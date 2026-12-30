#!/usr/bin/env python3
"""Redes urbanas dos concelhos do Oeste em falta no feed principal.

Fontes (PDFs oficiais arquivados em raw/pdf/):
- TUT — Transportes Urbanos de Torres Vedras (Barraqueiro Oeste), linhas
  794 (Roxa), 796 (Verde), 797 (Vermelha), 798 (Amarela) e 799 (Azul);
  tabelas extraídas por posição de texto (pdftotext -bbox).
  A linha 795 (TUT Praia 2026) só vigorou de 01/07 a 06/09/2026 e não é
  incluída na janela do feed.
- TUC — Transporte Urbano do Carregado (Boa Viagem, linha 9), PDF
  route_schedules oficial em vigor desde 22/09/2025.
- Boa Viagem 65 — circular de Sobral de Monte Agraço via Braçal, PDF
  route_schedules oficial em vigor desde 15/09/2026.
- TUA-C.A.S.A. — Transportes Urbanos de Arruda dos Vinhos (PDF municipal
  de 26/10/2026; circuitos 1, 2 e 3).
"""
import html
import re
import subprocess


# --------------------------------------------------------------- PDF parsing
def _bbox_lines(pdf, ytol=3.5):
    xml = subprocess.run(["pdftotext", "-bbox", pdf, "-"],
                         capture_output=True, text=True, check=True).stdout
    words = []
    for m in re.finditer(
            r'<word xMin="([0-9.]+)" yMin="([0-9.]+)" xMax="([0-9.]+)" '
            r'yMax="([0-9.]+)">(.*?)</word>', xml):
        x1, y1, x2, y2 = map(float, m.groups()[:4])
        words.append({"y1": y1, "y2": y2, "xc": (x1 + x2) / 2,
                      "x1": x1, "x2": x2, "t": html.unescape(m.group(5))})
    words.sort(key=lambda w: (w["y1"] + w["y2"]) / 2)
    lines = []
    for w in words:
        yc = (w["y1"] + w["y2"]) / 2
        if not lines or abs(yc - lines[-1][0]) > ytol:
            lines.append([yc, [w]])
        else:
            lines[-1][1].append(w)
    for _, ws in lines:
        ws.sort(key=lambda w: w["x1"])
    return lines


def _cluster_centers(xs):
    centers = []
    for x in sorted(xs):
        if not centers or x - centers[-1][-1] > 8:
            centers.append([x])
        else:
            centers[-1].append(x)
    centers = [sum(c) / len(c) for c in centers]
    merged = []
    for c in centers:
        if merged and c - merged[-1] < 15:
            merged[-1] = (merged[-1] + c) / 2
        else:
            merged.append(c)
    return merged


def parse_tut_pdf(pdf):
    """TUT PDFs (Barraqueiro Oeste): bullets on the left column, table from
    x≈240; day blocks separated vertically.  Returns list of table blocks."""
    rows = []
    for yc, ws in _bbox_lines(pdf):
        toks = [w for w in ws if w["x1"] > 330 and
                (re.fullmatch(r"\d{1,2}:\d{2}", w["t"]) or w["t"] == "-")]
        if not toks:
            continue
        firstx = min(w["x1"] for w in toks)
        lab = [w for w in ws if w["x2"] < firstx - 1 and
               w["x1"] >= 235 and w not in toks]
        if not lab:
            continue
        label = " ".join(w["t"] for w in lab)
        if ("Localidades" in label or label == "TUT" or
                any(k in label for k in ("Contact", "Em vigor", "LEGENDA",
                                         "Horário", "Tempo", "Timetable"))):
            continue
        rows.append({"y": yc, "label": label,
                     "tokens": [(w["xc"], w["t"]) for w in toks]})
    blocks = []
    for r in rows:
        if not blocks or r["y"] - blocks[-1][-1]["y"] > 25:
            blocks.append([r])
        else:
            blocks[-1].append(r)
    blocks = [b for b in blocks if len(b) >= 5]
    out = []
    for bi, b in enumerate(blocks):
        centers = _cluster_centers([x for r in b for x, _ in r["tokens"]])
        # merge again to be safe (dash vs time centres)
        blk = []
        for r in b:
            d = {}
            for x, t in r["tokens"]:
                j = min(range(len(centers)), key=lambda k: abs(centers[k] - x))
                if abs(centers[j] - x) > 12:
                    raise ValueError(f"{pdf}: token off column {x} {t}")
                d[j] = t
            if len(d) != len(r["tokens"]):
                raise ValueError(f"{pdf}: duplicate column in {r}")
            blk.append({"label": " ".join(r["label"].split()),
                        "cells": [d.get(j, "?") for j in range(len(centers))]})
        splits = [j for j in range(1, len(centers))
                  if centers[j] - centers[j - 1] > 50]
        out.append({"block": bi, "centers": centers, "splits": splits,
                    "rows": blk})
    return out


