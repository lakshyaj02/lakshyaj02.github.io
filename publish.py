"""Prepare Journal, Medium and X from a single private Markdown draft."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

import yaml
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
VAULT = ROOT.parent / 'inference-articles'
SITE = 'https://lakshyaj02.github.io/'
NAME = 'Lakshya Jagadish'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def pandoc(text, fmt):
    return subprocess.check_output(['pandoc', '-f', 'gfm', '-t', fmt,
                                    '--wrap=none', '--no-highlight', '--mathml'],
                                   input=text, text=True)


def read_post(path, slug):
    text = path.read_text(encoding='utf-8-sig')
    parts = re.split(r'^---[ \t]*$', text, maxsplit=2, flags=re.M)
    require(len(parts) == 3 and not parts[0].strip(), 'Missing YAML header')
    data = yaml.safe_load(parts[1])
    require(isinstance(data, dict) and data.get('slug') == slug, 'Check the slug in the header')
    for key in ('title', 'category', 'summary'):
        value = data.get(key)
        require(isinstance(value, str) and value.strip() and len(value.splitlines()) == 1,
                f'Provide one line for {key}')
    require(data.get('author', NAME) == NAME, 'Check author')
    require(data.get('status') in ('draft', 'ready'), 'Use status: draft or ready')
    targets = data.get('publish_to', ['website', 'medium', 'x'])
    require(isinstance(targets, list) and 'website' in targets and
            set(targets) <= {'website','medium','x'}, 'Invalid publish_to list')
    body = parts[2].lstrip('\n')
    require(body.strip(), 'The article is empty')
    require(not re.search(r'!\[\[|\[\[.*?\]\]', body), 'Use standard Markdown links')
    return data, targets, body


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls, self.ids, self.images = set(), set(), set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.add(a['id'])
        require(tag not in ('script','iframe','object','embed','base','style','form'),
                f'Unsupported element: {tag}')
        require(not any(k.startswith('on') or k == 'srcset' for k in a), 'Unsupported HTML attribute')
        if tag == 'img':
            require(a.get('alt') and a.get('src'), 'Images need a path and alt text')
            self.images.add(a['src'])
        if tag == 'a':
            self.urls.add(a.get('href',''))


def check_url(url):
    try:
        with urlopen(Request(url, headers={'User-Agent':'JournalLinkCheck/1.0'}), timeout=8):
            return None
    except HTTPError as exc:
        if exc.code in (404, 410):
            return 'Broken link: ' + url
        print('Could not verify:', url, exc.code)
    except (URLError, OSError, ValueError) as exc:
        print('Could not verify:', url, exc)


def validate(html, slug, dest, online):
    links = Links()
    links.feed(html)
    external = []
    for url in sorted(links.urls):
        if url.startswith('#'):
            require(url[1:] in links.ids, 'Missing heading: ' + url)
        elif url.startswith('mailto:'):
            continue
        else:
            parsed = urlsplit(url)
            require(parsed.scheme in ('http','https') and parsed.hostname and
                    not re.search(r'\s', url), 'Use a full HTTP(S) link: ' + url)
            external.append(url)
    if online:
        with ThreadPoolExecutor(max_workers=5) as pool:
            errors = list(filter(None, pool.map(check_url, external)))
        require(not errors, '\n'.join(errors))
    for src in links.images:
        require(re.fullmatch(r'assets/'+re.escape(slug)+r'/[A-Za-z0-9_-]+\.(png|jpe?g|webp|gif)', src)
                and not src.endswith('/social.png'), 'Use a local image in assets/'+slug+'/: '+src)
        image = (VAULT/'drafts'/src).resolve()
        require(image.is_relative_to(VAULT.resolve()) and image.is_file(), 'Missing image: '+src)
        with Image.open(image) as im:
            im.verify()
        shutil.copyfile(image, dest/image.name)
    return links.images


def social_card(title, dest):
    card = Image.new('RGB', (1200,630), '#f7f1e5')
    draw = ImageDraw.Draw(card)
    def font(size):
        for face in ('Georgia.ttf','/System/Library/Fonts/Supplemental/Georgia.ttf','DejaVuSerif.ttf'):
            try:
                return ImageFont.truetype(face,size)
            except OSError:
                pass
        return ImageFont.load_default(size=size)
    for size in range(78,23,-2):
        face = font(size)
        lines = ['']
        for word in title.split():
            trial = (lines[-1]+' '+word).strip()
            if draw.textlength(trial,font=face)>1050:
                lines.append(word)
            else:
                lines[-1] = trial
        if len(lines)*(size+16)<=375 and all(draw.textlength(s,font=face)<=1050 for s in lines):
            break
    else:
        raise ValueError('Title does not fit social card')
    draw.text((72,55),'Inference notes.',font=font(38),fill='#a43a20')
    draw.line((72,126,1128,126),fill='#a43a20',width=2)
    draw.multiline_text((72,166),'\n'.join(lines),font=face,spacing=12,fill='#342921')
    draw.text((72,542),NAME,font=font(32),fill='#a43a20')
    card.save(dest)


def exports(folder, data, targets, body, html, url, images):
    title = data['title']
    if 'medium' in targets:
        # Keep local images visible before deployment.
        for src in images:
            html = html.replace('src="'+src+'"','src="site/'+src+'"')
        (folder/'medium.html').write_text(
            '<!doctype html><meta charset="utf-8"><title>'+escape(title)+'</title>'
            '<style>body{max-width:700px;margin:3em auto;font:20px/1.6 Georgia}'
            'img{max-width:100%}pre{white-space:pre-wrap}</style><h1>'+escape(title)+'</h1>'+html)
        (folder/'canonical.txt').write_text(url+'\n')
    if 'x' in targets:
        plain = pandoc(body,'plain')
        (folder/'x-article.txt').write_text(title+'\n\n'+plain)
        # Conservative character budget. Never silently truncate a sentence.
        post = title+'\n\n'+url
        if len(title)>120:
            post = url
        (folder/'x-post.txt').write_text(post+'\n')
        chunks = []
        for para in re.split(r'\n\s*\n',plain.strip()):
            while len(para)>120:
                end = max(para.rfind('. ',0,120)+1, 0)
                if end<45:
                    end = para.rfind(' ',0,121)
                if end<=0:
                    raise ValueError('Long unbroken text in X draft. Use publish_to: [website, medium]')
                chunks.append(para[:end])
                para = para[end:].lstrip()
            if para:
                chunks.append(para)
        (folder/'x-thread.txt').write_text('\n\n---\n\n'.join([post,*chunks])+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('slug')
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--new', action='store_true')
    action.add_argument('--publish', action='store_true')
    parser.add_argument('--check-links', action='store_true', help='check external URLs during preview')
    args = parser.parse_args()
    slug = args.slug
    require(re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*',slug), 'Use a lowercase hyphenated slug')
    draft = VAULT/'drafts'/(slug+'.md')
    if args.new:
        draft.parent.mkdir(parents=True,exist_ok=True)
        (VAULT/'drafts'/'assets'/slug).mkdir(parents=True,exist_ok=True)
        with draft.open('x') as f:
            f.write((ROOT/'article-template.md').read_text().replace('SLUG',slug))
        print('Write here:',draft)
        return

    data, targets, body = read_post(draft,slug)
    filename = 'note-'+slug+'.html'
    asset = Path('assets')/slug
    note = Path('notes')/(date.today().isoformat()+'_'+slug+'.md')
    require(not (ROOT/filename).exists() and not (ROOT/asset).exists() and
            not list((ROOT/'notes').glob('*_'+slug+'.md')), 'Slug already published or reserved')
    if args.publish:
        require(data['status']=='ready', 'Set status: ready before publishing')
        require(git('branch','--show-current')=='main' and not git('status','--porcelain'),
                'Use a clean main checkout')
        require(git('ls-remote','origin','refs/heads/main').split()[0]==git('rev-parse','HEAD'),
                'Sync main with origin first')

    out = VAULT/'exports'/slug
    out.mkdir(parents=True,exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='release-',dir=out))
    dest = folder/'site'
    (dest/asset).mkdir(parents=True)
    html = pandoc(body,'html5')
    images = validate(html,slug,dest/asset,args.publish or args.check_links)
    social_card(data['title'],dest/asset/'social.png')
    for item in ('build.py','site.css','site.js','post.css','work.css','profile.jpeg'):
        if (ROOT/item).exists():
            shutil.copyfile(ROOT/item,dest/item)
    shutil.copytree(ROOT/'notes',dest/'notes')
    for item in (ROOT/'assets').glob('*'):
        if item.is_dir():
            shutil.copytree(item,dest/'assets'/item.name)
    (dest/note).write_text('\n'.join([data['category'],data['title'],data['summary'],body]))
    subprocess.run([sys.executable,'build.py'],cwd=dest,check=True)
    url = SITE+filename
    exports(folder,data,targets,body,html,url,images)
    print('Preview:',dest/filename)
    print('Exports:',folder)
    if not args.publish:
        return

    paths = [note, Path(filename), Path('index.html'), asset/'social.png', *map(Path,sorted(images))]
    for path in paths:
        (ROOT/path).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(dest/path, ROOT/path)
    names = list(map(str,paths))
    git('add','--',*names)
    git('commit','--only','-m','Publish '+data['title'],'--',*names)
    print('Committed',git('rev-parse','--short','HEAD'))
    git('push','origin','HEAD:main')
    print('Pushed to main. Check GitHub Pages before sharing:',url)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, yaml.YAMLError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
