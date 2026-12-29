#!/usr/bin/env python3
"""Extract the timetable matrix of Rodoviária do Alentejo line 8902
(Évora — Setúbal, PDF rod_E902E.pdf) using pdftotext -bbox coordinates.
Saves raw/rodoviaria-alentejo/E902E_parsed.json.
"""
import json, os, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(ROOT, "pdf", "rodoviaria-alentejo", "rod_E902E.pdf")
OUT = os.path.join(ROOT, "raw", "rodoviaria-alentejo", "E902E_parsed.json")

xml = subprocess.check_output(["pdftotext", "-bbox", PDF, "-"]).decode()
toks = []
for line in xml.splitlines():
    m = re.search(r'xMin="([0-9.]+)" yMin="([0-9.]+)" xMax="([0-9.]+)" yMax="([0-9.]+)">([^<]+)</word>', line)
    if m:
        x1, y1, x2, y2 = map(float, m.groups()[:4])
        toks.append((round(y1, 1), round(x1, 1), round(x2, 1), round((x1 + x2) / 2, 1), m.group(5)))
lines = []
for y, x1, x2, xc, t in sorted(toks):
    if not lines or abs(y - lines[-1][0]) > 2.5:
        lines.append([y, []])
    lines[-1][1].append((xc, t))


def line_at(y):
    for yy, items in lines:
        if abs(yy - y) < 1.5:
            return items
    raise KeyError(y)


COLS = [172, 205, 237, 270, 303, 335, 368, 401, 433, 466, 499, 530, 560]
TOP_ROWS = [
    ("Évora", "P", 244.4), ("Montemor-O-Novo", "C", 255.3), ("Montemor-O-Novo", "P", 266.2),
    ("Cabrela (Cruzamento)", "", 277.1), ("Fábrica MAN", "", 288.0),
    ("Vendas Novas", "C", 299.0), ("Vendas Novas", "P", 309.9),
    ("Pegões (Cruzamento)", "", 320.8), ("Pegões (Estação)", "", 331.7),
    ("Landeira", "", 342.6), ("Águas Moura", "", 353.6), ("Setúbal", "C", 364.1),
]
BOT_ROWS = [
    ("Setúbal", "P", 457.1), ("Águas Moura", "", 468.0), ("Landeira", "", 479.0),
    ("Pegões (Estação)", "", 489.9), ("Pegões (Cruzamento)", "", 500.8),
    ("Vendas Novas", "C", 511.7), ("Vendas Novas", "P", 522.6),
    ("Fábrica MAN", "", 533.6), ("Cabrela (Cruzamento)", "", 544.5),
    ("Montemor-O-Novo", "C", 555.4), ("Montemor-O-Novo", "P", 566.3),
    ("Évora", "C", 576.9),
]


def extract_row(y):
    items = line_at(y)
    vals = {}
    for xc, t in items:
        if xc < 155:
            continue
        if not (re.fullmatch(r"\d{1,2}:\d{2}", t) or t == "-"):
            continue
        i = min(range(len(COLS)), key=lambda j: abs(COLS[j] - xc))
        vals[i] = None if t == "-" else t
    return vals


def build(rows):
    # physical stops ordered; combine C (arrival) and P (departure)
    phys = []
    for name, role, y in rows:
        if not phys or phys[-1][0] != name:
            phys.append([name, None, None])
        vals = extract_row(y)
        # store per physical stop by row role: list of dict col->time
        phys[-1][1 if role == "C" else 2] = vals
        if role == "":
            phys[-1][1] = vals
            phys[-1][2] = vals
    trips = []
    for ci in range(len(COLS)):
        stoptimes = []
        for name, arr_vals, dep_vals in phys:
            a = arr_vals.get(ci) if arr_vals else None
            d = dep_vals.get(ci) if dep_vals else None
            # if both rows exist but one is '-' -> None; if stop single row both same
            if a is None and d is None:
                continue
            if a is None:
                a = d
            if d is None:
                d = a
            stoptimes.append({"stop": name, "arrival": a, "departure": d})
        if stoptimes:
            # Drop duplicated times where a stop appears at both ends? keep structure
            trips.append({"col": ci, "stops": stoptimes})
    return trips


top = build(TOP_ROWS)
bot = build(BOT_ROWS)
meta = {
    "line": "8902", "name": "Évora — Setúbal",
    "effective_from": "2025-08-16",
    "source_pdf": "pdf/rodoviaria-alentejo/rod_E902E.pdf",
    # footnotes keyed by column index (0-based, matching COLS)
    "top_notes": {"weekday": list(range(0, 11)), "saturday": [11, 12],
                  "a_no_august": [9], "c_fast": [3, 4]},
    "bot_notes": {"weekday": list(range(0, 11)), "saturday": [11, 12],
                  "a_no_august": [1], "b_school": [2], "c_fast": [6]},
    "top_trips": top, "bot_trips": bot,
    "footnotes": {
        "a": "Não se realiza em Agosto",
        "b": "Realiza-se no período escolar",
        "c": "Horários rápidos, com paragens nas Estações e em Silveiras (Café Oasis)",
    },
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(meta, open(OUT, "w"), ensure_ascii=False, indent=1)
print("wrote", OUT, "top", len(top), "bot", len(bot))
for key in ("top_trips", "bot_trips"):
    for tr in meta[key]:
        # sanity monotonic
        prev = None
        for s in tr["stops"]:
            for k in ("arrival", "departure"):
                h, m = map(int, s[k].split(":"))
                cur = h * 60 + m
                if prev is not None and cur < prev:
                    print("DECREASE", key, tr["col"], s, prev, cur)
                prev = cur
        print(key, tr["col"], len(tr["stops"]), tr["stops"][0]["stop"], tr["stops"][0]["departure"],
              "->", tr["stops"][-1]["stop"], tr["stops"][-1]["arrival"])