def parse_bv_pdf(pdf):
    """Boa Viagem route_schedules PDFs: one table per day/service block,
    service codes (AU, EU, AS, ADF...) printed vertically above columns."""
    token_re = re.compile(r"^(\d{1,2}:\d{2}|-|\*)$")
    lines = _bbox_lines(pdf, ytol=3.5)
    cand = []
    for yc, ws in lines:
        toks = [w for w in ws if w["x1"] > 140 and token_re.match(w["t"])]
        if not toks:
            continue
        firstx = min(w["x1"] for w in toks)
        lab = [w for w in ws if w["x2"] < firstx - 1 and w not in toks]
        if not lab:
            continue
        label = " ".join(w["t"] for w in lab)
        if any(k in label for k in ("Em vigor", "Contact", "LEGENDA",
                                    "A-U", "E-U", "A-S", "A-DF", "FE-U",
                                    "Ligação", "BUSINESS", "SATURDAYS",
                                    "SUNDAYS")):
            continue
        cand.append({"y": yc, "label": label,
                     "tokens": [(w["xc"], w["t"]) for w in toks]})
    blocks = []
    for r in cand:
        if not blocks or r["y"] - blocks[-1][-1]["y"] > 25:
            blocks.append([r])
        else:
            blocks[-1].append(r)
    blocks = [b for b in blocks if len(b) >= 2]
    out = []
    for bi, b in enumerate(blocks):
        centers = _cluster_centers([x for r in b for x, _ in r["tokens"]])
        blk = []
        for r in b:
            d = {}
            for x, t in r["tokens"]:
                j = min(range(len(centers)), key=lambda k: abs(centers[k] - x))
                if abs(centers[j] - x) > 12:
                    raise ValueError(f"{pdf}: token off column {x} {t}")
                d[j] = t
            blk.append({"label": " ".join(r["label"].split()),
                        "cells": [d.get(j, "?") for j in range(len(centers))]})
        y0 = b[0]["y"]
        yprev = blocks[bi - 1][-1]["y"] if bi > 0 else 0
        cols = [[] for _ in centers]
        for yc, ws in lines:
            if not (yprev < yc < y0 - 2):
                continue
            toks = [w for w in ws if w["x1"] > 140 and
                    re.fullmatch(r"[A-Z]{1,2}", w["t"])]
            if len(toks) < max(1, len(centers) // 2):
                continue
            for w in toks:
                j = min(range(len(centers)),
                        key=lambda k: abs(centers[k] - w["xc"]))
                if abs(centers[j] - w["xc"]) <= 10:
                    cols[j].append((yc, w["t"]))
        codes = ["".join(t for _, t in sorted(col)) for col in cols]
        out.append({"block": bi, "centers": centers, "codes": codes,
                    "rows": blk})
    return out


# ------------------------------------------------------------------ helpers
def _fix_midnight(items):
    prev = -1
    add = 0
    out = []
    for name, t in items:
        h, m = map(int, t.split(":"))
        v = h * 60 + m + add
        while v < prev:
            v += 24 * 60
            add += 24 * 60
        prev = v
        out.append((name, f"{v // 60:02d}:{v % 60:02d}"))
    return out


def _tut_label(label):
    label = " ".join(label.split())
    if label == "Terminal":
        return "Terminal TVD"
    if label == "Arena":
        return "Arena Shopping"
    if label == "Fisíca":
        return "Física"
    return label


# ----------------------------------------------------------- TUT (Torres Vedras)
TUT_LINES = [
    ("OU_TUT_794", "TUT794", "794 — Linha Roxa — Catefica – Torres Vedras",
     "tut_794_catefica.pdf", 12, 15, 6),
    ("OU_TUT_796", "TUT796", "796 — Linha Verde — Paúl – Torres Vedras",
     "tut_796_paul.pdf", 8, 14, 6),
    ("OU_TUT_797", "TUT797", "797 — Linha Vermelha — Sarge – Torres Vedras",
     "tut_797_sarge.pdf", 8, 14, 6),
    ("OU_TUT_798", "TUT798", "798 — Linha Amarela — Serra da Vila – Torres Vedras",
     "tut_798_serra_da_vila.pdf", 8, 14, 6),
    ("OU_TUT_799", "TUT799", "799 — Linha Azul — Hilarião – Torres Vedras",
     "tut_799_hilario.pdf", 7, 30, 8),
]

TUT_MANUAL = {
    "Terminal TVD": (39.0929573, -9.2660849),       # OSM Terminal Rodoviário de Torres Vedras
    "Esc. São Gonçalo": (39.0809430, -9.2629384),   # OSM Escola Básica São Gonçalo
    "Pq. Cor. Vitor Alves": (39.0805956, -9.2565359),
    "Pq. Acral": (39.0747959, -9.2511968),          # OSM Acral, EN8
    "João Pereira": (39.0738, -9.2450),             # APROXIMADA
    "Arneiros": (39.0726827, -9.2252835),           # OSM Arneiros (Rua da Fonte Nova)
    "Louriceira": (39.0710, -9.2283),               # OSM Louriceira
    "Orjariça": (39.0634956, -9.2350727),
    "Rot. Uvas -Catefica": (39.0597454, -9.2414067),
    "Rot. Quinta Prior": (39.0716868, -9.2480006),
    "Esc. Madeira Torres": (39.0850577, -9.2586259),
    "Varatojo": (39.0907671, -9.2772676),
    "Chagas": (39.1070163, -9.2916641),
    "Paúl": (39.1008854, -9.2852334),
    "Matos Velhos": (39.1062619, -9.2751707),
    "Forte S. Vicente": (39.1006306, -9.2660211),
    "Mercado": (39.0933480, -9.2569077),
    "Física": (39.0874772, -9.2563363),
    "SCUT": (39.0935, -9.2490),                     # APROXIMADA
    "Sarge, Quinta V. d'Amor": (39.1050218, -9.2329790),
    "Varandas de Arenes": (39.1012246, -9.2453485),
    "Arena Shopping": (39.1015663, -9.2529810),
    "Humberto Delgado": (39.0877431, -9.2553780),
    "Serra Vila": (39.0636318, -9.2658775),
    "Barro": (39.0727380, -9.2537262),
    "Centro de Saúde": (39.0795288, -9.2569299),
    "CAERO": (39.0838328, -9.2615752),
    "Graça": (39.0902756, -9.2587681),
    "Hilarião": (39.1066961, -9.2616657),
}


def build_tut_network(pdfdir):
    routes = []
    for rid, short, long_name, pdfname, nrows, n_util, n_fds in TUT_LINES:
        blocks = parse_tut_pdf(f"{pdfdir}/{pdfname}")
        assert len(blocks) == 2, (rid, len(blocks))
        trips = []
        util_cnt = fds_cnt = 0
        stop_order = []
        seen = set()
        for b in blocks:
            assert len(b["rows"]) == nrows, (rid, len(b["rows"]))
            ncols = len(b["rows"][0]["cells"])
            if b["splits"]:
                assert len(b["splits"]) == 1
                split = b["splits"][0]
            else:
                split = ncols
            for j in range(ncols):
                svc = "TUT_UTIL" if j < split else "TUT_FDS_FER"
                if svc == "TUT_UTIL":
                    util_cnt += 1
                else:
                    fds_cnt += 1
                items = [(_tut_label(r["label"]), r["cells"][j])
                         for r in b["rows"] if r["cells"][j] not in ("-", "", "*")]
                assert len(items) >= 2, (rid, j, items)
                for name, _ in items:
                    if name not in seen:
                        stop_order.append(name)
                        seen.add(name)
                trips.append({"service": svc,
                              "stops_times": _fix_midnight(items)})
        assert (util_cnt, fds_cnt) == (n_util, n_fds), (rid, util_cnt, fds_cnt)
        routes.append({"id": rid, "short": short, "long": long_name,
                       "agency_id": "BO",
                       "stops": stop_order, "trips": trips})
    return {
        "code": "TUT", "city": "Torres Vedras", "stop_prefix": "OU_TUT_",
        "bbox": (39.04, -9.32, 39.13, -9.20), "center": (39.09296, -9.26608),
        "manual": TUT_MANUAL, "agency_id": "BO", "routes": routes,
    }


# ---------------------------------------------------- TUC (Carregado / Alenquer)
TUC_MANUAL = {
    "Carregado (Estação)": (39.0054954, -8.9536674),  # OSM Estação de Carregado
    "Urb. Barrada (Centro de Saúde)": (39.0224013, -8.9754659),
    "Campera": (39.0288476, -8.9670029),
    "Torre (R. A. Cavaco)": (39.0378885, -8.9709186),
    "Trombeta (Fábrica Frissul)": (39.0340983, -8.9784104),
    "Carregado (Qta. da Mendanha)": (39.0278425, -8.9803525),
    "Carregado (Pr. Manuel M. Abreu)": (39.0242197, -8.9790293),
}
TUC_CODES = {"AU": "TUC_UTIL", "AS": "TUC_SAT", "ADF": "TUC_SUN_FER"}


def build_tuc_network(pdfdir):
    blocks = parse_bv_pdf(f"{pdfdir}/bv_9_tuc.pdf")
    assert len(blocks) == 3, len(blocks)
    trips = []
    stop_order = []
    seen = set()
    for b in blocks:
        for j, code in enumerate(b["codes"]):
            svc = TUC_CODES[code]
            items = [(r["label"], r["cells"][j]) for r in b["rows"]
                     if r["cells"][j] not in ("-", "", "*")]
            assert len(items) >= 2, (j, items)
            for name, _ in items:
                if name not in seen:
                    stop_order.append(name)
                    seen.add(name)
            trips.append({"service": svc,
                          "stops_times": _fix_midnight(items)})
    return {
        "code": "TUC", "city": "Carregado (Alenquer)", "stop_prefix": "OU_TUC_",
        "bbox": (38.99, -8.99, 39.05, -8.94), "center": (39.0224, -8.9755),
        "manual": TUC_MANUAL, "agency_id": "BV",
        "routes": [{
            "id": "OU_TUC_9", "short": "TUC9",
            "long": "TUC — Transporte Urbano do Carregado (linha 9)",
            "agency_id": "BV", "stops": stop_order, "trips": trips,
        }],
    }


# ------------------------------------------- Boa Viagem 65 (Sobral de M. Agraço)
SOB_MANUAL = {
    "Sobral de Monte Agraço (Secundária)": (39.0235967, -9.1490395),
    "Sobral de Monte Agraço (Terminal)": (39.0203723, -9.1535229),
    "Monfalim": (38.9976912, -9.1275036),
    "Pontes de Monfalim (Moinho)": (39.0012682, -9.1135776),
    "Zibreira de Fetais (Casal Zé Bogalho)": (39.0237047, -9.1051886),
    "Fetais (Lg. do Café)": (39.0230, -9.1120),       # APROXIMADA
    "Chã (Lg. Ramiro Correia)": (39.0178061, -9.1256189),
    "Freiria (Centro)": (39.0333148, -9.1307313),
    "Mata de Palhacana (X)": (39.0428009, -9.1257787),
    "Braçal": (39.0447978, -9.1374120),
    "Maceira (Lg. S. José)": (39.0443804, -9.1445985),
    "Folgorosa": (39.0412248, -9.1540901),
    "Buligueira (R. das Flores)": (39.0505520, -9.1607094),
    "São Domingos de Carmões (Posto de Combustível)": (39.0580738, -9.1359916),
    "Quinta Velha da Corujeira": (39.0470, -9.1350),   # APROXIMADA
}
SOB_CODES = {"AU": "SOB_AU", "EU": "SOB_EU"}


def build_sob_network(pdfdir):
    blocks = parse_bv_pdf(f"{pdfdir}/bv_65_sobral.pdf")
    assert len(blocks) == 1, len(blocks)
    b = blocks[0]
    trips = []
    stop_order = []
    seen = set()
    for j, code in enumerate(b["codes"]):
        svc = SOB_CODES[code]
        items = [(r["label"], r["cells"][j]) for r in b["rows"]
                 if r["cells"][j] not in ("-", "", "*")]
        assert len(items) >= 2, (j, items)
        for name, _ in items:
            if name not in seen:
                stop_order.append(name)
                seen.add(name)
        trips.append({"service": svc, "stops_times": _fix_midnight(items)})
    return {
        "code": "SOB", "city": "Sobral de Monte Agraço", "stop_prefix": "OU_SOB_",
        "bbox": (38.98, -9.18, 39.07, -9.09), "center": (39.0204, -9.1535),
        "manual": SOB_MANUAL, "agency_id": "BV",
        "routes": [{
            "id": "OU_SOB_65", "short": "Sob65",
            "long": "Boa Viagem 65 — Sobral de Monte Agraço (circular via Braçal)",
            "agency_id": "BV", "stops": stop_order, "trips": trips,
        }],
    }


# ------------------------------------------- TUA-C.A.S.A. (Arruda dos Vinhos)
ARR_MANUAL = {
    "Arruda – Terminal": (38.9830003, -9.0795384),
    "Casal do Telheiro": (38.9980347, -9.0816398),
    "A-dos-Arcos": (38.9762840, -9.1348636),
    "Camondes": (38.9762939, -9.1475016),
    "A-do-Baço": (38.9748152, -9.1648093),
    "Casal dos Matos": (38.9623057, -9.1619325),
    "Alcobela de Cima": (38.9607891, -9.1563161),
    "Alcobela de Baixo": (38.9546764, -9.1520274),
    "Carvalhal": (38.9437688, -9.1460948),
    "Tesoureira": (38.9345810, -9.1608367),
    "Quinta do Paço": (38.9452483, -9.1354409),
    "Arranhó": (38.9533255, -9.1349729),
    "N.ª Sr.ª da Ajuda": (38.9502293, -9.1276432),
    "Mata": (38.9744513, -9.0959061),
    "Capelã": (38.9809017, -9.0899096),
    "Adoseiros": (38.9504887, -9.1119382),
    "S. Tiago dos Velhos": (38.9389255, -9.1029104),
    "A-do-Mourão (via Rua dos Matos)": (38.9351566, -9.0879362),
    "Louriceira de Cima": (38.9679679, -9.1220212),
    "Louriceira de Baixo": (38.9787778, -9.1183519),
    "Corredouras": (38.9992087, -9.0686822),
    "Casais da Granja": (38.9970, -9.0520),            # APROXIMADA
    "Quinta da Serra": (38.9948745, -9.0401119),
    "Antas": (38.9933506, -9.0492275),
    "Cardosas": (38.9771268, -9.0409061),
    "Casal Não Há": (38.9728180, -9.0300650),
    "Rondulha": (38.9702357, -9.0323319),
    "Linhô": (38.9641247, -9.0518585),
    "Fonte Nova": (38.9649588, -9.0481163),
    "A-do-Barriga": (38.9583584, -9.0569634),
    "Ponte da Lage": (38.9741954, -9.0668919),
    "Fresca": (38.9977025, -9.0854095),
    "Lapão (Pias)": (39.0132804, -9.0946178),
    "Casal Doutor": (39.0070390, -9.0971690),
}


def _arr_trip(items, svc):
    return {"service": svc, "stops_times": _fix_midnight(items)}


def build_arr_network(pdfdir):
    # TUA-C.A.S.A. horario_2026_10_26.pdf (em vigor 26/10/2026)
    # Circuito 1 — 2.ªs e 4.ªs feiras (segundas e quartas)
    c1 = [
        ("Arruda – Terminal", "09:30"), ("Casal do Telheiro", "09:35"),
        ("A-dos-Arcos", "09:45"), ("Camondes", "09:48"),
        ("A-do-Baço", "09:52"), ("Casal dos Matos", "09:58"),
        ("Alcobela de Cima", "10:00"), ("Alcobela de Baixo", "10:02"),
        ("Carvalhal", "10:04"), ("Tesoureira", "10:08"),
        ("Quinta do Paço", "10:30"), ("Arranhó", "10:34"),
        ("N.ª Sr.ª da Ajuda", "10:36"), ("Mata", "10:45"),
        ("Arruda – Terminal", "10:52"),
    ]
    c2 = [
        ("Arruda – Terminal", "09:30"), ("Capelã", "09:34"),
        ("Mata", "09:37"), ("Adoseiros", "09:42"),
        ("S. Tiago dos Velhos", "09:48"),
        ("A-do-Mourão (via Rua dos Matos)", "09:52"),
        ("S. Tiago dos Velhos", "09:56"), ("N.ª Sr.ª da Ajuda", "10:04"),
        ("Louriceira de Cima", "10:07"), ("Louriceira de Baixo", "10:09"),
        ("Casal do Telheiro", "10:20"), ("Arruda – Terminal", "10:25"),
    ]
    c3 = [
        ("Arruda – Terminal", "09:30"), ("Corredouras", "09:35"),
        ("Casais da Granja", "09:40"), ("Quinta da Serra", "09:45"),
        ("Antas", "09:49"), ("Cardosas", "09:55"),
        ("Casal Não Há", "09:58"), ("Rondulha", "10:03"),
        ("Linhô", "10:05"), ("Fonte Nova", "10:08"),
        ("A-do-Barriga", "10:12"), ("Ponte da Lage", "10:15"),
        ("Arruda – Terminal", "10:20"), ("Fresca", "10:28"),
        ("Lapão (Pias)", "10:30"), ("Casal Doutor", "10:33"),
        ("Casal do Telheiro", "10:40"), ("Arruda – Terminal", "10:45"),
    ]

    def shift(items, mins):
        h, m = map(int, items[0][1].split(":"))
        base = h * 60 + m
        out = []
        for name, t in items:
            hh, mm = map(int, t.split(":"))
            v = hh * 60 + mm + mins
            if v < base:
                v += 24 * 60
            out.append((name, f"{v // 60:02d}:{v % 60:02d}"))
        return out

    routes = []
    meta = [
        ("OU_ARR_C1", "TUA1", "TUA-C.A.S.A. — Circuito 1 (Arranhó / Alcobela / Tesoureira)",
         "ARR_MON_WED", c1),
        ("OU_ARR_C2", "TUA2", "TUA-C.A.S.A. — Circuito 2 (S. Tiago dos Velhos / A-do-Mourão)",
         "ARR_TUE_FRI", c2),
        ("OU_ARR_C3", "TUA3", "TUA-C.A.S.A. — Circuito 3 (Cardosas / Lapão / Fresca)",
         "ARR_THU", c3),
    ]
    for rid, short, long_name, svc, items in meta:
        stops = []
        for name, _ in items:
            if name not in stops:
                stops.append(name)
        trips = [_arr_trip(shift(items, 0), svc),
                 _arr_trip(shift(items, 360), svc)]  # 09:30 and 15:30 (+6h)
        routes.append({"id": rid, "short": short, "long": long_name,
                       "agency_id": "ARR", "stops": stops, "trips": trips})
    return {
        "code": "ARR", "city": "Arruda dos Vinhos", "stop_prefix": "OU_ARR_",
        "bbox": (38.92, -9.18, 39.03, -9.02), "center": (38.9830, -9.0795),
        "manual": ARR_MANUAL, "agency_id": "ARR", "routes": routes,
    }


def build_restantes_networks(pdfdir):
    return [build_tut_network(pdfdir), build_tuc_network(pdfdir),
            build_sob_network(pdfdir), build_arr_network(pdfdir)]
