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

def page(file, active, title, summary, body):
    links = ''
    for label, url in nav.items():
        current = ' aria-current="page"' if active == label else ''
        links += f'<a href="{url}"{current}>{label}</a>'
    url = site + (file if file != 'index.html' else '')
    title = escape(title) + ' · ' + name
    summary = escape(summary)
    Path(file).write_text(f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{summary}">
<link rel="canonical" href="{url}">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{summary}">
<meta name="twitter:card" content="summary">
<link rel="stylesheet" href="site.css?v=2">
<script src="site.js" defer></script>
</head><body>
<header><a class="brand" href="index.html"><svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true"><path fill="currentColor" d="M1 20l15 8 15-8v5l-15 8L1 25zm0-7 15 8 15-8v5l-15 8L1 18zm0-2 15-9 15 9-15 8z"/></svg>{name}</a>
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
    title,desc,topic = map(escape,(title,desc,topic))
    topics[topic] = True
    file = 'note-' + slug + '.html'
    meta = f'<small><b>{topic}</b> · {when}</small>'
    rows += f'''<a class="row" data-topic="{topic}" href="{file}">
<div>{meta}<h3>{title}</h3><p>{desc}</p></div><span aria-hidden="true">↗</span></a>'''
    html = subprocess.check_output(['pandoc','-f','gfm','-t','html5','--no-highlight'],input=content,text=True)
    page(file,'Blogs',title,desc,f'''<article><a href="index.html">← All blogs</a>
<header>{meta}<h1>{title}</h1><p>{desc}</p></header>{html}</article>''')

if not rows:
    rows = """<div class="row"><div><small><b>Upcoming essay</b> · Scheduling</small>
<h3>What makes scheduling LLM inference different?</h3>
<p>How serving a stream of tokens changes the scheduling problem compared with a database query or a web search.</p></div></div>"""
filters = ''.join(f'<button aria-pressed="false">{t}</button>' for t in topics)
page('index.html','Blogs','Inference notes',intro,f'''
<section class="hero"><div><small>ML SYSTEMS BLOG</small>
<h1>Inference <i>notes.</i></h1><p>{intro}</p></div>
<canvas width="1100" height="600" aria-hidden="true"></canvas></section>
<section><div class="bar"><h2>Blogs</h2><div id="filters" hidden><button aria-pressed="true">All</button>{filters}</div></div>
{rows}</section>''')
page('work.html','My Work','My Work','LLM serving, efficient inference and networking research.','''
<section class="hero work"><small>ENGINEERING &amp; RESEARCH</small>
<h1>My <i>work.</i></h1>
<p>From wireless networks to serving language models at scale.</p>
<canvas width="2200" height="240" aria-hidden="true"></canvas></section>
<section><div class="bar"><h2>ML systems</h2></div>
<div class="row"><div><small><b>SoftBank</b> · AI infrastructure</small>
<h3>Serving language models across GPU clusters</h3>
<p>I integrate vLLM with NVIDIA Dynamo and work on how inference services recover from failures.</p></div></div>
<div class="row"><div><small><b>UT Austin</b> · Graduate research</small>
<h3>Efficient inference</h3>
<p>I studied block-sparse quantization and fast attention sketching during my master’s.</p></div></div></section>
<section><div class="bar"><h2>Selected research</h2></div>
<a class="row" href="https://arxiv.org/abs/2309.00144"><div>
<small><b>Read on arXiv</b> · 2023</small>
<h3>Multi Agent DeepRL based Joint Power and Subchannel Allocation in IAB Networks</h3>
<p>L. Jagadish, B. Sarma, R. Manivasakan</p></div><span aria-hidden="true">↗</span></a>
<a class="row" href="docs/GT_Project_Report.pdf"><div>
<small><b>Read report (PDF)</b> · 2022</small>
<h3>RL-Based Algorithm for Input Queued Switches in Heavy Traffic: An Empirical Study</h3>
<p>L. Jagadish, P. Jhunjunwala, S. Maguluri</p></div><span aria-hidden="true">↗</span></a></section>''')
page('about.html','About','About',intro,f'''
<article><img src="profile.jpeg" alt="{name}" width="128">
<h1>About me</h1><p>I'm {name}. I’m an engineer working on AI infrastructure at SoftBank. {intro}</p>
<p>During my master's at UT Austin, I worked on block-sparse quantization and fast attention sketching. Before joining SoftBank, I interned at d-Matrix and Microsoft.</p>
<p>In my spare time, I enjoy reading, painting, hiking, and photography.</p>
<p>If you’d like to talk about anything related to inference and AI, feel free to message me on <a href="{linkedin}">LinkedIn</a>.</p>
<a href="mailto:lakshyaj@utexas.edu">Email</a></article>''')
# Retain old bookmarks without serving retired pages.
for old, destination, label in [('courses.html','about.html','About'), ('research.html','work.html','My Work')]:
    Path(old).write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="refresh" content="0;url={destination}">
<link rel="canonical" href="{site}{destination}"><title>{label}</title>
<a href="{destination}">{label}</a></html>''')

page('random.html','Random','Random','Notes beyond engineering.','''
<article><h1>Random</h1>
<p>A place for occasional notes on hikes, photography, and everything outside of engineering.</p>
</article>''')
