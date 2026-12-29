#!/usr/bin/env python3
"""Extract schedule tables from TUViana PDFs using pdftotext -bbox word coordinates.

Returns list of sections: (line_no, day_label, rows) where each row is
(stop_name, [cell_value_or_'' ...]). A cell is 'HH:MM', '-' or '' (blank).
The first row is the 'Interface - Saída' header row, which also carries the
departure times of each trip column.
"""
import re
import subprocess
import xml.etree.ElementTree as ET

NS = {"x": "http://www.w3.org/1999/xhtml"}


def _rows_with_words(path):
    xml = subprocess.run(
        ["pdftotext", "-bbox", path, "-"], capture_output=True, text=True, check=True
    ).stdout
    root = ET.fromstring(xml)
    out = []
    for page in root.findall(".//x:page", NS):
        words = []
        for w in page.findall(".//x:word", NS):
            words.append(
                (
                    float(w.get("yMin")),
                    float(w.get("yMax")),
                    float(w.get("xMin")),
                    float(w.get("xMax")),
                    w.text or "",
                )
            )
        words.sort(key=lambda t: (t[0], t[2]))
        rows = []
        for y0, y1, x0, x1, t in words:
            yc = (y0 + y1) / 2.0
            if rows and abs(yc - rows[-1][0]) < 4.0:
                rows[-1][1].append((x0, x1, t))
            else:
                rows.append([yc, [(x0, x1, t)]])
        for yc, ws in rows:
            ws.sort(key=lambda t: t[0])
            out.append((yc, ws))
    return out


def parse_pdf(path):
    rows = _rows_with_words(path)
    sections = []
    cur_line = None
    cur_day = None
    i = 0
    while i < len(rows):
        _, words = rows[i]
        text = " ".join(t for _, _, t in words).strip()
        m = re.match(r"LINHA\s+(\d+)\s*-", text)
        if m:
            cur_line = int(m.group(1))
        if re.fullmatch(r"DIAS ÚTEIS|S[ÁA]BADOS|DOMINGOS E FERIADOS", text):
            cur_day = text
        if text.startswith("Interface") and re.search(r"\d{1,2}:\d{2}", text):
            times = [(x0, x1, t) for x0, x1, t in words if re.fullmatch(r"\d{1,2}:\d{2}", t)]
            colmin = min(x0 for x0, _, _ in times)
            htoks = []
            for x0, x1, t in words:
                if x0 >= colmin - 5 and (t == "-" or re.fullmatch(r"\d{1,2}:\d{2}", t)):
                    htoks.append((round((x0 + x1) / 2.0, 1), t))
            htoks.sort()
            centers = [c for c, _ in htoks]
            mat = [("Interface - Saída", [t for _, t in htoks])]
            j = i + 1
            while j < len(rows):
                _, w2 = rows[j]
                txt2 = " ".join(t for _, _, t in w2).strip()
                if re.search(
                    r"Os horários apresentados|Com efeitos|Produzido|Horários, linhas|disponíveis",
                    txt2,
                ):
                    j += 1
                    continue
                if re.fullmatch(
                    r"LINHA\s+.*|DIAS ÚTEIS|S[ÁA]BADOS|DOMINGOS E FERIADOS|Horários", txt2
                ):
                    break
                vals = [""] * len(centers)
                nameparts = []
                for x0, x1, t in w2:
                    is_tok = t == "-" or re.fullmatch(r"\d{1,2}:\d{2}", t)
                    if is_tok and x0 >= colmin - 5:
                        c = (x0 + x1) / 2.0
                        k = min(range(len(centers)), key=lambda k: abs(centers[k] - c))
                        vals[k] = t
                    else:
                        nameparts.append((x0, t))
                if any(vals):
                    mat.append((" ".join(t for _, t in sorted(nameparts)), vals))
                j += 1
            sections.append((cur_line, cur_day, mat))
            i = j
            continue
        i += 1
    return sections
