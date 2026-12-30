#!/usr/bin/env python3
"""Parse Boa Viagem interurban PDF timetables (personal, unofficial).

Text PDFs are parsed with pdftotext -bbox; raster PDFs 8 and 87 are handled
separately by OCR/manual verification (see scripts/ocr_raster.py and
raw/ocr/).  TUC line 9 and Sobral line 65 are already in ../oeste-urbanas/
and are excluded here to avoid duplication.
"""
import html
import os
import re
import subprocess
import unicodedata

TOKEN_RE = re.compile(r"^(\d{1,2}:\d{2}|-|\*)$")
EXCLUDED = {"9", "65"}
RASTER = {"8", "87"}


def _run(args):
    return subprocess.run(args, capture_output=True, text=True, check=True).stdout


def get_pages(pdf):
    xml = _run(["pdftotext", "-bbox", pdf, "-"])
    pages = []
    for pm in re.finditer(r"<page [^>]*>(.*?)</page>", xml, re.S):
        words = []
        for m in re.finditer(r'<word xMin="([0-9.]+)" yMin="([0-9.]+)" xMax="([0-9.]+)" yMax="([0-9.]+)">(.*?)</word>', pm.group(1)):
            x1, y1, x2, y2 = map(float, m.groups()[:4])
            t = html.unescape(m.group(5))
            words.append({"y1": y1, "y2": y2, "xc": (x1 + x2) / 2, "x1": x1, "x2": x2, "t": t})
        words.sort(key=lambda w: (w["y1"] + w["y2"]) / 2)
        lines = []
        for w in words:
            yc = (w["y1"] + w["y2"]) / 2
            if not lines or abs(yc - lines[-1][0]) > 3.5:
                lines.append([yc, [w]])
            else:
                lines[-1][1].append(w)
        for yc, ws in lines:
            ws.sort(key=lambda w: w["x1"])
        pages.append(lines)
    return pages


def cluster_centers(xs):
    centers = []
    for x in sorted(xs):
        if not centers or x - centers[-1][-1] > 8:
            centers.append([x])
        else:
            centers[-1].append(x)
    centers = [sum(c) / len(c) for c in centers]
    merged = []
    for c in centers:
        if merged and c - merged[-1] < 10:
            merged[-1] = (merged[-1] + c) / 2
        else:
            merged.append(c)
    return merged


def is_bad_label(label):
    return ("|" in label or label.startswith("*Vai") or "Em vigor" in label
            or label.startswith("Ligação") or label.startswith("Transbordo")
            or "Business Days" in label or "School Days" in label
            or re.match(r"^[A-Z]{1,2}(-[A-Z0-9]+)?\s*[-–]\s*(Anual|Escolar|Férias)", label) is not None)


