#!/usr/bin/env python3
"""Build unofficial personal GTFS feed for remaining Lezíria do Tejo urban /
Rodoviária do Tejo gaps (collected 2026-12-30).

Included (all currently published public timetables):
  * Scalabus / Transportes Urbanos de Santarém (4 urban lines + night/school
    trips) — official PDF linked from scalabus.pt and rodotejo.pt/urbanas/
    (reprinted Jan 2026; "em vigor a partir de 24 abril 2023").
  * TUC — Transporte Urbano do Cartaxo (single hourly circular line) —
    Câmara Municipal do Cartaxo current page + itinerary map (Outubro 2025)
    and Relatório Anual 2024 (1 line, 20.5 km, 11 weekday/5 Saturday circuits).
  * RodoLezíria — Azambuja–Rio Maior (new weekday timetable in force from
    27/04/2026; official RodoLezíria PDF).

No official GTFS is published by these operators. This is a personal,
unofficial transcription; verify against the official sources before use.
"""
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G

FEED_START = G.FEED_START
FEED_END = G.FEED_END
PDF_SCALABUS = os.path.join(ROOT, 'raw', 'pdf', 'scalabus_rede.pdf')


# --------------------------------------------------------------------------
# Scalabus PDF parsing (pdftotext -bbox + pdftoppm for PE column flags)
# --------------------------------------------------------------------------
SCALABUS_TABLES = {
    # name: (x0,x1,y0,y1,row_y,row_names,pe_rgb,split)
    'S1top': (185, 905, 250, 510,
              [262.2, 278.0, 293.7, 309.3, 324.4, 340.7, 356.4, 372.1,
               387.7, 403.4, 419.1, 434.6, 450.4, 466.1, 481.6, 497.5],
              ['Quinta da Besteira', 'Quinta dos Anjos', 'Zona Industrial',
               'Bairro Girão', 'São Pedro', 'Alto do Bexiga', 'Jardim de Cima',
               'Esc. Dom João II', 'São Bento*', 'Hospital', 'São Domingos',
               'Terminal Rodoviário', 'Esc. Ginestal Machado',
               'Esc. Mem Ramires', 'Retail Park', 'CNEMA'],
              (225, 221, 221), None),
    'S1bot': (185, 905, 525, 790,
              [533.4, 549.0, 564.9, 580.7, 593.9, 611.7, 628.0, 643.8,
               659.5, 675.3, 690.1, 706.8, 722.6, 738.3, 753.2, 769.7],
              ['CNEMA', 'Retail Park', 'Esc. Mem Ramires',
               'Esc. Ginestal Machado', 'Terminal Rodoviário', 'São Domingos',
               'Hospital', 'São Bento*', 'Esc. Dom João II', 'Jardim de Cima',
               'Alto do Bexiga', 'São Pedro', 'Bairro Girão',
               'Zona Industrial', 'Quinta dos Anjos', 'Quinta da Besteira'],
              (225, 221, 221), None),
    'S2a': (1170, 1930, 255, 305, [269.1, 287.5],
            ['Terminal Rodoviário', 'Estação CP'], None, None),
    'S2b': (1170, 1930, 310, 360, [324.4, 343.4],
            ['Estação CP', 'Terminal Rodoviário'], None, None),
    'S3out': (1150, 1930, 460, 570,
              [466.1, 484.4, 502.6, 521.1, 539.5, 557.8],
              ['Estação CP', 'Hospital', 'Terminal Rodoviário',
               'Hosp. Velho / ISLA', 'Esc. Gin. Machado', 'Politécnico'],
              (241, 241, 242), None),
    'S3ret': (1150, 1930, 585, 700,
              [593.9, 611.7, 628.0, 647.1, 665.0, 682.7],
              ['Politécnico', 'Esc. Gin. Machado', 'Hosp. Velho / ISLA',
               'Terminal Rodoviário', 'Hospital', 'Estação CP'],
              (241, 241, 242), None),
    'S4left': (1035, 1450, 800, 1000,
               [812.2, 837.1, 861.8, 886.4, 911.7, 935.8, 960.4, 984.9],
               ['Estação CP', 'Escola Agrária', 'Escola Enfermagem',
                'Outeirinho', 'Bairro Suíço - Zona Ind.', 'Bairro Bela Vista',
                'São Domingos', 'Terminal Rodoviário'],
               (234, 240, 221), None),
    'S4right': (1585, 1935, 800, 1000,
                [812.2, 837.1, 861.8, 886.4, 911.7, 935.8, 960.4, 984.9],
                ['Estação CP', 'Escola Agrária', 'Escola Enfermagem',
                 'Outeirinho', 'Bairro Suíço - Zona Ind.', 'Bairro Bela Vista',
                 'São Domingos', 'Terminal Rodoviário'],
                (234, 240, 221), None),
    'S1sat_left': (65, 400, 875, 1040,
                   [886.4, 903.5, 918.7, 933.9, 949.1, 967.3, 983.1,
                    998.8, 1014.8, 1030.5],
                   ['Quinta da Besteira', 'Bairro Girão', 'São Pedro',
                    'Alto do Bexiga', 'Jardim de Cima', 'Hospital',
                    'São Domingos', 'Terminal Rodoviário',
                    'Esc. Ginestal Machado', 'Retail Park'], None, None),
    'S1sat_right': (540, 940, 875, 1040,
                    [886.4, 903.5, 918.7, 933.9, 949.1, 967.3, 983.1,
                     998.8, 1014.8, 1030.5],
                    ['Quinta da Besteira', 'Bairro Girão', 'São Pedro',
                     'Alto do Bexiga', 'Jardim de Cima', 'Hospital',
                     'São Domingos', 'Terminal Rodoviário',
                     'Esc. Ginestal Machado', 'Retail Park'], None, None),
    'Noite1': (85, 350, 1140, 1260,
               [1152.4, 1170.2, 1184.5, 1202.2, 1219.8, 1236.4],
               ['Terminal Rodoviário', 'Hospital', 'Vale de Estacas (N3)',
                'São Pedro', 'Bairro do Girão', 'Zona Industrial'], None, None),
    'Noite2': (85, 350, 1270, 1380,
               [1280.5, 1297.0, 1313.5, 1330.1, 1346.6, 1363.2],
               ['Zona Industrial', 'Bairro do Girão', 'São Pedro',
                'Vale de Estacas (N3)', 'Hospital', 'Terminal Rodoviário'],
               None, None),
    'Esc': (540, 830, 1140, 1360,
            [1155.1, 1173.1, 1191.0, 1211.7, 1230.5, 1249.4, 1268.3,
             1287.1, 1306.0, 1324.8, 1342.8],
            ['Esc. Mem Ramires', 'Esc. Ginestal Machado',
             'Esc. Sá da Bandeira', 'São Domingos', 'Hospital',
             'Esc. Dom João II', 'Jardim de Cima', 'Alto do Bexiga',
             'São Pedro', 'Bairro Girão', 'Quinta da Besteira'],
            (225, 221, 221), None),
}

