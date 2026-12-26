# CLAUDE.md: martinabel.net

Personal academic website of Martin Abel (Peter M. Small Associate Professor of Economics, Bowdoin College).
Plain HTML/CSS/JS, hosted on GitHub Pages from this repository (`martinabel81/website`, branch `main`),
custom domain martinabel.net. Martin is an economist, not a programmer, and is using this project partly to
learn Claude Code. Explain what you do in plain language, show commands before running anything unusual,
and keep changes small and reviewable.

## Layout
| Path | Role |
|---|---|
| `content/site.json` | **Source of truth** for all papers, work in progress and student research. Edit this. |
| `templates/index.template.html` | Page layout, bio, teaching, SEO tags. Edit this, not `index.html`. |
| `index.html`, `data.js` | **Generated** by `python tools/build.py`. Never edit by hand. |
| `app.js`, `style.css` | Interactive behaviour (pop-ups, filters, search, BibTeX, audio) and design. |
| `assets/figures/` | Key figure per paper (PNG). `assets/audio/` AI audio summaries. `assets/og-image.png` link preview. |
| `tools/` | Python helpers: `build.py`, `find_papers.py`, `download_paper.py`, `extract_figures.py`, `config.json`. |
| `papers/` | Local PDFs and figure candidates. Git-ignored: never publish full-text PDFs from here. |

## Paper fields (content/site.json → papers[])
`id` (unique int), `title`, `authors` (comma-separated, display order), `venue` (journal, or "Under review"),
`year`, `detail` (e.g. "73(1): 307-338, 2024" or "IZA DP 18678"), `status` ("published" | "working"),
`featured` (true = card at top), `pin` (optional whole number; pinned papers go first in "All papers" and the
publication cards, 1 = top), `tags` (reuse existing: Labor, Behavioral, Development, South Africa,
Discrimination, COVID-19, Gender, Health, AI), `abstract` (verbatim from journal/IZA), `takeaway` (one-sentence
key finding shown above the figure), `figure` (path), `figureCaption` (what the figure shows + "(Figure N)"),
`audio` ({"src", "length"}), `links` ([label, url] pairs: PDF, Published version / IZA page, Replication files),
`media` ([outlet, url] pairs), `note`.

## Workflows
- **Check for new papers**: `python tools/find_papers.py` → report in `papers/new_candidates.md`. Ask Martin which to add.
- **Add a paper**: `python tools/download_paper.py iza:NNNNN` → copy the abstract verbatim from the IZA/journal page →
  add an entry to `content/site.json` → `python tools/build.py`.
- **Pick a figure**: `python tools/extract_figures.py papers/<file>.pdf` → view the PNGs in `papers/_figures/<file>/`
  → propose the main results figure (prefer graphs over tables and design diagrams) → after Martin approves, copy to
  `assets/figures/<short-name>.png` (max ~1400 px wide) and set `figure`, `figureCaption`, `takeaway`.
  If a paper has only tables, offer to draw a simple chart from the main table and say clearly it is a new chart.
- **Audio summary**: Martin makes it in NotebookLM; save as `assets/audio/<short-name>.m4a`, set `audio`.
- **Publish**: `python tools/build.py` → preview (open `index.html`) → `git add -A` → `git commit` with a clear
  message → `git push`. GitHub Pages updates martinabel.net within ~1 minute.

## Rules
- **Never invent research content.** Abstracts are copied verbatim; numbers in key findings must come from the paper.
  Martin approves every `takeaway` and figure choice before publishing.
- Label AI-generated material as such (audio summaries already carry a disclaimer in `app.js`).
- Keep the site dependency-free for visitors: no frameworks, no trackers without asking, external hosts only Google Fonts.
- Do not commit anything from `papers/`, large raw media (> 20 MB), or private files.
- Run `python tools/build.py` before every commit and fix any ERROR it prints; warnings list missing figures/audio.
- `tools/find_papers.py` and `tools/download_paper.py` were written without live network testing; if a source
  changed its page layout, fix the parser rather than guessing results.
- The DNS for martinabel.net is managed at WordPress.com (4 GitHub A records + `www` CNAME). Do not change the
  repository's Pages/custom-domain settings unless Martin asks.
