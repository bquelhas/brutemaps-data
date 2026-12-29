#!/usr/bin/env python3
"""Extract timetable data from the current RDP/Rodoviária do Tejo Rápidas PDFs
(Rápida Verde, Azul, Rosa, Laranja, Vermelha) using pdftotext -bbox coords.
Writes JSON files in raw/oeste-tejo/.
"""
import json, os, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "raw", "oeste-tejo")
os.makedirs(OUT, exist_ok=True)


def tokens(pdf, page):
    xml = subprocess.check_output(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), pdf, "-"]).decode()
    out = []
    for line in xml.splitlines():
        m = re.search(r'xMin="([0-9.]+)" yMin="([0-9.]+)" xMax="([0-9.]+)" yMax="([0-9.]+)">([^<]+)</word>', line)
        if m:
            x1, y1, x2, y2 = map(float, m.groups()[:4])
            out.append((round(y1, 1), round((x1 + x2) / 2, 1), m.group(5)))
    return out


def rows_from_times(times, tol=4.0):
    rows = []
    for y, x, t in sorted(times):
        if not rows or abs(y - rows[-1][0]) > tol:
            rows.append([y, []])
        rows[-1][1].append((x, t))
    return rows


def assign(items, cols, maxdist=10):
    out = [None] * len(cols)
    for x, t in items:
        if not re.fullmatch(r"\d{1,2}:\d{2}", t):
            continue
        if min(abs(x - c) for c in cols) > maxdist:
            continue
        i = min(range(len(cols)), key=lambda j: abs(cols[j] - x))
        if out[i] is not None:
            raise RuntimeError(f"collision {out[i]} vs {t} at {x}")
        out[i] = t
    return out


# ---------------- Rápida Verde ----------------
def parse_verde():
    pdf = os.path.join(ROOT, "pdf", "rdo", "rapida_linha_verde.pdf")
    toks = tokens(pdf, 2)
    cols = {
        "wd_out": [104.8, 130.6, 156.5, 182.4, 208.3],
        "wd_ret": [260.2, 286.1, 311.9, 337.8, 363.7],
        "we_out": [500.9, 526.7, 552.6, 578.5, 604.4],
        "we_ret": [656.3, 682.2, 708.0, 733.9, 759.9],
    }
    all_main = [x for v in cols.values() for x in v]
    times_main = [(y, x, t) for y, x, t in toks if re.fullmatch(r"\d{1,2}:\d{2}", t)
                  and min(abs(x - c) for c in all_main) <= 6]
    rows = rows_from_times(times_main, tol=4.0)
    # attach extension time/symbol tokens near rows
    ext_cols = [(82.0, 73.5, "wd_out_inicia"), (385.7, 394.5, "wd_ret_segue"),
                (478.0, 469.5, "we_out_inicia"), (781.7, 790.5, "we_ret_segue")]
    for y, x, t in toks:
        if 120 < y < 560 and 60 < x < 820:
            if re.fullmatch(r"\d{1,2}:\d{2}", t):
                if min(abs(x - c) for c in all_main) <= 6:
                    continue
                if any(abs(x - tx) <= 4 for tx, sx, nm in ext_cols):
                    i = min(range(len(rows)), key=lambda j: abs(rows[j][0] - y))
                    if abs(rows[i][0] - y) <= 7:
                        rows[i][1].append((x, t))
            elif t in ("1", "2", "3", "4", "A"):
                if any(abs(x - sx) <= 4 for tx, sx, nm in ext_cols) or abs(x - 73) < 3 or abs(x - 81) < 3:
                    i = min(range(len(rows)), key=lambda j: abs(rows[j][0] - y))
                    if abs(rows[i][0] - y) <= 7:
                        rows[i][1].append((x, t))
    names = {
        "wd_out": ["Caldas da Rainha (Terminal)", "Caldas da Rainha (Expoeste)", "Óbidos", "Bombarral", "Lisboa (Campo Grande)"],
        "wd_ret": ["Lisboa (Campo Grande)", "Bombarral", "Óbidos", "Caldas da Rainha (Expoeste)", "Caldas da Rainha (Terminal)"],
        "we_out": ["Caldas da Rainha (Terminal)", "Caldas da Rainha (Expoeste)", "Óbidos", "Bombarral", "Lisboa (Campo Grande)"],
        "we_ret": ["Lisboa (Campo Grande)", "Bombarral", "Óbidos", "Caldas da Rainha (Expoeste)", "Caldas da Rainha (Terminal)"],
    }
    ext_map = {"1": "Cadaval", "2": "Alcobaça", "3": "Nazaré"}
    out = {k: [] for k in cols}
    for y, items in rows:
        for key in cols:
            vals = assign(items, cols[key], maxdist=8)
            if not any(vals):
                continue
            stops = [{"stop": names[key][i], "time": vals[i]} for i in range(len(vals)) if vals[i]]
            # extension handling
            def get_ext(tx):
                ts = [t for x, t in items if abs(x - tx) <= 4 and re.fullmatch(r"\d{1,2}:\d{2}", t)]
                return ts[0] if ts else None
            def get_sym(sx):
                ss = [t for x, t in items if abs(x - sx) <= 4 and t in ext_map]
                return ss[0] if ss else None
            if key == "wd_out":
                tm, sy = get_ext(82.0), get_sym(73.5)
                if tm and sy:
                    stops.insert(0, {"stop": ext_map[sy], "time": tm, "note": "INICIA EM"})
            if key == "wd_ret":
                tm, sy = get_ext(385.7), get_sym(394.5)
                if tm and sy:
                    stops.append({"stop": ext_map[sy], "time": tm, "note": "SEGUE ATÉ"})
            if key == "we_out":
                tm, sy = get_ext(478.0), get_sym(469.5)
                if tm and sy:
                    stops.insert(0, {"stop": ext_map[sy], "time": tm, "note": "INICIA EM"})
            if key == "we_ret":
                tm, sy = get_ext(781.7), get_sym(790.5)
                if tm and sy:
                    stops.append({"stop": ext_map[sy], "time": tm, "note": "SEGUE ATÉ"})
            out[key].append(stops)
    return {
        "route": "Rápida Verde", "short": "RV", "effective_from": "2026-10-06",
        "source": "pdf/rdo/rapida_linha_verde.pdf",
        "stops": ["Caldas da Rainha (Terminal)", "Caldas da Rainha (Expoeste)", "Óbidos", "Bombarral",
                  "Lisboa (Campo Grande)", "Cadaval", "Alcobaça", "Nazaré"],
        "trips": out,
    }


