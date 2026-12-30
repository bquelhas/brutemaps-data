#!/usr/bin/env python3
"""Parse Barraqueiro Oeste interurban PDF timetables (personal, unofficial).

Reads the PDFs in raw/pdf/ (downloaded from
https://barraqueiro-oeste.pt/horarios-em-pdf/ in Dec 2026) using pdftotext
-layout / -bbox.  No times are invented; anything the PDF does not publish is
omitted.  The TUT urban lines 794-799 and the 2026 Christmas/New-Year special
700 PDF are excluded from the feed (see README.md).
"""
import html
import os
import re
import subprocess
import unicodedata
from collections import defaultdict

TIME_RE = re.compile(r"^\d{1,2}:\d{2}$")
ROUTE_RE = re.compile(r"^\d{3}$")
WD = {"2": 0, "3": 1, "4": 2, "5": 3, "6": 4}

EXCLUDED_NUMBERS = {"700", "794", "795", "796", "797", "798", "799"}


def _run(args):
    return subprocess.run(args, capture_output=True, text=True, check=True).stdout


def get_words(pdf):
    xml = _run(["pdftotext", "-bbox", pdf, "-"])
    pages = []
    for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)"[^>]*>(.*?)</page>', xml, re.S):
        W, H = float(pm.group(1)), float(pm.group(2))
        words = []
        for m in re.finditer(r'<word xMin="([0-9.]+)" yMin="([0-9.]+)" xMax="([0-9.]+)" yMax="([0-9.]+)">(.*?)</word>', pm.group(3)):
            x1, y1, x2, y2 = map(float, m.groups()[:4])
            t = html.unescape(m.group(5))
            words.append({"x1": x1, "x2": x2, "y1": y1, "y2": y2,
                          "yc": (y1 + y2) / 2, "xc": (x1 + x2) / 2, "t": t})
        pages.append({"W": W, "H": H, "words": words})
    return pages


def rowify(words, tol=3.5):
    ws = sorted(words, key=lambda w: (w["yc"], w["x1"]))
    rows = []
    for w in ws:
        if rows and abs(w["yc"] - rows[-1]["yc"]) <= tol:
            rows[-1]["ws"].append(w)
            n = len(rows[-1]["ws"])
            rows[-1]["yc"] = (rows[-1]["yc"] * (n - 1) + w["yc"]) / n
        else:
            rows.append({"yc": w["yc"], "ws": [w]})
    for r in rows:
        r["ws"].sort(key=lambda w: w["x1"])
    return rows


def split_regions(page):
    """Split a landscape page with two side-by-side tables into regions."""
    words = page["words"]
    rows = rowify(words)
    route_rows = []
    for r in rows:
        rts = [w for w in r["ws"] if ROUTE_RE.match(w["t"])]
        tms = [w for w in r["ws"] if TIME_RE.match(w["t"])]
        if rts and not tms and len(rts) >= max(1, len(r["ws"]) - 1):
            if all(200 <= int(w["t"]) <= 799 for w in rts):
                route_rows.append(r)
    locs = [w for w in words if w["t"] == "Localidades"]
    groups = []
    for w in sorted(locs, key=lambda w: w["xc"]):
        placed = False
        for g in groups:
            if abs(w["yc"] - g[0]["yc"]) < 8:
                g.append(w); placed = True; break
        if not placed:
            groups.append([w])
    splits = []
    for g in groups:
        if len(g) >= 2:
            g = sorted(g, key=lambda w: w["x1"])
            for a, b in zip(g, g[1:]):
                cand = [r for r in route_rows if g[0]["yc"] - 45 < r["yc"] < g[0]["yc"]]
                if not cand:
                    continue
                rr = min(cand, key=lambda r: abs(r["yc"] - g[0]["yc"]))
                toks = sorted([w for w in rr["ws"] if ROUTE_RE.match(w["t"])], key=lambda w: w["xc"])
                gaps = [(toks[i + 1]["xc"] - toks[i]["xc"], i) for i in range(len(toks) - 1)]
                if not gaps:
                    continue
                _, i = max(gaps)
                left_toks = toks[:i + 1]
                right_toks = toks[i + 1:]
                left_max = max(w["xc"] for w in left_toks)
                right_min = min(w["xc"] for w in right_toks) if right_toks else b["x1"]
                lab_starts = []
                for r2 in rows:
                    if r2["yc"] <= rr["yc"] + 2:
                        continue
                    if any(w["t"] in ("LEGENDA:", "Contact", "LEGENDA") for w in r2["ws"]):
                        break
                    if r2["yc"] > page["H"] * 0.83:
                        break
                    if right_toks:
                        if not any((TIME_RE.match(w["t"]) or w["t"] in ("-", "A8", "*")) and
                                   abs(w["xc"] - min(right_toks, key=lambda z: abs(z["xc"] - w["xc"]))["xc"]) <= 13
                                   for w in r2["ws"] if right_toks):
                            continue
                    for w in r2["ws"]:
                        if left_max + 8 < w["xc"] < right_min - 4 and not TIME_RE.match(w["t"]) \
                                and w["t"] not in ("-", "A8", "*"):
                            lab_starts.append(w["x1"])
                split = b["x1"] - 85
                if lab_starts:
                    split = min(lab_starts) - 1
                else:
                    split = max(split, left_max + 12)
                if split <= left_max + 2:
                    split = (left_max + right_min) / 2
                splits.append(split)
    splits = sorted(set(round(s, 1) for s in splits))
    bounds = [0] + splits + [page["W"] + 1]
    regs = []
    for i in range(len(bounds) - 1):
        rw = [w for w in words if bounds[i] <= w["xc"] < bounds[i + 1]]
        if rw:
            regs.append(rw)
    return regs


