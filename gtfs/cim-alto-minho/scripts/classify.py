#!/usr/bin/env python3
"""Classify the 101 downloaded CIM Alto Minho PDFs and map them to GTFS routes."""
import csv, json, os, sys, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import schedules

m = json.load(open(os.path.join(ROOT, "raw", "manifest.json"), encoding="utf-8"))
pdf_to_route = {}
route_obj = {}
for r in schedules.ROUTES:
    pdf_to_route[r["pdf"]] = r["id"]
    route_obj[r["id"]] = r
muni_path = os.path.join(ROOT, "data", "municipal_routes.json")
muni_skipped = {}
if os.path.exists(muni_path):
    mdata = json.load(open(muni_path, encoding="utf-8"))
    for r in mdata.get("routes", []):
        pdf_to_route[r["pdf"]] = r["id"]
        route_obj[r["id"]] = r
    muni_skipped = mdata.get("skipped", {})

PAGE_NAMES = {
    "linhas-inter-regionais-e-intermunicipais": "Inter-regional / Intermunicipal (CIM Alto Minho)",
    "linhas-municipais-arcos-de-valdevez": "Arcos de Valdevez",
    "linhas-municipais-caminha": "Caminha",
    "linhas-municipais-melgaco": "Melgaço",
    "linhas-municipais-moncao": "Monção",
    "linhas-municipais-paredes-de-coura": "Paredes de Coura",
    "linhas-municipais-ponte-da-barca": "Ponte da Barca",
    "linhas-municipais-ponte-de-lima": "Ponte de Lima",
    "linhas-municipais-valenca": "Valença",
    "linhas-municipais-viana-do-castelo": "Viana do Castelo",
    "linhas-municipais-vila-nova-de-cerveira": "Vila Nova de Cerveira",
}

# special statuses / notes by file basename
SPECIAL = {
    "linhas-inter-regionais-e-intermunicipais__arcos_de_valdevez_y_ponte_da_barca_ponte_de_lima.pdf":
        ("arquivado_duplicado_desactualizado", "Duplicado antigo (v2, 2026-03-17) da linha Arcos de Valdevez–Ponte da Barca–Ponte de Lima; o PDF v3 (2026-09-21) substitui-o e foi usado em INTER_01."),
    "linhas-inter-regionais-e-intermunicipais__paredes_de_coura_y_s._pedro_torre_valenca.pdf":
        ("arquivado_duplicado", "Mesmo horário de valenca_y_paredes_de_coura.pdf com título invertido; usado apenas como duplicado arquivado (INTER_08 usa o outro PDF)."),
    "linhas-municipais-viana-do-castelo__escola_de_barroselas.pdf":
        ("pendente", "Rede urbana de Viana do Castelo (TUViana) já coberta noutro feed; os 14 PDFs municipais de Viana ficam por converter nesta sessão."),
}

