#!/usr/bin/env python3
"""Parse Mobicab Castelo Branco timetable PDFs into JSON (with day-type blocks).

Each Ida/Volta table may contain several horizontal column blocks separated by a
wider gap; a rotated day label sits to the left of each block (Dias úteis,
Sábados, Domingos ou feriados, Dias Mercado..., Terças-Feiras..., etc.).
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

NS = {'x': 'http://www.w3.org/1999/xhtml'}
TIME_RE = re.compile(r'^\d{1,2}:\d{2}$')
DASH = {'-', '–', '—'}
CODE_RE = re.compile(r'^[A-Z0-9]+(?:/[A-Z0-9]+)?$')
SERVICE_CODES = {'A', 'PE', 'FPE', 'I', 'V', 'V1', 'V2', 'V1/V2', 'BF'}
IGNORE_CODES = {'IDA', 'VOLTA', 'HORÁRIO', 'CONTACTOS', 'LEGENDA', 'ÉPOCAS', 'TEL',
                'EMAIL', 'WEBSITE', 'APP', 'P', 'DE', 'VENDA', 'C', 'TRANSPORTES'}
LABEL_WORDS = {
    'Dias', 'úteis', 'Sábados', 'Sábado', 'Domingos', 'Domingo', 'ou', 'feriados',
    'feriados)', '(expeto', '(excepto', 'Mercado', 'Segundas,', 'Terças,', 'Terças',
    'Quartas,', 'Quartas', 'Quintas,', 'Quintas', 'Sextas,', 'Sextas', 'Sexta',
    'Segunda', 'Terça', 'Quarta', 'Quinta', '2ª', 'se', 'feriado', 'expeto', 'excepto',
}


def bbox_pages(pdf):
    xml = subprocess.check_output(['pdftotext', '-bbox-layout', pdf, '-'], stderr=subprocess.DEVNULL)
    root = ET.fromstring(xml)
    pages = []
    for page in root.findall('.//x:page', NS):
        words = []
        for w in page.findall('.//x:word', NS):
            t = (w.text or '').strip()
            if not t:
                continue
            x0, x1 = float(w.get('xMin')), float(w.get('xMax'))
            y0, y1 = float(w.get('yMin')), float(w.get('yMax'))
            words.append({'x0': x0, 'x1': x1, 'y0': y0, 'y1': y1,
                          'xc': (x0 + x1) / 2, 'yc': (y0 + y1) / 2, 't': t})
        pages.append((float(page.get('width')), float(page.get('height')), words))
    return pages


def group_lines(words, tol=2.5):
    groups = []
    for w in sorted(words, key=lambda w: (w['yc'], w['x0'])):
        for g in groups:
            if abs(g['yc'] - w['yc']) <= tol:
                g['words'].append(w)
                g['yc'] = sum(x['yc'] for x in g['words']) / len(g['words'])
                break
        else:
            groups.append({'yc': w['yc'], 'words': [w]})
    return [(g['yc'], sorted(g['words'], key=lambda w: w['x0'])) for g in sorted(groups, key=lambda g: g['yc'])]


def cluster_centers(vals, tol=5.0):
    vals = sorted(vals)
    clusters = []
    for x in vals:
        if not clusters or x - clusters[-1][-1] > tol:
            clusters.append([x])
        else:
            clusters[-1].append(x)
    return [sum(g) / len(g) for g in clusters]


def split_blocks(cols):
    if len(cols) <= 1:
        return [cols]
    diffs = [b - a for a, b in zip(cols, cols[1:])]
    if len(diffs) == 1:
        return [cols] if diffs[0] <= 55.0 else [[cols[0]], [cols[1]]]
    mn = min(diffs)
    typ = sorted(d for d in diffs if d <= mn * 1.45)
    typical = typ[len(typ) // 2]
    blocks = []
    cur = [cols[0]]
    for a, b in zip(cols, cols[1:]):
        if b - a > typical * 1.55:
            blocks.append(cur)
            cur = [b]
        else:
            cur.append(b)
    blocks.append(cur)
    return blocks


def parse_section(lines, start_idx, end_idx, direction, marker_y, page_no):
    rows_raw = lines[start_idx:end_idx]
    times = []
    for y, ws in rows_raw:
        for w in ws:
            if TIME_RE.match(w['t']):
                times.append(w['xc'])
    if not times:
        return None
    cols = cluster_centers(times, 5.0)
    if len(cols) > 1:
        spacing = min(b - a for a, b in zip(cols, cols[1:]))
    else:
        spacing = 50.0
    tol = max(4.0, min(9.0, spacing * 0.45))
    first_col_x = cols[0]
    name_bound = first_col_x - 35.0
    rows = []
    for y, ws in rows_raw:
        cell_assign = {}
        cell_ids = set()
        for w in ws:
            if TIME_RE.match(w['t']) or w['t'] in DASH:
                best = min(range(len(cols)), key=lambda i: abs(cols[i] - w['xc']))
                if abs(cols[best] - w['xc']) <= tol:
                    cell_assign[best] = w['t']
                    cell_ids.add(id(w))
        if not cell_assign:
            continue
        name_ws = []
        for w in ws:
            if id(w) in cell_ids:
                continue
            if w['x1'] <= name_bound:
                name_ws.append(w)
        name = ' '.join(w['t'] for w in name_ws).strip()
        if not name:
            continue
        if name in ('Dias', 'úteis', 'Sábados', 'Domingos', 'Dias úteis'):
            continue
        cells = [cell_assign.get(i) for i in range(len(cols))]
        rows.append({'name': name, 'cells': cells})
    # split into horizontal blocks
    blocks = split_blocks(cols)
    # code header line(s) above section marker / start
    code_tokens = []
    lo = max(0, start_idx - 12)
    cand_lines = []
    for idx in range(lo, start_idx + 1):
        y, ws = lines[idx]
        if marker_y is not None and y > marker_y + 3:
            continue
        if any(TIME_RE.match(w['t']) for w in ws):
            continue
        toks = [w for w in ws if CODE_RE.match(w['t']) and w['t'] in SERVICE_CODES]
        if toks:
            cand_lines.append(ws)
    if cand_lines:
        for w in cand_lines[-1]:
            if CODE_RE.match(w['t']) and w['t'] in SERVICE_CODES:
                code_tokens.append(w)
    codes = [None] * len(cols)
    for w in sorted(code_tokens, key=lambda w: w['xc']):
        near = [i for i, c in enumerate(cols) if abs(c - w['xc']) <= max(12.0, spacing * 0.7)]
        if not near:
            best = min(range(len(cols)), key=lambda i: abs(cols[i] - w['xc']))
            if abs(cols[best] - w['xc']) <= spacing * 1.1:
                near = [best]
        for i in near:
            if codes[i] is None:
                codes[i] = w['t']
            elif codes[i] != w['t']:
                codes[i] = codes[i] + '+' + w['t']
    # day labels per block: rotated text just left of each block's first column
    block_out = []
    sec_y0 = marker_y if marker_y is not None else rows_raw[0][0]
    sec_y1 = lines[end_idx][0] if end_idx < len(lines) else 1e9
    prev_last = None
    for bi, bcols in enumerate(blocks):
        first_c = bcols[0]
        last_c = bcols[-1]
        if prev_last is None:
            bx0, bx1 = first_c - 55.0, first_c - 3.0
        else:
            bx0, bx1 = prev_last + 10.0, first_c - 3.0
        label_toks = []
        for y, ws in lines:
            if not (sec_y0 - 5 <= y <= sec_y1 + 5):
                continue
            for w in ws:
                if w['t'] in LABEL_WORDS and bx0 <= w['xc'] <= bx1:
                    label_toks.append(w)
        # rotated text reads bottom-to-top
        label_toks.sort(key=lambda w: -w['yc'])
        day_label = ' '.join(w['t'] for w in label_toks).strip()
        idxs = [cols.index(c) for c in bcols]
        block_out.append({
            'cols_idx': idxs,
            'codes': [codes[i] for i in idxs],
            'col_centers': [round(c, 1) for c in bcols],
            'day_label': day_label,
        })
        prev_last = last_c
    return {
        'page': page_no, 'direction': direction,
        'cols': [round(c, 1) for c in cols],
        'codes': codes,
        'blocks': block_out,
        'rows': rows,
    }


def parse_pdf(fn):
    pages = bbox_pages(fn)
    sections = []
    for pi, (width, height, words) in enumerate(pages):
        lines = group_lines(words)
        markers = []
        for li, (y, ws) in enumerate(lines):
            for w in ws:
                if w['t'] in ('Ida', 'Volta') and w['x0'] < 250:
                    markers.append((li, y, 0 if w['t'] == 'Ida' else 1, w['t']))
                    break
        if markers:
            for mi, (li, y, direction, label) in enumerate(markers):
                end_li = markers[mi + 1][0] if mi + 1 < len(markers) else len(lines)
                sec = parse_section(lines, li + 1, end_li, direction, y, pi + 1)
                if sec and sec['rows']:
                    sec['label'] = label
                    sections.append(sec)
        else:
            first_idx = None
            for li, (y, ws) in enumerate(lines):
                if any(TIME_RE.match(w['t']) for w in ws):
                    first_idx = li
                    break
            if first_idx is not None:
                sec = parse_section(lines, first_idx, len(lines), 0, None, pi + 1)
                if sec and sec['rows']:
                    sec['label'] = 'CIRC'
                    sections.append(sec)
    return {'file': os.path.basename(fn), 'sections': sections}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdfs')
    ap.add_argument('out')
    args = ap.parse_args()
    docs = []
    warnings = []
    for fn in sorted(glob.glob(os.path.join(args.pdfs, '*.pdf')),
                     key=lambda p: (int(re.sub(r'\D', '', os.path.basename(p)) or 0), p)):
        code = os.path.splitext(os.path.basename(fn))[0]
        try:
            doc = parse_pdf(fn)
            doc['code'] = code
            docs.append(doc)
            for s in doc['sections']:
                for b in s['blocks']:
                    if any(c is None for c in b['codes']):
                        warnings.append(f'{code} p{s["page"]} {s.get("label")}: blank code {b["codes"]} label={b["day_label"]!r}')
                    if not b['day_label']:
                        warnings.append(f'{code} p{s["page"]} {s.get("label")}: no day label block {b["codes"]}')
                if not s['rows']:
                    warnings.append(f'{code} p{s["page"]}: no rows')
        except Exception as e:
            warnings.append(f'{code}: ERROR {e}')
    json.dump({'docs': docs, 'warnings': warnings}, open(args.out, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f'{len(docs)} docs, {sum(len(d["sections"]) for d in docs)} sections')
    for w in warnings[:120]:
        print('WARN', w, file=sys.stderr)


if __name__ == '__main__':
    main()
