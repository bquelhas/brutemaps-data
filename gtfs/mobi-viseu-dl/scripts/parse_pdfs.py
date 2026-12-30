#!/usr/bin/env python3
"""Parse MobiViseuDãoLafões (VDL) timetable PDFs into JSON.

Input: directory of PDFs downloaded from the official CMS index
(`https://vdl.elevensystems.pt/api/cms/Schedules/Career`, 167 files).

Output: parsed_schedules.json with one entry per PDF:
  {file, short, long, sections: [{direction, codes, rows: [[name, [cell,...]]]}]}

Uses `pdftotext -bbox-layout` (Poppler) word coordinates so blank cells and
side-by-side IDA/VOLTA tables are handled reliably.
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
CODE_RE = re.compile(r'^[A-Z]+-[A-Z0-9]+$')
ARROWS = {'⬇', '⬆', '➜', '▼', '▲', '↓', '↑', '➔', '⟶', '➝'}


def bbox_pages(pdf):
    xml = subprocess.check_output(['pdftotext', '-bbox-layout', pdf, '-'], stderr=subprocess.DEVNULL)
    root = ET.fromstring(xml)
    pages = []
    title = None
    for el in root.iter():
        if el.tag.endswith('title') and el.text:
            title = el.text.strip()
            break
    for page in root.findall('.//x:page', NS):
        words = []
        for w in page.findall('.//x:word', NS):
            t = w.text or ''
            if not t.strip():
                continue
            x0, x1 = float(w.get('xMin')), float(w.get('xMax'))
            y0, y1 = float(w.get('yMin')), float(w.get('yMax'))
            words.append({
                'x0': x0, 'x1': x1, 'y0': y0, 'y1': y1,
                'xc': (x0 + x1) / 2.0, 'yc': (y0 + y1) / 2.0, 't': t.strip()
            })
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
    out = []
    for g in sorted(groups, key=lambda g: g['yc']):
        out.append((g['yc'], sorted(g['words'], key=lambda w: w['x0'])))
    return out


def line_text(ws):
    return ' '.join(w['t'] for w in ws)


def find_headers(lines):
    """Find IDA/VOLTA header tokens on a page. Returns list of dicts with x0 and line index."""
    headers = []
    for li, (yc, ws) in enumerate(lines):
        # header token must be near the left of its table and uppercase IDA/VOLTA
        for w in ws:
            t = w['t'].upper()
            if t in ('IDA', 'VOLTA'):
                headers.append({'line': li, 'yc': yc, 'x0': w['x0'], 'label': t,
                                'token_x1': w['x1']})
    return headers


def parse_page(page):
    width, height, words = page
    lines = group_lines(words)
    headers = find_headers(lines)
    if not headers:
        return []
    # human-readable title is handled by caller
    sections = []
    # Group headers by line; set horizontal spans using same-line headers
    for hi, h in enumerate(headers):
        li = h['line']
        same_line = [x for x in headers if x['line'] == li]
        same_line.sort(key=lambda x: x['x0'])
        idx = same_line.index(h)
        x_start = max(0.0, h['x0'] - 12.0)
        if idx + 1 < len(same_line):
            x_end = same_line[idx + 1]['x0'] - 6.0
        else:
            x_end = width + 1.0
        # vertical extent: next header line (any header below), or footer area
        below = [x['yc'] for x in headers if x['yc'] > h['yc'] + 1.0]
        y_end = min(below) if below else height
        # footer starts ~ height-40; ensure table stops before footer/legend
        header_yc, header_words = lines[li]
        hwords = [w for w in header_words if x_start <= w['xc'] < x_end]
        # service codes are tokens after the IDA/VOLTA label
        codes_tokens = []
        for w in hwords:
            if w['x0'] <= h['token_x1'] + 1.0:
                continue
            if CODE_RE.match(w['t']):
                codes_tokens.append(w)
        if not codes_tokens:
            continue
        cols = [(w['xc'] + w['x1'] - w['x0'] * 0) for w in codes_tokens]
        # use true token centre (x0+x1)/2
        cols = [(w['x0'] + w['x1']) / 2.0 for w in codes_tokens]
        codes = [w['t'] for w in codes_tokens]
        if any(b <= a for a, b in zip(cols, cols[1:])):
            # codes listed out of order? sort by x
            pairs = sorted(zip(cols, codes))
            cols = [p[0] for p in pairs]; codes = [p[1] for p in pairs]
        if len(cols) > 1:
            spacing = min(b - a for a, b in zip(cols, cols[1:]))
        else:
            spacing = 100.0
        tol = max(6.0, min(14.0, spacing * 0.45))
        first_col = cols[0]
        rows = []
        prev_row = None
        for lj in range(li + 1, len(lines)):
            yc, ws = lines[lj]
            if yc >= y_end - 1.0:
                break
            # keep only words in this table's horizontal span
            tw = [w for w in ws if x_start <= w['xc'] < x_end]
            if not tw:
                continue
            raw_line = line_text(tw)
            low = raw_line.lower()
            if ('|' in [w['t'] for w in tw] or low.startswith('continua na página')
                    or low.startswith('este horário') or 'página ' in low and 'de ' in low
                    or low.startswith('edição de')):
                continue
            # candidate cell tokens: times or dashes close to a column centre
            cell_assign = {}
            name_ws = []
            for w in tw:
                assigned = False
                if TIME_RE.match(w['t']) or w['t'] in DASH:
                    best = None
                    bestd = 1e9
                    for ci, c in enumerate(cols):
                        d = abs(w['xc'] - c)
                        if d < bestd:
                            bestd, best = d, ci
                    if bestd <= tol:
                        if best in cell_assign:
                            # duplicate cell token on same row -> probably not a cell?
                            pass
                        cell_assign[best] = w['t']
                        assigned = True
                if not assigned:
                    if w['t'] in ARROWS:
                        continue
                    name_ws.append(w)
            if not cell_assign:
                # possible wrapped stop name line or note/legend
                txt = line_text(tw)
                if (prev_row is not None and 0 < yc - prev_row['yc'] <= 12.0
                        and all(w['x0'] < first_col - 5 for w in name_ws)
                        and '|' not in txt and not txt.lower().startswith('este horário')
                        and 'página' not in txt.lower()):
                    prev_row['name'] += ' ' + ' '.join(w['t'] for w in name_ws)
                continue
            name = ' '.join(w['t'] for w in name_ws).strip()
            if not name:
                # header continuation / legend line with a dash? skip
                continue
            cells = [cell_assign.get(ci) for ci in range(len(cols))]
            row = {'yc': yc, 'name': name, 'cells': cells}
            rows.append(row)
            prev_row = row
        if rows:
            sections.append({
                'direction': 0 if h['label'] == 'IDA' else 1,
                'label': h['label'],
                'codes': codes,
                'rows': [{k: r[k] for k in ('name', 'cells')} for r in rows],
                'page_headers': [header_yc],
            })
    return sections


def parse_pdf(fn):
    title, pages = bbox_pages(fn)
    all_sections = []
    # Merge continuation sections across pages: key (direction, tuple(codes))
    merged = {}
    order = []
    for page in pages:
        secs = parse_page(page)
        for s in secs:
            key = (s['direction'], tuple(s['codes']))
            if key in merged:
                merged[key]['rows'].extend(s['rows'])
            else:
                merged[key] = s
                order.append(key)
    all_sections = [merged[k] for k in order]
    # Determine long name from PDF metadata title "Horário linha 500 — Calde - Viseu"
    long_name = None
    if title:
        mm = re.search(r'—\s*(.+)$', title)
        if mm:
            long_name = mm.group(1).strip()
    return {'file': os.path.basename(fn), 'title': title, 'long': long_name,
            'sections': [
                {'direction': s['direction'], 'label': s['label'],
                 'codes': s['codes'], 'rows': s['rows']} for s in all_sections
            ]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdfs')
    ap.add_argument('out')
    args = ap.parse_args()
    docs = []
    warnings = []
    files = sorted(glob.glob(os.path.join(args.pdfs, '*.pdf')))
    for i, fn in enumerate(files):
        short = os.path.splitext(os.path.basename(fn))[0]
        try:
            doc = parse_pdf(fn)
            doc['short'] = short
            docs.append(doc)
            if not doc['sections']:
                warnings.append(f'{short}: no sections parsed')
        except Exception as e:
            warnings.append(f'{short}: ERROR {e}')
        if (i + 1) % 20 == 0:
            print(f'{i+1}/{len(files)}', file=sys.stderr, flush=True)
    json.dump({'docs': docs, 'warnings': warnings}, open(args.out, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    nsec = sum(len(d['sections']) for d in docs)
    ncols = sum(len(s['codes']) for d in docs for s in d['sections'])
    print(f'{len(docs)} docs, {nsec} sections, {ncols} trip columns, {len(warnings)} warnings')
    for w in warnings[:80]:
        print('WARN', w, file=sys.stderr)


if __name__ == '__main__':
    main()