def parse_page(page):
    regs = split_regions(page)
    out = []
    for ri, rw in enumerate(regs):
        rows = rowify(rw)
        route_idxs = []
        for i, r in enumerate(rows):
            rts = [w for w in r["ws"] if ROUTE_RE.match(w["t"])]
            tms = [w for w in r["ws"] if TIME_RE.match(w["t"])]
            if rts and not tms and len(rts) >= max(1, len(r["ws"]) - 1):
                if all(200 <= int(w["t"]) <= 799 for w in rts):
                    route_idxs.append(i)
        for k, idx in enumerate(route_idxs):
            route_row = rows[idx]
            cols = sorted([w for w in route_row["ws"] if ROUTE_RE.match(w["t"])], key=lambda w: w["xc"])
            xs = [c["xc"] for c in cols]
            next_idx = route_idxs[k + 1] if k + 1 < len(route_idxs) else len(rows)
            stop_rows = []
            for r in rows[idx + 1:next_idx]:
                if any(w["t"] in ("LEGENDA:", "Contact", "LEGENDA") for w in r["ws"]):
                    break
                if r["yc"] > page["H"] * 0.83:
                    break
                data = []
                for w in r["ws"]:
                    if TIME_RE.match(w["t"]) or w["t"] in ("-", "A8", "*"):
                        j = min(range(len(xs)), key=lambda j: abs(xs[j] - w["xc"]))
                        if abs(xs[j] - w["xc"]) <= 13:
                            data.append((j, w["t"]))
                if not data:
                    continue
                first_col = min(xs)
                label = " ".join(w["t"] for w in r["ws"] if w["x2"] <= first_col - 4 or w["xc"] < first_col - 10)
                label = " ".join(label.split())
                if not label:
                    continue
                stop_rows.append({"y": r["yc"], "label": label, "data": data})
            if not stop_rows:
                continue
            first_stop_y = stop_rows[0]["y"]
            header_rows = [r for r in rows if route_row["yc"] - 58 <= r["yc"] < first_stop_y and r is not route_row]
            code_candidates = []
            for r in header_rows:
                if r["yc"] > route_row["yc"] + 1:
                    for w in r["ws"]:
                        if re.fullmatch(r"[A-Z]{1,4}", w["t"]) and w["t"] not in (
                                "Localidades", "HORÁRIO", "Timetable", "LEGENDA"):
                            j = min(range(len(xs)), key=lambda j: abs(xs[j] - w["xc"]))
                            if abs(xs[j] - w["xc"]) <= 13:
                                code_candidates.append((j, w["t"], r["yc"]))
            codes = {}
            for j, c, y in sorted(code_candidates, key=lambda t: t[2]):
                codes[j] = c
            day_words = []
            for r in rows:
                if route_row["yc"] - 60 <= r["yc"] < first_stop_y:
                    for w in r["ws"]:
                        if re.search(r"(?i)(dias|úteis|uteis|sábado|sabado|domingo|feriado|todos|^e$|^os$)", w["t"]):
                            day_words.append({"x": w["xc"], "y": r["yc"], "t": w["t"]})
            dw = sorted(day_words, key=lambda z: (round(z["y"] / 4), z["x"]))
            lines = []
            for w in dw:
                if lines and abs(w["y"] - lines[-1]["y"]) < 4:
                    lines[-1]["ws"].append(w)
                else:
                    lines.append({"y": w["y"], "ws": [w]})
            phrases = []
            for ln in lines:
                ws = sorted(ln["ws"], key=lambda z: z["x"])
                cur = []
                for w in ws:
                    if cur and (w["x"] - cur[-1]["x"]) > 100:
                        phrases.append(cur); cur = []
                    cur.append(w)
                if cur:
                    phrases.append(cur)
            merged = []
            for ph in phrases:
                phxs = [w["x"] for w in ph]
                xc = sum(phxs) / len(phxs)
                placed = False
                for m in merged:
                    if abs(xc - m["xc"]) < 55 and abs(ph[0]["y"] - m["y2"]) < 22:
                        m["ws"] += ph
                        m["xc"] = (m["xc"] * m["n"] + xc * len(ph)) / (m["n"] + len(ph))
                        m["n"] += len(ph)
                        m["y2"] = max(m["y2"], ph[0]["y"])
                        placed = True
                        break
                if not placed:
                    merged.append({"ws": ph, "xc": xc, "n": len(ph), "y1": ph[0]["y"], "y2": ph[0]["y"]})
            phr = []
            for m in merged:
                txt = " ".join(w["t"] for w in sorted(m["ws"], key=lambda z: (z["y"], z["x"])))
                cats = set()
                if ("dias" in txt.lower()) and ("úteis" in txt.lower() or "uteis" in txt.lower()):
                    cats.add("UTIL")
                if "ábado" in txt or "ABADO" in txt.upper():
                    cats.add("SAT")
                if "omingo" in txt or "OMINGO" in txt.upper():
                    cats.add("SUN")
                if "eriado" in txt or "ERIADO" in txt.upper():
                    cats.add("HOL")
                if "todos" in txt.lower() and "dias" in txt.lower():
                    cats |= {"SAT", "SUN", "HOL"}
                if cats:
                    phr.append({"xc": m["xc"], "cats": sorted(cats)})
            col_cats = []
            if not phr:
                col_cats = [["UTIL"] for _ in xs]
            elif len(phr) == 1:
                col_cats = [phr[0]["cats"] for _ in xs]
            else:
                phr = sorted(phr, key=lambda p: p["xc"])
                n, k = len(xs), len(phr)
                # if more phrases than columns keep the k nearest? (rare)
                if k > n:
                    phr = phr[:n]
                    k = n
                pref = [0.0]
                for x in xs:
                    pref.append(pref[-1] + x)
                INF = 1e18
                dp = [[INF] * (n + 1) for _ in range(k + 1)]
                bt = [[None] * (n + 1) for _ in range(k + 1)]
                dp[0][0] = 0.0
                for j in range(1, k + 1):
                    for b in range(j, n + 1):
                        for a in range(j - 1, b):
                            if dp[j - 1][a] >= INF:
                                continue
                            m = (pref[b] - pref[a]) / (b - a)
                            cost = (m - phr[j - 1]["xc"]) ** 2 * (b - a)
                            if dp[j - 1][a] + cost < dp[j][b]:
                                dp[j][b] = dp[j - 1][a] + cost
                                bt[j][b] = a
                # backtrack
                segs = [None] * k
                b = n
                for j in range(k, 0, -1):
                    a = bt[j][b]
                    if a is None:
                        a = max(j - 1, b - 1)
                    segs[j - 1] = (a, b)
                    b = a
                for j, (a, b) in enumerate(segs):
                    for _ in range(a, b):
                        col_cats.append(phr[j]["cats"])
            out.append({
                "page": None, "region": ri, "routes": [c["t"] for c in cols],
                "codes": {j: codes.get(j) for j in range(len(xs))},
                "col_cats": col_cats,
                "stops": [{
                    "label": s["label"],
                    "cells": [next((t for jj, t in s["data"] if jj == j), None) for j in range(len(xs))],
                } for s in stop_rows],
            })
    return out