# ---------------- Rápida Azul ----------------
def parse_azul():
    pdf = os.path.join(ROOT, "pdf", "rdo", "rapida_linha_azul.pdf")
    toks = tokens(pdf, 2)
    L = [107, 133, 159, 184.5, 211, 236, 262, 288, 314]
    R = [530, 556, 581, 607, 633, 659, 685, 711, 737]
    times = [(y, x, t) for y, x, t in toks if re.fullmatch(r"\d{1,2}:\d{2}", t)]
    rows = rows_from_times(times, tol=3.0)
    out_names = ["Peniche (Gare)", "Peniche (Tribunal)", "Geraldes", "Alto do Veríssimo",
                 "Praia da Areia Branca", "Lourinhã", "Marteleira", "Carrasqueira", "Lisboa (Campo Grande)"]
    ret_names = ["Lisboa (Campo Grande)", "Carrasqueira", "Marteleira", "Lourinhã",
                 "Praia da Areia Branca", "Alto do Veríssimo", "Geraldes", "Peniche (Tribunal)", "Peniche (Gare)"]
    out = {k: [] for k in ("wd_out", "wd_ret", "we_out", "we_ret")}
    for y, items in rows:
        left = assign([(x, t) for x, t in items if x < 400], L, maxdist=6)
        right = assign([(x, t) for x, t in items if x >= 400], R, maxdist=6)
        key = "wd" if y < 400 else "we"
        if any(left):
            out[key + "_out"].append([{"stop": out_names[i], "time": left[i]} for i in range(9) if left[i]])
        if any(right):
            out[key + "_ret"].append([{"stop": ret_names[i], "time": right[i]} for i in range(9) if right[i]])
    return {
        "route": "Rápida Azul", "short": "RA", "effective_from": "2026-11-02",
        "source": "pdf/rdo/rapida_linha_azul.pdf",
        "stops": out_names,
        "trips": out,
        # identified in PDF footnote: the 00:30 Lisboa -> Peniche trip runs Tue-Sat,
        # except the day after a public holiday.
        "special_night_trip": {"key": "wd_ret", "match_first": "00:30"},
        "note": "Rodapé: o horário 00:30 Lisboa→Peniche efetua-se de terça-feira a sábado, excepto no dia seguinte a um feriado. Dias úteis e fim de semana/feriados conforme tabela; não se aplicam alterações sazonais além das indicadas.",
    }


