#!/usr/bin/env python3
"""Build the unofficial AveiroBus GTFS feed from extracted timetable data."""
import json, re, csv, zipfile, unicodedata, datetime
from pathlib import Path
from collections import defaultdict
import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / 'out' / 'gtfs'
OUT.mkdir(parents=True, exist_ok=True)

START = datetime.date(2026, 12, 29)
END = datetime.date(2027, 12, 31)
FEED_VERSION = '2026-12-29'

# Portuguese public holidays + Aveiro municipal holiday within validity window
HOLIDAYS = {
    datetime.date(2027, 1, 1): 'Ano Novo',
    datetime.date(2027, 3, 26): 'Sexta-feira Santa',
    datetime.date(2027, 4, 25): 'Dia da Liberdade',
    datetime.date(2027, 5, 1): 'Dia do Trabalhador',
    datetime.date(2027, 5, 12): 'Feriado municipal de Aveiro',
    datetime.date(2027, 5, 27): 'Corpo de Deus',
    datetime.date(2027, 6, 10): 'Dia de Portugal',
    datetime.date(2027, 8, 15): 'Assunção de Nossa Senhora',
    datetime.date(2027, 10, 5): 'Implantação da República',
    datetime.date(2027, 11, 1): 'Todos os Santos',
    datetime.date(2027, 12, 1): 'Restauração da Independência',
    datetime.date(2027, 12, 8): 'Imaculada Conceição',
    datetime.date(2027, 12, 25): 'Natal',
}

# Approximate school-year periods within validity (docs note exact school calendar not published)
SCHOOL_PERIODS = [
    (datetime.date(2026, 12, 29), datetime.date(2027, 6, 30)),
    (datetime.date(2027, 9, 1), datetime.date(2027, 12, 31)),
]

def in_school(d):
    return any(a <= d <= b for a, b in SCHOOL_PERIODS)

def daterange(a, b):
    d = a
    while d <= b:
        yield d
        d += datetime.timedelta(days=1)

def ymd(d):
    return d.strftime('%Y%m%d')

# ---------- stop normalisation (imported logic) ----------
import importlib.util
spec = importlib.util.spec_from_file_location('cs', BASE / 'scripts' / 'canonical_stops.py')
cs = importlib.util.module_from_spec(spec); spec.loader.exec_module(cs)
canon = cs.canon

ROUTES = [
    ('1',  '1',  'Cacia (EB23 Rio Novo Príncipe) | Sarrazola | Aveiro', 3),
    ('2',  '2',  'Monte Cacia (por JF Cacia) | Aveiro | Aradas', 3),
    ('3',  '3',  'Cacia - EB23 Rio Novo do Príncipe | Taboeira | Aveiro', 3),
    ('4',  '4',  'Carregal | Eixo | Aveiro', 3),
    ('5',  '5',  'Colégio D. José I | Aveiro (via Solposto)', 3),
    ('6',  '6',  'Escolas Velhas Oliveirinha | Aveiro', 3),
    ('7',  '7',  'Colégio D. José I | Aveiro (via Quinta do Torto)', 3),
    ('8',  '8',  'São Bento | Mamodeiro | Aveiro', 3),
    ('10', '10', 'Verba | Nariz | Aveiro', 3),
    ('11', '11', 'Terminal Rodoviário | Universidade Crasto', 3),
    ('12', '12', 'Verba | Nariz | EB23 Castro Matoso', 3),
    ('AZ', 'Azul', 'Linha Centro Azul', 3),
    ('VD', 'Verde', 'Linha Centro Verde', 3),
    ('13', '13', 'Aveiro | Forte da Barra (Ferry) | São Jacinto', 4),
]
ROUTE_LONG = {r[0]: r[2] for r in ROUTES}

