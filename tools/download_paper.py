"""Download a paper PDF into the papers/ folder (which is not published).

Usage (from the repository folder):
    python tools/download_paper.py iza:18976
    python tools/download_paper.py doi:10.3368/jhr.1120-11318R3
    python tools/download_paper.py https://example.org/paper.pdf  --name partisan

iza:NUMBER  downloads the IZA discussion paper.
doi:DOI     asks OpenAlex for a free (open-access) PDF of that article. Many journal
            versions are paywalled; then use your working-paper version instead.
URL         downloads that PDF directly.
Requires: pip install requests
"""
import argparse
import json
import pathlib
import sys

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "tools" / "config.json").read_text(encoding="utf-8"))
HEADERS = {"User-Agent": f"Mozilla/5.0 (martinabel.net site tools; mailto:{CFG['contact_email']})"}


def resolve(ref):
    if ref.startswith("iza:"):
        n = ref[4:]
        return [f"https://docs.iza.org/dp{n}.pdf"], f"dp{n}"
    if ref.startswith("doi:"):
        doi = ref[4:]
        w = requests.get(f"https://api.openalex.org/works/doi:{doi}", headers=HEADERS, timeout=30).json()
        urls = [loc.get("pdf_url") for loc in [w.get("best_oa_location") or {}] + (w.get("oa_locations") or [])]
        urls = [u for u in dict.fromkeys(urls) if u]
        if not urls:
            sys.exit(f"No free PDF found for {doi}. Landing page: https://doi.org/{doi}")
        return urls, doi.replace("/", "_")
    return [ref], pathlib.Path(ref.split("?")[0]).stem or "paper"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ref")
    ap.add_argument("--name", help="file name to save as (without .pdf)")
    args = ap.parse_args()
    urls, default = resolve(args.ref)
    dest = ROOT / "papers" / f"{args.name or default}.pdf"
    dest.parent.mkdir(exist_ok=True)
    for url in urls:
        try:
            r = requests.get(url, headers=HEADERS, timeout=60)
            if r.ok and r.content[:4] == b"%PDF":
                dest.write_bytes(r.content)
                print(f"Saved {dest} ({len(r.content) // 1024} KB) from {url}")
                print(f"Next: python tools/extract_figures.py {dest.relative_to(ROOT)}")
                return
            print(f"Not a PDF ({r.status_code}) at {url}")
        except requests.RequestException as e:
            print(f"Failed {url}: {e}")
    sys.exit("Download failed - open the link in your browser and save the PDF into the papers folder.")


if __name__ == "__main__":
    main()
