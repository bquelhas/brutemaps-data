#!/usr/bin/env python3
"""Constrói o feed GTFS pessoal/não oficial do MUV (Viseu urbano) a partir de:
- raw/parsed_schedules.json  (extraído dos PDFs oficiais de dez/2026)
- raw/lines.json             (nomes/ids oficiais das 24 linhas)
- raw/stops.json             (registo de paragens/coordenadas da API MUV)
- scripts/stop_overrides.json (aliases e paragens novas fora da API)

Uso: python3 scripts/build_gtfs.py
"""
import csv
import datetime as dt
import json
import os
import re
import unicodedata
import zipfile
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw')
GTFS_DIR = os.path.join(ROOT, 'gtfs')
ZIP_PATH = os.path.join(ROOT, 'muv-viseu.zip')

AGENCY_ID = 'MUV'
SERVICE_START = dt.date(2026, 12, 1)
SERVICE_END = dt.date(2027, 12, 31)
FEED_VERSION = '2026-12-29'
TZ = 'Europe/Lisbon'

# chave interna -> route_id e nome a usar
KEY_TO_ROUTE = {
    'LC1': ('MUV_LC1', 'Circuito Urbano C1'),
    'LC2': ('MUV_LC2', 'Circuito Urbano C2'),
    'L1': ('MUV_L1', 'COMV » RIO DE LOBA'),
    'L2': ('MUV_L2', 'COMV » PÓVOA DE MEDRONHOSA'),
    'L3': ('MUV_L3', 'COMV » ESCULCA / TRAVASSÓS DE CIMA'),
    'L4-I': ('MUV_L4_I', 'COMV » ORGENS / STO. ESTEVÃO (Circuito 1)'),
    'L4-II': ('MUV_L4_II', 'COMV » ORGENS / STO. ESTEVÃO (Circuito 2)'),
    'L5': ('MUV_L5', 'COMV » MOURE DE MADALENA'),
    'L6': ('MUV_L6', 'COMV » MOURE DE CARVALHAL'),
    'L7': ('MUV_L7', 'COMV » MUNDÃO / CAVERNÃES'),
    'L8': ('MUV_L8', 'COMV » RANHADOS / VISO SUL'),
    'L9': ('MUV_L9', 'COMV » FRAGOSELA'),
    'L11': ('MUV_L11', 'COMV » COIMBRÕES'),
    'L12': ('MUV_L12', 'COMV » OLIVEIRA DE BARREIROS'),
    '12V': ('MUV_12V', 'Linha 12 (Variante) - Oliveira de Barreiros'),
    'L13': ('MUV_L13', 'COMV » VILA CHÃ DE SÁ (VIA REPESES)'),
    'L14': ('MUV_L14', 'COMV » FIGUEIRÓ (VIA COUTO DE CIMA)'),
    'L15': ('MUV_L15', 'HOSPITAL » QUEIRELA'),
    'L16': ('MUV_L16', 'HOSPITAL » LUSTOSA / PIAGET'),
    'L16V': ('MUV_L16', 'HOSPITAL » LUSTOSA / PIAGET (Variante)'),
    'L17': ('MUV_L17', 'COMV » B. NORAD (VIA FULGOSA / BIGAS)'),
    'L18': ('MUV_L18', 'HOSPITAL » OLIVEIRA DE CIMA'),
    'L19': ('MUV_L19', 'AGUIEIRA » FAÍL (VIA HOSPITAL)'),
    'L20': ('MUV_L20', 'HOSPITAL » RIBAFEITA (VIA SILG. DE BODIOSA)'),
    'L21': ('MUV_L21', 'COMV » CASAL MEÃO (VIA SILGUEIROS)'),
}

DAY_MAP = {
    'dias_uteis': ('MUV_UTEIS', 'UTEIS'),
    'sabados': ('MUV_SAB', 'SAB'),
    'domingos_feriados': ('MUV_DOM_FER', 'DOM_FER'),
}


def norm(s):
    s = unicodedata.normalize('NFKD', s or '')
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = s.lower()
    return re.sub(r'[^a-z0-9]+', '', s)