SCALABUS_STOP_MAP = {
    'Quinta da Besteira': 'SC_QUINTA_BESTEIRA',
    'Quinta dos Anjos': 'SC_QUINTA_ANJOS',
    'Zona Industrial': 'SC_ZONA_INDUSTRIAL',
    'Bairro Girão': 'SC_BAIRRO_GIRAO',
    'Bairro do Girão': 'SC_BAIRRO_GIRAO',
    'São Pedro': 'SC_SAO_PEDRO',
    'Alto do Bexiga': 'SC_ALTO_BEXIGA',
    'Jardim de Cima': 'SC_JARDIM_CIMA',
    'Esc. Dom João II': 'SC_DJOAO_II',
    'São Bento*': 'SC_SA_BANDEIRA',
    'Esc. Sá da Bandeira': 'SC_SA_BANDEIRA',
    'Hospital': 'SC_HOSPITAL',
    'São Domingos': 'SC_SAO_DOMINGOS',
    'Terminal Rodoviário': 'SC_TERMINAL',
    'Esc. Ginestal Machado': 'SC_GINESTAL',
    'Esc. Gin. Machado': 'SC_GINESTAL',
    'Esc. Mem Ramires': 'SC_MEM_RAMIRES',
    'Retail Park': 'SC_RETAIL',
    'CNEMA': 'SC_CNEMA',
    'Estação CP': 'SC_ESTACAO',
    'Hosp. Velho / ISLA': 'SC_ISLA',
    'Politécnico': 'SC_POLITECNICO',
    'Escola Agrária': 'SC_ES_AGRARIA',
    'Escola Enfermagem': 'SC_ES_ENFERMAGEM',
    'Outeirinho': 'SC_OUTEIRINHO',
    'Bairro Suíço - Zona Ind.': 'SC_BAIRRO_SUICO',
    'Bairro Bela Vista': 'SC_BELA_VISTA',
    'Vale de Estacas (N3)': 'SC_VALE_ESTACAS',
}


