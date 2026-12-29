#!/usr/bin/env python3
"""Fetch CIM Alto Minho public transport pages and PDFs (personal, unofficial GTFS build)."""
import os, re, json, time, urllib.parse, datetime
import requests
from bs4 import BeautifulSoup

BASE = "https://www.cim-altominho.pt"
HOME = BASE + "/pt/transportes-publicos/"
HDRS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) personal-transit-data-research/1.0"}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
PDF = os.path.join(ROOT, "pdf")
os.makedirs(RAW, exist_ok=True)
os.makedirs(PDF, exist_ok=True)
TODAY = "2026-12-29"

def fetch(url, path, binary=False, force=False):
    if os.path.exists(path) and os.path.getsize(path) > 0 and not force:
        return True
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HDRS, timeout=60)
            if r.status_code == 200 and len(r.content) > 0:
                with open(path, "wb") as f:
                    f.write(r.content)
                return True
            print("HTTP", r.status_code, url)
        except Exception as e:
            print("ERR", url, e)
        time.sleep(2)
    return False

def slug(s):
    s = s.lower().replace("ç","c").replace("ã","a").replace("á","a").replace("à","a").replace("â","a").replace("é","e").replace("ê","e").replace("í","i").replace("ó","o").replace("ô","o").replace("õ","o").replace("ú","u")
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s

def main():
    fetch(HOME, os.path.join(RAW, "transportes-publicos.html"), force=True)
    home = BeautifulSoup(open(os.path.join(RAW, "transportes-publicos.html"), encoding="utf-8"), "html.parser")
    pages = []
    for a in home.find_all("a", href=True):
        h = a["href"]
        if "/pt/transportes-publicos/" in h and "linhas-" in h:
            full = urllib.parse.urljoin(BASE, h)
            if full not in pages:
                pages.append(full)
    manifest = {"collected": TODAY, "source_home": HOME, "pages": pages, "pdfs": []}
    for page in pages:
        name = page.rstrip("/").split("/")[-1]
        fn = os.path.join(RAW, name + ".html")
        ok = fetch(page, fn, force=True)
        if not ok:
            continue
        soup = BeautifulSoup(open(fn, encoding="utf-8"), "html.parser")
        for a in soup.find_all("a", href=True):
            h = a["href"]
            if ".pdf" in h.lower():
                full = urllib.parse.urljoin(BASE, h)
                label = a.get_text(" ", strip=True)
                manifest["pdfs"].append({"page": page, "page_slug": name, "url": full, "label": label, "raw_href": h})
    # dedupe by url+page, also record all
    seen = set()
    out = []
    for item in manifest["pdfs"]:
        key = item["url"]
        if key in seen:
            continue
        seen.add(key)
        pu = urllib.parse.urlparse(item["url"])
        basefn = os.path.basename(urllib.parse.unquote(pu.path))
        # prefix municipality page slug to avoid collisions
        fn = item["page_slug"] + "__" + basefn
        item["file"] = "pdf/" + fn
        item["downloaded"] = fetch(item["url"], os.path.join(PDF, fn))
        out.append(item)
    manifest["pdfs"] = out
    json.dump(manifest, open(os.path.join(RAW, "manifest.json"), "w"), ensure_ascii=False, indent=2)
    print("pages:", len(pages), "unique pdfs:", len(out), "downloaded:", sum(1 for x in out if x["downloaded"]))
    for item in out:
        print(("OK " if item["downloaded"] else "FAIL "), item["file"], "<-", item["url"])

if __name__ == "__main__":
    main()
