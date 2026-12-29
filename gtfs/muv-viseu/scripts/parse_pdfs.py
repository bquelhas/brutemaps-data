#!/usr/bin/env python3
"""Extrai as matrizes de horários dos PDFs oficiais do MUV (versão completa).

Uso:
    python3 scripts/parse_pdfs.py [--raw raw] [--out raw/parsed_schedules.json]

Cada PDF completo tem uma (ou várias) páginas com paragens nas linhas e
partidas nas colunas. Usamos as coordenadas (bbox) das palavras para mapear
cada hora à sua coluna, porque algumas células estão em branco (não servida /
fim de percurso) e não têm o símbolo '–'.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

NS = {'x': 'http://www.w3.org/1999/xhtml'}
TIME_RE = re.compile(r'^\d{2}:\d{2}$')

# chave -> (ficheiro PDF completo, ficheiro PDF reduzido C1/C2, id API, lineNr API)
LINE_MAP = {
    'LC1': ('horario_linha_c1.pdf', 'horarios_muv_a5_dez2026_c1.pdf', 23, 'LC1'),
    'LC2': ('horario_linha_c2.pdf', 'horarios_muv_a5_dez2026_c2.pdf', 24, 'LC2'),
    'L1': ('horario_linha_01.pdf', None, 36, 'L1'),
    'L2': ('horario_linha_02.pdf', None, 2, 'L2'),
    'L3': ('horario_linha_03.pdf', None, 3, 'L3'),
    'L4-I': ('horario_linha_04_circuito_1.pdf', None, 4, 'L4-I'),
    'L4-II': ('horario_linha_04_circuito_2.pdf', None, 5, 'L4-II'),
    'L5': ('horario_linha_05.pdf', None, 6, 'L5'),
    'L6': ('horario_linha_06.pdf', None, 7, 'L6'),
    'L7': ('horario_linha_07.pdf', None, 8, 'L7'),
    'L8': ('horario_linha_08.pdf', None, 9, 'L8'),
    'L9': ('horario_linha_09.pdf', None, 10, 'L9'),
    'L11': ('horario_linha_11.pdf', None, 12, 'L11'),
    'L12': ('horario_linha_12.pdf', None, 13, 'L12'),
    '12V': ('horario_linha_12_variante.pdf', None, 30, '12V'),
    'L13': ('horario_linha_13.pdf', None, 14, 'L13'),
    'L14': ('horario_linha_14.pdf', None, 15, 'L14'),
    'L15': ('horario_linha_15.pdf', None, 16, 'L15'),
    'L16': ('horario_linha_16.pdf', None, 17, 'L16'),
    'L16V': ('horario_linha_16_variante.pdf', None, 17, 'L16'),  # variante da linha 16
    'L17': ('horario_linha_17.pdf', None, 18, 'L17'),
    'L18': ('horario_linha_18.pdf', None, 19, 'L18'),
    'L19': ('horario_linha_19.pdf', None, 20, 'L19'),
    'L20': ('horario_linha_20.pdf', None, 21, 'L20'),
    'L21': ('horario_linha_21.pdf', None, 22, 'L21'),
}

DAY_ORDER = ['dias_uteis', 'sabados', 'domingos_feriados']


def bbox_pages(pdf):
    xml = subprocess.check_output(['pdftotext', '-bbox-layout', pdf, '-'])
    root = ET.fromstring(xml)
    pages = []
    for page in root.findall('.//x:page', NS):
        words = []
        for w in page.findall('.//x:word', NS):
            x0, x1 = float(w.get('xMin')), float(w.get('xMax'))
            y0, y1 = float(w.get('yMin')), float(w.get('yMax'))
            words.append({
                'x0': x0, 'x1': x1, 'y0': y0, 'y1': y1,
                'yc': (y0 + y1) / 2.0, 't': (w.text or '')
            })
        pages.append((float(page.get('width')), float(page.get('height')), words))
    return pages


def layout_pages(pdf):
    out = subprocess.check_output(['pdftotext', '-layout', pdf, '-']).decode('utf-8')
    return [p for p in out.split('\f')]


def cluster_1d(vals, tol=2.0):
    groups = []
    for v in sorted(vals):
        if not groups or v - groups[-1][-1] > tol:
            groups.append([v])
        else:
            groups[-1].append(v)
    return [sum(g) / len(g) for g in groups]


def group_rows(words, tol=3.0):
    byrow = {}
    for w in words:
        key = None
        for k in byrow:
            if abs(k - w['yc']) <= tol:
                key = k
                break
        if key is None:
            key = w['yc']
        byrow.setdefault(key, []).append(w)
    return [(k, sorted(byrow[k], key=lambda w: w['x0'])) for k in sorted(byrow)]


def parse_page(words, layout_text):
    """Devolve counts (nº partidas por tipo de dia), ncols e rows [(label, [hora|None])]."""
    rows_sorted = group_rows(words)
    matrix_rows = []
    for yc, ws in rows_sorted:
        toks = [w for w in ws if TIME_RE.match(w['t']) or w['t'] == '–']
        times = [w for w in ws if TIME_RE.match(w['t'])]
        if times:
            matrix_rows.append((yc, ws, toks))
    centers = [(w['x0'] + w['x1']) / 2.0 for _, _, toks in matrix_rows for w in toks]
    cols = cluster_1d(centers, 2.0)

    counts = []
    for line in layout_text.splitlines():
        if 'partidas' in line:
            counts = [int(n) for n in re.findall(r'(\d+)\s+partidas', line)]
            if not counts:
                m = re.search(r'partidas\s+(\d+)\s*[–-]\s*(\d+)\s+de\s+(\d+)', line)
                if m:
                    counts = [int(m.group(2)) - int(m.group(1)) + 1]
            if counts:
                break

    # Rótulos das paragens: prefixo da linha de texto antes da primeira hora.
    labels = []
    for line in layout_text.splitlines():
        mm = re.search(r'\d{2}:\d{2}', line)
        if mm:
            prefix = line[:mm.start()]
            parts = re.split(r'\s{2,}', prefix.strip())
            lab = parts[0].strip() if parts else ''
            labels.append(lab)
    if len(labels) != len(matrix_rows):
        return {'error': f'label rows mismatch {len(labels)} vs {len(matrix_rows)}',
                'counts': counts, 'ncols': len(cols)}

    rows_out = []
    for lab, (yc, ws, toks) in zip(labels, matrix_rows):
        row = [None] * len(cols)
        for w in toks:
            c = (w['x0'] + w['x1']) / 2.0
            idx = min(range(len(cols)), key=lambda i: abs(cols[i] - c))
            if abs(cols[idx] - c) > 3.0:
                return {'error': f'token {w["t"]} longe da coluna {c}', 'counts': counts}
            if TIME_RE.match(w['t']):
                row[idx] = w['t']
        rows_out.append((lab, row))
    return {'counts': counts, 'ncols': len(cols), 'cols': cols, 'rows': rows_out}


def parse_normal(pdf):
    pages = bbox_pages(pdf)
    lpages = layout_pages(pdf)
    parsed = [parse_page(words, lt) for _, _, words, lt in
              [(p[0], p[1], p[2], lpages[i]) for i, p in enumerate(pages)]]
    for i, r in enumerate(parsed):
        if 'error' in r:
            raise RuntimeError(f'{pdf} página {i+1}: {r["error"]}')
    counts = parsed[0]['counts']
    ncols = sum(counts)
    labels0 = [lab for lab, _ in parsed[0]['rows']]
    allrows = []
    for pi, r in enumerate(parsed):
        if r['ncols'] != ncols:
            raise RuntimeError(f'{pdf} página {pi+1}: ncols {r["ncols"]} != {ncols}')
        # Em PDFs de várias páginas as linhas são continuação; os rótulos não se repetem.
        allrows.extend(r['rows'])
    bounds = []
    s = 0
    for c in counts:
        bounds.append((s, s + c))
        s += c
    days = DAY_ORDER[:len(counts)]
    out = {}
    for day, (a, b) in zip(days, bounds):
        trips = []
        for j in range(a, b):
            tr = [[lab, row[j]] for lab, row in allrows if row[j] is not None]
            trips.append(tr)
        out[day] = trips
    return out, allrows, counts


def parse_variant(pdf):
    """PDFs com dois blocos lado a lado (12V e 16V): blocos partilham as colunas."""
    pages = bbox_pages(pdf)
    if len(pages) != 1:
        raise RuntimeError(f'{pdf}: esperado 1 página')
    w, h, words = pages[0]
    mid = w / 2.0
    blocks = []
    for lo, hi in [(0, mid), (mid, w)]:
        ws = [x for x in words if x['x0'] >= lo and x['x0'] < hi]
        rows = []
        for yc, rws in group_rows(ws):
            toks = [x for x in rws if TIME_RE.match(x['t']) or x['t'] == '–']
            times = [x for x in rws if TIME_RE.match(x['t'])]
            if times:
                rows.append((yc, rws, toks))
        centers = [(x['x0'] + x['x1']) / 2.0 for _, _, toks in rows for x in toks]
        cols = cluster_1d(centers, 2.0)
        first = cols[0]
        rows_out = []
        for yc, rws, toks in rows:
            zon_idx = None
            for i, x in enumerate(rws):
                if re.match(r'^ZON', x['t']):
                    zon_idx = i
                    break
            labws = []
            for x in rws:
                if x['x1'] >= first - 2:
                    break
                if zon_idx is not None and x is rws[zon_idx]:
                    break
                labws.append(x)
            label = ' '.join(x['t'] for x in labws).strip()
            row = [None] * len(cols)
            for x in toks:
                c = (x['x0'] + x['x1']) / 2.0
                idx = min(range(len(cols)), key=lambda i: abs(cols[i] - c))
                if abs(cols[idx] - c) > 3.0:
                    raise RuntimeError(f'{pdf}: token {x["t"]} longe da coluna')
                if TIME_RE.match(x['t']):
                    row[idx] = x['t']
            rows_out.append((label, row))
        blocks.append(rows_out)
    if len(blocks[0]) == 0 or len(blocks[1]) == 0:
        raise RuntimeError(f'{pdf}: bloco vazio')
    n0 = len(blocks[0][0][1])
    n1 = len(blocks[1][0][1])
    if n0 != n1:
        raise RuntimeError(f'{pdf}: nº colunas diferente nos blocos {n0} vs {n1}')
    allrows = blocks[0] + blocks[1]
    trips = []
    for j in range(n0):
        tr = [[lab, row[j]] for lab, row in allrows if row[j] is not None]
        trips.append(tr)
    # remove colunas vazias (não acontece nos PDFs atuais; defesa)
    trips = [t for t in trips if t]
    return {'dias_uteis': trips}, allrows, [len(trips)]


def parse_reduced_weekend_markers(reduced_pdf):
    txt = subprocess.check_output(['pdftotext', '-layout', reduced_pdf, '-']).decode('utf-8')
    idx = txt.find('SÁBADOS, DOMINGOS E FERIADOS')
    if idx < 0:
        raise RuntimeError(f'{reduced_pdf}: secção de fim de semana não encontrada')
    sec = txt[idx:]
    markers = {}
    for line in sec.splitlines():
        m = re.match(r'^\s*(\d{2}:\d{2})\s+([AB](?:\s+[AB])*)\s', line)
        if m:
            markers[m.group(1)] = m.group(2).split()
    return markers


def parse_circular(pdf, reduced_pdf):
    pages = bbox_pages(pdf)
    lpages = layout_pages(pdf)
    parsed = [parse_page(words, lt) for _, _, words, lt in
              [(p[0], p[1], p[2], lpages[i]) for i, p in enumerate(pages)]]
    for i, r in enumerate(parsed):
        if 'error' in r:
            raise RuntimeError(f'{pdf} página {i+1}: {r["error"]}')
    # +-----------------------------------------------------------
    # Páginas 1-2: DIAS ÚTEIS em duas metades (20 + 19 partidas)
    # Página 3: SÁBADOS, DOMINGOS E FERIADOS (17 partidas)
    # ------------------------------------------------------------
    p1, p2, p3 = parsed
    labels1 = [lab for lab, _ in p1['rows']]
    labels2 = [lab for lab, _ in p2['rows']]
    labels3 = [lab for lab, _ in p3['rows']]
    if labels1 != labels2 or labels1 != labels3:
        raise RuntimeError(f'{pdf}: rótulos diferentes entre páginas')
    if p1['counts'] != [20] or p2['counts'] != [19] or p3['counts'] != []:
        raise RuntimeError(f'{pdf}: contagens inesperadas {p1["counts"]}, {p2["counts"]}, {p3["counts"]}')
    # Dias úteis: páginas 1 e 2 têm a mesma lista de paragens e colunas
    # diferentes (partidas 1-20 e 21-39). Cada coluna é uma viagem completa.
    weekday_trips = []
    for page in (p1, p2):
        for j in range(page['ncols']):
            tr = [[lab, row[j]] for lab, row in page['rows'] if row[j] is not None]
            weekday_trips.append(tr)
    # Fim de semana: 17 colunas; classificar Sábado (A) / Domingo+feriados (B)
    markers = parse_reduced_weekend_markers(reduced_pdf)
    sab, dom = [], []
    first_stop = p3['rows'][0]
    for j in range(p3['ncols']):
        dep = first_stop[1][j]
        if dep not in markers:
            raise RuntimeError(f'{pdf}: partida {dep} da página 3 sem marcador A/B')
        mk = markers[dep]
        tr = [[lab, row[j]] for lab, row in p3['rows'] if row[j] is not None]
        if 'A' in mk:
            sab.append(tr)
        if 'B' in mk:
            dom.append(tr)
    allrows = p1['rows']
    return {'dias_uteis': weekday_trips, 'sabados': sab, 'domingos_feriados': dom}, \
           allrows, [len(weekday_trips), len(sab), len(dom)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw', default='raw')
    ap.add_argument('--out', default='raw/parsed_schedules.json')
    args = ap.parse_args()
    raw = args.raw
    out = {}
    for key, (pdf_name, reduced_name, api_id, line_nr) in LINE_MAP.items():
        pdf = os.path.join(raw, 'pdfs', 'completa', pdf_name)
        if key.startswith('LC'):
            res, rows, counts = parse_circular(
                pdf, os.path.join(raw, 'pdfs', 'reduzida', reduced_name))
        elif key in ('12V', 'L16V'):
            res, rows, counts = parse_variant(pdf)
        else:
            res, rows, counts = parse_normal(pdf)
        out[key] = {
            'key': key,
            'api_id': api_id,
            'line_nr': line_nr,
            'pdf': f'raw/pdfs/completa/{pdf_name}',
            'counts': counts,
            'services': res,
        }
        print(f'{key:6s} counts={counts} ' +
              ' '.join(f'{d}={len(t)}' for d, t in res.items()))
    os.makedirs(os.path.dirname(args.out) or '.', exist_ok=True)
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('escrito', args.out)


if __name__ == '__main__':
    main()
