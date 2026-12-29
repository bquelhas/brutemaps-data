#!/usr/bin/env python3
"""Parse municipal PDF timetable tables from pdftotext -bbox-layout into structured blocks."""
import json, os, re, subprocess, sys, xml.etree.ElementTree as ET
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NS = {'x': 'http://www.w3.org/1999/xhtml'}
TIME_RE = re.compile(r'^\d{1,2}:\d{2}$')
MARK_RE = re.compile(r'^[a-zA-Z]\)$')
X_RE = re.compile(r'^[Xx]$')

def extract_words(pdf):
    out = subprocess.run(['pdftotext', '-bbox-layout', pdf, '-'], capture_output=True, text=True, check=True).stdout
    root = ET.fromstring(out)
    pages = root.findall('.//x:page', NS)
    words = []
    for pi, page in enumerate(pages):
        for w in page.findall('.//x:word', NS):
            t = (w.text or '').strip()
            if not t:
                continue
            words.append({
                'p': pi, 'x0': float(w.get('xMin')), 'x1': float(w.get('xMax')),
                'y0': float(w.get('yMin')), 'y1': float(w.get('yMax')), 't': t,
            })
    return words

def cluster_rows(words, tol=5.5):
    words = sorted(words, key=lambda w: (w['p'], w['y0'], w['x0']))
    rows = []
    for w in words:
        placed = False
        for r in reversed(rows[-30:]):
            if r['p'] == w['p'] and abs(r['y'] - w['y0']) <= tol:
                r['words'].append(w)
                placed = True
                break
        if not placed:
            rows.append({'p': w['p'], 'y': w['y0'], 'words': [w]})
    for r in rows:
        r['words'].sort(key=lambda w: w['x0'])
        r['text'] = ' '.join(w['t'] for w in r['words'])
    rows.sort(key=lambda r: (r['p'], r['y']))
    return rows

def is_cell(t):
    return bool(TIME_RE.match(t) or X_RE.match(t))

def normalize_time(t):
    if TIME_RE.match(t):
        h, m = t.split(':')
        return f'{int(h):02d}:{m}'
    return 'X'

def parse_blocks(pdf):
    words = extract_words(pdf)
    rows = cluster_rows(words)
    # Identify stop rows (contain time or X tokens, and a left label)
    stop_rows = []
    marker_only_rows = []
    for r in rows:
        cells = [w for w in r['words'] if is_cell(w['t'])]
        if cells:
            first_x = min(w['x0'] for w in cells)
            label_words = [w['t'] for w in r['words'] if w['x0'] < first_x - 1 and not is_cell(w['t'])]
            if not label_words:
                continue
            stop_rows.append({'row': r, 'label': ' '.join(label_words).strip(), 'cells': cells})
        else:
            marks = [w for w in r['words'] if MARK_RE.match(w['t'])]
            if marks and len(marks) == len(r['words']):
                marker_only_rows.append(r)
    if not stop_rows:
        return []
    # Split blocks when a marker-only row lies strictly between consecutive stop rows (same page)
    blocks = []
    cur = []
    prev_r = None
    for sr in stop_rows:
        r = sr['row']
        split = False
        if cur and (r['p'] != prev_r['p']):
            split = True
        elif cur:
            between = [mr for mr in marker_only_rows if mr['p'] == r['p'] and prev_r['y'] + 1 < mr['y'] < r['y'] - 1]
            if between:
                split = True
        if split:
            blocks.append(cur); cur = []
        cur.append(sr); prev_r = r
    if cur:
        blocks.append(cur)

    out_blocks = []
    for bi, block in enumerate(blocks):
        all_cells = [c for sr in block for c in sr['cells']]
        xs = sorted(c['x0'] for c in all_cells)
        clusters = []
        for x in xs:
            if clusters and abs(x - clusters[-1][-1]) <= 10:
                clusters[-1].append(x)
            else:
                clusters.append([x])
        col_bounds = [(min(cl), max(cl)) for cl in clusters]
        merged = []
        for lo, hi in col_bounds:
            if merged and lo - merged[-1][1] < 22:
                merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
            else:
                merged.append((lo, hi))
        col_bounds = merged
        def col_index(c):
            best = None; bd = 1e9
            for ci, (lo, hi) in enumerate(col_bounds):
                d = 0 if lo - 2 <= c['x0'] <= hi + 12 else min(abs(c['x0']-lo), abs(c['x0']-hi))
                if d < bd:
                    bd = d; best = ci
            return best
        first_row = block[0]['row']
        first_y = first_row['y']; first_p = first_row['p']
        if bi == 0:
            ymin = -1e9
        else:
            ymin = blocks[bi-1][-1]['row']['y']
        markers_by_col = [[] for _ in col_bounds]
        for r in marker_only_rows:
            if r['p'] != first_p or not (ymin < r['y'] < first_y - 1):
                continue
            for w in r['words']:
                if not MARK_RE.match(w['t']):
                    continue
                cx = (w['x0'] + w['x1']) / 2
                best = None; bd = 1e9
                for ci, (lo, hi) in enumerate(col_bounds):
                    center = lo + 15
                    d = abs(cx - center)
                    if lo - 12 <= cx <= hi + 14 and d < bd:
                        bd = d; best = ci
                if best is None:
                    best = min(range(len(col_bounds)), key=lambda ci: abs(cx - (col_bounds[ci][0]+15)))
                markers_by_col[best].append(w['t'].lower())
        parsed_rows = []
        for sr in block:
            cells = [None] * len(col_bounds)
            for c in sr['cells']:
                ci = col_index(c)
                val = normalize_time(c['t'])
                if cells[ci] is None:
                    cells[ci] = val
                else:
                    cells[ci] += '/' + val
            parsed_rows.append({'stop': sr['label'], 'cells': cells})
        out_blocks.append({
            'page': first_p,
            'y_start': first_y,
            'columns': len(col_bounds),
            'markers': markers_by_col,
            'rows': parsed_rows,
        })
    return out_blocks

def all_municipal_pdfs():
    rows = [r for r in json.load(open(os.path.join(ROOT, 'raw', 'classification.json'))) if r['status'] == 'pendente']
    return [os.path.join(ROOT, r['file']) for r in rows]

def main():
    out = {}
    for pdf in all_municipal_pdfs():
        blocks = parse_blocks(pdf)
        out[os.path.basename(pdf)] = blocks
    json.dump(out, open(os.path.join(ROOT, 'raw', 'parsed_municipal.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('parsed', len(out), 'pdfs')
    for fn, blocks in out.items():
        print(f'{fn}: blocks={len(blocks)} cols={[b["columns"] for b in blocks]} rows={[len(b["rows"]) for b in blocks]} markers={[b["markers"] for b in blocks]}')

if __name__ == '__main__':
    main()
