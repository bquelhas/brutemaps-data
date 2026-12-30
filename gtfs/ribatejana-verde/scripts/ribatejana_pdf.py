#!/usr/bin/env python3
"""Parse Ribatejana official timetable PDFs (Dec 2026) into trips.

Uses pdftotext -bbox; groups words into rows, identifies day headings and
aligned departure columns, reads bottom service-code rows, and returns one
trip per timetable column.  Times are never invented; stops without a printed
time in a column are omitted from that trip.
"""
import html, os, re, subprocess, unicodedata
from collections import defaultdict

TIME_RE = re.compile(r'^\d{1,2}[:.]\d{2}$')
ARROW = {'>', '➜', '→'}
CODE_RE = re.compile(r'^[A-Z]{1,4}\d?$')

# PDF filename -> [(route number, title)] ; route markers in the PDF can change the route
ROUTES = {
    '901.pdf': [('901', 'Coruche – Lisboa'), ('921', 'Coruche – Lisboa (Rápida AE)')],
    '902.pdf': [('902', 'Santarém – Vila Franca de Xira')],
    '903.pdf': [('903', 'Granho – Vila Franca de Xira')],
    '904.pdf': [('904', 'Cabeção – Coruche')],
    '905.pdf': [('905', 'Santarém – Cortiçadas de Lavre')],
    '908.pdf': [('908', 'Glória do Ribatejo – Santarém (Escolas)')],
    '909.pdf': [('909', 'Benavente – Coruche (via Biscaínho)')],
    '910.pdf': [('910', 'Canha – Coruche (Escola Secundária)')],
    '911.pdf': [('911', 'Brejoeira – Coruche (via Carapuções e Brejoeira)')],
    '912.pdf': [('912', 'Benavente – Biscaínho (Cruzamento)')],
    '913-917.pdf': [('913', 'Ovelhas – Coruche')],
    '914.pdf': [('914', 'Coruche – Fajarda')],
    '915.pdf': [('915', 'Coruche – Retiro da Erra')],
    '918.pdf': [('918', 'Coruche – Coruche (circular)')],
    '919-922.pdf': [('922', 'Samora Correia – Vila Franca de Xira'), ('919', 'Murteira – Vila Franca de Xira')],
    '924.pdf': [('924', 'Várzea Fresca – Salvaterra de Magos (Magos Bus Linha Vermelha)')],
    '926.pdf': [('926', 'Coruche – Muge (Escolar)')],
    '932.pdf': [('932', 'Cancelas – Salvaterra de Magos (Magos Bus Azul Escuro)')],
    '933.pdf': [('933', 'Foros de Salvaterra – Salvaterra de Magos (Magos Bus Cor de Laranja)')],
    '934.pdf': [('934', 'Foros de Salvaterra – Salvaterra de Magos (Magos Bus Lilás)')],
    '935.pdf': [('935', 'Marinhais (Escola) – Marinhais (Rua da Cerâmica) (Magos Bus Azul Claro)')],
    '936.pdf': [('936', 'Marinhais (Centro) – Marinhais (Rua do Furo) (Magos Bus Verde)')],
    '937.pdf': [('937', 'Marinhais (Escola) – Marinhais (Quinta da Cantoneira) (Magos Bus Cinzenta)')],
    '942.pdf': [('942', 'Arados – Samora Correia – Arados')],
}


def norm_key(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    return ' '.join(s.split())


def _words(pdf):
    xml = subprocess.run(['pdftotext', '-bbox', pdf, '-'], capture_output=True, text=True, check=True).stdout
    pages = []
    for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)"[^>]*>(.*?)</page>', xml, re.S):
        W, H = float(pm.group(1)), float(pm.group(2))
        ws = []
        for m in re.finditer(r'<word xMin="([0-9.]+)" yMin="([0-9.]+)" xMax="([0-9.]+)" yMax="([0-9.]+)">(.*?)</word>', pm.group(3)):
            x1, y1, x2, y2 = map(float, m.groups()[:4])
            t = html.unescape(m.group(5)).strip()
            if not t:
                continue
            ws.append({'x1': x1, 'x2': x2, 'y1': y1, 'y2': y2,
                       'xc': (x1 + x2) / 2, 'yc': (y1 + y2) / 2, 't': t})
        pages.append({'W': W, 'H': H, 'words': ws})
    return pages


