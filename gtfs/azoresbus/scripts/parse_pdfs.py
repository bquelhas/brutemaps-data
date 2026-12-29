#!/usr/bin/env python3
"""Parse AzoresBus timetable PDFs (converted with pdftotext -bbox-layout) into JSON.

Output: data/timetables.json with routes, sections, services, stop rows and times.
"""
import glob, json, os, re, sys
from lxml import etree

NS = {'x': 'http://www.w3.org/1999/xhtml'}
TIME_RE = re.compile(r'^\d{1,2}:\d{2}$')
CODE_RE = re.compile(r'^(?:A|E|FE|JS)$')
CODE2_RE = re.compile(r'^(?:U|S|DF|SDF|[0-9]{1,4})$')
LABEL_WORDS = {
    'IDA', 'VOLTA', 'OUTBOUND', 'INBOUND', '|',
    'DIAS', 'ÚTEIS', 'BUSINESS', 'DAYS',
    'FINS', 'DE', 'SEMANA', 'E', 'FERIADOS', 'NON-BUSINESS', 'NON',
    'SÁBADOS', 'SATURDAYS', 'DOMINGOS', 'SUNDAYS', 'SEGUNDAS', 'TERÇAS',
    'QUARTAS', 'QUINTAS', 'SEXTAS',
}
TRIGGERS = LABEL_WORDS - {'E', 'DE', '|'}


def read_pages(fn):
    t = etree.parse(fn)
    pages = []
    for p in t.findall('.//x:page', NS):
        words = []
        for w in p.findall('.//x:word', NS):
            words.append((float(w.get('yMin')), float(w.get('xMin')), float(w.get('xMax')), w.text or ''))
        words.sort()
        lines = []
        for y, x0, x1, txt in words:
            if lines and abs(y - lines[-1][0]) < 2.0:
                lines[-1][1].append((x0, x1, txt))
            else:
                lines.append([y, [(x0, x1, txt)]])
        pages.append([(y, sorted(ws)) for y, ws in lines])
    return pages


def line_text(ws):
    return ' '.join(t for _, _, t in ws)


def is_legend(toks):
    texts = [t for _, _, t in toks]
    return (len(texts) >= 2 and texts[1] == '|' and
            re.match(r'^[A-Z0-9]+-[A-Z0-9]+$', texts[0]) is not None)


def parse_header_line(toks):
    """Return (labels, codes) if line looks like a header line, else None.
    labels = label words at left, codes = list of (x0,x1,tok)."""
    if not toks:
        return None
    if is_legend(toks):
        return None
    if any(TIME_RE.match(t) or t == '-' for _, _, t in toks):
        return None
    texts = [t for _, _, t in toks]
    labels = []
    idx = 0
    if texts[0] in TRIGGERS:
        while idx < len(texts) and texts[idx] in LABEL_WORDS:
            if texts[idx] == 'E':
                nxt = texts[idx + 1] if idx + 1 < len(texts) else None
                if nxt not in ('FERIADOS', 'DOMINGOS', 'SÁBADOS', 'SATURDAYS', 'SUNDAYS'):
                    break
            labels.append(texts[idx])
            idx += 1
    else:
        # line with only codes
        pass
    rest = toks[idx:]
    if not rest:
        return None
    if not all(CODE_RE.match(t) or CODE2_RE.match(t) for _, _, t in rest):
        return None
    # a line of plain words that happen to be codes? e.g. name only not possible
    return labels, rest


