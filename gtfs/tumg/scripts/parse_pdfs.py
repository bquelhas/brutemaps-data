#!/usr/bin/env python3
"""Extrai horários/paragens dos PDFs oficiais atuais da TUMG (www.tumg.pt).

Lê raw/pdf/*.pdf com `pdftotext -bbox-layout` (os PDFs são vetoriais; sem OCR)
e usa o GTFS TUMG 2025 do NAP #10230 (raw/tumg_2025.zip) apenas para:
  - coordenadas oficiais das paragens (por alinhamento com as sequências antigas);
  - não inventar paragens nem horários: células em branco não geram stop_times.

Duas células com erro evidente no PDF oficial são omitidas (documentadas no
README):
  - linha 12, viagem 17:15, Jardim Infância Pedrulheira = 10:00 (deveria ser ~17:48)
  - linha 14 (volta), viagem 15:35, Rua 9 de abril = 15:24 (deveria ser ~15:55)
O parque da Cerca (novo nome de paragem em 2026) e a paragem Restaurante Paris
(linha N) não existem no GTFS antigo: são criadas com coordenadas OSM/Nominatim
(documentadas em data/stops.json).

Saída:
  data/timetables.json  — rotas/padrões/viagens/sequências já com stop_id
  data/stops.json       — paragens usadas (id, nome, lat, lon, fonte)
"""
import collections
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import unicodedata
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "raw")
PDF_DIR = os.path.join(RAW, "pdf")
OLD_ZIP = os.path.join(RAW, "tumg_2025.zip")
DATA = os.path.join(ROOT, "data")
WS = re.compile(r"\s+")
TIME_RE = re.compile(r"^\d{1,2}:\d{2}$")

# ---------------------------------------------------------------- PDF parsing
def get_words(fn):
    path = os.path.join(PDF_DIR, fn)
    s = subprocess.check_output(["pdftotext", "-bbox-layout", path, "-"]).decode("utf-8", "replace")
    return [(float(a), float(b), float(c), float(d), t) for a, b, c, d, t in
            re.findall(r'<word xMin="([0-9.]+)" yMin="([0-9.]+)" xMax="([0-9.]+)" yMax="([0-9.]+)">([^<]+)</word>', s)]


def group_rows(words, ytol=1.8):
    rows = []
    for w in sorted(words, key=lambda w: (w[1], w[0])):
        for r in rows:
            if abs(r["y"] - w[1]) <= ytol:
                r["words"].append(w)
                break
        else:
            rows.append({"y": w[1], "words": [w]})
    for r in rows:
        r["words"].sort(key=lambda w: w[0])
    return sorted(rows, key=lambda r: r["y"])


