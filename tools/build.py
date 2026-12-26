"""Build the website from content/site.json.

Usage (from the repository folder):
    python tools/build.py

What it does:
  1. Checks content/site.json for common mistakes (missing fields, missing files).
  2. Writes data.js, which the browser uses for the interactive features.
  3. Writes index.html from templates/index.template.html, filling in a plain
     HTML copy of the papers and student projects. Search engines and link-preview
     bots read this copy; in the browser, app.js replaces it with the interactive version.
  4. Updates the date in sitemap.xml.

Only the Python standard library is needed.
"""
import datetime
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content" / "site.json"
TEMPLATE = ROOT / "templates" / "index.template.html"

REQUIRED = ["id", "title", "authors", "venue", "year", "status", "tags", "abstract", "links"]
STATUSES = {"published", "working"}


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


# ---------------------------------------------------------------- checks
def check(data):
    problems, warnings = [], []
    ids = set()
    for p in data["papers"]:
        name = f'paper {p.get("id")} ({str(p.get("title", ""))[:40]})'
        for k in REQUIRED:
            if k not in p or p[k] in (None, ""):
                problems.append(f"{name}: missing '{k}'")
        if p.get("id") in ids:
            problems.append(f"{name}: duplicate id")
        ids.add(p.get("id"))
        if p.get("status") not in STATUSES:
            problems.append(f"{name}: status must be 'published' or 'working'")
        if "pin" in p and not isinstance(p["pin"], int):
            problems.append(f"{name}: 'pin' must be a whole number (1 = top)")
        for field in ("figure",):
            if p.get(field) and not (ROOT / p[field]).exists():
                warnings.append(f"{name}: {field} file not found: {p[field]}")
        if p.get("audio") and not (ROOT / p["audio"]["src"]).exists():
            warnings.append(f"{name}: audio file not found: {p['audio']['src']}")
        if p.get("figure") and not p.get("takeaway"):
            warnings.append(f"{name}: has a figure but no 'takeaway' (key finding)")
    return problems, warnings


# ---------------------------------------------------------------- static HTML
def pin(p):
    """Papers with a 'pin' go first in the paper list and publication cards (1 = top)."""
    return p.get("pin", float("inf"))


def card_venue(p):
    """Published: journal. Working paper: journal status if more than 'Under review', else the IZA number."""
    if p["status"] == "published":
        return p["venue"]
    return p["venue"] if p.get("venue") and p["venue"] != "Under review" else p.get("detail", "")


def card(p):
    venue = f'{esc(card_venue(p))}, {p["year"]}'
    thumb = f'<div class="thumb"><img src="{esc(p["figure"])}" alt="" loading="lazy"></div>' if p.get("figure") else ""
    return (f'<button class="fcard" data-paper="{p["id"]}">{thumb}<div class="body">'
            f'<div class="title">{esc(p["title"])}</div><div class="authors">{esc(p["authors"])}</div>'
            f'<div class="venue">{venue}</div></div></button>')


def row(p):
    venue = esc(p["venue"]) + (f', {esc(p["detail"])}' if p.get("detail") and p["status"] == "published" else "")
    links = "".join(f'<a class="btn" href="{esc(u)}">{esc(l)}</a>' for l, u in p["links"])
    finding = f'<p><strong>Key finding:</strong> {esc(p["takeaway"])}</p>' if p.get("takeaway") else ""
    return (f'<div class="prow" id="row-{p["id"]}"><button aria-expanded="false"><div>'
            f'<div class="ptitle">{esc(p["title"])}</div><div class="authors">{esc(p["authors"])}</div>'
            f'<div class="venue">{venue}</div></div><div class="year">{p["year"]}</div></button>'
            f'<div class="pdetail">{finding}<p class="abstract">{esc(p["abstract"])}</p>'
            f'<div class="links">{links}</div></div></div>')


def student(s):
    return (f'<button class="scard"><div class="simg"></div><div class="sbody">'
            f'<div class="stitle">{esc(s["title"])}</div><div class="sauthor">{esc(s["author"])}</div>'
            f'</div></button>')


def fill(tpl, el_id, inner):
    pattern = re.compile(r'(<(div|ul)[^>]*\bid="%s"[^>]*>)(.*?)(</\2>)' % re.escape(el_id), re.S)
    if not pattern.search(tpl):
        sys.exit(f"ERROR: container #{el_id} not found in {TEMPLATE.name}")
    return pattern.sub(lambda m: m.group(1) + inner + m.group(4), tpl, count=1)


def main():
    data = json.loads(CONTENT.read_text(encoding="utf-8"))
    problems, warnings = check(data)
    for w in warnings:
        print("warning:", w)
    if problems:
        print("\n".join("ERROR: " + p for p in problems))
        sys.exit(1)

    papers = data["papers"]
    order = {"published": 0, "working": 1}
    listed = sorted(papers, key=lambda p: (pin(p), order[p["status"]], -p["year"] if p["status"] == "working" else 0))
    featured = sorted([p for p in papers if p.get("featured") and p["status"] == "published"], key=pin)
    featured_wp = sorted([p for p in papers if p.get("featured") and p["status"] == "working"],
                         key=lambda p: (-p["year"], -p["id"]))

    # 1) data.js for the browser
    (ROOT / "data.js").write_text(
        "// GENERATED by tools/build.py from content/site.json - edit that file, not this one.\n"
        "window.SITE_DATA = " + json.dumps(data, indent=2, ensure_ascii=False) + ";\n", encoding="utf-8", newline="\n")

    # 2) index.html with a crawler-readable copy of the content
    tpl = TEMPLATE.read_text(encoding="utf-8")
    tpl = fill(tpl, "featured", "".join(card(p) for p in featured))
    tpl = fill(tpl, "featured-wp", "".join(card(p) for p in featured_wp))
    tpl = fill(tpl, "paper-list", "".join(row(p) for p in listed))
    tpl = fill(tpl, "ongoing", "".join(
        f'<li><span class="t">{esc(o["title"])}</span> <span class="muted">(with {esc(o["authors"])})</span></li>'
        for o in data["ongoing"]))
    tpl = fill(tpl, "theses", "".join(student(s) for s in data["students"]["theses"]))
    tpl = fill(tpl, "covid", "".join(student(s) for s in data["students"]["covid"]))
    tpl = tpl.replace("<html lang=\"en\">",
                      "<html lang=\"en\">\n<!-- GENERATED by tools/build.py - edit templates/index.template.html instead. -->", 1)
    (ROOT / "index.html").write_text(tpl, encoding="utf-8", newline="\n")

    # 3) sitemap date
    sm = ROOT / "sitemap.xml"
    if sm.exists():
        today = datetime.date.today().isoformat()
        sm.write_text(re.sub(r"<lastmod>[^<]*</lastmod>", f"<lastmod>{today}</lastmod>", sm.read_text(encoding="utf-8"), count=1),
                      encoding="utf-8", newline="\n")

    print(f"Built site: {len(papers)} papers ({len(featured)} featured publications, "
          f"{len(featured_wp)} featured working papers), {len(warnings)} warning(s).")


if __name__ == "__main__":
    main()
