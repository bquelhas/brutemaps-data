#!/usr/bin/env python3
"""Build the unofficial personal Mobicab (Castelo Branco) GTFS feed.

Sources:
  * raw/parsed_schedules.json — 21 official PDF timetables from mocab.pt/horarios/
  * raw/mcb_stops.json — official stop coordinates from https://mcb.elevensystems.pt/api/stops
  * raw/mobicab_lines.json — route names from mocab.pt/horarios/
Personal, unofficial compilation; not affiliated with Mobicab / Rodonorte.
"""
import csv
import datetime
import json
import os
import re
import unicodedata
import zipfile
from collections import defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'raw')
OUT = os.path.join(BASE, 'out', 'gtfs')
ZIP = os.path.join(BASE, 'mobicab.zip')

START = datetime.date(2026, 12, 30)
END = datetime.date(2027, 12, 31)
FEED_VERSION = '2026-12-30'

HOLIDAYS = {
    datetime.date(2027, 1, 1): 'Ano Novo',
    datetime.date(2027, 3, 26): 'Sexta-feira Santa',
    datetime.date(2027, 4, 25): 'Dia da Liberdade',
    datetime.date(2027, 5, 1): 'Dia do Trabalhador',
    datetime.date(2027, 5, 27): 'Corpo de Deus',
    datetime.date(2027, 6, 10): 'Dia de Portugal',
    datetime.date(2027, 8, 15): 'Assunção de Nossa Senhora',
    datetime.date(2027, 10, 5): 'Implantação da República',
    datetime.date(2027, 11, 1): 'Todos os Santos',
    datetime.date(2027, 12, 1): 'Restauração da Independência',
    datetime.date(2027, 12, 8): 'Imaculada Conceição',
    datetime.date(2027, 12, 25): 'Natal',
}

SCHOOL_TERMS = [
    (datetime.date(2026, 9, 11), datetime.date(2026, 12, 15)),
    (datetime.date(2027, 1, 4), datetime.date(2027, 3, 19)),
    (datetime.date(2027, 4, 5), datetime.date(2027, 6, 11)),
    (datetime.date(2027, 9, 13), datetime.date(2027, 12, 17)),
]
SCHOOL_BREAKS = [
    (datetime.date(2026, 12, 16), datetime.date(2026, 12, 31)),
    (datetime.date(2027, 2, 8), datetime.date(2027, 2, 10)),
    (datetime.date(2027, 3, 22), datetime.date(2027, 4, 2)),
    (datetime.date(2027, 12, 20), datetime.date(2027, 12, 31)),
]


