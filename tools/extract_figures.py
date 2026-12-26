"""Find the figures in a paper PDF and save each one as a PNG for review.

Usage (from the repository folder):
    python tools/extract_figures.py papers/dp18678.pdf
    python tools/extract_figures.py papers/dp18678.pdf --all      # include appendix figures (A1, B2, ...)

Output goes to papers/_figures/<pdf name>/ :
    fig_3_p14.png ...   one image per figure (caption excluded)
    review.html         a contact sheet: open it in a browser to compare candidates

How it works: it looks for captions such as "Figure 3:" and then takes the
graphics (lines, shapes, images) closest to that caption, above or below it,
plus the small text inside them (axis labels, legends). Check the result: odd
layouts can need a manual crop. Requires PyMuPDF (pip install pymupdf).
"""
import argparse
import html
import pathlib
import re

import pymupdf

CAPTION = re.compile(r"^\s*(Figure|FIGURE|Fig\.)\s+([A-Z]?\d+)\s*[:.]")
DPI = 200


def body_text_blocks(page):
    """Paragraph text: wide blocks with many words. Figures never extend into these."""
    out = []
    width = page.rect.width
    for b in page.get_text("blocks"):
        x0, y0, x1, y1, text = b[:5]
        if len(text.split()) > 12 and (x1 - x0) > 0.55 * width:
            out.append(pymupdf.Rect(x0, y0, x1, y1))
    return out


def graphics_rects(page):
    rects = [pymupdf.Rect(d["rect"]) for d in page.get_drawings() if d["rect"].width > 2 or d["rect"].height > 2]
    for img in page.get_images(full=True):
        rects += [pymupdf.Rect(r) for r in page.get_image_rects(img[0])]
    return [r for r in rects if r.width < page.rect.width * 0.98]  # drop full-page frames


def union(rects):
    u = pymupdf.Rect(rects[0])
    for r in rects[1:]:
        u |= r
    return u


def find_figure(page, cap_rect):
    """Return the figure rectangle belonging to a caption, or None."""
    body = body_text_blocks(page)
    g = graphics_rects(page)
    top_margin, bottom_margin = page.rect.height * 0.06, page.rect.height * 0.94

    def band(side):
        if side == "above":
            lo = max([b.y1 for b in body if b.y1 <= cap_rect.y0] + [top_margin])
            hi = cap_rect.y0
        else:
            lo = cap_rect.y1
            hi = min([b.y0 for b in body if b.y0 >= cap_rect.y1] + [bottom_margin])
        inside = [r for r in g if r.y0 >= lo - 2 and r.y1 <= hi + 2]
        return inside, lo, hi

    best = None
    for side in ("above", "below"):
        inside, lo, hi = band(side)
        if not inside:
            continue
        area = sum(r.width * r.height for r in inside) + len(inside)  # count also rewards many small strokes
        # prefer the side closest to the caption when both have graphics
        u = union(inside)
        gap = (cap_rect.y0 - u.y1) if side == "above" else (u.y0 - cap_rect.y1)
        score = area / (1 + max(gap, 0) / 20)
        if best is None or score > best[0]:
            best = (score, u, lo, hi)
    if best is None:
        return None
    _, u, lo, hi = best
    # add small text inside the band that touches the graphic (axis labels, legends, panel titles)
    for b in page.get_text("blocks"):
        r = pymupdf.Rect(b[:4])
        text = b[4].strip()
        is_label = len(text.split()) <= 12 or r.width < 0.55 * page.rect.width
        is_note = re.match(r"^(Notes?|Source|Sources)\b", text) is not None
        is_page_number = text.isdigit() and r.y0 > page.rect.height * 0.9
        if r.y0 >= lo - 2 and r.y1 <= hi + 2 and is_label and not (CAPTION.match(text) or is_note or is_page_number):
            if r.intersects(pymupdf.Rect(u.x0 - 40, u.y0 - 12, u.x1 + 40, u.y1 + 12)):
                u |= r
    u = u + (-6, -6, 6, 6)
    u.y0, u.y1 = max(u.y0, lo), min(u.y1, hi - 1)  # never cross into the caption or notes
    return u & page.rect


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf")
    ap.add_argument("--all", action="store_true", help="include appendix figures")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    pdf = pathlib.Path(args.pdf)
    out = pathlib.Path(args.out) if args.out else pdf.parent / "_figures" / pdf.stem
    out.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(pdf)
    found, seen = [], set()

    for page in doc:
        for b in page.get_text("blocks"):
            m = CAPTION.match(b[4])
            if not m:
                continue
            label = m.group(2)
            if (label[0].isalpha() and not args.all) or label in seen:
                continue  # skip appendix figures, and in-text references repeated later
            cap = pymupdf.Rect(b[:4])
            rect = find_figure(page, cap)
            if rect is None or rect.height < 40:
                continue
            seen.add(label)
            name = f"fig_{label}_p{page.number + 1}.png"
            page.get_pixmap(clip=rect, dpi=DPI).save(out / name)
            caption = " ".join(b[4].split())
            found.append((label, page.number + 1, name, caption))
            print(f"Figure {label} (page {page.number + 1}) -> {out / name}")

    cards = "".join(
        f'<div class="c"><img src="{n}"><p><b>Figure {html.escape(l)}</b> · page {p}<br>{html.escape(c)}</p></div>'
        for l, p, n, c in found)
    (out / "review.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Figures: " + html.escape(pdf.name) + "</title>"
        "<style>body{font:14px system-ui;margin:20px;background:#f4f4f2}.c{background:#fff;margin:0 0 20px;padding:12px;"
        "border-radius:8px;max-width:900px}img{max-width:100%;border:1px solid #ddd}</style>"
        f"<h1>{html.escape(pdf.name)}: {len(found)} figures</h1>" + cards, encoding="utf-8")
    print(f"\n{len(found)} figures saved. Open {out / 'review.html'} to compare them.")
    if not found:
        print("No figures found - the paper may only have tables. Consider building a chart from a table.")


if __name__ == "__main__":
    main()