def parse_pdf(pdf):
    blocks = []
    for pi, lines in enumerate(get_pages(pdf)):
        cand = []
        for yc, ws in lines:
            toks = [w for w in ws if w["x1"] > 140 and TOKEN_RE.match(w["t"])]
            if not toks:
                continue
            firstx = min(w["x1"] for w in toks)
            lab = [w for w in ws if w["x2"] < firstx - 1 and w not in toks]
            if not lab:
                continue
            label = " ".join(" ".join(w["t"] for w in lab).split())
            if is_bad_label(label):
                continue
            cand.append({"y": yc, "label": label, "tokens": [(w["xc"], w["t"]) for w in toks]})
        pblocks = []
        for r in cand:
            if not pblocks or r["y"] - pblocks[-1][-1]["y"] > 25:
                pblocks.append([r])
            else:
                pblocks[-1].append(r)
        pblocks = [b for b in pblocks if len(b) >= 2]
        for bi, b in enumerate(pblocks):
            if any(is_bad_label(r["label"]) for r in b):
                continue
            centers = cluster_centers([x for r in b for x, _ in r["tokens"]])
            rows = []
            ok = True
            for r in b:
                d = {}
                for x, t in r["tokens"]:
                    j = min(range(len(centers)), key=lambda k: abs(centers[k] - x))
                    if abs(centers[j] - x) > 12:
                        ok = False
                        break
                    d[j] = t
                if not ok or len(d) != len(r["tokens"]):
                    ok = False
                    break
                rows.append({"label": r["label"], "cells": [d.get(j, "?") for j in range(len(centers))]})
            if not ok:
                continue
            y0 = b[0]["y"]
            yprev = pblocks[bi - 1][-1]["y"] if bi > 0 else 0
            cols = [[] for _ in centers]
            for yc, ws in lines:
                if not (yprev < yc < y0 - 2):
                    continue
                toks = [w for w in ws if w["x1"] > 140 and re.fullmatch(r"[A-Z]{1,2}|[0-9]{1,4}", w["t"])]
                if len(toks) < max(1, len(centers) // 2):
                    continue
                for w in toks:
                    j = min(range(len(centers)), key=lambda k: abs(centers[k] - w["xc"]))
                    if abs(centers[j] - w["xc"]) <= 10:
                        cols[j].append((yc, w["t"]))
            codes = ["".join(t for _, t in sorted(col)) for col in cols]
            blocks.append({"page": pi, "block": len(blocks), "codes": codes, "rows": rows})
    return blocks


def parse_title(pdf):
    txt = _run(["pdftotext", "-layout", pdf, "-"])
    first = " ".join(txt.strip().splitlines()[0].split()) if txt.strip() else ""
    m = re.match(r"^(\d+)\s+(.*)$", first)
    num = m.group(1) if m else None
    name = m.group(2).strip() if m else first
    vig = ""
    for l in txt.splitlines():
        if "Em vigor" in l:
            vig = " ".join(l.split())
            break
    return num, name, vig


def _norm_key(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def parse_all(pdf_dir, ocr_dir=None):
    routes = {}
    files = sorted(f for f in os.listdir(pdf_dir) if f.endswith(".pdf"))
    for fn in files:
        m = re.match(r"bv_(\d+)\.pdf$", fn)
        if not m:
            continue
        num = m.group(1)
        if num in EXCLUDED or num in RASTER:
            continue
        pdf = os.path.join(pdf_dir, fn)
        pnum, name, vig = parse_title(pdf)
        if pnum != num:
            num = pnum or num
        blocks = parse_pdf(pdf)
        trips = []
        for bi, b in enumerate(blocks):
            if any(is_bad_label(r["label"]) for r in b["rows"]):
                continue
            for j in range(len(b["codes"])):
                stops = []
                for r in b["rows"]:
                    c = r["cells"][j]
                    if ":" in c:
                        stops.append([r["label"], c])
                    elif c not in ("-", "*", "?"):
                        raise ValueError(f"{fn}: weird cell {c} in {r['label']}")
                if len(stops) < 2:
                    continue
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
                code = b["codes"][j]
                if not code:
                    code = "AU"
                trips.append({
                    "file": fn, "block": bi, "col": j, "code": code,
                    "stops": mins,
                })
        routes[num] = {"num": num, "title": name, "vigor": vig, "trips": trips, "files": [fn]}
    # optional OCR-verified data for raster 8 / 87
    if ocr_dir and os.path.isdir(ocr_dir):
        import json
        for num in sorted(RASTER):
            p = os.path.join(ocr_dir, f"bv_{num}.json")
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    d = json.load(f)
                for tr in d["trips"]:
                    mins = []
                    prev = -1
                    dayadd = 0
                    for lab, tm in tr["stops"]:
                        h, mi = map(int, tm.split(":"))
                        v = h * 60 + mi
                        while v + dayadd * 1440 < prev:
                            dayadd += 1
                        v += dayadd * 1440
                        mins.append([lab, v])
                        prev = v
                    tr["stops"] = mins
                routes[num] = d
    return routes