rows = []
for x in m["pdfs"]:
    fn = x["file"]
    base = os.path.basename(fn)
    page = x["page_slug"]
    muni = PAGE_NAMES.get(page, page)
    route = pdf_to_route.get(fn)
    if base in SPECIAL:
        status, note = SPECIAL[base]
    elif route:
        status, note = "convertido", f"Convertido para {route}."
    else:
        status, note = "pendente", "PDF com camada de texto; por transcrever nesta sessão."
    if x["text_layer"]:
        extraction = "texto_pdftotext"
    else:
        extraction = "imagem_ocr_tesseract"
        note = (note + " " if note else "") + "PDF sem camada de texto; tabela lida por OCR (400 dpi, por) e verificada."
    # direction/service summary
    if route:
        ro = route_obj[route]
        dirs = " / ".join(sorted({d["headsign"] for d in ro["directions"]}))
        svcs = sorted({t["service"] for d in ro["directions"] for t in d["trips"]})
        OLD_PT = {
            "weekday_no_holiday": "Seg-Sex excepto feriados",
            "weekday_all_year": "Seg-Sex todo o ano",
            "weekday_no_august": "Seg-Sex excepto agosto",
            "weekday_school": "Seg-Sex período escolar (aprox.)",
            "wednesday_school": "Quarta-feira período escolar (aprox.)",
            "saturday_no_holiday": "Sábados excepto feriados",
            "daily_all_year": "Diário todo o ano (assumido)",
        }
        RULE_PT = {
            "WD_SCHOOL": "Seg-Sex período escolar (aprox.)",
            "WD_ALL_NOHOL": "Seg-Sex excepto feriados",
            "WD_NO_AUG": "Seg-Sex excepto agosto",
            "WD_NO_JULAUG": "Seg-Sex excepto julho/agosto",
            "WD_OUT": "Seg-Sex fora do período escolar (aprox. jul-ago)",
            "WD_CARNIVAL": "Seg-Sex excepto feriados/Carnaval/24 e 31 Dez",
            "MWF_SCHOOL": "Seg/Qua/Sex período escolar",
            "MWF_OUT": "Seg/Qua/Sex fora do período escolar",
            "MWF_ALL": "Seg/Qua/Sex excepto feriados",
            "MTTF_SCHOOL": "Seg/Ter/Qui/Sex período escolar",
            "MTT_SCHOOL": "Seg/Ter/Qui período escolar",
            "MON_WED_ALL": "Seg/Qua excepto feriados",
            "MON_WED_OUT": "Seg/Qua fora do período escolar",
            "WED_SCHOOL": "Quarta período escolar",
            "WED_OUT": "Quarta fora do período escolar",
            "WED_ALL": "Quartas excepto feriados",
            "SAT_ALL_NOHOL": "Sábados excepto feriados",
            "DAILY_ALL": "Diário todo o ano",
        }
        def svc_label(x):
            if x in OLD_PT: return OLD_PT[x]
            if x in RULE_PT: return RULE_PT[x]
            return " + ".join(RULE_PT.get(k, k) for k in x.split("+"))
        svc_pt = "; ".join(svc_label(x) for x in svcs)
        directions = dirs
        service_days = svc_pt
    elif status.startswith("arquivado"):
        directions = "ver PDF"
        service_days = "ver PDF"
    else:
        # Pending municipal PDF: extract day/footnote lines from the text layer
        txt_path = os.path.join(ROOT, "raw", "text", base[:-4] + ".txt")
        txt = open(txt_path, encoding="utf-8", errors="replace").read() if os.path.exists(txt_path) else ""
        hits = []
        for line in txt.splitlines():
            l = " ".join(line.split())
            if re.search(r"segunda|sábado|sabado|domingo|dias úteis|per[ií]odo escolar|feriado|anual|só à|so a|quarta-feira", l, re.I):
                if l not in hits and len(l) < 180:
                    hits.append(l)
        directions = "ver tabela do PDF (ida/volta)"
        service_days = " | ".join(hits[:4]) if hits else "não extraído (pendente)"
    base_pdf = "pdf/" + base
    if base in muni_skipped or base_pdf in muni_skipped:
        status = "parcial_nao_convertido"
        note = muni_skipped.get(base, muni_skipped.get(base_pdf))
    if base_pdf.endswith("escola_de_barroselas.pdf") or base_pdf.endswith("escola_de_castelo_do_neiva.pdf") or base_pdf.endswith("escola_de_monte_da_ola.pdf"):
        status = "convertido_parcial"
        note = (note + " " if note else "") + "Viagens de ida para a escola convertidas; as horas de 'Saídas Escola' não indicam destino/paragens/hora de chegada e não foram modeladas."
    rows.append({
        "file": fn,
        "page": page,
        "network_or_municipality": muni,
        "label": x.get("label", ""),
        "source_url": x["url"],
        "collected": m["collected"],
        "pages": x.get("pages"),
        "extraction": extraction,
        "text_layer": x.get("text_layer"),
        "chars": x.get("chars"),
        "gtfs_route": route or "",
        "directions": directions,
        "service_days": service_days,
        "status": status,
        "notes": note,
    })

out_csv = os.path.join(ROOT, "raw", "classification.csv")
with open(out_csv, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
json.dump(rows, open(os.path.join(ROOT, "raw", "classification.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

from collections import Counter, defaultdict
print("total", len(rows), Counter(r["status"] for r in rows), Counter(r["extraction"] for r in rows))
by = defaultdict(Counter)
for r in rows:
    by[r["network_or_municipality"]][r["status"]] += 1
for k in sorted(by):
    print(f"{k:45s}", dict(by[k]), "total", sum(by[k].values()))
print("routes with PDFs:", len(pdf_to_route), "unique routes:", len(route_obj))
