#!/usr/bin/env python3
"""Parse Transdev Interior (Beira Baixa) timetable PDFs into JSON.

Input: directory of 20 PDFs downloaded from https://www.transdev.pt/horarios/beira-baixa
(the 19 regular lines + the seasonal Boom Festival 1052).

Output: parsed_schedules.json with one entry per PDF:
  {file, code, sections: [{page, block, cols:[x...], codes:[...], header_labels:[...],
                           rows:[[name,[cell,...]],...]}]}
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
TIME_RE = re.compile(r'^\d{1,2}[:.]\d{2}$')
DASH = {'–', '—', '-'}
LEGEND_WORDS = {'Escolar', 'Férias', 'Escolares', 'Terças', 'Quartas', 'Quintas', 'Sextas',
                'Segundas', 'Sábados', 'Domingos', 'Mercado', 'Festival', 'Apenas',
                'realiza', 'durante', 'Boom', 'edição', 'Em', 'vigor', 'partir', 'Este',
                'horário', 'anula', 'substitui', 'anteriormente', 'publicados',
                'Ligação', 'com', 'linha'}


def bbox_pages(pdf):
    xml = subprocess.check_output(['pdftotext', '-bbox-layout', pdf, '-'], stderr=subprocess.DEVNULL)
    root = ET.fromstring(xml)
    title = None
    for el in root.iter():
        if el.tag.endswith('title') and el.text:
            title = el.text.strip()
            break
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
    return title, pages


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


def norm_time(t):
    return t.replace('.', ':') if TIME_RE.match(t) else t


def is_time(t):
    return bool(TIME_RE.match(t))


def parse_block(lines, cols, x_start, first_col_x, last_col_x, prev_last_x, page_no, block_idx):
    tol = 13.0
    rows = []
    prev_row = None
    last_row_y = None
    for yc, ws in lines:
        # ignore legend / footer prose lines
        if any(w['t'] in LEGEND_WORDS for w in ws):
            continue
        # candidate cells: time or dash tokens near a column centre
        cells = [None] * len(cols)
        cell_tokens = []
        for w in ws:
            t = norm_time(w['t'])
            if is_time(t) or w['t'] in DASH:
                best = min(range(len(cols)), key=lambda i: abs(cols[i] - w['xc']))
                if abs(cols[best] - w['xc']) <= tol:
                    cells[best] = t if is_time(t) else '–'
                    cell_tokens.append(w)
        # name tokens: non-cell words left of this block's first column and
        # starting right of the previous block's last time column
        cell_ids = {id(w) for w in cell_tokens}
        name_ws = []
        for w in ws:
            if id(w) in cell_ids:
                continue
            if w['t'].strip() in ('',):
                continue
            if w['x0'] >= x_start and w['x1'] <= first_col_x - 4:
                # skip second block names if page edge etc
                name_ws.append(w)
        name = ' '.join(w['t'] for w in name_ws).strip()
        if not any(is_time(c) for c in cells if c):
            if name and prev_row is not None and last_row_y is not None and 0 < yc - last_row_y <= 13:
                prev_row['name'] += ' ' + name
            continue
        if not name:
            continue
        row = {'name': name, 'cells': cells}
        rows.append(row)
        prev_row = row
        last_row_y = yc
    # footer codes: tokens below last table row and before legend; align by x centre
    footer_tokens = []
    if rows:
        header_y = rows[0].get('_yc')
        # find y of last row from lines again (store in rows? easier: recompute max y)
    # collect footer by scanning lines with no time tokens and y > max row y
    return rows


def parse_page(page, page_no):
    width, height, words = page
    # remove the vertical legal note printed in the right margin
    words = [w for w in words if w['x0'] < width - 25.0]
    lines = group_lines(words)
    # column centres from time tokens only ('.' accepted as ':')
    centers = []
    for _, ws in lines:
        for w in ws:
            if is_time(w['t']):
                centers.append(w['xc'])
    centers.sort()
    clusters = []
    for x in centers:
        if not clusters or x - clusters[-1][-1] > 6.0:
            clusters.append([x])
        else:
            clusters[-1].append(x)
    col_centers = [sum(g) / len(g) for g in clusters]
    if not col_centers:
        return []
    # split into blocks on large gaps
    blocks = []
    cur = [col_centers[0]]
    for x in col_centers[1:]:
        if x - cur[-1] > 60.0:
            blocks.append(cur)
            cur = [x]
        else:
            cur.append(x)
    blocks.append(cur)
    sections = []
    for bi, cols in enumerate(blocks):
        prev_max_x = 0.0
        if bi > 0:
            prev_cols = blocks[bi - 1]
            # previous block time tokens max x1: use centre + 12 approx
            prev_max_x = max(prev_cols) + 12.0
        x_start = 0.0 if bi == 0 else prev_max_x + 1.0
        # first column left edge: use centre - 14
        first_col_x = cols[0] - 14.0
        last_col_x = cols[-1] + 14.0
        # parse rows
        tol = 13.0
        rows = []
        prev_row = None
        last_row_y = None
        for yc, ws in lines:
            # skip legend / footer prose lines
            if any(w['t'] in LEGEND_WORDS for w in ws):
                continue
            cells = [None] * len(cols)
            cell_ids = set()
            for w in ws:
                t = norm_time(w['t'])
                if is_time(t) or w['t'] in DASH:
                    best = min(range(len(cols)), key=lambda i: abs(cols[i] - w['xc']))
                    if abs(cols[best] - w['xc']) <= tol:
                        cells[best] = t if is_time(t) else '–'
                        cell_ids.add(id(w))
            name_ws = []
            for w in ws:
                if id(w) in cell_ids:
                    continue
                if w['x0'] >= x_start and w['x1'] <= first_col_x:
                    name_ws.append(w)
            name = ' '.join(w['t'] for w in name_ws).strip()
            if not any(is_time(c) for c in cells if c):
                if name and prev_row is not None and last_row_y is not None and 0 < yc - last_row_y <= 13:
                    prev_row['name'] += ' ' + name
                continue
            if not name:
                continue
            row = {'name': name, 'cells': cells, '_yc': yc}
            rows.append(row)
            prev_row = row
            last_row_y = yc
        # header labels (Dias úteis / Domingos) above first row
        header_labels = []
        if rows:
            first_y = rows[0]['_yc']
            hy = None
            for yc, ws in lines:
                if yc >= first_y:
                    break
                txt = ' '.join(w['t'] for w in ws)
                if 'Dias úteis' in txt or 'Domingos' in txt or 'Sábados' in txt or 'Todos os dias' in txt:
                    # collect label items by x within this block approximate range
                    toks = [w for w in ws if w['x0'] >= x_start - 20 and w['x0'] < last_col_x + 40]
                    # combine 'Dias' + 'úteis'
                    labels = []
                    i = 0
                    while i < len(toks):
                        tt = toks[i]['t']
                        if tt == 'Dias' and i + 1 < len(toks) and toks[i + 1]['t'] == 'úteis':
                            labels.append(('Dias úteis', (toks[i]['xc'] + toks[i + 1]['xc']) / 2))
                            i += 2
                        elif tt in ('Domingos', 'Sábados'):
                            labels.append((tt, toks[i]['xc']))
                            i += 1
                        elif tt == 'Todos' and i + 2 < len(toks) and toks[i + 1]['t'] == 'os' and toks[i + 2]['t'] == 'dias':
                            labels.append(('Todos os dias', toks[i + 2]['xc']))
                            i += 3
                        else:
                            i += 1
                    if labels:
                        header_labels.extend(labels)
        # footer codes: lines after last row and before legend/end, tokens near column centres
        codes = [None] * len(cols)
        if rows:
            last_y = rows[-1]['_yc']
            token_groups = [[] for _ in cols]
            for yc, ws in lines:
                if yc <= last_y + 1.0:
                    continue
                if any(w['t'] in LEGEND_WORDS for w in ws):
                    break
                for w in ws:
                    if is_time(w['t']) or w['t'] in DASH:
                        continue
                    if w['x0'] < x_start - 5 or w['x0'] > last_col_x + 20:
                        continue
                    best = min(range(len(cols)), key=lambda i: abs(cols[i] - w['xc']))
                    if abs(cols[best] - w['xc']) <= 25.0:
                        token_groups[best].append((w['x0'], w['yc'], w['t']))
            for i, toks in enumerate(token_groups):
                if toks:
                    toks.sort(key=lambda z: (z[0], z[1]))
                    # concatenate fragments in x order (e.g. 5 + 2U + E -> 52UE)
                    codes[i] = ''.join(t[2] for t in toks)
        for r in rows:
            r.pop('_yc', None)
        sections.append({
            'page': page_no, 'block': bi, 'cols': [round(c, 1) for c in cols],
            'codes': codes, 'header_labels': [l for l, _ in header_labels],
            'header_label_x': [[l, round(x, 1)] for l, x in header_labels],
            'rows': rows,
        })
    return sections


def parse_pdf(fn):
    title, pages = bbox_pages(fn)
    out = []
    for pi, page in enumerate(pages):
        secs = parse_page(page, pi + 1)
        out.extend(secs)
    return {'file': os.path.basename(fn), 'title': title, 'sections': out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdfs')
    ap.add_argument('out')
    args = ap.parse_args()
    docs = []
    warnings = []
    for fn in sorted(glob.glob(os.path.join(args.pdfs, '*.pdf'))):
        code = os.path.splitext(os.path.basename(fn))[0]
        try:
            doc = parse_pdf(fn)
            doc['code'] = code
            docs.append(doc)
            for s in doc['sections']:
                if not s['rows']:
                    warnings.append(f'{code} p{s["page"]} b{s["block"]}: no rows')
                if any(c is None for c in s['codes']):
                    warnings.append(f'{code} p{s["page"]} b{s["block"]}: blank code in {s["codes"]}')
                if len(set(s['cols'])) != len(s['cols']):
                    warnings.append(f'{code} p{s["page"]} b{s["block"]}: dup col')
        except Exception as e:
            warnings.append(f'{code}: ERROR {e}')
    json.dump({'docs': docs, 'warnings': warnings}, open(args.out, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f'{len(docs)} docs, {sum(len(d["sections"]) for d in docs)} sections')
    for w in warnings[:120]:
        print('WARN', w, file=sys.stderr)


if __name__ == '__main__':
    main()
