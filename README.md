# Inference notes

[Read the Journal](https://lakshyaj02.github.io/)

## Set up once on macOS

Use a local checkout with permission to push to origin/main. Install Git, Python 3.10+ and Pandoc 3+ first. If you use Homebrew, run `brew install python pandoc`.

```sh
git clone https://github.com/lakshyaj02/lakshyaj02.github.io.git
cd lakshyaj02.github.io
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

In a new terminal, return to this checkout and run `source .venv/bin/activate`. Use a UTF-8 environment. GitHub Pages serves the committed HTML. No CI secrets or additional deployment workflow are required.

## Write a post

```sh
git pull --ff-only
python publish.py --new fundamentals-of-llm-inference
```

Open the sibling directory `../inference-articles/drafts` as an Obsidian vault or in VS Code. The script creates a Markdown file and a matching image folder there. Keep this vault private. It is outside the site repository and is not backed up by a site push.

Fill in the header, then write the body below it. Use plain Markdown with standard links. Omit a repeated title heading. Example:

```markdown
---
title: "Fundamentals of LLM inference"
slug: fundamentals-of-llm-inference
category: Inference
summary: "How a prompt turns into a stream of tokens."
status: draft
publish_to: [website, medium, x]
---

## Prefill and decode

Write your article here.

![Timeline of prefill and decode](assets/fundamentals-of-llm-inference/timeline.png)
```

Use PNG, JPEG, GIF, or WebP files in the matching folder. Use letters, digits, hyphens and underscores in filenames. Reserve social.png for the generated card. Use full HTTP(S) URLs or heading anchors. Use dollar delimiters for math, fenced code for snippets, and standard Markdown image syntax instead of wiki links. Only use trusted drafts. Remove private comments, hidden markup and image metadata before publishing. The entire article body and referenced image files become public.

## Preview and release

```sh
python publish.py fundamentals-of-llm-inference
```

This creates a fresh local release folder under `../inference-articles/exports`. Open the printed preview file. The script does not rewrite sentences. It renders Markdown as HTML. Review the typography, images, formulas and links. Add `--check-links` to contact external URLs during preview. Publishing checks them automatically. Missing images, invalid links and HTTP 404/410 stop the release. Other network failures print warnings, so check those links manually.

When ready, set `status: ready` in the private draft and save. Confirm the working tree is clean, then run:

```sh
python publish.py fundamentals-of-llm-inference --publish
```

This publishes **only the website**. It commits the article source, rendered post, updated homepage, referenced images and social card to main, then pushes to origin. It uses today's local date and refuses existing slugs. If the push fails after committing, inspect `git status` and `git log -1`, resolve the push problem and push the existing commit. Do not rerun publication. For later edits update the dated source in notes, run `python build.py`, review the diff and commit the changes. Each source starts with category, title and summary on separate lines.

## Cross-post after the website URL opens

- **Medium** — Import the live URL from canonical.txt or open medium.html locally and copy the rendered article into a Medium draft. Check the canonical URL, images, code, equations and tables in the editor. Upload images from the release's site/assets folder if the clipboard drops them.
- **X** — Use x-post.txt for a link post, x-article.txt for a plain-text article draft, or x-thread.txt for a verbatim text split. The horizontal separators mark individual posts. Check lengths and line breaks before sending. Attach images manually. The generated 1200 × 630 social.png is under site/assets/<slug>/.
- **Timing** — The tool does not sign in to Medium or X, publish social posts, or guarantee simultaneous release. Wait for the public website URL to work before sharing it. Platform formatting can differ.

Omit medium or x from publish_to if you don't want those exports. No sample posts or private exports belong in this repository.