def norm_name(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper()
    return re.sub(r'\s+', ' ', s).strip()


def is_holiday(d):
    return d in HOLIDAYS


def in_ranges(d, ranges):
    return any(a <= d <= b for a, b in ranges)


def is_school_day(d):
    if d.weekday() >= 5 or is_holiday(d):
        return False
    if not in_ranges(d, SCHOOL_TERMS):
        return False
    return not in_ranges(d, SCHOOL_BREAKS)


def second_saturday(d):
    return d.weekday() == 5 and 8 <= d.day <= 14


def market_day(d, route_code):
    if is_holiday(d):
        return False
    if route_code == '105':
        # Sarzedas monthly market: 2nd Saturday of each month (see README)
        return second_saturday(d)
    # Castelo Branco weekly street market: every Monday
    return d.weekday() == 0


def day_label_ok(label, d, route_code):
    wd = d.weekday()
    if label == 'Dias úteis':
        return wd < 5 and not is_holiday(d)
    if label == 'Sábados':
        return wd == 5 and not is_holiday(d)
    if label == 'Domingos':
        return wd == 6
    if label == 'Domingos ou feriados':
        return wd == 6 or is_holiday(d)
    if label == 'Domingos ou 2ª se feriado':
        return wd == 6 or (wd == 0 and is_holiday(d))
    if label == 'Dias Mercado (expeto feriados)':
        return market_day(d, route_code)
    if label == 'Terças, Quartas, Quintas, Sextas (expeto feriados)':
        return 1 <= wd <= 4 and not is_holiday(d)
    if label == 'Segundas, Terças, Quartas, Quintas, Sextas, Sábados (expeto feriados)':
        return 0 <= wd <= 5 and not is_holiday(d)
    if label == 'Terças, Quartas, Quintas, Sextas, Sábados (expeto feriados)':
        return 1 <= wd <= 5 and not is_holiday(d)
    raise ValueError(f'unknown day label {label!r}')


def code_ok(code, d):
    if code == 'A':
        return True
    if code in ('PE', 'FPE'):
        return is_school_day(d) if code == 'PE' else (not is_school_day(d))
    if code == 'I':
        return d.month not in (7, 8)
    if code == 'V':
        return d.month in (7, 8)
    if code == 'V1':
        return d.month == 7
    if code == 'V2':
        return d.month == 8
    if code == 'V1/V2':
        return d.month in (7, 8)
    if code == 'BF':
        return False
    raise ValueError(f'unknown code {code!r}')


def service_dates(code, label, route_code):
    out = []
    d = START
    while d <= END:
        if code_ok(code, d) and day_label_ok(label, d, route_code):
            out.append(d)
        d += datetime.timedelta(days=1)
    return out


def write_csv(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


LABEL_SLUG = {
    'Dias úteis': 'UT',
    'Sábados': 'SAB',
    'Domingos': 'DOM',
    'Domingos ou feriados': 'DOMFER',
    'Domingos ou 2ª se feriado': 'DOM2FER',
    'Dias Mercado (expeto feriados)': 'MER',
    'Terças, Quartas, Quintas, Sextas (expeto feriados)': 'TQFS',
    'Segundas, Terças, Quartas, Quintas, Sextas, Sábados (expeto feriados)': 'STQFS',
    'Terças, Quartas, Quintas, Sextas, Sábados (expeto feriados)': 'TQFSB',
}


def time_secs(t, day_off=0):
    hh, mm = map(int, t.split(':'))
    return (hh + day_off) * 3600 + mm * 60


def fmt_time(s):
    return f'{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}'


def main():
    parsed = json.load(open(os.path.join(RAW, 'parsed_schedules.json'), encoding='utf-8'))
    stops_api = json.load(open(os.path.join(RAW, 'mcb_stops.json'), encoding='utf-8'))
    lines_meta = {x['code']: x for x in json.load(open(os.path.join(RAW, 'mobicab_lines.json'), encoding='utf-8'))}

    api_by_norm = defaultdict(list)
    for s in stops_api:
        api_by_norm[norm_name(s['name'])].append(s)
    for k in api_by_norm:
        api_by_norm[k].sort(key=lambda s: int(s['id']) if str(s['id']).isdigit() else s['id'])

    # Overrides / aliases for six PDF stop names absent from the platform stop list.
    # Terminal Rodoviário (C.C. Transportes) A/B/C: OSM nodes with MOBICAB network, local_ref A/B/C.
    # R. Eugenia Martins = R. EUGENIA LIMA na API.
    # ZI - Rua R: ausente da API; coordenada estimada a meio entre ZI - Rua D e ZI - Rua I.
    aliases = {
        'R. EUGENIA MARTINS A': 'R. EUGENIA LIMA A',
        'R. EUGENIA MARTINS B': 'R. EUGENIA LIMA B',
    }
    overrides = {
        'C.C. TRANSPORTES A': ('TERM_A', 39.8190168, -7.4884241,
                               'Terminal Rodoviário de Castelo Branco, cais A (OSM node 9883565757, rede MOBICAB); ausente da API /api/stops'),
        'C.C. TRANSPORTES B': ('TERM_B', 39.8188668, -7.4892370,
                               'Terminal Rodoviário de Castelo Branco, cais B (OSM node 9883565758, rede MOBICAB); ausente da API /api/stops'),
        'C.C. TRANSPORTES C': ('TERM_C', 39.8186659, -7.4892306,
                               'Terminal Rodoviário de Castelo Branco, cais C (OSM node 4229967281, rede MOBICAB); ausente da API /api/stops'),
        'ZI - RUA R': ('ZI_RUA_R', 39.8066555, -7.531082,
                       'Paragem ausente da API; coordenada estimada a meio entre ZI - Rua D e ZI - Rua I (ver README)'),
    }

    stop_meta = {}
    stop_rows = []
    for doc in parsed['docs']:
        for sec in doc['sections']:
            for r in sec['rows']:
                nm = r['name'].strip()
                key = norm_name(nm)
                if key in aliases:
                    key = norm_name(aliases[key])
                if key in overrides:
                    oid, lat, lon, desc = overrides[key]
                    sid = 'MCB_' + oid
                    if sid not in stop_meta:
                        stop_meta[sid] = (nm, lat, lon, desc)
                elif key in api_by_norm:
                    s = api_by_norm[key][0]
                    sid = 'MCB_' + str(s['id'])
                    desc = ''
                    if key in (norm_name('R. EUGENIA LIMA A'), norm_name('R. EUGENIA LIMA B')) and \
                       nm.upper().replace('EUGENIA MARTINS', 'EUGENIA LIMA') != s['name'].upper():
                        desc = 'Alias da API: ' + s['name']
                    if sid not in stop_meta:
                        stop_meta[sid] = (nm, s['position']['lat'], s['position']['lon'], desc)
                else:
                    raise SystemExit(f'Unresolved stop: {nm!r}')
                r['stop_id'] = sid
    for sid, (name, lat, lon, desc) in sorted(stop_meta.items()):
        stop_rows.append([sid, name, desc, f'{lat:.7f}', f'{lon:.7f}', '', '0', '', 'Europe/Lisbon', '0'])

    route_rows = []
    trip_rows = []
    stop_time_rows = []
    service_cache = {}
    service_meta = {}
    used_services = set()
    warnings = []

    for doc in parsed['docs']:
        short = doc['code']
        meta = lines_meta.get(short, {})
        long_name = meta.get('name') or short
        route_id = f'MCB_{short}'
        rapi = next((x for x in json.load(open(os.path.join(RAW, 'mcb_routes.json'), encoding='utf-8'))
                     if str(x['id']) == short), {})
        color = rapi.get('color', '00ABED')
        if not re.match(r'^[0-9A-Fa-f]{6}$', color or ''):
            color = '00ABED'
        cr, cg, cb = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)
        text_color = '000000' if (0.299 * cr + 0.587 * cg + 0.114 * cb) > 150 else 'FFFFFF'
        route_rows.append([route_id, 'MCB', short, long_name, '', '3', '', color, text_color])
        for sec in doc['sections']:
            direction = sec['direction']
            rows = sec['rows']
            for blk in sec['blocks']:
                label = blk['day_label']
                for ci, code in zip(blk['cols_idx'], blk['codes']):
                    if code is None:
                        warnings.append(f'{short}: col {ci} no code')
                        continue
                    # build stop list for this column
                    stops = []
                    for r in rows:
                        cell = r['cells'][ci]
                        if cell and re.match(r'^\d{1,2}:\d{2}$', cell):
                            stops.append((r['stop_id'], cell, r['name']))
                    if not stops:
                        continue
                    # service calendar key; season I/V affect dates
                    dates = tuple(service_dates(code, label, short))
                    if not dates:
                        warnings.append(f'{short}: {code} {label!r} has no dates')
                        continue
                    svc_key = (code, LABEL_SLUG[label], 'SAR' if short == '105' and 'Mercado' in label else 'MON')
                    svc_id = f'MCB_{svc_key[0]}_{svc_key[1]}' + (f'_{svc_key[2]}' if svc_key[2] == 'SAR' else '')
                    if svc_id not in service_cache:
                        service_cache[svc_id] = dates
                        service_meta[svc_id] = (code, label)
                    used_services.add(svc_id)
                    trip_id = f'MCB_{short}_{direction}_{code.replace("/", "")}_{len(trip_rows)+1:05d}'
                    headsign = stops[-1][2].strip() if stops else long_name
                    trip_rows.append([route_id, svc_id, trip_id, headsign, str(direction), ''])
                    # normalise times (after-midnight wrap)
                    day_off = 0
                    prev = -1
                    for seq, (sid, t, nm) in enumerate(stops, 1):
                        secs = time_secs(t, day_off)
                        if secs < prev:
                            alt = time_secs(t, day_off + 24)
                            if alt >= prev:
                                day_off += 24
                                secs = alt
                            else:
                                warnings.append(f'{short} {trip_id}: time back {nm} {t}')
                        prev = max(prev, secs)
                        stop_time_rows.append([trip_id, fmt_time(secs), fmt_time(secs), sid, str(seq),
                                               '', '0', '0', '', '1'])

    # calendar.txt + calendar_dates.txt
    cal_rows = []
    cal_date_rows = []
    for svc_id in sorted(used_services):
        dates = service_cache[svc_id]
        dset = set(dates)
        dmin, dmax = dates[0], dates[-1]
        mask = [0] * 7
        for d in dates:
            mask[d.weekday()] = 1
        cal_rows.append([svc_id] + [str(x) for x in mask] + [dmin.strftime('%Y%m%d'), dmax.strftime('%Y%m%d')])
        d = dmin
        while d <= dmax:
            if mask[d.weekday()] and d not in dset:
                cal_date_rows.append([svc_id, d.strftime('%Y%m%d'), '2'])
            d += datetime.timedelta(days=1)
    cal_date_rows.sort(key=lambda r: (r[0], r[1]))

    os.makedirs(OUT, exist_ok=True)
    write_csv(os.path.join(OUT, 'agency.txt'),
              ['agency_id', 'agency_name', 'agency_url', 'agency_timezone', 'agency_lang', 'agency_phone'],
              [['MCB', 'Mobicab — Castelo Branco (recolha pessoal não oficial)',
                'https://mobicab.pt/', 'Europe/Lisbon', 'pt', '272247808']])
    write_csv(os.path.join(OUT, 'stops.txt'),
              ['stop_id', 'stop_name', 'stop_desc', 'stop_lat', 'stop_lon', 'zone_id',
               'location_type', 'parent_station', 'stop_timezone', 'wheelchair_boarding'],
              stop_rows)
    write_csv(os.path.join(OUT, 'routes.txt'),
              ['route_id', 'agency_id', 'route_short_name', 'route_long_name', 'route_desc',
               'route_type', 'route_url', 'route_color', 'route_text_color'], route_rows)
    write_csv(os.path.join(OUT, 'trips.txt'),
              ['route_id', 'service_id', 'trip_id', 'trip_headsign', 'direction_id', 'block_id'],
              trip_rows)
    write_csv(os.path.join(OUT, 'stop_times.txt'),
              ['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence',
               'stop_headsign', 'pickup_type', 'drop_off_type', 'shape_dist_traveled', 'timepoint'],
              stop_time_rows)
    write_csv(os.path.join(OUT, 'calendar.txt'),
              ['service_id', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday',
               'start_date', 'end_date'], cal_rows)
    write_csv(os.path.join(OUT, 'calendar_dates.txt'),
              ['service_id', 'date', 'exception_type'], cal_date_rows)
    write_csv(os.path.join(OUT, 'feed_info.txt'),
              ['feed_publisher_name', 'feed_publisher_url', 'feed_lang', 'feed_start_date', 'feed_end_date',
               'feed_version', 'feed_contact_url'],
              [['Recolha pessoal não oficial — Mobicab Castelo Branco (brutemaps-data)',
                'https://github.com/bquelhas/brutemaps-data/tree/main/gtfs/mobicab',
                'pt', START.strftime('%Y%m%d'), END.strftime('%Y%m%d'), FEED_VERSION,
                'https://github.com/bquelhas/brutemaps-data/issues']])
    write_csv(os.path.join(OUT, 'attributions.txt'),
              ['organization_name', 'is_producer', 'is_operator', 'is_authority', 'attribution_url', 'attribution_email', 'attribution_phone'],
              [['Mobicab / Rodonorte Castelo Branco (horários publicados em mocab.pt)',
                '1', '1', '0', 'https://mobicab.pt/', 'mobicab@rodonorte.pt', '272247808']])

    with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(OUT)):
            if fn.endswith('.txt'):
                info = zipfile.ZipInfo(fn, date_time=(2026, 12, 30, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, open(os.path.join(OUT, fn), 'rb').read())

    print('routes', len(route_rows), 'stops', len(stop_rows), 'trips', len(trip_rows),
          'stop_times', len(stop_time_rows), 'services', len(cal_rows),
          'calendar_dates', len(cal_date_rows), 'warnings', len(warnings))
    for w in warnings[:30]:
        print('WARN', w)


if __name__ == '__main__':
    main()
