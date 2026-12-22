"""Run from the repository root with Python 3 and Pandoc."""
from pathlib import Path
from html import escape
from datetime import date
import subprocess

site = 'https://lakshyaj02.github.io/'
github = 'https://github.com/lakshyaj02'
linkedin = 'https://www.linkedin.com/in/lakshya-jagadish-83b083209/'
name = 'Lakshya Jagadish'
intro = 'I write about LLM inference, GPU performance, and the systems that serve models at scale.'
nav = {'Blogs':'index.html','My Work':'work.html','About':'about.html','Random':'random.html'}

def page(file, active, title, summary, body, preview=None):
    links = ''
    for label, url in nav.items():
        current = ' aria-current="page"' if active == label else ''
        links += f'<a href="{url}"{current}>{label}</a>'
    url = site + (file if file != 'index.html' else '')
    title = escape(title) + ' · ' + name
    summary = escape(summary)
    work_style = '<link rel="stylesheet" href="work.css">' if file == 'work.html' else ''
    if file.startswith('note-'):
        work_style = '<link rel="stylesheet" href="post.css">'
    if preview:
        work_style += f"""
<meta property="og:type" content="article">
<meta property="og:image" content="{site}{preview}">
<meta name="twitter:image" content="{site}{preview}">
<meta name="author" content="{name}">
"""
    Path(file).write_text(f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<link rel="icon" href="assets/brand/lj.ico?v=fern">
<link rel="apple-touch-icon" href="assets/brand/lj.png?v=fern">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{summary}">
<link rel="canonical" href="{url}">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{summary}">
<meta name="twitter:card" content="{'summary_large_image' if preview else 'summary'}">
<link rel="stylesheet" href="site.css?v=3">
{work_style}<script src="site.js" defer></script>
</head><body>
<header><a class="brand" href="index.html"><img src="assets/brand/lj.png?v=fern" width="32" height="32" alt="" style="border-radius:7px">{name}</a>
<nav>{links}</nav>
<button id="theme" aria-label="Toggle dark mode"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M20.8 14A9 9 0 0 1 10 3.2 9 9 0 1 0 20.8 14Z"/></svg></button></header>
<main>{body}</main>
<footer>© {name}<a href="{github}">GitHub ↗</a><a href="{linkedin}">LinkedIn ↗</a></footer>
</body></html>
''')

rows = ''
topics = {}
for post in sorted(Path('notes').glob('*.md'), reverse=True):
    stamp, slug = post.stem.split('_',1)
    topic,title,desc,content = post.read_text().split('\n',3)
    when = 'Sample' if stamp.startswith('0000') else date.fromisoformat(stamp).strftime('%b %d, %Y')
    raw_title, raw_desc = title, desc
    title,desc,topic = map(escape,(title,desc,topic))
    topics[topic] = True
    file = 'note-' + slug + '.html'
    meta = f'<small><b>{topic}</b> · {when}</small>'
    rows += f'''<a class="row" data-topic="{topic}" href="{file}">
<div>{meta}<h3>{title}</h3><p>{desc}</p></div><span aria-hidden="true">↗</span></a>'''
    preview = f'assets/{slug}/social.png'
    options = ['--mathml'] if Path(preview).is_file() else []
    html = subprocess.check_output(['pandoc','-f','gfm','-t','html5','--no-highlight',*options],input=content,text=True)
    page(file,'Blogs',raw_title,raw_desc,f'''<article><a href="index.html">← All blogs</a>
<header>{meta}<h1>{title}</h1></header>{html}</article>''', preview if Path(preview).is_file() else None)

if not rows:
    rows = """<div class="row"><div><small><b>Upcoming essay</b> · Scheduling</small>
<h3>What makes scheduling LLM inference different?</h3>
<p>How serving a stream of tokens changes the scheduling problem compared with a database query or a web search.</p></div></div>"""
filters = ''.join(f'<button aria-pressed="false">{t}</button>' for t in topics)
page('index.html','Blogs','Inference notes',intro,f'''
<section class="hero"><div><small>AI SYSTEMS BLOG</small>
<h1>Inference <i>notes.</i></h1><p>{intro}</p></div>
<canvas width="1100" height="600" aria-hidden="true"></canvas></section>
<section><div class="bar"><h2>Blogs</h2><div id="filters" hidden><button aria-pressed="true">All</button>{filters}</div></div>
{rows}</section>''')
page('work.html','My Work','My Work','LLM serving, efficient inference and networking research.','''
<div class="portfolio">
<h1>My Work</h1>
<section><h2>Experience</h2><div>
<h3>SoftBank</h3><small>Software engineer (inference)</small>
<p>I build the systems that deploy and serve models for SoftBank’s Inference as a Service offering on <a href="https://infrinia.ai/">Infrinia</a>. I focus on making deployments reliable and keeping model endpoints available through failures so we meet our service-level objectives (SLOs).</p>
<h3>UT Austin</h3><small>Graduate Research Assistant</small>
<p>During my master’s, I studied block-sparse quantization and fast attention sketching for efficient inference.</p>
</div></section>
<section><h2>Publications<br> &amp; reports</h2><div>
<h3>Efficient quantization techniques for Large Language Models</h3>
<p>Lakshya Jagadish · Master’s report, UT Austin · May 2025</p>
<a href="https://repositories.lib.utexas.edu/items/c7592c5c-f605-48a1-931e-4937e4ad13b2">Texas ScholarWorks ↗</a> · <a href="https://repositories.lib.utexas.edu/bitstreams/91ee82d5-1782-4db2-bb12-34a330358f27/download">Download report (PDF)</a>
<h3>Multi Agent DeepRL based Joint Power and Subchannel Allocation in IAB Networks</h3>
<p>L. Jagadish, B. Sarma, R. Manivasakan · 2023</p>
<a href="https://arxiv.org/abs/2309.00144">Read on arXiv ↗</a>
<h3>RL-Based Algorithm for Input Queued Switches in Heavy Traffic: An Empirical Study</h3>
<p>L. Jagadish, P. Jhunjunwala, S. Maguluri · 2022</p>
<a href="docs/GT_Project_Report.pdf">Read report (PDF) ↗</a>
</div></section></div>''')
page('about.html','About','About',intro,f'''
<article><img src="profile.jpeg" alt="{name}" width="128">
<h1>About me</h1><p>I'm {name}. I’m an engineer working on AI infrastructure at SoftBank. {intro}</p>
<p>During my master's at UT Austin, I worked on block-sparse quantization and fast attention sketching. Before joining SoftBank, I interned at d-Matrix and Microsoft.</p>
<p>In my spare time, I enjoy reading, painting, hiking, and photography.</p>
<p>If you’d like to talk about anything related to inference and AI, feel free to message me on <a href="{linkedin}">LinkedIn</a>.</p>
</article>''')
# Retain old bookmarks without serving retired pages.
for old, destination, label in [('courses.html','about.html','About'), ('research.html','work.html','My Work')]:
    Path(old).write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8">
<link rel="icon" href="assets/brand/lj.ico?v=fern">
<link rel="apple-touch-icon" href="assets/brand/lj.png?v=fern">
<meta http-equiv="refresh" content="0;url={destination}">
<link rel="canonical" href="{site}{destination}"><title>{label}</title>
<a href="{destination}">{label}</a></html>''')

page('random.html','Random','Random','Notes beyond engineering.','''
<article><h1>Random</h1>
<p>A place for occasional notes on hikes, photography, and everything outside of engineering.</p>
</article>''')
