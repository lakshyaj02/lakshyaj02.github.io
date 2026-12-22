"""Run with python -m unittest test_publish. Uses a disposable local Git remote."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from PIL import Image


class PublishTest(unittest.TestCase):
    def test_release(self):
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            site = home/'site'
            site.mkdir()
            for path in ['publish.py','article-template.md','build.py','site.css','post.css','site.js','index.html']:
                shutil.copyfile(Path(__file__).parent/path, site/path)
            (site/'notes').mkdir()

            def run(*args, success=True):
                proc = subprocess.run(args, cwd=site, capture_output=True, text=True)
                self.assertEqual(proc.returncode == 0, success, proc.stderr)
                return proc.stdout.strip()

            def publish(*args, **kw):
                return run(sys.executable,'publish.py','sample',*args,**kw)

            run('git','init','-b','main')
            run('git','config','user.name','Local test')
            run('git','config','user.email','local@example.invalid')
            run('git','add','.')
            run('git','commit','-m','Test fixture')
            run('git','init','--bare','../remote')
            run('git','remote','add','origin','../remote')
            run('git','push','origin','main')
            publish('--new')
            vault = home/'inference-articles'
            md = vault/'drafts/sample.md'
            publish('--new',success=False)
            text = md.read_text().replace('title: ""','title: "A & B"').replace('summary: ""','summary: Exact')
            text += 'Keep these words.\n\n![Graph](assets/sample/test.png)\n'
            md.write_text(text)
            publish(success=False)
            images = vault/'drafts/assets/sample'
            Image.new('RGB',(8,8)).save(images/'test.png')
            (images/'secret.txt').write_text('private')
            publish()
            self.assertEqual(run('git','status','--porcelain'),'')
            publish('--publish',success=False)
            md.write_text(text.replace('status: draft','status: ready'))
            publish('--publish')
            self.assertEqual(run('git','rev-parse','HEAD'),run('git','--git-dir=../remote','rev-parse','main'))
            self.assertFalse((site/'assets/sample/secret.txt').exists())
            self.assertIn('A &amp; B',(site/'index.html').read_text())
            self.assertIn('Keep these words.',(site/'note-sample.html').read_text())
            with Image.open(site/'assets/sample/social.png') as im:
                self.assertEqual(im.size,(1200,630))
            for path in ['medium.html','x-article.txt','x-thread.txt','x-post.txt','canonical.txt']:
                self.assertTrue(list((vault/'exports/sample').glob('*/'+path)))
            publish('--publish',success=False)