def _rowify(words, tol=3.0):
    ws = sorted(words, key=lambda w: (w['yc'], w['x1']))
    rows = []
    for w in ws:
        if rows and abs(w['yc'] - rows[-1]['yc']) <= tol:
            r = rows[-1]
            r['ws'].append(w)
            n = len(r['ws'])
            r['yc'] = (r['yc'] * (n - 1) + w['yc']) / n
        else:
            rows.append({'yc': w['yc'], 'ws': [w]})
    for r in rows:
        r['ws'].sort(key=lambda w: w['x1'])
        r['text'] = ' '.join(w['t'] for w in r['ws'])
    return rows


def _day_markers(row):
    """Find day headings in a row; returns list (kind, x_start)."""
    ws = row['ws']
    text = row['text']
    low = text.lower()
    out = []
    # simple normalise accents
    def deacc(s):
        return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn').lower()
    l = deacc(text)
    # locate substrings via token sequence (strip punctuation so commas don't break phrases)
    toks = [re.sub(r'[^a-z0-9]+', '', deacc(w['t'])) for w in ws]
    # build char map to word x
    pos = 0
    spans = []
    for w, t in zip(ws, toks):
        spans.append((pos, pos + len(t), w['x1']))
        pos += len(t) + 1
    full = ' '.join(toks)
    def find_phrase(phrase):
        # phrase is built from concatenated tokens with spaces in full? build compact string with spans
        comp = ''
        cmap = []
        for w, t in zip(ws, toks):
            for ch in t:
                cmap.append(w['x1'])
            comp += t
        start = comp.find(phrase)
        if start < 0:
            return None
        return cmap[start] if start < len(cmap) else ws[0]['x1']
    for phrase, kind in [
        ('segundaasextafeira', 'weekday'),
        ('segundaasexta', 'weekday'),
        ('sabadosdomingoseferiados', 'weekend_hol'),
        ('sabadodomingoseferiados', 'weekend_hol'),
        ('domingoseferiados', 'sun_hol'),
        ('sabados', 'sat'),
        ('sabado', 'sat'),
        ('domingo', 'sun'),
    ]:
        x = find_phrase(phrase)
        if x is not None:
            # avoid duplicates from overlapping phrases (e.g. sábado inside sábados)
            if not any(k == kind and abs(x0 - x) < 5 for k, x0 in out):
                out.append((kind, x))
    # deduplicate overlapping matches in the same heading: prefer the longest kind
    pruned = []
    for kind, x in sorted(out, key=lambda z: (z[1], -len(z[0]))):
        same = [i for i, (k2, x2) in enumerate(pruned) if abs(x2 - x) < 6]
        if same:
            i = same[0]
            k2, x2 = pruned[i]
            rank = {'weekend_hol': 4, 'weekday': 3, 'sun_hol': 2, 'sat': 1, 'sun': 1}
            if rank.get(kind, 0) > rank.get(k2, 0):
                pruned[i] = (kind, x)
        else:
            pruned.append((kind, x))
    if any(k == 'weekend_hol' for k, _ in pruned):
        pruned = [(k, x) for k, x in pruned if k in ('weekend_hol', 'weekday')]
    return pruned


def _is_heading_row(row):
    return bool(_day_markers(row))


def _parse_time(t):
    t = t.replace('.', ':')
    h, m = t.split(':')
    return int(h) * 60 + int(m)


