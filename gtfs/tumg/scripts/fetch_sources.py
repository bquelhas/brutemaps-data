#!/usr/bin/env python3
"""Recolha pessoal das fontes públicas da TUMG (Marinha Grande).

Guarda em raw/ (ignorado pelo git; arquivar no repo privado de evidências):
  - line_pages.json / page_*.json: páginas WordPress das linhas (www.tumg.pt)
  - pdf/*.pdf: horários oficiais atuais (setembro de 2026, 14V junho 2026,
    14N/16N julho 2024, N sem data no PDF)
  - pdf_meta.json / SOURCES.md: URL, bytes, SHA-256 e data de modificação
  - transportes_urbanos.html: página com os avisos de sazonalidade
  - tumg_2025.zip: feed GTFS antigo (NAP #10230) só para coordenadas de paragens
"""
import hashlib
import json
import os
import re
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "raw")
PDF_DIR = os.path.join(RAW, "pdf")
UA = "brutemaps-data-personal-gtfs/1.0 (recolha pessoal nao oficial)"
WP = "https://www.tumg.pt/wp-json/wp/v2/"
OLD_ZIP_ID = "1ttAzAvxnF5iE9zqU1uE7nmdMLkMUfykq"
OLD_ZIP_SHA256 = "baa3cd00c47f540b18d1797ea5df8825da120c8fce37a5761654905b681e3866"


def get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def main():
    os.makedirs(PDF_DIR, exist_ok=True)
    pages = json.loads(get(WP + "pages?per_page=100&_fields=id,slug,title,link,modified"))
    line_pages = {}
    for p in pages:
        if not p["slug"].startswith("linha-"):
            continue
        d = json.loads(get(WP + f"pages/{p['id']}?_fields=id,slug,title,link,modified,content"))
        line_pages[p["slug"]] = d
    with open(os.path.join(RAW, "line_pages.json"), "w", encoding="utf-8") as f:
        json.dump(line_pages, f, ensure_ascii=False, indent=1)

    pdf_meta = {}
    for slug, d in sorted(line_pages.items()):
        html = d["content"]["rendered"]
        urls = sorted(set(re.findall(r"https?://[^\"' <>\\]+\.pdf", html, re.I)))
        assert len(urls) == 1, (slug, urls)
        url = urls[0]
        name = url.rsplit("/", 1)[-1]
        data = get(url, timeout=120)
        with open(os.path.join(PDF_DIR, name), "wb") as f:
            f.write(data)
        pdf_meta[name] = {
            "page_slug": slug,
            "page_title": re.sub(r"<[^>]+>", "", d["title"]["rendered"]),
            "page_modified": d["modified"],
            "page_url": d["link"],
            "pdf_url": url,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        print(f"{slug:14s} {name} {len(data)} B {pdf_meta[name]['sha256'][:16]}")

    # Página institucional com avisos de funcionamento sazonal (14V/N/14N/16N)
    html = get("https://www.tumg.pt/transportes-urbanos/")
    with open(os.path.join(RAW, "transportes_urbanos.html"), "wb") as f:
        f.write(html)

    # Feed antigo de 2025 (NAP #10230, CIMRL/TRENMO) — só coordenadas das paragens
    old_path = os.path.join(RAW, "tumg_2025.zip")
    old = get(f"https://drive.google.com/uc?export=download&id={OLD_ZIP_ID}", timeout=120)
    old_sha = hashlib.sha256(old).hexdigest()
    assert old_sha == OLD_ZIP_SHA256, f"tumg_2025.zip mudou de conteúdo: {old_sha}"
    with open(old_path, "wb") as f:
        f.write(old)
    pdf_meta["_old_2025_feed"] = {
        "url": f"https://drive.google.com/file/d/{OLD_ZIP_ID}/view",
        "bytes": len(old),
        "sha256": old_sha,
        "note": "GTFS TUMG 2025 do NAP #10230, caducado/inválido; usado apenas para coordenadas das paragens",
    }
    with open(os.path.join(RAW, "pdf_meta.json"), "w", encoding="utf-8") as f:
        json.dump(pdf_meta, f, ensure_ascii=False, indent=1)

    lines = ["# Fontes TUMG (recolha pessoal, não oficial)", "",
             "Recolha em 2026-12-30 de https://www.tumg.pt/ (páginas WordPress e PDFs oficiais).", ""]
    for name, m in sorted(pdf_meta.items()):
        if name.startswith("_"):
            continue
        lines.append(f"- `pdf/{name}` — {m['page_title']} — página modificada {m['page_modified']} — "
                     f"{m['bytes']} B — SHA-256 `{m['sha256']}` — {m['pdf_url']}")
    m = pdf_meta["_old_2025_feed"]
    lines += ["", f"Feed antigo NAP #10230: {m['url']} — {m['bytes']} B — SHA-256 `{m['sha256']}` (só coordenadas).", ""]
    with open(os.path.join(RAW, "SOURCES.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("OK", len(pdf_meta) - 1, "PDFs + old zip")


if __name__ == "__main__":
    main()