def slugify(s):
    s = unicodedata.normalize('NFKD', s or '')
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = s.upper()
    s = re.sub(r'[^A-Z0-9]+', '_', s).strip('_')
    return s[:32]


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def write_tsv(path, fieldnames, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow(r)


def to_min(t):
    h, m = t.split(':')
    return int(h) * 60 + int(m)


def fmt_time(m):
    h, mi = divmod(m, 60)
    return f'{h:02d}:{mi:02d}:00'


def easter(year):
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return dt.date(year, month, day)


def holidays_range(start, end):
    """Feriados nacionais PT, Carnaval, 2.ª feira de Páscoa e feriado municipal de Viseu."""
    hol = {}
    for y in range(start.year, end.year + 1):
        e = easter(y)
        fixed = [
            (1, 1, 'Ano Novo'),
            (4, 25, 'Dia da Liberdade'),
            (5, 1, 'Dia do Trabalhador'),
            (6, 10, 'Dia de Portugal'),
            (8, 15, 'Assunção de Nossa Senhora'),
            (9, 21, 'Feriado Municipal de Viseu (São Mateus)'),
            (10, 5, 'Implantação da República'),
            (11, 1, 'Todos os Santos'),
            (12, 1, 'Restauração da Independência'),
            (12, 8, 'Imaculada Conceição'),
            (12, 25, 'Natal'),
        ]
        for mo, da, name in fixed:
            d = dt.date(y, mo, da)
            if start <= d <= end:
                hol[d] = name
        # móveis
        moves = [
            (e - dt.timedelta(days=47), 'Terça-feira de Carnaval'),
            (e - dt.timedelta(days=2), 'Sexta-feira Santa'),
            (e, 'Domingo de Páscoa'),
            (e + dt.timedelta(days=1), 'Segunda-feira de Páscoa'),
            (e + dt.timedelta(days=60), 'Corpo de Deus'),
        ]
        for d, name in moves:
            if start <= d <= end:
                hol[d] = name
    return hol


def repair_trip_times(trip, key, day, trip_idx, repairs):
    """Garante horas não decrescentes.

    Se a sequência já é monótona, não altera nada. Caso contrário, resolve o
    problema por programação dinâmica: cada hora só pode ficar igual (custo 0),
    ser deslocada ±1h/±10h (custo baixo, gralha de dígito de hora) ou ser
    substituída por outro valor presente na viagem (custo alto, fixar a um
    vizinho), escolhendo a solução monótona de custo mínimo.
    """
    orig = [to_min(t) for _, t in trip]
    n = len(orig)
    if all(orig[i] <= orig[i + 1] for i in range(n - 1)):
        return orig
    maxv = 24 * 60 - 1
    cand = set()
    for t in orig:
        for v in (t, t - 60, t + 60, t - 600, t + 600):
            if 0 <= v <= maxv:
                cand.add(v)
        if 0 <= t <= maxv:
            cand.add(t)
    cand = sorted(cand)
    INF = 10 ** 12
    dp = [[INF] * len(cand) for _ in range(n)]
    parent = [[-1] * len(cand) for _ in range(n)]

    def cost(i, v):
        if v == orig[i]:
            return 0
        for shift in (-60, 60, -600, 600):
            if v == orig[i] + shift:
                return 500_000 + (n - i)
        return 1_000_000 + (n - i)

    for j, v in enumerate(cand):
        dp[0][j] = cost(0, v)
    for i in range(1, n):
        # prefix minimum of previous row
        best = INF
        best_j = -1
        pref_best = [INF] * len(cand)
        pref_idx = [-1] * len(cand)
        for j, v in enumerate(cand):
            if dp[i - 1][j] < best:
                best = dp[i - 1][j]
                best_j = j
            pref_best[j] = best
            pref_idx[j] = best_j
        for j, v in enumerate(cand):
            dp[i][j] = pref_best[j] + cost(i, v)
            parent[i][j] = pref_idx[j]
    # termina no valor de custo mínimo
    j = min(range(len(cand)), key=lambda k: dp[n - 1][k])
    out = [0] * n
    for i in range(n - 1, -1, -1):
        out[i] = cand[j]
        j = parent[i][j]
    for i, (lab, orig_t) in enumerate(trip):
        if out[i] != orig[i]:
            if out[i] == orig[i] - 60 or out[i] == orig[i] + 60 or out[i] == orig[i] - 600 or out[i] == orig[i] + 600:
                shift = out[i] - orig[i]
                method = f'hora {shift:+d} min'
            else:
                method = 'fixado ao vizinho (gralha PDF)'
            repairs.append({
                'line': key, 'service': day, 'trip': trip_idx,
                'stop': lab, 'original': orig_t,
                'repaired': f'{out[i]//60:02d}:{out[i]%60:02d}', 'method': method,
            })
    return out


def main():
    parsed = load_json(os.path.join(RAW, 'parsed_schedules.json'))
    lines_json = load_json(os.path.join(RAW, 'lines.json'))['content']
    api_stops = load_json(os.path.join(RAW, 'stops.json'))['content']
    overrides = load_json(os.path.join(ROOT, 'scripts', 'stop_overrides.json'))

    # --- registo de paragens -------------------------------------------------
    by_norm = {}
    for s in api_stops:
        s['_norm'] = norm(s['name'])
        by_norm[s['_norm']] = s
    alias_map = {}
    for lab, target in overrides.get('aliases', {}).items():
        t = by_norm.get(norm(target))
        if t is None:
            raise RuntimeError(f'alias target not found: {target}')
        alias_map[lab] = t

    stops_out = OrderedDict()  # stop_id -> row
    label_to_stopid = {}
    new_stop_labels = overrides.get('new_stops', {})
    new_stop_ids = {}
    for lab in sorted(new_stop_labels):
        meta = new_stop_labels[lab]
        sid = 'MUV_NEW_' + slugify(meta.get('name', lab))
        # garantir uniquidade
        base = sid
        n = 2
        while sid in stops_out:
            sid = f'{base}_{n}'
            n += 1
        new_stop_ids[lab] = sid
        stops_out[sid] = {
            'stop_id': sid,
            'stop_code': '',
            'stop_name': meta['name'],
            'stop_desc': 'Paragem nova/actualização dez/2026; coordenadas: ' + meta.get('source', 'estimadas'),
            'stop_lat': f"{float(meta['lat']):.6f}",
            'stop_lon': f"{float(meta['lon']):.6f}",
            'location_type': '0',
        }
        label_to_stopid[lab] = sid

    def resolve_label(lab):
        if lab in label_to_stopid:
            return label_to_stopid[lab]
        if lab in alias_map:
            s = alias_map[lab]
            sid = f"MUV_{s['id']}"
            add_api_stop(s, sid)
            label_to_stopid[lab] = sid
            return sid
        s = by_norm.get(norm(lab))
        if s is None:
            raise RuntimeError(f'paragem sem correspondência: {lab!r}')
        sid = f"MUV_{s['id']}"
        add_api_stop(s, sid)
        label_to_stopid[lab] = sid
        return sid

    def add_api_stop(s, sid):
        if sid in stops_out:
            return
        name = re.sub(r'\s+', ' ', s['name']).strip()
        stops_out[sid] = {
            'stop_id': sid,
            'stop_code': (s.get('code') or '').strip(),
            'stop_name': name,
            'stop_desc': '',
            'stop_lat': f"{float(s['location']['lat']):.6f}",
            'stop_lon': f"{float(s['location']['lng']):.6f}",
            'location_type': '0',
        }

    # --- serviços / calendário ----------------------------------------------
    cal_rows = [
        {'service_id': 'MUV_UTEIS', 'monday': 1, 'tuesday': 1, 'wednesday': 1,
         'thursday': 1, 'friday': 1, 'saturday': 0, 'sunday': 0,
         'start_date': SERVICE_START.strftime('%Y%m%d'),
         'end_date': SERVICE_END.strftime('%Y%m%d')},
        {'service_id': 'MUV_SAB', 'monday': 0, 'tuesday': 0, 'wednesday': 0,
         'thursday': 0, 'friday': 0, 'saturday': 1, 'sunday': 0,
         'start_date': SERVICE_START.strftime('%Y%m%d'),
         'end_date': SERVICE_END.strftime('%Y%m%d')},
        {'service_id': 'MUV_DOM_FER', 'monday': 0, 'tuesday': 0, 'wednesday': 0,
         'thursday': 0, 'friday': 0, 'saturday': 0, 'sunday': 1,
         'start_date': SERVICE_START.strftime('%Y%m%d'),
         'end_date': SERVICE_END.strftime('%Y%m%d')},
    ]
    hol = holidays_range(SERVICE_START, SERVICE_END)
    cal_dates = set()
    for d, name in sorted(hol.items()):
        wd = d.weekday()  # 0=Mon
        ds = d.strftime('%Y%m%d')
        if wd <= 4:
            cal_dates.add(('MUV_UTEIS', ds, 2))
            cal_dates.add(('MUV_DOM_FER', ds, 1))
        elif wd == 5:
            cal_dates.add(('MUV_SAB', ds, 2))
            cal_dates.add(('MUV_DOM_FER', ds, 1))
        # domingo: já é MUV_DOM_FER (sem exceção)

    cal_date_rows = [{'service_id': s, 'date': d, 'exception_type': e}
                     for s, d, e in sorted(cal_dates, key=lambda x: (x[1], x[0], x[2]))]
    # verificar ausência de pares duplicados/contraditórios
    seen = {}
    for s, d, e in cal_dates:
        if (s, d) in seen:
            raise RuntimeError(f'exceção duplicada {s} {d}')
        seen[(s, d)] = e

    # --- rotas ---------------------------------------------------------------
    api_lines = {l['id']: l for l in lines_json}
    routes_out = OrderedDict()
    for key, (rid, longname) in KEY_TO_ROUTE.items():
        if rid in routes_out:
            continue
        api_id = parsed[key]['api_id']
        api_line = api_lines[api_id]
        short = api_line['lineNr']
        if key == 'L16V':
            continue
        routes_out[rid] = {
            'route_id': rid,
            'agency_id': AGENCY_ID,
            'route_short_name': short,
            'route_long_name': longname,
            'route_desc': '',
            'route_type': '3',
            'route_color': 'FFD100',
            'route_text_color': '000000',
        }

    # --- viagens e stop_times ------------------------------------------------
    trips_out = []
    stop_times_out = []
    repairs = []
    trip_counter = {}
    trip_total_by_line = {}
    for key in KEY_TO_ROUTE:
        info = parsed[key]
        rid, longname = KEY_TO_ROUTE[key]
        for day, trips in info['services'].items():
            service_id, short_service = DAY_MAP[day]
            for idx, tr in enumerate(trips, 1):
                if len(tr) < 2:
                    raise RuntimeError(f'{key}/{day} viagem {idx} tem <2 paragens')
                times = repair_trip_times(tr, key, day, idx, repairs)
                # ids
                base = f'{key.replace("-", "_")}_{short_service}'
                trip_counter[base] = trip_counter.get(base, 0) + 1
                tid = f'MUV_{base}_{trip_counter[base]:02d}'
                headsign = longname
                if key == 'L16V':
                    headsign = 'HOSPITAL » LUSTOSA / PIAGET (Variante)'
                if key == 'L4-I':
                    headsign = 'COMV » ORGENS / STO. ESTEVÃO (Circuito 1)'
                if key == 'L4-II':
                    headsign = 'COMV » ORGENS / STO. ESTEVÃO (Circuito 2)'
                trips_out.append({
                    'route_id': rid,
                    'service_id': service_id,
                    'trip_id': tid,
                    'trip_headsign': headsign,
                    'trip_short_name': short_service,
                })
                for seq, ((lab, orig_t), tmin) in enumerate(zip(tr, times), 1):
                    sid = resolve_label(lab)
                    tstr = fmt_time(tmin)
                    stop_times_out.append({
                        'trip_id': tid,
                        'arrival_time': tstr,
                        'departure_time': tstr,
                        'stop_id': sid,
                        'stop_sequence': seq,
                        'stop_headsign': '',
                        'pickup_type': 0,
                        'drop_off_type': 0,
                    })
                trip_total_by_line[key] = trip_total_by_line.get(key, 0) + 1

    # --- ficheiros GTFS ------------------------------------------------------
    os.makedirs(GTFS_DIR, exist_ok=True)
    agency = [{
        'agency_id': AGENCY_ID,
        'agency_name': 'MUV – Mobilidade Urbana de Viseu (operador Berrelhas)',
        'agency_url': 'https://muv.pt/',
        'agency_timezone': TZ,
        'agency_lang': 'pt',
    }]
    write_tsv(os.path.join(GTFS_DIR, 'agency.txt'), list(agency[0].keys()), agency)
    stop_fields = ['stop_id', 'stop_code', 'stop_name', 'stop_desc', 'stop_lat',
                   'stop_lon', 'location_type']
    write_tsv(os.path.join(GTFS_DIR, 'stops.txt'), stop_fields,
              [{k: r.get(k, '') for k in stop_fields} for r in stops_out.values()])
    route_fields = ['route_id', 'agency_id', 'route_short_name', 'route_long_name',
                    'route_desc', 'route_type', 'route_color',
                    'route_text_color']
    write_tsv(os.path.join(GTFS_DIR, 'routes.txt'), route_fields,
              list(routes_out.values()))
    trip_fields = ['route_id', 'service_id', 'trip_id', 'trip_headsign', 'trip_short_name']
    write_tsv(os.path.join(GTFS_DIR, 'trips.txt'), trip_fields, trips_out)
    st_fields = ['trip_id', 'arrival_time', 'departure_time', 'stop_id',
                 'stop_sequence', 'stop_headsign', 'pickup_type', 'drop_off_type']
    write_tsv(os.path.join(GTFS_DIR, 'stop_times.txt'), st_fields, stop_times_out)
    cal_fields = ['service_id', 'monday', 'tuesday', 'wednesday', 'thursday',
                  'friday', 'saturday', 'sunday', 'start_date', 'end_date']
    write_tsv(os.path.join(GTFS_DIR, 'calendar.txt'), cal_fields, cal_rows)
    write_tsv(os.path.join(GTFS_DIR, 'calendar_dates.txt'),
              ['service_id', 'date', 'exception_type'], cal_date_rows)

    feed_info = [{
        'feed_publisher_name': 'Compilação pessoal não oficial (GTFS MUV Viseu)',
        'feed_publisher_url': 'https://muv.pt/',
        'feed_lang': 'pt',
        'feed_start_date': SERVICE_START.strftime('%Y%m%d'),
        'feed_end_date': SERVICE_END.strftime('%Y%m%d'),
        'feed_version': FEED_VERSION,
    }]
    write_tsv(os.path.join(GTFS_DIR, 'feed_info.txt'), list(feed_info[0].keys()), feed_info)

    attributions = [
        {
            'attribution_id': 'MUV_AUTORIDADE',
            'agency_id': AGENCY_ID,
            'route_id': '', 'trip_id': '',
            'organization_name': 'Câmara Municipal de Viseu / MUV – Mobilidade Urbana de Viseu',
            'is_producer': 1, 'is_operator': 0, 'is_authority': 1,
            'attribution_url': 'https://www.cm-viseu.pt/pt/areas-servicos/mobilidade-urbana-estacionamento/tarifarios-e-horarios',
            'attribution_email': '', 'attribution_phone': '',
        },
        {
            'attribution_id': 'MUV_OPERADOR',
            'agency_id': AGENCY_ID,
            'route_id': '', 'trip_id': '',
            'organization_name': 'Berrelhas (operador)',
            'is_producer': 0, 'is_operator': 1, 'is_authority': 0,
            'attribution_url': 'https://muv.pt/',
            'attribution_email': '', 'attribution_phone': '',
        },
        {
            'attribution_id': 'COMPILACAO_PESSOAL',
            'agency_id': AGENCY_ID,
            'route_id': '', 'trip_id': '',
            'organization_name': 'Recolha pessoal não oficial (compilação GTFS)',
            'is_producer': 1, 'is_operator': 0, 'is_authority': 0,
            'attribution_url': 'https://muv.pt/',
            'attribution_email': '', 'attribution_phone': '',
        },
    ]
    attr_fields = ['attribution_id', 'agency_id', 'route_id', 'trip_id',
                   'organization_name', 'is_producer', 'is_operator', 'is_authority',
                   'attribution_url', 'attribution_email', 'attribution_phone']
    write_tsv(os.path.join(GTFS_DIR, 'attributions.txt'), attr_fields, attributions)

    # metadata de compilação
    meta = {
        'generated': dt.datetime.now().isoformat(timespec='seconds'),
        'source_pdfs_date': '2026-12-01 (em vigor desde 1 de dezembro de 2026)',
        'feed_start_date': SERVICE_START.isoformat(),
        'feed_end_date': SERVICE_END.isoformat(),
        'routes': len(routes_out),
        'stops': len(stops_out),
        'trips': len(trips_out),
        'stop_times': len(stop_times_out),
        'calendar_dates': len(cal_date_rows),
        'trips_by_line': trip_total_by_line,
        'new_stops': len(new_stop_ids),
        'repairs': repairs,
        'holidays': {d.isoformat(): n for d, n in sorted(hol.items())},
    }
    with open(os.path.join(RAW, 'build_meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)

    # zip GTFS (só ficheiros GTFS na raiz)
    gtfs_files = ['agency.txt', 'stops.txt', 'routes.txt', 'trips.txt',
                  'stop_times.txt', 'calendar.txt', 'calendar_dates.txt',
                  'feed_info.txt', 'attributions.txt']
    if os.path.exists(ZIP_PATH):
        os.remove(ZIP_PATH)
    with zipfile.ZipFile(ZIP_PATH, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in gtfs_files:
            z.write(os.path.join(GTFS_DIR, name), arcname=name)
    print(f'GTFS escrito: {ZIP_PATH}')
    print(f"rotas={len(routes_out)} paragens={len(stops_out)} viagens={len(trips_out)} "
          f"stop_times={len(stop_times_out)} calendar_dates={len(cal_date_rows)} "
          f"correções_horárias={len(repairs)}")
    print('viagens por linha:', trip_total_by_line)


if __name__ == '__main__':
    main()