def parse_pdf(pdf):
    pages = get_words(pdf)
    res = []
    for pi, p in enumerate(pages):
        for t in parse_page(p):
            t["page"] = pi
            res.append(t)
    return res


def parse_legend(pdf):
    txt = _run(["pdftotext", "-layout", pdf, "-"])
    idx = txt.find("LEGENDA")
    leg = txt[idx:] if idx >= 0 else ""
    matches = list(re.finditer(r"(?<![A-Za-z0-9_])([A-Z]{1,4})\s*[-–]\s*", leg))
    out = {}
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(leg)
        desc = " ".join(leg[m.end():end].split())
        out.setdefault(m.group(1), desc)
    return out


def route_titles(pdf):
    txt = _run(["pdftotext", "-layout", pdf, "-"])
    lines = txt.splitlines()[:18]
    text = "\n".join(lines)
    titles = {}
    ms = list(re.finditer(r"(\d{3})_", text))
    for i, m in enumerate(ms):
        num = m.group(1)
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        name = text[m.end():end].split("\n")[0]
        name = re.split(r"\s{4,}", name)[0]
        name = " ".join(name.split()).strip(" -–")
        if num not in titles and len(name) > 2:
            titles[num] = name
    # titles without underscore, e.g. "723 Lourinhã – Lourinhã via Atalaia"
    for l in lines[:8]:
        m = re.match(r"^\s*(\d{3})\s+([A-Za-zÀ-ÿ].*)$", l)
        if m and m.group(1) not in titles:
            titles[m.group(1)] = " ".join(m.group(2).split())
    return titles