# ---------------- Rápida Rosa ----------------
def parse_rosa():
    pdf = os.path.join(ROOT, "pdf", "rdo", "rapida_rosa.pdf")
    toks = tokens(pdf, 1)
    times = [(y, x, t) for y, x, t in toks if re.fullmatch(r"\d{1,2}:\d{2}", t)]
    rows = rows_from_times(times, tol=4.0)
    out_cols = [89, 122, 155, 188, 220, 253, 286, 319, 352]
    ret_cols = [88, 121, 154, 187, 220, 253, 285, 318, 351]
    out_names = ["Caldas da Rainha", "Alfeizerão", "São Martinho do Porto", "Famalicão", "Nazaré",
                 "Valado dos Frades", "Leiria (IPL)", "Leiria (Capuchos)", "Leiria Gare"]
    ret_names = ["Leiria Gare", "Leiria (Capuchos)", "Leiria (IPL)", "Valado dos Frades", "Nazaré",
                 "Famalicão", "São Martinho do Porto", "Alfeizerão", "Caldas da Rainha"]
    out = {"wd_out": [], "wd_ret": []}
    for y, items in rows:
        if y < 250:
            v = assign(items, out_cols)
            out["wd_out"].append([{"stop": out_names[i], "time": v[i]} for i in range(9) if v[i]])
        else:
            v = assign(items, ret_cols)
            out["wd_ret"].append([{"stop": ret_names[i], "time": v[i]} for i in range(9) if v[i]])
    return {
        "route": "Rápida Rosa", "short": "RR", "effective_from": "2026-10-06",
        "source": "pdf/rdo/rapida_rosa.pdf", "stops": out_names, "trips": out,
        "note": "Efetuam-se nos dias úteis (PDF).",
    }


# ---------------- Rápida Laranja ----------------
def parse_laranja():
    pdf = os.path.join(ROOT, "pdf", "tejo", "rapida_linha_laranja.pdf")
    toks = tokens(pdf, 1)
    times = [(y, x, t) for y, x, t in toks if re.fullmatch(r"\d{1,2}:\d{2}", t)]
    rows = rows_from_times(times, tol=5.0)
    out_cols = [109, 158, 212, 266, 318]
    ret_cols = [108, 159, 212, 267, 320]
    out_names = ["Alpiarça", "Almeirim", "Santarém", "Cartaxo", "Lisboa (Campo Grande)"]
    ret_names = ["Lisboa (Campo Grande)", "Cartaxo", "Santarém", "Almeirim", "Alpiarça"]
    out = {"wd_out": [], "wd_ret": []}
    for y, items in rows:
        if y < 300:
            v = assign(items, out_cols, maxdist=8)
            out["wd_out"].append([{"stop": out_names[i], "time": v[i]} for i in range(5) if v[i]])
        else:
            v = assign(items, ret_cols, maxdist=8)
            out["wd_ret"].append([{"stop": ret_names[i], "time": v[i]} for i in range(5) if v[i]])
    return {
        "route": "Rápida Laranja", "short": "RL", "effective_from": "2026-01-05",
        "source": "pdf/tejo/rapida_linha_laranja.pdf", "stops": out_names, "trips": out,
        "note": "Dias úteis; PDF indica ligação a carreiras interurbanas em Santarém e alterações em férias/épocas festivas.",
    }


# ---------------- Rápida Vermelha ----------------
def parse_vermelha():
    pdf = os.path.join(ROOT, "pdf", "tejo", "rapida_linha_vermelha.pdf")
    toks = tokens(pdf, 1)
    times = [(y, x, t) for y, x, t in toks if re.fullmatch(r"\d{1,2}:\d{2}", t)]
    rows = rows_from_times(times, tol=4.0)
    out_cols = [79, 139, 196, 249, 302]
    ret_cols = [78, 138, 195, 248, 302]
    out_names = ["Rio Maior", "Vale Judeus (X)", "Alcoentre", "Gare do Oriente", "Lisboa (Campo Grande)"]
    ret_names = ["Lisboa (Campo Grande)", "Gare do Oriente", "Alcoentre", "Vale Judeus (X)", "Rio Maior"]
    out = {"wd_out": [], "wd_ret": []}
    for y, items in rows:
        if y < 330:
            v = assign(items, out_cols)
            out["wd_out"].append([{"stop": out_names[i], "time": v[i]} for i in range(5) if v[i]])
        else:
            v = assign(items, ret_cols)
            out["wd_ret"].append([{"stop": ret_names[i], "time": v[i]} for i in range(5) if v[i]])
    return {
        "route": "Rápida Vermelha", "short": "RVR", "effective_from": "2026-04-13",
        "source": "pdf/tejo/rapida_linha_vermelha.pdf", "stops": out_names, "trips": out,
        "note": "Dias úteis; PDF indica alterações em férias/épocas festivas.",
    }


if __name__ == "__main__":
    all_d = {
        "verde": parse_verde(), "azul": parse_azul(), "rosa": parse_rosa(),
        "laranja": parse_laranja(), "vermelha": parse_vermelha(),
    }
    for k, v in all_d.items():
        fn = os.path.join(OUT, f"{k}.json")
        json.dump(v, open(fn, "w"), ensure_ascii=False, indent=1)
        counts = {kk: len(vv) for kk, vv in v["trips"].items()}
        print(k, counts, "stops", len(v["stops"]))