def slug(s):
    s = unicodedata.normalize('NFD', s.lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    s = re.sub(r'[^a-z0-9]+', '_', s).strip('_')
    return s or 'stop'

def parse_hm(t):
    h, m = t.split(':')[:2]
    return int(h) * 60 + int(m)

def normalize_trip_times(times):
    """Normalise HH:MM list to HH:MM:SS, converting after-midnight times to 24+."""
    out = []
    prev = None
    offset = 0
    for t in times:
        mins = parse_hm(t)
        if prev is not None and mins < prev % 1440 and (mins + 1440 - prev) <= 6 * 60:
            offset += 1440
        # simpler: if mins + offset < previous absolute minute and gap < 6h, add 1440
        absmin = mins + offset
        if prev is not None and absmin < prev and (prev - absmin) <= 6 * 60:
            offset += 1440
            absmin += 1440
        hh = absmin // 60
        mm = absmin % 60
        out.append(f'{hh:02d}:{mm:02d}:00')
        prev = absmin
    return out

def detect_colored_columns(page, block):
    im = np.array(Image.open(BASE / 'out' / 'preview' / f'm{page}.png').convert('RGB')).astype(int)
    H, W, _ = im.shape
    factor = W / 3508
    colored = {}
    for j, c in enumerate(block['col_centers']):
        best = (0.0, None)
        for row in block['rows']:
            x0 = max(0, int((c - 40) * factor)); x1 = min(W, int((c + 40) * factor))
            y0 = max(0, int((row['yc'] - 16) * factor)); y1 = min(H, int((row['yc'] + 16) * factor))
            patch = im[y0:y1, x0:x1].reshape(-1, 3)
            sat = patch.max(axis=1) - patch.min(axis=1)
            frac = float((sat > 35).mean())
            if frac > best[0]:
                sel = patch[patch.mean(axis=1) > 90]
                med = np.median(sel if len(sel) else patch, axis=0)
                best = (frac, tuple(int(v) for v in med))
        if best[0] > 0.25:
            colored[j] = {'frac': round(best[0], 2), 'rgb': best[1]}
    return colored

def main():
    # ---- collect trips ----
    trips = []  # dicts: line, direction, service_id, headsign, stops, times, source
    raw = json.loads((BASE / 'out' / 'raster_fixed.json').read_text())
    pages = {'6': '1', '7': '2', '8': '3', '9': '4', '10': '5', '11': '6',
             '12': '7', '13': '8', '14': '10'}

    for pg, line in pages.items():
        for bi, block in enumerate(raw[pg]['blocks']):
            colored = detect_colored_columns(pg, block)
            groups = block['col_group']
            for ti, trip in enumerate(block['trips']):
                j = trip['col']
                stops = [canon(s) for s in trip['stops']]
                times = normalize_trip_times(trip['times'])
                if len(stops) < 2 or len(times) != len(stops):
                    print('WARN short trip', line, bi, j, len(stops), len(times)); continue
                dt = groups[j]
                if dt == 'weekend_holiday':
                    svc = 'fim_semana'
                elif j in colored:
                    svc = 'util_escolar'
                else:
                    svc = 'util'
                trips.append({
                    'line': line, 'block': bi, 'col': j,
                    'direction': bi,
                    'service_id': svc,
                    'headsign': stops[-1],
                    'stops': stops, 'times': times,
                    'source': f'media_{pg}.pdf',
                })

    # ---- vector schedules (11, AZ, VD, 13) ----
    vec = json.loads((BASE / 'out' / 'vector_schedules.json').read_text())
    vec_pages = {'11': 15, 'AZ': 17, 'VD': 18, '13': 19}
    for code in ('11', 'AZ', 'VD', '13'):
        for bi, b in enumerate(vec[code]):
            daytype = b['daytype']
            if code == '11':
                if daytype == 'weekday_except_august':
                    svc = 'util_excepto_agosto'
                elif daytype == 'sunday_holiday_school_period':
                    svc = 'domingo_feriado_escolar'
                else:
                    raise ValueError(daytype)
                direction = 0 if b.get('direction') == 'A' else 1
            elif code in ('AZ', 'VD'):
                svc = 'util' if daytype == 'weekday' else 'fim_semana'
                direction = 0
            else:  # 13
                svc = 'util' if daytype == 'weekday' else 'fim_semana'
                direction = 0 if b['direction'].startswith('S. JACINTO') else 1
            stops = [canon(s) for s in b['stops']]
            for ci, col in enumerate(b['columns']):
                # col is list of times per stop in order
                times = normalize_trip_times(col)
                if len(times) != len(stops):
                    print('WARN vec mismatch', code, bi, len(times), len(stops)); continue
                headsign = stops[-1]
                if code == 'AZ':
                    headsign = 'Circular (Linha Centro Azul)'
                elif code == 'VD':
                    headsign = 'Circular (Linha Centro Verde)'
                trips.append({
                    'line': code, 'block': bi, 'col': ci,
                    'direction': direction,
                    'service_id': svc,
                    'headsign': headsign,
                    'stops': stops, 'times': times,
                    'source': f'media_{vec_pages[code]}.pdf',
                })

    # ---- manual L12 ----
    l12 = json.loads((BASE / 'out' / 'manual_l12.json').read_text())
    svc_map = {'school_all': 'util_escolar', 'school_4_6': 'util_escolar_4_6',
               'school_2_3_5': 'util_escolar_2_3_5'}
    for bi, t in enumerate(l12['trips']):
        stops = [canon(s) for s in t['stops']]
        times = normalize_trip_times(t['times'])
        trips.append({
            'line': '12', 'block': t['direction'], 'col': bi,
            'direction': t['direction'],
            'service_id': svc_map[t['service']],
            'headsign': t['headsign'],
            'stops': stops, 'times': times,
            'source': 'media_16.pdf',
        })

    print('total trips', len(trips))

    # ---- stops & coordinates ----
    coords = json.loads((BASE / 'out' / 'stop_coords.json').read_text())
    all_stop_names = []
    for t in trips:
        for s in t['stops']:
            if s not in all_stop_names:
                all_stop_names.append(s)
    missing_coords = [s for s in all_stop_names if s not in coords]
    if missing_coords:
        raise SystemExit(f'missing coords for {missing_coords}')
    # deterministic stop_id
    used_ids = set()
    stop_id_map = {}
    for s in sorted(all_stop_names):
        sid = 'S_' + slug(s)
        base = sid; k = 2
        while sid in used_ids:
            sid = f'{base}_{k}'; k += 1
        used_ids.add(sid)
        stop_id_map[s] = sid

    # ---- routes ----
    routes = ROUTES

    # ---- write txt files ----
    def write_csv(name, header, rows):
        with open(OUT / name, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)

    write_csv('agency.txt',
              ['agency_id', 'agency_name', 'agency_url', 'agency_timezone', 'agency_lang'],
              [['AVB', 'AveiroBus (Recolha pessoal não oficial)', 'https://aveirobus.pt', 'Europe/Lisbon', 'pt']])

    stop_rows = []
    for s in sorted(all_stop_names):
        c = coords[s]
        stop_rows.append([stop_id_map[s], s, f'{c["lat"]:.6f}', f'{c["lon"]:.6f}'])
    write_csv('stops.txt', ['stop_id', 'stop_name', 'stop_lat', 'stop_lon'], stop_rows)

    route_rows = [[rid, 'AVB', short, longname, rtype] for rid, short, longname, rtype in routes]
    write_csv('routes.txt', ['route_id', 'agency_id', 'route_short_name', 'route_long_name', 'route_type'], route_rows)

    # calendar base
    # service definitions
    cal = []  # service_id, mon..sun, start, end
    # regular
    cal.append(['util', 1, 1, 1, 1, 1, 0, 0, ymd(START), ymd(END)])
    cal.append(['fim_semana', 0, 0, 0, 0, 0, 1, 1, ymd(START), ymd(END)])
    cal.append(['util_escolar', 1, 1, 1, 1, 1, 0, 0, ymd(START), ymd(END)])
    cal.append(['util_escolar_4_6', 0, 0, 1, 0, 1, 0, 0, ymd(START), ymd(END)])
    cal.append(['util_escolar_2_3_5', 1, 1, 0, 1, 0, 0, 0, ymd(START), ymd(END)])
    cal.append(['util_excepto_agosto', 1, 1, 1, 1, 1, 0, 0, ymd(START), ymd(END)])
    cal.append(['domingo_feriado_escolar', 0, 0, 0, 0, 0, 0, 1, ymd(START), ymd(END)])
    write_csv('calendar.txt',
              ['service_id', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday',
               'saturday', 'sunday', 'start_date', 'end_date'], cal)

    # calendar_dates exceptions
    exc = {}  # (service_id, date) -> exception_type
    def add_exc(svc, d, typ):
        key = (svc, d)
        # don't add duplicate
        exc[key] = typ

    all_weekdays = lambda d: d.weekday() < 5
    for d in daterange(START, END):
        is_hol = d in HOLIDAYS
        wd = d.weekday()  # Mon=0..Sun=6
        # util: remove public holidays (weekdays; if weekend doesn't matter)
        if wd < 5 and is_hol:
            add_exc('util', d, 2)
        # fim_semana: add public holidays that are not Sat/Sun
        if is_hol and wd < 5:
            add_exc('fim_semana', d, 1)
        # util_escolar: remove all weekdays outside school periods and public holidays
        if wd < 5 and (not in_school(d) or is_hol):
            add_exc('util_escolar', d, 2)
        # util_escolar_4_6 (Wed/Fri) & 2_3_5 (Mon/Tue/Thu)
        if wd in (2, 4) and (not in_school(d) or is_hol):
            add_exc('util_escolar_4_6', d, 2)
        if wd in (0, 1, 3) and (not in_school(d) or is_hol):
            add_exc('util_escolar_2_3_5', d, 2)
        # util_excepto_agosto: remove August weekdays and holidays
        if wd < 5 and (d.month == 8 or is_hol):
            add_exc('util_excepto_agosto', d, 2)
        # domingo_feriado_escolar: active Sundays in school period (from 2nd Sunday Sep)
        if wd == 6:
            # outside school period or before 2nd Sunday of September -> remove
            second_sun_sep = None
            if d.month == 9:
                sundays = [x for x in range(1, 15) if datetime.date(d.year, 9, x).weekday() == 6]
                second_sun_sep = datetime.date(d.year, 9, sundays[1]) if len(sundays) >= 2 else datetime.date(d.year, 9, 14)
            if (not in_school(d)) or (d.month == 9 and d < second_sun_sep):
                add_exc('domingo_feriado_escolar', d, 2)
        # domingo_feriado_escolar: add Monday holidays within school period
        if wd == 0 and is_hol and in_school(d):
            add_exc('domingo_feriado_escolar', d, 1)

    # if same key got both add/remove, remove wins? Check conflicts
    exc_rows = [[svc, ymd(d), typ] for (svc, d), typ in sorted(exc.items(), key=lambda kv: (kv[0][0], kv[0][1]))]
    write_csv('calendar_dates.txt', ['service_id', 'date', 'exception_type'], exc_rows)

    # trips and stop_times
    trip_rows = []
    st_rows = []
    # assign unique trip ids
    for idx, t in enumerate(trips):
        line = t['line']
        trip_id = f'L{line}_B{t["block"]}_C{t["col"]:02d}'
        # ensure unique
        t['trip_id'] = trip_id
        trip_rows.append([line, t['service_id'], trip_id, t['headsign'], str(t['direction'])])
        for seq, (s, tm) in enumerate(zip(t['stops'], t['times']), 1):
            st_rows.append([trip_id, tm, tm, stop_id_map[s], str(seq)])
    # check duplicate trip ids
    ids = [r[2] for r in trip_rows]
    if len(ids) != len(set(ids)):
        raise SystemExit('duplicate trip ids')
    write_csv('trips.txt', ['route_id', 'service_id', 'trip_id', 'trip_headsign', 'direction_id'], trip_rows)
    write_csv('stop_times.txt', ['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence'], st_rows)

    write_csv('feed_info.txt',
              ['feed_publisher_name', 'feed_publisher_url', 'feed_lang',
               'feed_start_date', 'feed_end_date', 'feed_version', 'feed_contact_url'],
              [['Recolha pessoal não oficial — AveiroBus (a partir de aveirobus.pt)',
                'https://aveirobus.pt/circuito-urbano', 'pt', ymd(START), ymd(END), FEED_VERSION,
                'https://aveirobus.pt/circuito-urbano']])

    write_csv('attributions.txt',
              ['attribution_id', 'agency_id', 'organization_name',
               'attribution_url', 'is_producer', 'is_operator', 'is_authority'],
              [['AVB_SOURCE', 'AVB', 'AveiroBus / Transdev', 'https://aveirobus.pt/circuito-urbano',
                '1', '1', '0']])

    # stats
    by_line = defaultdict(lambda: {'trips': 0, 'stops': set(), 'services': set()})
    for t in trips:
        bl = by_line[t['line']]
        bl['trips'] += 1
        bl['stops'].update(t['stops'])
        bl['services'].add(t['service_id'])
    stats = {
        'generated': datetime.date.today().isoformat(),
        'feed_start': ymd(START), 'feed_end': ymd(END),
        'lines': {k: {'trips': v['trips'], 'stops': len(v['stops']),
                      'services': sorted(v['services'])} for k, v in sorted(by_line.items())},
        'total_trips': len(trips),
        'total_stops': len(stop_rows),
        'total_stop_times': len(st_rows),
        'calendar_dates': len(exc_rows),
    }
    (BASE / 'out' / 'stats.json').write_text(json.dumps(stats, ensure_ascii=False, indent=1))
    print('wrote', OUT)
    print('stops', len(stop_rows), 'routes', len(route_rows), 'trips', len(trip_rows), 'stop_times', len(st_rows))
    for k, v in stats['lines'].items():
        print(' ', k, v)

    # zip
    zip_path = BASE / 'out' / 'aveirobus-gtfs-2026-12-29.zip'
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.glob('*.txt')):
            z.write(p, p.name)
    print('zip', zip_path)

if __name__ == '__main__':
    main()