def parse_section(lines, start, hdr_lines, title, pi, warn):
    labels = []
    code_rows = []
    for y, ws in hdr_lines:
        res = parse_header_line(ws)
        if res is None:
            warn(f'bad header line {title} p{pi}: {line_text(ws)}')
            continue
        lab, codes = res
        labels.extend(lab)
        code_rows.append(codes)
    # cluster code tokens into columns by x center (tolerance 6)
    cols = []
    for ri, row in enumerate(code_rows):
        for x0, x1, t in row:
            xc = (x0 + x1) / 2
            for c in cols:
                if abs(c['xc'] - xc) < 6:
                    if ri in c['codes']:
                        warn(f'dup code row {title} p{pi} {t}')
                    c['codes'][ri] = t
                    break
            else:
                cols.append({'xc': xc, 'codes': {ri: t}})
    cols.sort(key=lambda c: c['xc'])
    nrows = len(code_rows)
    services = []
    for c in cols:
        if nrows == 2:
            c1, c2 = c['codes'].get(0), c['codes'].get(1)
            services.append(f'{c1}-{c2}' if c1 and c2 else None)
        elif nrows == 1:
            services.append(c['codes'].get(0))
        else:
            services.append(None)
    if nrows != 2:
        warn(f'{title} p{pi}: nrows={nrows} labels={labels} services={services}')
    if any(s is None for s in services):
        warn(f'{title} p{pi}: missing service code in cols {services}')
    spacing = (cols[-1]['xc'] - cols[0]['xc']) / (len(cols) - 1) if len(cols) > 1 else 30
    tol = max(8, spacing * 0.42)
    # parse rows until next header/legend
    raw = []
    j = start
    n = len(lines)
    while j < n:
        y, ws = lines[j]
        if y < 20:
            j += 1
            continue
        toks = list(ws)
        texts = [t for _, _, t in toks]
        if parse_header_line(toks) is not None:
            break
        if is_legend(toks):
            break
        # row? has any time/- token
        if any(TIME_RE.match(t) or t == '-' for t in texts):
            cells = [None] * len(cols)
            name_words = []
            cp = None
            for x0, x1, t in toks:
                xc = (x0 + x1) / 2
                best = min(range(len(cols)), key=lambda k: abs(cols[k]['xc'] - xc))
                if TIME_RE.match(t) or t == '-':
                    if abs(cols[best]['xc'] - xc) > tol:
                        warn(f'off-col {title} p{pi} y{y:.1f} {t}@{x0:.0f} xc={xc:.1f} cols={[round(c["xc"],1) for c in cols]} tol={tol:.1f}')
                    if cells[best] is not None:
                        warn(f'dup cell {title} p{pi} {t} col{best}')
                    cells[best] = t
                elif t in ('C', 'P') and xc < cols[0]['xc'] and cols[0]['xc'] - xc < spacing * 1.2:
                    cp = t
                else:
                    name_words.append(t)
            name = ' '.join(name_words).strip()
            raw.append({'type': 'cp' if cp else 'stop', 'cp': cp, 'name': name, 'cells': cells})
        else:
            raw.append({'type': 'nameonly', 'name': line_text(ws)})
        j += 1
    # Convert raw rows to stops; handle C / name / P patterns
    stops = []
    k = 0
    while k < len(raw):
        r = raw[k]
        if r['type'] == 'stop':
            if not r['name']:
                warn(f'row without name {title} p{pi} {r}')
            stops.append({'name': r['name'], 'cells': r['cells'], 'arr': None, 'dep': None})
            k += 1
        elif r['type'] == 'nameonly':
            warn(f'stray nameonly {title} p{pi}: {r["name"]}')
            k += 1
        elif r['type'] == 'cp':
            cluster = []
            while k < len(raw) and raw[k]['type'] in ('cp', 'nameonly'):
                cluster.append(raw[k]); k += 1
            name = None; arr_cells = None; dep_cells = None
            for item in cluster:
                if item['type'] == 'nameonly':
                    if name is not None:
                        warn(f'overwrite nameonly {title} p{pi}: {name} -> {item["name"]}')
                    name = item['name']
                elif item['cp'] == 'C':
                    if name is not None and arr_cells is not None and dep_cells is None:
                        stops.append({'name': name, 'cells': arr_cells, 'arr': arr_cells, 'dep': None})
                        name = None; arr_cells = None
                    arr_cells = item['cells']
                else:
                    dep_cells = item['cells']
                    if name is not None:
                        stops.append({'name': name, 'cells': dep_cells, 'arr': arr_cells, 'dep': dep_cells})
                        name = None; arr_cells = None; dep_cells = None
            if name is not None:
                stops.append({'name': name, 'cells': dep_cells or arr_cells, 'arr': arr_cells, 'dep': dep_cells})
            elif arr_cells is not None:
                warn(f'unconsumed cp cluster {title} p{pi}: {cluster}')
    return {
        'page': pi + 1,
        'title': title,
        'labels': labels,
        'direction_label': ' '.join(labels),
        'services': services,
        'ncols': len(cols),
        'col_x': [round(c['xc'], 1) for c in cols],
        'stops': stops,
    }, j


def parse_doc(fn, warnings=None):
    warnings = warnings if warnings is not None else []
    warn = warnings.append
    pages = read_pages(fn)
    title = None
    sections = []
    for pi, page in enumerate(pages):
        lines = [(y, ws) for y, ws in page if ws]
        if lines and lines[0][0] < 20:
            t = line_text(lines[0][1]).strip()
            if title is None:
                title = t
            lines = lines[1:]
        i, n = 0, len(lines)
        while i < n:
            toks = lines[i][1]
            if is_legend(toks):
                i += 1
                continue
            if parse_header_line(toks) is not None:
                hdr_lines = []
                while i < n and parse_header_line(lines[i][1]) is not None:
                    hdr_lines.append(lines[i]); i += 1
                sec, i = parse_section(lines, i, hdr_lines, title, pi, warn)
                sections.append(sec)
            elif any(TIME_RE.match(t) or t == '-' for _, _, t in toks):
                warn(f'row outside section {title} p{pi} y{lines[i][0]:.1f} {line_text(toks)[:80]}')
                i += 1
            else:
                i += 1
    return {'file': os.path.basename(fn), 'title': title, 'sections': sections}


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else 'bbox'
    out = sys.argv[2] if len(sys.argv) > 2 else 'data/timetables.json'
    warnings = []
    docs = []
    for fn in sorted(glob.glob(os.path.join(src, '*.html'))):
        docs.append(parse_doc(fn, warnings))
    json.dump({'docs': docs, 'warnings': warnings}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(docs)} docs, {sum(len(d["sections"]) for d in docs)} sections, {len(warnings)} warnings')
    for w in warnings[:100]:
        print('WARN', w, file=sys.stderr)


if __name__ == '__main__':
    main()
