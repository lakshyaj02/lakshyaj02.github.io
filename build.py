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
nav = {'Blogs':'index.html','My Work':'research.html','About':'about.html','Random':'random.html'}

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
<link rel="stylesheet" href="site.css">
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
page('research.html','My Work','My Work','Papers and reports on reinforcement learning and networking.','''
<article><h1>My Work</h1>
<h2>LLM serving at SoftBank</h2>
<p>I work on deploying models across GPU clusters. My work includes integrating vLLM with NVIDIA Dynamo and improving how inference services recover from failures.</p>
<h2>Efficient inference at UT Austin</h2>
<p>My graduate work explored block-sparse quantization and fast attention sketching.</p>
<hr><h2>Earlier research</h2>
<h2>Multi Agent DeepRL based Joint Power and Subchannel Allocation in IAB Networks</h2>
<p>L. Jagadish, B. Sarma, R. Manivasakan<br>ECCS 2023 · Vienna, Austria</p>
<a href="https://ieeexplore.ieee.org/abstract/document/10295504">Read paper ↗</a>
<h2>RL-Based Algorithm for Input Queued Switches in Heavy Traffic: An Empirical Study</h2>
<p>L. Jagadish, P. Jhunjunwala, S. Maguluri · 2022</p>
<a href="docs/GT_Project_Report.pdf">Read report (PDF) ↗</a></article>''')
page('about.html','About','About',intro,f'''
<article><img src="profile.jpeg" alt="{name}" width="128">
<h1>About me</h1><p>I'm {name}. I’m an engineer working on AI infrastructure at SoftBank. {intro}</p>
<p>During my master's at UT Austin, I worked on block-sparse quantization and fast attention sketching. Before joining SoftBank, I interned at d-Matrix and Microsoft.</p>
<p>Away from my keyboard, I like exploring national parks and finding places to photograph the night sky.</p>
<a href="courses.html">Coursework</a> · <a href="mailto:lakshyaj@utexas.edu">Email</a></article>''')
page('courses.html','About','Coursework','Graduate and undergraduate courses.',
      '<article><a href="about.html">← About</a><h1>Coursework</h1>'+Path('courses.inc').read_text()+'</article>')

page('random.html','Random','Random','Notes beyond engineering.','''
<article><h1>Random</h1>
<p>A place for occasional notes on hikes, photography, and everything outside of engineering.</p>
</article>''')
