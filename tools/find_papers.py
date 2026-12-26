"""Look for papers by Martin Abel that are not on the website yet.

Usage (from the repository folder):
    python tools/find_papers.py

Sources checked (settings in tools/config.json):
  - OpenAlex   (free academic database: journal articles, DOIs, open-access PDFs)
  - RePEc/IDEAS author page (working papers, including IZA discussion papers)
  - IZA discussion paper search

Each paper found is compared with content/site.json by title. Anything that
looks new is printed and saved to papers/new_candidates.md, with the link you
need for tools/download_paper.py. Nothing on the website is changed.
Requires: pip install requests
"""
import difflib
import json
import pathlib
import re
import sys

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "tools" / "config.json").read_text(encoding="utf-8"))
HEADERS = {"User-Agent": f"martinabel.net site tools (mailto:{CFG['contact_email']})"}


def norm(t):
    return re.sub(r"[^a-z0-9 ]", "", t.lower()).strip()


def get(url, params=None):
    r = requests.get(url, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r


# ---------------------------------------------------------------- sources
def openalex():
    ids = CFG["openalex_author_ids"]
    if not ids:
        res = get("https://api.openalex.org/authors", {"search": CFG["author_name"], "per-page": 25}).json()["results"]
        for a in res:
            insts = " ".join(i.get("display_name", "") for i in a.get("last_known_institutions") or [])
            insts += " " + " ".join(x.get("institution", {}).get("display_name", "") for x in a.get("affiliations") or [])
            if any(h.lower() in insts.lower() for h in CFG["affiliation_hints"]):
                ids.append(a["id"].rsplit("/", 1)[-1])
                print(f"  OpenAlex author match: {a['display_name']} ({ids[-1]}), {a.get('works_count')} works, {insts.strip()[:80]}")
        if not ids:
            print("  OpenAlex: no author profile matched the affiliation hints; set openalex_author_ids in tools/config.json")
            return []
        print("  Tip: copy these IDs into openalex_author_ids in tools/config.json to skip this lookup next time.")
    out = []
    for aid in ids:
        res = get("https://api.openalex.org/works", {"filter": f"author.id:{aid}", "per-page": 200,
                                                    "sort": "publication_date:desc"}).json()["results"]
        for w in res:
            src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name", "")
            pdf = (w.get("best_oa_location") or {}).get("pdf_url")
            out.append({"title": w.get("title") or "", "year": w.get("publication_year"), "where": src,
                        "link": w.get("doi") or w.get("id"), "pdf": pdf, "source": "OpenAlex"})
    return out


def repec():
    page = get(CFG["repec_author_page"]).text
    out = []
    for m in re.finditer(r'<a href="(/p/[^"]+\.html)">([^<]+)</a>', page):
        href, title = m.groups()
        iza = re.search(r"/p/iza/izadps/dp(\d+)\.html", href)
        out.append({"title": title.strip(), "year": None, "where": "IZA DP " + iza.group(1) if iza else "RePEc working paper",
                    "link": "https://ideas.repec.org" + href,
                    "pdf": f"iza:{iza.group(1)}" if iza else None, "source": "RePEc"})
    return out


def iza():
    page = get(CFG["iza_search_url"]).text
    out = []
    for m in re.finditer(r'href="(?:https://www\.iza\.org)?(/[a-z]{0,2}/?publications/dp/(\d+)/[^"]*)"[^>]*>\s*([^<]{15,})<', page):
        _, num, title = m.groups()
        out.append({"title": " ".join(title.split()), "year": None, "where": f"IZA DP {num}",
                    "link": f"https://www.iza.org/publications/dp/{num}", "pdf": f"iza:{num}", "source": "IZA"})
    return out


def main():
    site = json.loads((ROOT / "content" / "site.json").read_text(encoding="utf-8"))
    known = [norm(p["title"]) for p in site["papers"]] + [norm(o["title"]) for o in site["ongoing"]]

    found, failed = [], 0
    for name, fn in (("OpenAlex", openalex), ("RePEc", repec), ("IZA", iza)):
        print(f"Checking {name} ...")
        try:
            items = fn()
            print(f"  {len(items)} items")
            found += items
        except Exception as e:  # keep going if one source is down or changed its layout
            print(f"  skipped: {e}")
            failed += 1
    if failed == 3:
        sys.exit("\nCould not reach any source - check your internet connection and try again.")

    new, seen = [], set()
    for f in found:
        t = norm(f["title"])
        if not t or t in seen:
            continue
        seen.add(t)
        best = max((difflib.SequenceMatcher(None, t, k).ratio() for k in known), default=0)
        if best < 0.85:  # not on the site (allowing for small title changes)
            f["closest_match"] = round(best, 2)
            new.append(f)

    if not new:
        print("\nNo new papers found - the website looks up to date.")
        return
    lines = ["# Papers found that are not on the website", "",
             "| Title | Where | Year | Source | Link | Download with |", "|---|---|---|---|---|---|"]
    print(f"\n{len(new)} possible new papers:")
    for f in new:
        dl = f["pdf"] or (f"doi:{f['link'].split('doi.org/')[1]}" if f["link"] and "doi.org/" in f["link"] else "-")
        print(f"- {f['title']}  [{f['where']}, {f['year'] or ''}]  -> python tools/download_paper.py {dl}")
        lines.append(f"| {f['title']} | {f['where']} | {f['year'] or ''} | {f['source']} | {f['link']} | `{dl}` |")
    out = ROOT / "papers" / "new_candidates.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n\nSome entries may be duplicates, book chapters or other people's papers - check before adding.\n",
                   encoding="utf-8")
    print(f"\nSaved to {out}")


if __name__ == "__main__":
    sys.exit(main())