def _code_clusters(row, col_xs):
    """Cluster short code tokens in a row and align to nearest timetable column."""
    # keep only plausible code tokens in upper-case (including digits), not words like A) notes
    toks = [w for w in row['ws'] if CODE_RE.match(w['t']) and not w['t'].endswith(')')]
    if not toks:
        return {}
    toks.sort(key=lambda w: w['xc'])
    clusters = []
    for w in toks:
        placed = False
        for c in clusters:
            if abs(w['xc'] - c['xc']) <= 12:
                c['ws'].append(w)
                c['xc'] = sum(z['xc'] for z in c['ws']) / len(c['ws'])
                placed = True
                break
        if not placed:
            clusters.append({'xc': w['xc'], 'ws': [w]})
    out = {}
    for c in clusters:
        text = ''.join(w['t'] for w in sorted(c['ws'], key=lambda z: z['x1']))
        # assign to nearest col if close enough
        j = min(range(len(col_xs)), key=lambda j: abs(col_xs[j] - c['xc']))
        if abs(col_xs[j] - c['xc']) <= 16:
            # if two clusters map same col, join in reading order
            out[j] = out.get(j, '') + text
    return out


def parse_pdf(path, filename):
    main_routes = ROUTES[filename]
    default_route = main_routes[0][0]
    pages = _words(path)
    trips = []
    stops_seen = {}
    warnings = []
    # global unprefixed notes (apply to columns without service code, e.g. 926/935/936/937/942)
    global_school = False
    global_no_ascension = False
    for page in pages:
        for r in _rowify(page['words']):
            low = r['text'].lower()
            if any(TIME_RE.match(w['t']) for w in r['ws']):
                continue
            if re.search(r'\b[a-z]\)\s*', low):
                continue
            if 'efetua-se no período escolar' in low or 'efetua se no periodo escolar' in low:
                global_school = True
            if 'não se efetua na 5ª feira da ascenção' in low or 'nao se efetua na 5a feira da ascencao' in low:
                global_no_ascension = True
    default_code = ('A' if global_school else '') + ('L' if global_no_ascension else '')
    for pi, page in enumerate(pages):
        rows = _rowify(page['words'])
        # split into blocks starting at day heading rows
        blocks = []
        cur = None
        for ri, row in enumerate(rows):
            markers = _day_markers(row)
            # a row that is *only* heading-like? In 901/903 title row has numbers > not heading.
            if markers and len(row['ws']) <= 12:
                # header row may be 918 with weekday+saturday; start new block
                cur = {'heading': row, 'markers': markers, 'rows': [], 'y0': row['yc']}
                blocks.append(cur)
            elif cur is not None:
                # stop block at notes/validity
                low = row['text'].lower()
                if low.startswith('notas') or low.startswith('em vigor') or 'efetua-se' in low and re.match(r'^[a-z]\)', low):
                    cur = None
                else:
                    cur['rows'].append(row)
        for b in blocks:
            # separate code rows and stop rows
            # first find rough min time x among rows
            time_rows = []
            for r in b['rows']:
                tw = [w for w in r['ws'] if TIME_RE.match(w['t'])]
                if tw:
                    time_rows.append((r, tw))
            if not time_rows:
                continue
            # column clustering over all time words in block
            all_times = [w for _, tw in time_rows for w in tw]
            all_times.sort(key=lambda w: w['xc'])
            col_xs = []
            for w in all_times:
                if col_xs and abs(w['xc'] - col_xs[-1]) <= 8:
                    col_xs[-1] = (col_xs[-1] + w['xc']) / 2
                else:
                    col_xs.append(w['xc'])
            # merge columns closer than 12 (same col due noisy x)
            merged = []
            for x in col_xs:
                if merged and x - merged[-1] < 12:
                    merged[-1] = (merged[-1] + x) / 2
                else:
                    merged.append(x)
            col_xs = merged
            if not col_xs:
                continue
            min_col = min(col_xs)
            # classify rows: code rows (no label at left / all code tokens), stop rows, ignore
            stop_rows = []
            code_row = None
            for r in b['rows']:
                low = r['text'].lower()
                if low.startswith('notas') or low.startswith('em vigor') or 'efetua-se' in low:
                    continue
                # ignore header/title leftovers and rows with arrows only
                tw = [w for w in r['ws'] if TIME_RE.match(w['t'])]
                # label words left of first column (min_col - 12), excluding arrows/times
                label_ws = [w for w in r['ws'] if w['xc'] < min_col - 10 and w['t'] not in ARROW and not TIME_RE.match(w['t'])]
                label = ' '.join(w['t'] for w in label_ws).strip()
                # code row: no label and all tokens are short codes (or split letters)
                if not label:
                    if r['ws'] and all(CODE_RE.match(w['t']) or w['t'] in ARROW for w in r['ws']):
                        codes = _code_clusters(r, col_xs)
                        if codes:
                            code_row = codes if code_row is None else {**code_row, **codes}
                    continue
                # skip lines that are notes fragments / validity / route title
                if re.match(r'^[a-z]\)', low) or low.startswith('em vigor') or low.startswith('este horário') or low.startswith('este horario'):
                    continue
                # assign times to columns
                cols = {}
                for w in tw:
                    j = min(range(len(col_xs)), key=lambda j: abs(col_xs[j] - w['xc']))
                    if abs(col_xs[j] - w['xc']) <= 12:
                        cols[j] = _parse_time(w['t'])
                # clean label weird leftovers
                label = ' '.join(label.split())
                if not label or label in ('>', '->'):
                    continue
                stop_rows.append((r['yc'], label, cols))
            # Some 901/903 pages have notes text to the right of the table in same rows (x > columns)
            # times only assigned if near columns, label_ws might include notes? label_ws only left; fine.
            if not stop_rows:
                continue
            # route markers in heading row (e.g. 921, 919) at x near columns
            route_by_col = {}
            for w in b['heading']['ws']:
                if re.fullmatch(r'\d{3}', w['t']) and w['t'] != default_route:
                    j = min(range(len(col_xs)), key=lambda j: abs(col_xs[j] - w['xc']))
                    if abs(col_xs[j] - w['xc']) <= 20:
                        route_by_col[j] = w['t']
                # also route markers may appear row directly above first stop? handled in heading only for now
            # detect route labels anywhere in block header lines before first stop row (e.g., 901 921)
            # We also allow route marker words in code row? no.
            for j, x in enumerate(col_xs):
                raw_stops = []
                for y, lab, cols in stop_rows:
                    if j in cols:
                        raw_stops.append((lab, cols[j]))
                if len(raw_stops) < 2:
                    continue
                # split into trips when time resets (e.g. 926 has outbound+return under one heading)
                parts = []
                cur = []
                prev_raw = None
                prev_h = None
                for lab, mins in raw_stops:
                    if prev_raw is not None and mins < prev_raw:
                        # overnight rollover only if previous late evening and current early morning
                        if prev_raw >= 18 * 60 and mins <= 6 * 60:
                            h = mins + 24 * 60
                        else:
                            if cur:
                                parts.append(cur)
                            cur = []
                            prev_raw = None
                            prev_h = None
                            h = mins
                    else:
                        h = mins
                        if prev_h is not None and h < prev_h:
                            h += 24 * 60
                    cur.append((lab, h))
                    prev_raw = mins
                    prev_h = h
                if cur:
                    parts.append(cur)
                markers = sorted(b['markers'], key=lambda z: z[1])
                day = markers[0][0]
                for kind, mx in markers:
                    if x >= mx - 20:
                        day = kind
                code = code_row.get(j, '') if code_row else ''
                if not code:
                    code = default_code
                route = route_by_col.get(j, default_route)
                for st in parts:
                    if len(st) < 2:
                        continue
                    d = dict(route=route, stops=st,
                             day=day, code=code, file=filename, page=pi,
                             b_y=b['y0'], col_x=x)
                    trips.append(d)
                    for lab, _ in st:
                        stops_seen.setdefault(lab, 0)
                        stops_seen[lab] += 1
    # fallback route markers in other heading-like rows: for 901/903 route markers appear above columns in row after heading? handled heading row.
    return trips, stops_seen, warnings


def parse_all(pdf_dir):
    all_trips = []
    stops = defaultdict(int)
    warns = []
    for fn in sorted(os.listdir(pdf_dir)):
        if fn not in ROUTES:
            continue
        trips, ss, ws = parse_pdf(os.path.join(pdf_dir, fn), fn)
        all_trips.extend(trips)
        for k, v in ss.items():
            stops[k] += v
        warns.extend(ws)
        print(f'{fn}: {len(trips)} trips', flush=True)
    return all_trips, dict(stops), warns
