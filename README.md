# martinabel.net

Academic website of Martin Abel. Plain HTML/CSS/JS on GitHub Pages, custom domain martinabel.net.

## How it fits together
```
content/site.json  ─┐
templates/index.template.html ─┤  python tools/build.py  →  index.html + data.js  →  git push  →  martinabel.net
assets/ (figures, audio, CV) ──┘
```
- Edit **content/site.json** (papers, work in progress, student research) and **templates/index.template.html** (bio, teaching).
- **index.html** and **data.js** are generated. Don't edit them by hand.
- See **CLAUDE.md** for paper fields and workflows, and **GETTING-STARTED.md** for the Claude Code setup.

## Tools (run from this folder)
| Command | What it does |
|---|---|
| `python tools/build.py` | Check the content and rebuild the site |
| `python tools/find_papers.py` | Look on OpenAlex, RePEc and IZA for papers not yet on the site |
| `python tools/download_paper.py iza:18976` | Download a paper PDF into `papers/` (not published) |
| `python tools/extract_figures.py papers/dp18976.pdf` | Save every figure as a PNG in `papers/_figures/` for review |

One-time setup: `pip install -r tools/requirements.txt`

## Link to a paper
`martinabel.net/#paper-19` opens that paper directly.
