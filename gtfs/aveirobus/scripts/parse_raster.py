#!/usr/bin/env python3
"""Parse raster AveiroBus timetable PDFs from tesseract TSV + 150dpi colour previews."""
import re, json, sys, unicodedata
from pathlib import Path
import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent.parent
OCR = BASE / 'out' / 'ocr'
PREV = BASE / 'out' / 'preview'

HEADER_KEYS = ('DIAS', 'UTEIS', 'ÚTEIS', 'FIM-DE-SEMANA', 'FERIADOS', 'DOMINGOS',
               'SABADOS', 'SÁBADOS', 'AGOSTO', 'SEGUNDA', 'FEIRA')

TIME_RE = re.compile(r'^[0-9OolI]{1,2}[:;.,][0-9OolI]{2}$')
TIME_SEARCH_RE = re.compile(r'([0-9OolI]{1,2})[:;.,]([0-9OolI]{2})')
DASH_RE = re.compile(r'^[\-–—_=~.]+$')

def clean_time_token(t):
    """Return canonical HH:MM if token is a time (tolerating brackets/noise), else None."""
    t = t.strip().strip('[](){}|:;,. ')
    t = t.replace('O', '0').replace('o', '0')
    if not t:
        return None
    m = TIME_SEARCH_RE.fullmatch(t)
    if m:
        hh = m.group(1).replace('l', '1').replace('I', '1')
        mm = m.group(2).replace('l', '1').replace('I', '1')
        h = int(hh)
        # common OCR confusion: leading tens '1' read as '4' (47:27 -> 17:27)
        if 40 <= h <= 49:
            h -= 30
        return f'{h:02d}:{mm}'
    return None
ZONE_RE = re.compile(r'^(?:Z[12]|N|E|[12])$')

def norm_txt(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.upper()) if unicodedata.category(c) != 'Mn')

def load_tsv(path):
    rows = []
    with open(path, encoding='utf-8', errors='replace') as f:
        header = f.readline().rstrip('\n').split('\t')
        for line in f:
            parts = line.rstrip('\n').split('\t')
            if len(parts) != len(header):
                continue
            d = dict(zip(header, parts))
            # TSV columns: level page_num block_num par_num line_num word_num left top width height conf text
            # actually header names may be shifted? inspect first line
            rows.append(d)
    return rows

def read_tsv_words(path):
    words = []
    with open(path, encoding='utf-8', errors='replace') as f:
        head = f.readline().rstrip('\n').split('\t')
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) != len(head):
                continue
            if p[0] != '5':
                continue
            text = p[11].strip()
            if not text:
                continue
            words.append({
                'left': int(p[6]), 'top': int(p[7]),
                'width': int(p[8]), 'height': int(p[9]),
                'conf': float(p[10]), 'text': text,
                'xc': int(p[6]) + int(p[8]) / 2,
                'yc': int(p[7]) + int(p[9]) / 2,
            })
    return words

def detect_bars(preview_path, words, tsv_w):
    """Find coloured table header bars in preview image and label them from OCR words.
    Returns groups: [{y0,y1, bars:[{x0,x1,label, daytype}]}] in TSV coordinates."""
    im = np.array(Image.open(preview_path).convert('RGB'))
    h, w, _ = im.shape
    scale = tsv_w / w
    mx = im.max(axis=2).astype(int); mn = im.min(axis=2).astype(int)
    sat = (mx - mn) > 45
    # candidate rows with many saturated pixels
    row_count = sat.sum(axis=1)
    cand = np.where((row_count > 60) & (np.arange(h) > int(h*0.08)) & (np.arange(h) < int(h*0.78)))[0]
    # group contiguous y (allow gap 2)
    ygroups = []
    for y in cand:
        if ygroups and y - ygroups[-1][-1] <= 2:
            ygroups[-1].append(int(y))
        else:
            ygroups.append([int(y)])
    raw_bars = []
    for g in ygroups:
        if not (8 <= len(g) <= 36):
            continue
        band = sat[g[0]:g[-1]+1]
        col = band.any(axis=0)
        xs = np.where(col)[0]
        if len(xs) == 0:
            continue
        splits = np.where(np.diff(xs) > 1)[0]
        starts = np.r_[xs[0], xs[splits+1]]; ends = np.r_[xs[splits], xs[-1]]
        for a, b in zip(starts, ends):
            if b - a < 70:
                continue
            # label from words inside bar bbox
            x0, x1 = a * scale, (b + 1) * scale
            y0, y1 = g[0] * scale, (g[-1] + 1) * scale
            ws = [wd for wd in words if x0 - 5 <= wd['xc'] <= x1 + 5 and y0 - 6 <= wd['yc'] <= y1 + 6]
            label = ' '.join(wd['text'] for wd in sorted(ws, key=lambda z: z['left']))
            # A table header bar has time-like OCR words in cells directly below it.
            below = [wd for wd in words
                     if x0 - 20 <= wd['xc'] <= x1 + 20
                     and y1 - 2 <= wd['yc'] <= y1 + 110
                     and clean_time_token(wd['text'])]
            if not below:
                continue
            raw_bars.append({'y0': g[0], 'y1': g[-1], 'x0': int(a), 'x1': int(b),
                             'label': label, 'is_header': bool(below)})
    # sort again and group
    raw_bars.sort(key=lambda b: (b['y0'], b['x0']))
    blocks = []
    for bar in raw_bars:
        placed = False
        for blk in blocks:
            if abs(bar['y0'] - blk['y0']) <= 6 and abs(bar['y1'] - blk['y1']) <= 6:
                blk['bars'].append(bar)
                placed = True
                break
        if not placed:
            blocks.append({'y0': bar['y0'], 'y1': bar['y1'], 'bars': [bar]})
    # scale bar x coords to TSV space
    for blk in blocks:
        for b in blk['bars']:
            b['tx0'] = b['x0'] * scale; b['tx1'] = b['x1'] * scale
        blk['ty0'] = blk['y0'] * scale; blk['ty1'] = blk['y1'] * scale
    return blocks, scale