def tmin(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def fmt_min(x):
    return f"{x // 60:02d}:{x % 60:02d}:00"


def parse_table(words, y0, y1, stop_x=(0, 1000), col_x=(0, 1000), services=None,
                night=False, skip_cells=(), max_col_diff=5.0):
    rows = [r for r in group_rows(words) if y0 - 1.5 <= r["y"] <= y1 + 1.5]
    col_xs = None
    for r in rows:
        ts = [(w[0], w[4]) for w in r["words"] if TIME_RE.match(w[4]) and col_x[0] <= w[0] <= col_x[1]]
        if ts:
            col_xs = sorted(x for x, _ in ts)
            break
    if not col_xs:
        raise RuntimeError(f"no times in table y={y0}..{y1}")
    ncols = len(col_xs)
    if services is None:
        services = [["WD"]] * ncols
    assert len(services) == ncols, (ncols, len(services), services)
    min_sp = min([b - a for a, b in zip(col_xs, col_xs[1:])] or [30])
    tol = min(max_col_diff, min_sp * 0.4)
    trips = [[] for _ in range(ncols)]
    anomalies = []
    row_stops = []
    for r in rows:
        tws = [w for w in r["words"] if TIME_RE.match(w[4]) and col_x[0] <= w[0] <= col_x[1]]
        if not tws:
            continue
        sw = [w for w in r["words"] if stop_x[0] <= w[0] <= stop_x[1] and not TIME_RE.match(w[4])]
        stop = WS.sub(" ", " ".join(w[4] for w in sw)).strip()
        if not stop:
            anomalies.append(f"row y={r['y']:.1f} times without stop")
            continue
        row_stops.append(stop)
        cmap = {}
        for w in tws:
            x = w[0]
            idx = min(range(ncols), key=lambda i: abs(col_xs[i] - x))
            if abs(col_xs[idx] - x) > tol:
                anomalies.append(f"row {stop}: time {w[4]} at x={x:.1f} not near col")
                continue
            if (stop, idx) in skip_cells:
                anomalies.append(f"skipped invalid source cell: {stop} col {idx} = {w[4]}")
                continue
            if idx in cmap:
                anomalies.append(f"row {stop}: duplicate col {idx}")
            cmap[idx] = tmin(w[4])
        for idx, m in cmap.items():
            trips[idx].append((stop, m))
    out_trips = []
    for idx in range(ncols):
        seq = trips[idx]
        if not seq:
            anomalies.append(f"column {idx} {services[idx]} has no times")
            continue
        if night and seq[0][1] < 12 * 60:
            seq = [(s, m + 24 * 60) for s, m in seq]
        bad = [(i, seq[i - 1], seq[i]) for i in range(1, len(seq)) if seq[i][1] < seq[i - 1][1]]
        if bad:
            anomalies.append(f"column {idx} {services[idx]} start={seq[0][1]}: non-monotonic {bad}")
        out_trips.append({"col": idx, "services": services[idx], "stops": seq,
                          "start_min": seq[0][1]})
    return {"col_xs": col_xs, "trips": out_trips, "anomalies": anomalies,
            "row_stops": row_stops}


W, S, B, N = ["WD"], ["SAT"], ["WD", "SAT"], ["NIGHT_SUMMER"]
DF, SS = ["SUN_HOL"], ["SAT_SUMMER"]

ROUTE_META = {
    "1": ("1", "Linha Verde 1 — Circular Urbana (Garcia e Pilado)"),
    "2": ("2", "Linha Verde 2 — Circular Urbana (Garcia)"),
    "3": ("3", "Linha Azul 3 — Circular Urbana (Ordem, via Amieirinha)"),
    "4": ("4", "Linha Azul 4 — Circular Urbana (Ordem, via Guarda Nova)"),
    "5-6": ("5/6", "Linha Amarela 5/6 — Zona Industrial"),
    "7-8": ("7/8", "Linha Amarela 7/8 — Cemitério (Casal Galego)"),
    "9": ("9", "Linha Vermelha 9 — Circular Urbana (Pero Neto, via Trutas)"),
    "10": ("10", "Linha Vermelha 10 — Circular Urbana (Pero Neto e Amieira, via Embra)"),
    "11": ("11", "Linha Roxa 11 — Circular Urbana (Picassinos, via Embra)"),
    "12": ("12", "Linha Roxa 12 — Circular Urbana (Picassinos e Albergaria, via Comeira)"),
    "13": ("13", "Linha Rosa 13 — Marinha Grande / Moita"),
    "14": ("14", "Linha Laranja 14 — Marinha Grande / Vieira de Leiria"),
    "14V": ("14V", "Linha Laranja 14V — Marinha Grande / Vieira de Leiria (Verão)"),
    "14N": ("14N", "Linha Laranja 14N (14A) — Noturna: Marinha Grande / Vieira de Leiria / Praia da Vieira (Verão)"),
    "15": ("15", "Linha Laranja 15 — Vieira de Leiria / Praia da Vieira"),
    "16": ("16", "Linha Branca 16 — Marinha Grande / São Pedro de Moel"),
    "16N": ("16N", "Linha Branca 16N — Noturna: Marinha Grande / São Pedro de Moel (Verão)"),
    "N": ("N", "Linha Noturna N — Marinha Grande / São Pedro de Moel / Praia da Vieira / Vieira de Leiria (Verão)"),
}

HEADSIGNS = {
    "1-circular": "Garcia e Pilado (circular)",
    "2-circular": "Garcia (circular)",
    "3-circular": "Ordem via Amieirinha (circular)",
    "4-circular": "Ordem via Guarda Nova (circular)",
    "5-6-circular": "Zona Industrial (circular)",
    "7-8-out": "Cemitério Casal Galego",
    "7-8-back": "Marinha Grande (Rua 9 de Abril)",
    "9-circular": "Pero Neto via Trutas (circular)",
    "10-circular": "Pero Neto e Amieira via Embra (circular)",
    "11-circular": "Picassinos via Embra (circular)",
    "12-circular": "Picassinos e Albergaria via Comeira (circular)",
    "13-circular": "Moita (circular)",
    "14-mg-vieira": "Vieira de Leiria (Largo da República)",
    "14-vieira-mg": "Marinha Grande (Rua 9 de Abril)",
    "14v-mg-vieira": "Praia da Vieira (Posto de Turismo)",
    "14v-vieira-mg": "Marinha Grande (Rua 9 de Abril)",
    "14n-mg-vieira": "Praia da Vieira (Posto de Turismo)",
    "14n-vieira-mg": "Marinha Grande (Rua 9 de Abril)",
    "15-praia": "Vieira de Leiria — Praia da Vieira (circular)",
    "15-indústria": "Vieira de Leiria — Vila / Indústria (circular)",
    "16-mg-spdm": "São Pedro de Moel (Rotunda Posto de Turismo)",
    "16-spdm-mg": "Marinha Grande (Rua 9 de Abril)",
    "16n-mg-spdm": "São Pedro de Moel (Avenida do Farol / Praia Velha)",
    "16n-spdm-mg": "Marinha Grande (Rua 9 de Abril)",
    "n-mg-vieira": "Vieira de Leiria (Largo da República)",
    "n-vieira-mg": "Marinha Grande (Rua 9 de Abril)",
}

# (ficheiro, route_id, pattern_id, direction, [tabelas])
CONFIG = [
    ("01-TUMG-linha-verde-1-2.pdf", "1", "1-circular", 0, [
        dict(y0=240.0, y1=885.0, stop_x=(0, 315), col_x=(300, 900),
             services=[W, W, B, W, B, B, W, W, W, W, W, W])]),
    ("02-TUMG-linha-verde-2-2.pdf", "2", "2-circular", 0, [
        dict(y0=153.0, y1=435.0, stop_x=(0, 170), col_x=(170, 600), services=[W] * 13)]),
    ("03-TUMG-linha-azul-3-2.pdf", "3", "3-circular", 0, [
        dict(y0=160.0, y1=431.0, stop_x=(0, 240), col_x=(240, 560), services=[W] * 8)]),
    ("04-TUMG-linha-azul-4-2.pdf", "4", "4-circular", 0, [
        dict(y0=144.0, y1=421.0, stop_x=(0, 210), col_x=(210, 600),
             services=[W, W, S, W, W, S, W, S, W, W, W, W])]),
    ("05-06-TUMG-linha-amarela-5-6-2.pdf", "5-6", "5-6-circular", 0, [
        dict(y0=136.0, y1=363.0, stop_x=(0, 180), col_x=(180, 620),
             services=[W, W, B, B, W, W, B, W, W, W, W, W, W, W, W, W])]),
    ("07-08-TUMG-linha-amarela-7-8-2.pdf", "7-8", "7-8-out", 0, [
        dict(y0=157.0, y1=229.0, stop_x=(0, 198), col_x=(198, 250), services=[B])]),
    ("07-08-TUMG-linha-amarela-7-8-2.pdf", "7-8", "7-8-back", 1, [
        dict(y0=157.0, y1=229.0, stop_x=(295, 460), col_x=(460, 520), services=[B])]),
    ("09-TUMG-linha-vermelha-9-2.pdf", "9", "9-circular", 0, [
        dict(y0=152.0, y1=452.0, stop_x=(0, 205), col_x=(205, 620), services=[W] * 13)]),
    ("10-TUMG-linha-vermelha-10-1.pdf", "10", "10-circular", 0, [
        dict(y0=142.0, y1=450.0, stop_x=(0, 185), col_x=(185, 620),
             services=[W, W, W, B, W, S, W, B, W, W, W, W, W])]),
    ("11-TUMG-linha-roxa-11-1.pdf", "11", "11-circular", 0, [
        dict(y0=153.0, y1=471.0, stop_x=(0, 190), col_x=(190, 620), services=[W] * 13)]),
    ("12-TUMG-linha-roxa-12-1.pdf", "12", "12-circular", 0, [
        dict(y0=146.0, y1=531.0, stop_x=(0, 190), col_x=(190, 620),
             services=[W, W, W, B, W, S, W, B, W, W, W, W, W],
             skip_cells={("Jardim Infância Pedrulheira", 11)})]),
    ("13-TUMG-linha-rosa-1.pdf", "13", "13-circular", 0, [
        dict(y0=159.0, y1=378.0, stop_x=(0, 235), col_x=(235, 600),
             services=[W, W, B, B, W, B, W, W, W, W])]),
    ("14-TUMG-linha-laranja-14-1.pdf", "14", "14-mg-vieira", 0, [
        dict(y0=162.0, y1=310.0, stop_x=(0, 220), col_x=(220, 600),
             services=[W] * 6 + [S] * 2)]),
    ("14-TUMG-linha-laranja-14-1.pdf", "14", "14-vieira-mg", 1, [
        dict(y0=344.0, y1=448.0, stop_x=(0, 220), col_x=(220, 600),
             services=[W] * 6 + [S] * 2, skip_cells={("Rua 9 de abril", 3)})]),
    ("14-TUMG-linha-laranja-14V.pdf", "14V", "14v-mg-vieira", 0, [
        dict(y0=154.0, y1=286.0, stop_x=(0, 265), col_x=(265, 600),
             services=[SS, SS, DF, DF, DF])]),
    ("14-TUMG-linha-laranja-14V.pdf", "14V", "14v-vieira-mg", 1, [
        dict(y0=327.0, y1=447.0, stop_x=(0, 265), col_x=(265, 600),
             services=[SS, SS, DF, DF, DF])]),
    ("14-TUMG-linha-laranja-14N.pdf", "14N", "14n-mg-vieira", 0, [
        dict(y0=117.0, y1=180.0, stop_x=(0, 210), col_x=(210, 400), services=[N] * 3, night=True)]),
    ("14-TUMG-linha-laranja-14N.pdf", "14N", "14n-vieira-mg", 1, [
        dict(y0=218.0, y1=276.0, stop_x=(0, 210), col_x=(210, 400), services=[N] * 3, night=True)]),
    ("15-TUMG-linha-laranja-15-1.pdf", "15", "15-praia", 0, [
        dict(y0=151.0, y1=328.0, stop_x=(0, 205), col_x=(205, 600),
             services=[W] * 11 + [S] * 5)]),
    ("15-TUMG-linha-laranja-15-1.pdf", "15", "15-indústria", 1, [
        dict(y0=356.0, y1=541.0, stop_x=(0, 205), col_x=(205, 600),
             services=[W] * 6 + [S] * 3)]),
    ("16-TUMG-linha-branca-16-1.pdf", "16", "16-mg-spdm", 0, [
        dict(y0=168.0, y1=236.0, stop_x=(0, 230), col_x=(230, 520),
             services=[W, S, W, S, W, W, W])]),
    ("16-TUMG-linha-branca-16-1.pdf", "16", "16-spdm-mg", 1, [
        dict(y0=271.0, y1=328.0, stop_x=(0, 230), col_x=(230, 520),
             services=[W, S, W, S, W, W, W])]),
    ("16-TUMG-linha-branca-16N.pdf", "16N", "16n-mg-spdm", 0, [
        dict(y0=134.0, y1=211.0, stop_x=(0, 210), col_x=(210, 350), services=[N] * 4, night=True)]),
    ("16-TUMG-linha-branca-16N.pdf", "16N", "16n-spdm-mg", 1, [
        dict(y0=240.0, y1=309.0, stop_x=(0, 210), col_x=(210, 350), services=[N] * 4, night=True)]),
    ("Linha-N-Noturna.pdf", "N", "n-mg-vieira", 0, [
        dict(y0=151.0, y1=218.0, stop_x=(0, 245), col_x=(245, 400), services=[N] * 4, night=True)]),
    ("Linha-N-Noturna.pdf", "N", "n-vieira-mg", 1, [
        dict(y0=278.0, y1=345.0, stop_x=(0, 245), col_x=(245, 400), services=[N] * 4, night=True)]),
]

OLD_ROUTE = {"5-6": "56", "7-8-out": "7", "7-8-back": "8", "14N": "14V"}
OLD_ROUTE_BY_PATTERN = {"5-6-circular": "56", "7-8-out": "7", "7-8-back": "8",
                        "14n-mg-vieira": "14V", "14n-vieira-mg": "14V"}

# Nomes das paragens do GTFS TUMG 2025 que têm outro nome nos PDFs de 2026
ALIASES = {
    "Rua 9 de abril": "Correios (Rua 9 de Abril)",
    "Rua 9 de Abril": "Correios (Rua 9 de Abril)",
    "Rua 9 de abril - Marinha Grande (Paragem Inicial)": "Correios (Rua 9 de Abril)",
    "Rua 9 de abril - Marinha Grande (Paragem Final)": "Correios (Rua 9 de Abril)",
    "Av. Victor Gallo / Cemitério": "Av. Victor Gallo (cemitério)",
    "Av. Victor Gallo / Cemitério Antigo": "Av. Victor Gallo (cemitério)",
    "Avenida Victor Gallo": "Av. Victor Gallo",
    "Av. Victor Gallo 1": "Av. Victor Gallo",
    "Av. da Liberdade / Esc. Guilherme Stephens": "Av. Liberdade / Esc. Guilherme Stephens",
    "Av. da Liberdade / Zona Comercial": "Av. Liberdade / Zona Comercial",
    "Av. Eng.º Arala Pinto / Campos de Ténis": "Av. Engº. Arala Pinto",
    "Av. Engº Arala Pinto / Campos de Ténis": "Av. Engº. Arala Pinto",
    "Av. Engº Arala Pinto / Centro de Saúde": "Av. Engº. Arala Pinto / Centro Saúde",
    "Av. Engº. Arala Pinto / Mercado": "Av. Engº. Arala Pinto",
    "Av. Eng.º Arala Pinto / Zona Comercial": "Av. Engº Arala Pinto / Zona Comercial",
    "Avenida do Farol (Parque Campismo)": "Avenida do Farol (Parque Campismo) São Pedro Moel",
    "Avenida do Farol (cruzamento da Praia Velha)": "Avenida do Farol (cruzamento da Praia Velha) São Pedro Moel",
    "Avenida dos Pescadores - Posto de Turismo": "Avenida dos Pescadores: Posto de Turismo da Praia",
    "Avenida dos Pescadores - Posto de Turismo Praia da Vieira": "Avenida dos Pescadores: Posto de Turismo da Praia",
    "Avenida dos Pescadores - Posto de Turismo da Praia": "Avenida dos Pescadores: Posto de Turismo da Praia",
    "Cruzamento Rua João Fresco C/Rua das Rosas": "Cruzamento da Rua João Fresco C/Rua das Rosas",
    "Cruzamento da Rua da Indústria Metalúrgica": "Cruzamento Rua da Indústria Metalúrgica",
    "Est. S. Pedro Moel 1": "Est. S. Pedro de Moel 1",
    "Est. S. Pedro Moel 2": "Est. S. Pedro de Moel 2",
    "Estrada da Praia (cruz. ER349 com a Rua do Forninho)": "Estrada da Praia (Cruz. ER349/Rua do Forninho)",
    "Estrada da Praia (cruzamento da ER349 com a Rua do Forninho)": "Estrada da Praia (Cruz. ER349/Rua do Forninho)",
    "Estádio Municipal (1)": "Estádio Municipal",
    "Largo da República Vieira de Leiria (Paragem Final)": "Largo da República",
    "Largo da República Vieira de Leiria (Paragem Inicial)": "Largo da República",
    "Largo do Casal dos Ossos": "Largo Casal dos Ossos",
    "N242 – Rotunda do Mourão": "N242 – Rotunda do Mourão (Zona Urbana)",
    "Rua Dr. João Pereira Venâncio 1": "Rua Dom João Pereira Venâncio 1",
    "Rua Dr. João Pereira Venâncio 2": "Rua Dom João Pereira Venâncio 2",
    "Rua Manuel Dinis Parreira (Rotunda Continente)": "Rua Manuel Dinis Parreira (Rot. Continente)",
    "Rua das Campainhas (Escola Nery Capucho)": "Rua Campainhas (Escola Nery Capucho)",
    "Rua dos Cravos de Abril": "Rua Cravos de Abril / Museu",
    "Rotunda do Vidraceiro / Zona Comercial": "Rotunda do Vidraceiro",
    "Escola Pinhal do Rei": "Rua da Boavista - Esc. Pinhal do Rei",
}

NEW_STOPS = {
    "Parque da Cerca": {
        "stop_id": "TUMG_PC", "stop_name": "Parque da Cerca",
        "lat": 39.747743, "lon": -8.935154,
        "coord_source": "aprox.: substitui paragem Rua Infante D. Henrique do GTFS TUMG 2025, "
                        "junto ao limite sul do Parque da Cerca (OSM boundingbox 39.74774..39.75125, "
                        "-8.93666..-8.93420); média das duas paragens antigas na mesma rua (12 m)"},
    "Est. S. Pedro Moel - Restaurante Paris": {
        "stop_id": "TUMG_RP", "stop_name": "Est. S. Pedro Moel - Restaurante Paris",
        "lat": 39.746074, "lon": -8.943586,
        "coord_source": "OSM/Nominatim: Residencial Paris (restaurante), "
                        "Estrada de São Pedro de Moel, Marinha Grande (aprox. à paragem; "
                        "GTFS TUMG 2025 tinha Est. S. Pedro de Moel 1/2 a ~50-270 m)"},
}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def canon(name):
    return ALIASES.get(name, name)


def lcs_align(a, b):
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        ai = a[i]
        for j in range(m - 1, -1, -1):
            dp[i][j] = 1 + dp[i + 1][j + 1] if ai == b[j] else max(dp[i + 1][j], dp[i][j + 1])
    res = []
    i = j = 0
    while i < n and j < m:
        if a[i] == b[j]:
            res.append((i, j))
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            i += 1
        else:
            j += 1
    return res


def load_old():
    z = zipfile.ZipFile(OLD_ZIP)
    def rows(name):
        return list(csv.DictReader(io.TextIOWrapper(z.open(name), "utf-8-sig")))
    stops = {s["stop_id"]: s for s in rows("stops.txt")}
    trips = rows("trips.txt")
    by = collections.defaultdict(list)
    for x in rows("stop_times.txt"):
        by[x["trip_id"]].append(x)
    oldtrips = []
    for t in trips:
        xs = sorted(by[t["trip_id"]], key=lambda x: int(x["stop_sequence"]))
        oldtrips.append({
            "route": t["route_id"], "dir": t["direction_id"], "trip_id": t["trip_id"],
            "ids": [x["stop_id"] for x in xs],
            "names": [stops[x["stop_id"]]["stop_name"] for x in xs],
        })
    return stops, oldtrips


def effective_date(fn):
    path = os.path.join(PDF_DIR, fn)
    txt = subprocess.check_output(["pdftotext", "-layout", path, "-"]).decode("utf-8", "replace")
    m = re.search(r"Horário em vigor:\s*(\d{1,2})\s+([a-zãéíóúç]+)\s+(\d{4})", txt, re.I)
    if not m:
        return None
    months = {"janeiro": 1, "fevereiro": 2, "março": 3, "abril": 4, "maio": 5, "junho": 6,
              "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12}
    return f"{int(m.group(3)):04d}-{months[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"


def main():
    os.makedirs(DATA, exist_ok=True)
    old_stops, oldtrips = load_old()
    old_by_name = collections.defaultdict(list)
    for sid, s in old_stops.items():
        old_by_name[s["stop_name"]].append(sid)
    old_by_norm = collections.defaultdict(list)
    for name, ids in old_by_name.items():
        old_by_norm[norm(name)].extend(ids)

    # ---- 1. extrair PDFs
    parsed = {}
    anomalies = []
    cache = {}
    pdf_names = set()
    for fn, route, pat, direction, tables in CONFIG:
        pdf_names.add(fn)
        if fn not in cache:
            cache[fn] = get_words(fn)
        parsed[pat] = {"route": route, "pattern": pat, "direction": direction,
                       "trips": [], "stop_rows": []}
        for tab in tables:
            res = parse_table(cache[fn], **tab)
            for t in res["trips"]:
                parsed[pat]["trips"].append({
                    "services": t["services"], "start_min": t["start_min"],
                    "stops": [[s, fmt_min(m)] for s, m in t["stops"]],
                })
            parsed[pat]["stop_rows"] += res["row_stops"]
            anomalies += [f"{fn} {route} {pat}: {a}" for a in res["anomalies"]]

    # ---- 2. mapear nomes de paragens para o GTFS antigo
    old_seq_cache = {}
    ref_mapping = {}  # pattern -> list of stop_id/None per reference stop row
    for pat, p in parsed.items():
        src_names = list(p["stop_rows"])
        cnames = [canon(s) for s in src_names]
        direction = p["direction"]
        mapping = [None] * len(src_names)
        if pat.startswith("16n"):
            # GTFS 2025 não tinha 16N: usar paragens das linhas 16 e N do mesmo sentido
            by_route_dir = {}
            for route_old in ("16", "N"):
                cand = [t for t in oldtrips if t["route"] == route_old and t["dir"] == str(direction)]
                m = {}
                for t in cand:
                    for nm, sid in zip(t["names"], t["ids"]):
                        m.setdefault(nm, sid)
                by_route_dir[route_old] = m
            for i, nm in enumerate(cnames):
                if nm in NEW_STOPS:
                    mapping[i] = None
                elif nm in by_route_dir["16"]:
                    mapping[i] = by_route_dir["16"][nm]
                elif nm in by_route_dir["N"]:
                    mapping[i] = by_route_dir["N"][nm]
                elif norm(nm) in old_by_norm:
                    mapping[i] = old_by_norm[norm(nm)][0]
                else:
                    raise RuntimeError(f"paragem sem coordenadas em {pat}: {src_names[i]}")
        else:
            old_route = OLD_ROUTE_BY_PATTERN.get(pat, p["route"])
            cand = [t for t in oldtrips if t["route"] == old_route and t["dir"] == str(direction)]
            if not cand:
                raise RuntimeError(f"sem rota antiga {old_route} dir {direction} para {pat}")
            best = None
            cn = [norm(c) for c in cnames]
            for ot in cand:
                al = lcs_align(cn, [norm(n) for n in ot["names"]])
                score = len(al) - abs(len(ot["names"]) - len(cnames)) * 0.001
                if best is None or score > best[0]:
                    best = (score, ot, al)
            _, ot, al = best
            matched = {i: ot["ids"][j] for i, j in al}
            for i, nm in enumerate(cnames):
                if nm in NEW_STOPS:
                    mapping[i] = None
                    continue
                if i in matched:
                    mapping[i] = matched[i]
                elif nm in old_by_name:
                    mapping[i] = old_by_name[nm][0]
                elif norm(nm) in old_by_norm:
                    mapping[i] = old_by_norm[norm(nm)][0]
                else:
                    raise RuntimeError(f"paragem sem coordenadas em {pat}: {src_names[i]}")
        ref_mapping[pat] = mapping

    # ---- 3. aplicar mapeamento a todas as viagens (incluindo paragens em branco)
    final_patterns = {}
    display_votes = collections.defaultdict(collections.Counter)
    for pat, p in parsed.items():
        ref_names = [canon(s) for s in p["stop_rows"]]
        mapping = ref_mapping[pat]
        new_stop_by_cname = {canon(k): v for k, v in NEW_STOPS.items()}
        final_trips = []
        for t in p["trips"]:
            # alinhar a sequência (subconjunto, por causa de células em branco) à sequência de referência
            seq = []
            pos = 0
            for src_name, tm in t["stops"]:
                cn = canon(src_name)
                j = pos
                while j < len(ref_names) and ref_names[j] != cn:
                    j += 1
                if j >= len(ref_names):
                    # fallback por nome (não deve acontecer)
                    j = next((k for k, n in enumerate(ref_names) if n == cn), None)
                if j is None:
                    raise RuntimeError(f"não alinhei {src_name} em {pat}")
                pos = j + 1
                sid = mapping[j]
                if sid is None:
                    ns = new_stop_by_cname[cn]
                    sid = ns["stop_id"]
                    display_votes[sid][ns["stop_name"]] += 1
                else:
                    display_votes[sid][src_name] += 1
                seq.append([sid, tm])
            final_trips.append({"services": t["services"], "stops": seq})
        final_patterns[pat] = {
            "pattern_id": pat,
            "route_id": p["route"],
            "direction": p["direction"],
            "headsign": HEADSIGNS[pat],
            "trips": final_trips,
        }

    # ---- 4. nomes canónicos das paragens usadas
    used_ids = sorted({sid for p in final_patterns.values() for t in p["trips"]
                       for sid, _ in t["stops"]})
    display_overrides = {
        "mp15": "Rua 9 de Abril",
    }
    # normalizar nomes de exibição
    def clean_display(s):
        if s == "Estádio Municipal (1)":
            return "Estádio Municipal"
        if s == "Rua 9 de abril":
            return "Rua 9 de Abril"
        return s

    stops_out = []
    for sid in used_ids:
        if sid in display_votes:
            name = display_votes[sid].most_common(1)[0][0]
            name = display_overrides.get(sid, clean_display(name))
            if sid in (v["stop_id"] for v in NEW_STOPS.values()):
                ns = next(v for v in NEW_STOPS.values() if v["stop_id"] == sid)
                lat, lon, src = ns["lat"], ns["lon"], ns["coord_source"]
            else:
                os_ = old_stops[sid]
                lat, lon, src = float(os_["stop_lat"]), float(os_["stop_lon"]), "GTFS TUMG 2025 (NAP #10230)"
        else:
            ns = next(v for v in NEW_STOPS.values() if v["stop_id"] == sid)
            name, lat, lon, src = ns["stop_name"], ns["lat"], ns["lon"], ns["coord_source"]
        stops_out.append({"stop_id": sid, "stop_name": name,
                          "stop_lat": round(lat, 6), "stop_lon": round(lon, 6),
                          "coord_source": src})
    stops_out.sort(key=lambda s: s["stop_id"])

    # ---- 5. metadados das fontes
    meta = {}
    if os.path.exists(os.path.join(RAW, "pdf_meta.json")):
        meta = json.load(open(os.path.join(RAW, "pdf_meta.json"), encoding="utf-8"))
    sources = {}
    for fn in sorted(pdf_names):
        m = meta.get(fn, {})
        sources[fn] = {
            "effective_date": effective_date(fn),
            "page_slug": m.get("page_slug"),
            "page_modified": m.get("page_modified"),
            "pdf_url": m.get("pdf_url"),
            "sha256": m.get("sha256"),
            "bytes": m.get("bytes"),
        }

    routes_out = []
    by_route = collections.defaultdict(list)
    for pat, p in final_patterns.items():
        by_route[p["route_id"]].append(p)
    for rid in ROUTE_META:
        short, long_name = ROUTE_META[rid]
        routes_out.append({
            "route_id": rid, "short_name": short, "long_name": long_name,
            "patterns": sorted(by_route[rid], key=lambda p: p["pattern_id"]),
        })

    out = {
        "description": "Horários TUMG 2026/2027 extraídos dos PDFs oficiais www.tumg.pt (recolha pessoal não oficial)",
        "pdfs": sources,
        "routes": routes_out,
        "parse_anomalies": anomalies,
    }
    with open(os.path.join(DATA, "timetables.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open(os.path.join(DATA, "stops.json"), "w", encoding="utf-8") as f:
        json.dump({"stops": stops_out}, f, ensure_ascii=False, indent=1)

    ncols = sum(len(p["trips"]) for p in final_patterns.values())
    ntrips = sum(len(t["services"]) for p in final_patterns.values() for t in p["trips"])
    nst = sum(len(t["stops"]) for p in final_patterns.values() for t in p["trips"])
    nst_expanded = sum(len(t["stops"]) * len(t["services"]) for p in final_patterns.values() for t in p["trips"])
    print(f"routes={len(routes_out)} patterns={len(final_patterns)} trip_columns={ncols} "
          f"trips(expanded)={ntrips} stops={len(stops_out)} stop_times(columns)={nst} "
          f"stop_times(expanded)={nst_expanded}")
    for a in anomalies:
        print("ANOMALY", a)
    print("NEW STOPS:", [s for s in stops_out if s["stop_id"].startswith("TUMG_")])


if __name__ == "__main__":
    main()