def _parse_weekdays(desc):
    out = set()
    for m in re.finditer(r"([2-6])\s*[ªº]", desc):
        out.add(WD[m.group(1)])
    return out


def classify_legend(desc):
    d = desc.lower()
    if "período de verão" in d or "periodo de verao" in d or "verão" in d:
        period = "summer"
    elif d.strip().startswith("anual") or "anual" in d.split(".")[0]:
        period = "annual"
    elif "não escolar" in d or "nao escolar" in d:
        period = "nonschool"
    elif "período escolar" in d or "periodo escolar" in d:
        period = "school"
    elif "anual" in d:
        period = "annual"
    else:
        period = "annual"
    mentioned = _parse_weekdays(d)
    if "excepto" in d:
        days = set(range(5)) - mentioned if mentioned else set(range(5))
    else:
        days = mentioned if mentioned else set(range(5))
    return period, sorted(days)


def _norm_key(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


# Cosmetic variants of the same stop printed in different tables of one PDF.
ALIASES = {
    "costa d agua": "Costa de Água",
    "aldeia n s gloria": "Aldeia N.S. Glória",
}


def canonical_name(name, freq):
    key = _norm_key(name)
    if key in ALIASES:
        return ALIASES[key]
    return name


def parse_all(pdf_dir):
    routes = defaultdict(lambda: {"title": None, "trips": [], "files": set()})
    titles_all = {}
    legends_all = {}
    files = sorted(f for f in os.listdir(pdf_dir) if f.endswith(".pdf"))
    for fn in files:
        m = re.match(r"bq_(\d{3})\.pdf$", fn)
        if not m:
            continue
        num = m.group(1)
        if num in EXCLUDED_NUMBERS:
            continue
        pdf = os.path.join(pdf_dir, fn)
        legends = parse_legend(pdf)
        titles = route_titles(pdf)
        titles_all.update(titles)
        legends_all.update(legends)
        tabs = parse_pdf(pdf)
        for ti, t in enumerate(tabs):
            for j in range(len(t["routes"])):
                rnum = t["routes"][j]
                if rnum not in titles and rnum in titles_all:
                    titles = {**titles, rnum: titles_all[rnum]}
                code = t["codes"].get(j)
                cats = tuple(t["col_cats"][j])
                stops = []
                for s in t["stops"]:
                    c = s["cells"][j]
                    if c and TIME_RE.match(c):
                        stops.append([s["label"], c])
                if len(stops) < 2:
                    continue
                if code and code not in legends:
                    raise ValueError(f"{fn}: code {code} without legend")
                period, days = classify_legend(legends[code]) if code else ("annual", [0, 1, 2, 3, 4])
                if code and period == "summer" and code != "D":
                    pass
                # rollover past midnight -> GTFS >24:00
                mins = []
                prev = -1
                dayadd = 0
                for lab, tm in stops:
                    h, mi = map(int, tm.split(":"))
                    v = h * 60 + mi
                    while v + dayadd * 1440 < prev:
                        dayadd += 1
                    v += dayadd * 1440
                    mins.append((lab, v))
                    prev = v
                head_name = route_titles_title(titles, rnum, mins)
                routes[rnum]["trips"].append({
                    "file": fn, "page": t["page"], "table": ti, "col": j,
                    "code": code, "cats": cats, "period": period, "days": days,
                    "stops": mins,
                })
                routes[rnum]["files"].add(fn)
                if not routes[rnum]["title"]:
                    routes[rnum]["title"] = head_name
    # fallback titles from endpoints
    for rnum, r in routes.items():
        if not r["title"]:
            r["title"] = f"Carreira {rnum}"
    return routes, legends_all, titles_all


def route_titles_title(titles, rnum, mins):
    t = titles.get(rnum)
    if t:
        return t.rstrip(" -–")
    return f"Carreira {rnum}"