def classify_daytype(label):
    n = norm_txt(label)
    n = re.sub(r'\s+', ' ', n).strip()
    if 'EXCETO AGOSTO' in n:
        return 'weekday_except_august'
    if 'FIM-DE-SEMANA' in n:
        return 'weekend_holiday'
    if 'SABADO' in n:
        return 'saturday'
    if 'DOMINGOS' in n and 'UFERIADO' not in n:
        return 'sunday_holiday'
    if 'DOMINGOS' in n and ('2.' in n or '2A' in n or 'FEIRA' in n):
        return 'sunday_or_monday_holiday'
    if 'DIAS UTEIS' in n or 'UTEIS' in n:
        return 'weekday'
    return 'unknown:' + label

def infer_block_daytypes(bars):
    """Fallback for header text missed by tesseract on raster pages: all raster
    pages with a second header bar use it for weekend/holiday service."""
    labels = [classify_daytype(b['label']) if b.get('label') else None for b in bars]
    for i, lab in enumerate(labels):
        if lab and not lab.startswith('unknown'):
            continue
        # infer from position when sibling weekday bar is labelled
        if any((l or '').startswith('weekday') for l in labels):
            labels[i] = 'weekend_holiday' if i > 0 else 'weekday'
        else:
            labels[i] = 'weekday' if i == 0 else 'weekend_holiday'
    return labels

