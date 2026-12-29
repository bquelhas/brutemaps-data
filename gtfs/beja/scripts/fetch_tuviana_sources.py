#!/usr/bin/env python3
"""Download raw TUViana sources (CM Viana page, regular + Dec 24/31 PDFs, site JS)."""
import os
import re
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_CM = "https://www.cm-viana-castelo.pt"
CM_PAGE = BASE_CM + "/areas-de-atividade/ordenamento-do-territorio-e-mobilidade/mobilidade/transportes/tuviana"
SITE = "https://transportesviana.pt/"
UA = {"User-Agent": "Mozilla/5.0"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=60).read()


def main():
    raw = os.path.join(ROOT, "raw", "tuviana")
    pdf_dir = os.path.join(raw, "pdf")
    site_dir = os.path.join(raw, "site")
    os.makedirs(pdf_dir, exist_ok=True)
    os.makedirs(site_dir, exist_ok=True)

    cm = get(CM_PAGE).decode("utf-8", "replace")
    open(os.path.join(raw, "cm_page.html"), "w", encoding="utf-8").write(cm)
    links = sorted(set(re.findall(r'href="([^"]+\.pdf)"', cm)))
    for link in links:
        name = os.path.basename(link)
        data = get(BASE_CM + link)
        open(os.path.join(pdf_dir, name), "wb").write(data)
        print("pdf", name, len(data))

    index = get(SITE).decode("utf-8", "replace")
    open(os.path.join(site_dir, "index.html"), "w", encoding="utf-8").write(index)
    js_paths = sorted(set(re.findall(r'src="(/assets/[^"]+\.js)"', index)))
    for p in js_paths:
        data = get(SITE.rstrip("/") + p)
        out = os.path.join(site_dir, os.path.basename(p))
        open(out, "wb").write(data)
        print("js", os.path.basename(p), len(data))


if __name__ == "__main__":
    main()