def _parse_bbox(xml_path):
    txt = open(xml_path, encoding='utf-8', errors='ignore').read()
    words = []
    for a, b, c, d, w in re.findall(
            r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', txt):
        words.append((float(a), float(b), float(c), float(d), w))
    return words


def _load_ppm(path):
    with open(path, 'rb') as f:
        assert f.readline().strip() == b'P6'
        line = f.readline()
        while line.startswith(b'#'):
            line = f.readline()
        w, h = map(int, line.split())
        f.readline()
        data = f.read()
    return w, h, data


def _bg_color(ppm, x0, x1, y, page_w, page_h):
    w, h, data = ppm
    sx, sy = w / page_w, h / page_h
    counts = Counter()
    for x in range(int((x0 + 1) * sx), int((x0 + 5) * sx) + 1):
        for yy in range(int((y + 2) * sy), int((y + 10) * sy) + 1):
            if 0 <= x < w and 0 <= yy < h:
                i = (yy * w + x) * 3
                counts[tuple(data[i:i + 3])] += 1
    for rgb, n in counts.most_common(6):
        if sum(rgb) > 120:
            return rgb
    return (0, 0, 0)


def _bg_class(rgb, pe_rgb):
    r, g, b = rgb
    if r > 245 and g > 245 and b > 245:
        return 'white'
    if pe_rgb and abs(r - pe_rgb[0]) <= 8 and abs(g - pe_rgb[1]) <= 8 and abs(b - pe_rgb[2]) <= 8:
        return 'pe'
    if abs(r - 146) <= 22 and abs(g - 194) <= 22 and abs(b - 83) <= 22:
        return 'green'
    if (abs(r - 251) <= 10 and abs(g - 212) <= 10 and abs(b - 180) <= 10) or \
       (abs(r - 253) <= 8 and abs(g - 233) <= 8 and abs(b - 217) <= 8):
        return 'orange'
    if abs(r - 218) <= 12 and abs(g - 227) <= 12 and abs(b - 240) <= 12:
        return 'blue'
    # near-white anti-alias
    if min(r, g, b) > 235:
        return 'white'
    return 'other'


def parse_scalabus(pdf_path):
    tmp = tempfile.mkdtemp(prefix='scalabus_')
    bbox = os.path.join(tmp, 'bbox.html')
    ppm_base = os.path.join(tmp, 'page')
    subprocess.run(['pdftotext', '-bbox', pdf_path, bbox], check=True)
    subprocess.run(['pdftoppm', '-r', '72', '-singlefile', pdf_path, ppm_base], check=True)
    words = _parse_bbox(bbox)
    ppm = _load_ppm(ppm_base + '.ppm')
    # get page size from bbox xml
    xml = open(bbox, encoding='utf-8', errors='ignore').read()
    m = re.search(r'<page width="([\d.]+)" height="([\d.]+)">', xml)
    page_w, page_h = float(m.group(1)), float(m.group(2))

    tables = {}
    for name, (x0, x1, y0, y1, row_ys, row_names, pe_rgb, _split) in SCALABUS_TABLES.items():
        toks = []
        for x, y, X, Y, w in words:
            if x0 <= x <= x1 and y0 <= y <= y1 and (
                    re.match(r'^\d{1,2}:\d{2}$', w) or w in ('-', '*')):
                toks.append(((x + X) / 2.0, y, w))
        xs = sorted(set(round(x, 1) for x, y, w in toks))
        cols = []
        for x in xs:
            for c in cols:
                if abs(x - c[0]) <= 12:
                    c[1].append(x)
                    c[0] = sum(c[1]) / len(c[1])
                    break
            else:
                cols.append([x, [x]])
        cols = [c[0] for c in cols]
        grid = [[''] * len(cols) for _ in row_ys]
        for x, y, w in toks:
            ci = min(range(len(cols)), key=lambda i: abs(cols[i] - x))
            ri = min(range(len(row_ys)), key=lambda i: abs(row_ys[i] - y))
            if abs(cols[ci] - x) > 12 or abs(row_ys[ri] - y) > 5:
                continue
            if grid[ri][ci] == '' or w != '-':
                grid[ri][ci] = w
        bounds = []
        for i, c in enumerate(cols):
            lo = (cols[i - 1] + c) / 2 if i > 0 else c - 17
            hi = (c + cols[i + 1]) / 2 if i + 1 < len(cols) else c + 17
            bounds.append((lo, hi))
        colors = [[''] * len(cols) for _ in row_ys]
        if pe_rgb:
            for j, (lo, hi) in enumerate(bounds):
                for i, y in enumerate(row_ys):
                    colors[i][j] = _bg_class(_bg_color(ppm, lo, hi, y, page_w, page_h), pe_rgb)
        tables[name] = {'cols': cols, 'grid': grid, 'colors': colors,
                        'rows': row_names, 'row_y': row_ys}
    # sanity checks against known PDF structure
    expect = {'S1top': 20, 'S1bot': 20, 'S2a': 13, 'S2b': 13, 'S3out': 16,
              'S3ret': 15, 'S4left': 12, 'S4right': 10, 'S1sat_left': 7,
              'S1sat_right': 8, 'Noite1': 2, 'Noite2': 2, 'Esc': 3}
    for k, n in expect.items():
        if len(tables[k]['cols']) != n:
            raise RuntimeError(f'{k}: expected {n} cols, got {len(tables[k]["cols"])}')
    return tables


def _norm_time(t):
    h, m = t.split(':')
    return f'{int(h):02d}:{int(m):02d}'


def _to_min(t):
    h, m = t.split(':')
    return int(h) * 60 + int(m)


def _fmt_min(mins):
    return f'{mins // 60:02d}:{mins % 60:02d}'


def add_scalabus_trips(feed, tables, get_service):
    def column_specs(table_name):
        tb = tables[table_name]
        return tb['grid'], tb['rows'], tb['colors']

    def emit(rid, direction, svc_kind, stops, headsign=None):
        if len(stops) < 2:
            return None
        sid = get_service(svc_kind)
        return feed.trip(rid, direction, sid, stops, headsign=headsign)

    def emit_column(table_name, col, direction, reverse=False, add24=False,
                    fixed_service=None, saturday_only=False, skip_rows=()):
        tb = tables[table_name]
        grid, rows, colors = tb['grid'], tb['rows'], tb['colors']
        n = len(rows)
        order = list(range(n - 1, -1, -1)) if reverse else list(range(n))
        served = []
        prev_mins = None
        for i in order:
            if i in skip_rows:
                continue
            v = grid[i][col]
            if re.match(r'^\d{1,2}:\d{2}$', v):
                mins = _to_min(_norm_time(v))
                if add24 and mins < 12 * 60:
                    mins += 24 * 60
                if prev_mins is not None and mins < prev_mins and mins + 24 * 60 >= prev_mins:
                    mins += 24 * 60
                served.append((i, mins))
                prev_mins = mins
        if not served:
            return []
        # calendar flags only for tables with PE background colours
        has_pe_colors = any(bool(c) for row in colors for c in row)
        pe = {}
        if has_pe_colors:
            col_bgs = [colors[i][col] for i in range(n)]
            has_white = any(b == 'white' for b in col_bgs)
            for i, mins in served:
                b = colors[i][col]
                if b == 'pe':
                    pe[i] = True
                elif b in ('green', 'orange', 'blue'):
                    pe[i] = not has_white
                else:
                    pe[i] = False
        if fixed_service:
            return [emit('TJ_SC1' if table_name.startswith(('S1', 'Noite', 'Esc')) else
                         'TJ_SC2' if table_name.startswith('S2') else
                         'TJ_SC3' if table_name.startswith('S3') else 'TJ_SC4',
                         direction, fixed_service,
                         [(SCALABUS_STOP_MAP[rows[i]], _fmt_min(mins)) for i, mins in served])]
        if not has_pe_colors:
            rid = ('TJ_SC1' if table_name.startswith(('S1', 'Noite', 'Esc')) else
                   'TJ_SC2' if table_name.startswith('S2') else
                   'TJ_SC3' if table_name.startswith('S3') else 'TJ_SC4')
            return [emit(rid, direction, 'wd',
                         [(SCALABUS_STOP_MAP[rows[i]], _fmt_min(mins)) for i, mins in served])]
        pe_served = [(i, m) for i, m in served if pe[i]]
        white_served = [(i, m) for i, m in served if not pe[i]]
        out = []
        if pe_served and white_served:
            # PE variant includes full column; non-PE variant only white cells.
            out.append(emit('TJ_SC1' if table_name.startswith('S1') else
                            'TJ_SC3' if table_name.startswith('S3') else 'TJ_SC4',
                            direction, 'pe',
                            [(SCALABUS_STOP_MAP[rows[i]], _fmt_min(m)) for i, m in served]))
            if len(white_served) >= 2:
                out.append(emit('TJ_SC1' if table_name.startswith('S1') else
                                'TJ_SC3' if table_name.startswith('S3') else 'TJ_SC4',
                                direction, 'pne',
                                [(SCALABUS_STOP_MAP[rows[i]], _fmt_min(m)) for i, m in white_served]))
        elif pe_served:
            out.append(emit('TJ_SC1' if table_name.startswith('S1') else
                            'TJ_SC3' if table_name.startswith('S3') else 'TJ_SC4',
                            direction, 'pe',
                            [(SCALABUS_STOP_MAP[rows[i]], _fmt_min(m)) for i, m in served]))
        else:
            out.append(emit('TJ_SC1' if table_name.startswith('S1') else
                            'TJ_SC3' if table_name.startswith('S3') else 'TJ_SC4',
                            direction, 'wd',
                            [(SCALABUS_STOP_MAP[rows[i]], _fmt_min(m)) for i, m in served]))
        return [t for t in out if t]

    # Scalabus 1 weekdays: top = Quinta da Besteira -> Retail Park/CNEMA,
    # bottom = CNEMA/Retail Park -> Quinta da Besteira.
    for c in range(20):
        emit_column('S1top', c, 0)
    for c in range(20):
        emit_column('S1bot', c, 1)
    # Scalabus 2
    for c in range(13):
        emit_column('S2a', c, 0)
    for c in range(13):
        emit_column('S2b', c, 1)
    # Scalabus 3 outbound / return. Note: column 08:10 has '*' at Politécnico
    # ("só segue até ao Politécnico em Período não Escolar") without a
    # published time; modeled only to Terminal Rodoviário (published stops).
    for c in range(16):
        emit_column('S3out', c, 0)
    for c in range(15):
        emit_column('S3ret', c, 1)
    # Scalabus 4 left (Estação CP -> Terminal) and right (Terminal -> Estação)
    for c in range(12):
        emit_column('S4left', c, 0)
    for c in range(10):
        emit_column('S4right', c, 1, reverse=True)
    # Scalabus 1 Sábados, Domingos e Feriados. Left = Quinta -> Retail;
    # right = Retail/Terminal -> Quinta (times decrease top-down), last right
    # column is Saturday-only (blue shading / footnote).
    for c in range(7):
        emit_column('S1sat_left', c, 0, fixed_service='satsunhol')
    for c in range(8):
        svc = 'sat' if c == 7 else 'satsunhol'
        emit_column('S1sat_right', c, 1, reverse=True, fixed_service=svc)
    # Noite (weekday nights; times after midnight encoded >24:00)
    for c in range(2):
        emit_column('Noite1', c, 0, add24=(c == 1), fixed_service='wd')
    for c in range(2):
        emit_column('Noite2', c, 1, add24=True, fixed_service='wd')
    # Escolas (school days only): direction to Quinta da Besteira
    for c in range(3):
        emit_column('Esc', c, 1, fixed_service='pe')


# --------------------------------------------------------------------------
# TUC Cartaxo circular line
# --------------------------------------------------------------------------
TUC_STOPS = [f'TUC_{i:02d}' for i in range(1, 39)]


def build_tuc(feed, geo, get_service):
    # Stop geometry and loop order 01..38 (+39 = same Praça 15 de Dezembro)
    seq = TUC_STOPS + ['TUC_01']
    # interpolate intermediate times over the 60-minute cycle implied by
    # hourly departures (1 vehicle) and the 20.5 km official line length.
    # Cumulative great-circle distance proportional to time; rounded to
    # minute and made monotonic. These intermediate times are approximate;
    # only the hourly departure/arrival at Praça 15 de Dezembro is official.
    coords = [(geo[s]['lat'], geo[s]['lon']) for s in seq]

    def hav(a, b):
        lat1, lon1 = map(math.radians, a)
        lat2, lon2 = map(math.radians, b)
        dlat, dlon = lat2 - lat1, lon2 - lon1
        h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        return 2 * 6371.0 * math.asin(math.sqrt(h))

    dists = [0.0]
    for a, b in zip(coords, coords[1:]):
        dists.append(dists[-1] + hav(a, b))
    total = dists[-1]
    offsets = []
    last = 0
    for d in dists:
        m = int(round(d / total * 60))
        if m <= last and len(offsets) > 0:
            m = last + 1
        if m > 60:
            m = 60
        offsets.append(m)
        last = m
    offsets[-1] = 60
    # weekday departures 08:00..18:00 hourly (11 circuits; Relatório 2024:
    # 11 circuits/day weekdays), Saturday 08:00..12:00 (5 circuits).
    svc_wd = get_service('wd')
    svc_sat = get_service('sat')
    for dep in range(8 * 60, 19 * 60, 60):
        st = [(seq[k], _fmt_min(dep + offsets[k])) for k in range(len(seq))]
        feed.trip('TJ_TUC', 0, svc_wd, st,
                  headsign='Praça 15 de Dezembro (circular)')
    for dep in range(8 * 60, 13 * 60, 60):
        st = [(seq[k], _fmt_min(dep + offsets[k])) for k in range(len(seq))]
        feed.trip('TJ_TUC', 0, svc_sat, st,
                  headsign='Praça 15 de Dezembro (circular)')


# --------------------------------------------------------------------------
# RodoLezíria Azambuja–Rio Maior (PDF 22/04/2026, in force 27/04/2026)
# --------------------------------------------------------------------------
def build_az_rm(feed, get_service):
    svc = get_service('wd')
    outbound = [
        [(0, '07:25'), (1, '07:33'), (2, '07:39'), (3, '07:45'), (4, '08:00'), (5, '08:08')],
        [(0, '19:25'), (1, '19:33'), (2, '19:39'), (3, '19:45'), (4, '20:00'), (5, '20:08')],
    ]
    inbound = [
        [(5, '06:45'), (4, '06:53'), (2, '07:09'), (1, '07:15'), (0, '07:23')],
        [(5, '18:45'), (4, '18:53'), (2, '19:09'), (1, '19:15'), (0, '19:23')],
    ]
    stops = ['AR_AZAMBUJA', 'AR_AVEIRAS_BAIXO', 'AR_AVEIRAS_CIMA',
             'AR_ALCOENTRE', 'AR_ASSEICEIRA', 'AR_RIO_MAIOR']
    for trip in outbound:
        feed.trip('TJ_AZRM', 0, svc, [(stops[k], t) for k, t in trip],
                  headsign='Rio Maior')
    for trip in inbound:
        feed.trip('TJ_AZRM', 1, svc, [(stops[k], t) for k, t in trip],
                  headsign='Azambuja')


# --------------------------------------------------------------------------
def main():
    out_zip = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'tejo-restantes.zip')
    geo = json.load(open(os.path.join(HERE, 'geocode_cache.json'), encoding='utf-8'))
    feed = G.Feed('TJ_')
    feed.agency('SCALABUS',
                'Scalabus — Transportes Urbanos de Santarém (recolha pessoal não oficial)',
                'http://www.scalabus.pt/')
    feed.agency('TUC',
                'TUC — Transporte Urbano do Cartaxo / Município do Cartaxo (recolha pessoal não oficial)',
                'https://www.cm-cartaxo.pt/informacao/tuc-transporte-urbano-do-cartaxo')
    feed.agency('RLZ',
                'RodoLezíria — Transportes Rodoviários de Passageiros, Unipessoal, Lda. (recolha pessoal não oficial)',
                'https://www.rodoleziria.pt/')

    # stops (only add those with coordinates in cache; assert all used exist)
    approx = []
    for sid, d in geo.items():
        desc = ''
        if d.get('source') == 'approx':
            desc = 'Coordenada aproximada — ' + d.get('note', '')
            approx.append(sid)
        elif d.get('source') == 'rodoleziria':
            desc = 'Coordenada reutilizada do feed rodoleziria — ' + d.get('note', '')
        feed.stop(sid, d['name'], float(d['lat']), float(d['lon']), desc=desc)

    feed.route('TJ_SC1', 'SC1', 'Scalabus 1 — Quinta da Besteira ↔ Retail Park (via Escolas/CNEMA)', agency_id='SCALABUS')
    feed.route('TJ_SC2', 'SC2', 'Scalabus 2 — Estação CP ↔ Terminal Rodoviário', agency_id='SCALABUS')
    feed.route('TJ_SC3', 'SC3', 'Scalabus 3 — Estação CP ↔ Politécnico', agency_id='SCALABUS')
    feed.route('TJ_SC4', 'SC4', 'Scalabus 4 — Estação CP ↔ Terminal Rodoviário (via ESA/Enfermagem)', agency_id='SCALABUS')
    feed.route('TJ_TUC', 'TUC', 'TUC — Transporte Urbano do Cartaxo (circuito urbano)', agency_id='TUC')
    feed.route('TJ_AZRM', 'Az-RM', 'Azambuja – Rio Maior (RodoLezíria)', agency_id='RLZ')

    services = {}
    def get_service(kind):
        if kind == 'wd':
            dates = set(G.weekdays())
        elif kind == 'pe':
            dates = set(G.school_days())
        elif kind == 'pne':
            dates = set(G.non_school_weekdays())
        elif kind == 'satsunhol':
            dates = set(G.saturdays()) | set(G.sundays_and_holidays())
        elif kind == 'sat':
            dates = set(G.saturdays())
        else:
            raise ValueError(kind)
        dates = {d for d in dates if FEED_START <= d <= FEED_END}
        if not dates:
            raise ValueError('empty service ' + kind)
        key = tuple(sorted(dates))
        if key not in services:
            sid = 'TJ_SVC_' + kind
            feed.service(sid, dates)
            services[key] = sid
        return services[key]

    tables = parse_scalabus(PDF_SCALABUS)
    add_scalabus_trips(feed, tables, get_service)
    build_tuc(feed, geo, get_service)
    build_az_rm(feed, get_service)

    feed_info = {
        'feed_publisher_name': 'Recolha pessoal não oficial — Lezíria do Tejo (Scalabus, TUC Cartaxo, RodoLezíria)',
        'feed_publisher_url': 'https://github.com/bquelhas/brutemaps-data',
        'feed_lang': 'pt',
        'feed_start_date': FEED_START.strftime('%Y%m%d'),
        'feed_end_date': FEED_END.strftime('%Y%m%d'),
        'feed_version': '2026-12-30-recolha-pessoal-nao-oficial',
        'feed_contact_url': 'https://github.com/bquelhas/brutemaps-data',
    }
    attribution = [
        {'attribution_id': 'SCALABUS', 'agency_id': 'SCALABUS',
         'organization_name': 'Transportes Urbanos de Santarém / Scalabus — horário oficial scalabus.pt (recolha pessoal não oficial; sem licença aberta declarada)',
         'attribution_url': 'http://www.scalabus.pt/', 'is_producer': 1, 'is_operator': 1, 'is_authority': 0},
        {'attribution_id': 'TUC', 'agency_id': 'TUC',
         'organization_name': 'TUC — Transporte Urbano do Cartaxo / Município do Cartaxo — horário oficial cm-cartaxo.pt (recolha pessoal não oficial; sem licença aberta declarada)',
         'attribution_url': 'https://www.cm-cartaxo.pt/informacao/tuc-transporte-urbano-do-cartaxo',
         'is_producer': 1, 'is_operator': 1, 'is_authority': 0},
        {'attribution_id': 'RLZ', 'agency_id': 'RLZ',
         'organization_name': 'RodoLezíria — horário oficial Azambuja–Rio Maior em rodotejo.pt (recolha pessoal não oficial; sem licença aberta declarada)',
         'attribution_url': 'https://www.rodotejo.pt/', 'is_producer': 1, 'is_operator': 1, 'is_authority': 0},
    ]
    stats = feed.write(out_zip, feed_info, attribution)
    stats.update({
        'routes': len(feed.routes),
        'approx_stops': len(approx),
        'per_route': dict(sorted(Counter(t['route_id'] for t in feed.trips).items())),
    })
    os.makedirs(os.path.join(ROOT, 'raw'), exist_ok=True)
    with open(os.path.join(ROOT, 'raw', 'build_stats.json'), 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print('WROTE', out_zip)
    print(json.dumps({k: stats[k] for k in ('agencies', 'stops', 'routes', 'trips',
                                            'stop_times', 'services', 'service_exceptions',
                                            'approx_stops')}, ensure_ascii=False))
    print('per_route', stats['per_route'])
    print('approx_stops', approx)


if __name__ == '__main__':
    main()