def parse_page(n):
    tsv = OCR / f'm{n}_300.tsv'
    prev = PREV / f'm{n}.png'
    words = read_tsv_words(tsv)
    # tsv image width: get from PNG size if exists else 3508
    png = OCR / f'm{n}_300.png'
    with Image.open(png) as im:
        tsv_w, tsv_h = im.size
    blocks, scale = detect_bars(prev, words, tsv_w)
    # group words into text lines by y center
    words_sorted = sorted(words, key=lambda w: (w['yc'], w['left']))
    lines = []
    for w in words_sorted:
        if lines and abs(w['yc'] - lines[-1]['yc']) <= 12:
            ln = lines[-1]
            ln['words'].append(w)
            ln['yc'] = sum(x['yc'] for x in ln['words']) / len(ln['words'])
        else:
            lines.append({'yc': w['yc'], 'words': [w]})
    for ln in lines:
        ln['words'].sort(key=lambda w: w['left'])
    out_blocks = []
    for bi, blk in enumerate(blocks):
        y_start = blk['ty1'] + 2
        y_end = blocks[bi+1]['ty0'] - 4 if bi + 1 < len(blocks) else tsv_h * 0.78
        # collect time tokens in y range to find columns per bar
        row_lines = [ln for ln in lines if y_start + 15 <= ln['yc'] <= y_end]
        all_tokens = []
        for ln in row_lines:
            for w in ln['words']:
                t = w['text'].strip()
                ct = clean_time_token(t)
                if ct or DASH_RE.match(t.strip()):
                    all_tokens.append((w, t))
        bar_infos = []
        inferred_dts = infer_block_daytypes(blk['bars'])
        for bar, inferred_dt in zip(blk['bars'], inferred_dts):
            dt = classify_daytype(bar['label'])
            if dt.startswith('unknown') or not bar.get('label'):
                dt = inferred_dt
            # time tokens inside bar x-range
            tt = [(w, clean_time_token(t)) for w, t in all_tokens if bar['tx0'] - 20 <= w['xc'] <= bar['tx1'] + 20 and clean_time_token(t)]
            if not tt:
                bar_infos.append({'bar': bar, 'daytype': dt, 'cols': []})
                continue
            tt.sort(key=lambda z: z[0]['xc'])
            clusters = []
            for w, t in tt:
                if clusters and abs(w['xc'] - clusters[-1][-1]) <= 35:
                    clusters[-1].append(w['xc'])
                else:
                    clusters.append([w['xc']])
            centers = [sum(c)/len(c) for c in clusters]
            # merge clusters closer than 55? shouldn't happen
            bar_infos.append({'bar': bar, 'daytype': dt, 'cols': centers})
        # assign tokens to columns
        col_centers = []
        for info in bar_infos:
            for c in info['cols']:
                col_centers.append(c)
        col_centers.sort()
        if not col_centers:
            continue
        rows = []
        for ln in row_lines:
            cells = [None] * len(col_centers)
            confs = [None] * len(col_centers)
            stop_words = []
            first_col_x = min(col_centers) - 45
            zone_words = []
            other_right = []
            for w in ln['words']:
                t = w['text'].strip()
                # find nearest col within 34px
                if w['xc'] >= first_col_x:
                    idx = min(range(len(col_centers)), key=lambda i: abs(col_centers[i]-w['xc']))
                    if abs(col_centers[idx] - w['xc']) <= 34:
                        ct = clean_time_token(t)
                        if ct:
                            cells[idx] = ct
                            confs[idx] = w['conf']
                        elif DASH_RE.match(t.strip()):
                            cells[idx] = None
                        else:
                            if re.search(r'[A-Za-zÀ-ÿ]', t):
                                other_right.append(t)
                    # anything right of the first column is table content, never stop name
                    continue
                # left side -> stop name
                if ZONE_RE.match(t) and w['xc'] < first_col_x - 120:
                    zone_words.append(t)
                else:
                    stop_words.append(t)
            stop_toks = [x for x in stop_words if x.strip('|[](){}')]
            stop = ' '.join(stop_toks).strip()
            stop = re.sub(r'\s+', ' ', stop)
            stop = re.sub(r'\s*\|\s*$', '', stop)
            # tesseract often glues the trailing direction letter to the previous word
            stop = re.sub(r'([a-zà-ÿ\)])([AB])$', r'\1 \2', stop)
            if stop and any(c is not None for c in cells):
                rows.append({'stop': stop, 'cells': cells, 'confs': confs, 'yc': ln['yc']})
        # sanity: keep rows that have at least one time (non-None); rows with only dashes still stop maybe
        # label bar groups per column
        col_group = []
        for info in bar_infos:
            col_group.extend([info['daytype']] * len(info['cols']))
        # build trips per column
        trips = []
        for j in range(len(col_centers)):
            seq = [(r['stop'], r['cells'][j], r['confs'][j]) for r in rows if r['cells'][j] is not None]
            if len(seq) >= 2:
                trips.append({'col': j, 'daytype': col_group[j],
                              'stops': [s for s, _, _ in seq], 'times': [t for _, t, _ in seq],
                              'confs': [c for _, _, c in seq]})
        out_blocks.append({
            'line_page': n,
            'header_y': blk['y0'],
            'bars': [{'label': b['label'], 'daytype': bi_dt,
                      'x0': b['tx0'], 'x1': b['tx1']} for b, bi_dt in zip(blk['bars'], inferred_dts)],
            'n_rows': len(rows),
            'rows': rows,
            'col_centers': col_centers,
            'col_group': col_group,
            'trips': trips,
        })
    return {'page': n, 'blocks': out_blocks,
            'bars_debug': [[b['label'] for b in blk['bars']] for blk in blocks]}

if __name__ == '__main__':
    pages = [int(x) for x in sys.argv[1:]] if len(sys.argv) > 1 else [6,7,8,9,10,11,12,13,14,16]
    res = {}
    for n in pages:
        if not (OCR / f'm{n}_300.tsv').exists() or (OCR / f'm{n}_300.tsv').stat().st_size < 1000:
            print('missing', n); continue
        r = parse_page(n)
        res[str(n)] = r
        print('page', n, 'blocks', len(r['blocks']), 'bars', r['bars_debug'])
        for b in r['blocks']:
            print('  block y', b['header_y'], 'bars', [(x['daytype'], round(x['x0']), round(x['x1'])) for x in b['bars']],
                  'rows', b['n_rows'], 'cols', len(b['col_centers']), 'trips', len(b['trips']))
    (BASE / 'out' / 'raster_raw.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
