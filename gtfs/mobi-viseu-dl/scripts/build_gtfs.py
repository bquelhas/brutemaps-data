#!/usr/bin/env python3
"""Build the unofficial personal MobiViseuDãoLafões (VDL) GTFS feed.

Sources:
  * raw/parsed_schedules.json — timetables parsed from the 167 official PDFs
    listed by https://vdl.elevensystems.pt/api/cms/Schedules/Career
  * raw/stops.json — official stop registry/coordinates from https://vdl.elevensystems.pt/api/stops
  * raw/routes.json, raw/cms_schedules.json — route metadata

The feed is a personal, unofficial compilation (not endorsed by VDL Mobilidade,
Transdev, CIM Viseu Dão Lafões or Eleven Systems). Dates are modelled for
2026-12-30 .. 2027-12-31 using the official Portuguese 2026/27 and 2027/28
school calendars (Despacho n.º 8368/2024, as amended).
"""
import csv
import datetime
import json
import math
import os
import re
import unicodedata
import zipfile
from collections import defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'raw')
OUT = os.path.join(BASE, 'out', 'gtfs')
ZIP = os.path.join(BASE, 'mobi-viseu-dl.zip')

START = datetime.date(2026, 12, 30)
END = datetime.date(2027, 12, 31)
FEED_VERSION = '2026-12-30'

# National public holidays (continental Portugal) inside the validity window.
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

# Official school terms (Despacho n.º 8368/2024; secondary 2026 start 21 Sep but
# the network serves all levels and the second/third terms are identical).
SCHOOL_TERMS = [
    (datetime.date(2026, 9, 11), datetime.date(2026, 12, 15)),
    (datetime.date(2027, 1, 4), datetime.date(2027, 3, 19)),
    (datetime.date(2027, 4, 5), datetime.date(2027, 6, 11)),  # last day for 5.º-8.º/10.º
    (datetime.date(2027, 9, 13), datetime.date(2027, 12, 17)),
]
SCHOOL_BREAKS = [
    (datetime.date(2026, 12, 16), datetime.date(2026, 12, 31)),
    (datetime.date(2027, 2, 8), datetime.date(2027, 2, 10)),
    (datetime.date(2027, 3, 22), datetime.date(2027, 4, 2)),
    (datetime.date(2027, 12, 20), datetime.date(2027, 12, 31)),
]
SCHOOL_TERMS_CONSERVATIVE = SCHOOL_TERMS

WEEKDAY_DIGIT = {'2': 0, '3': 1, '4': 2, '5': 3, '6': 4}
MARKET_ANCHOR = datetime.date(2027, 1, 4)  # fortnightly Monday market in Aguiar da Beira


def norm_name(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper()
    return re.sub(r'\s+', ' ', s).strip()


def in_ranges(d, ranges):
    return any(a <= d <= b for a, b in ranges)


def is_public_holiday(d):
    return d in HOLIDAYS


def is_weekday(d):
    return d.weekday() < 5


def is_school_day(d):
    if not is_weekday(d) or is_public_holiday(d):
        return False
    if not in_ranges(d, SCHOOL_TERMS_CONSERVATIVE):
        return False
    return not in_ranges(d, SCHOOL_BREAKS)


def is_school_holiday_weekday(d):
    return is_weekday(d) and not is_public_holiday(d) and not is_school_day(d)


def market_monday(d):
    return d.weekday() == 0 and (d - MARKET_ANCHOR).days % 14 == 0


def parse_weekdays(suffix):
    if suffix == 'U':
        return {0, 1, 2, 3, 4}
    if suffix == 'S':
        return {5}
    days = set()
    for ch in suffix:
        if ch not in WEEKDAY_DIGIT:
            raise ValueError(f'unsupported weekday suffix {suffix}')
        days.add(WEEKDAY_DIGIT[ch])
    return days


def service_dates(code):
    month = None
    if code == 'AGO-3':
        days = {1}
        filt = lambda d: d.month == 8
    elif code == 'XAGO-U':
        days = parse_weekdays('U')
        filt = lambda d: d.month != 8
    elif 'MAGB' in code:
        days = {0}
        if code == 'A-MAGB':
            filt = lambda d: market_monday(d)
        elif code == 'E-MAGB':
            filt = lambda d: market_monday(d) and is_school_day(d)
        elif code == 'FE-MAGB':
            filt = lambda d: market_monday(d) and is_school_holiday_weekday(d)
        elif code == 'E-XMAGB':
            filt = lambda d: (not market_monday(d)) and is_school_day(d)
        else:
            raise ValueError(f'unknown market code {code}')
    else:
        prefix, suffix = code.split('-', 1)
        days = parse_weekdays(suffix)
        if prefix == 'A':
            filt = lambda d: True
        elif prefix == 'E':
            filt = lambda d: is_school_day(d)
        elif prefix == 'FE':
            filt = lambda d: is_school_holiday_weekday(d)
        elif prefix == 'EIMP':
            months = {1, 3, 5, 9, 11}
            filt = lambda d: is_school_day(d) and d.month in months
        elif prefix == 'EPAR':
            months = {2, 4, 6, 10, 12}
            filt = lambda d: is_school_day(d) and d.month in months
        else:
            raise ValueError(f'unknown service prefix in {code}')
    out = []
    d = START
    while d <= END:
        if d.weekday() in days and not is_public_holiday(d) and filt(d):
            out.append(d)
        d += datetime.timedelta(days=1)
    return sorted(set(out))


def write_csv(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    parsed = json.load(open(os.path.join(RAW, 'parsed_schedules.json'), encoding='utf-8'))
    stops_api = json.load(open(os.path.join(RAW, 'stops.json'), encoding='utf-8'))
    routes_api = {r['id']: r for r in json.load(open(os.path.join(RAW, 'routes.json'), encoding='utf-8'))}
    cms = {str(x['id']): x for x in json.load(open(os.path.join(RAW, 'cms_schedules.json'), encoding='utf-8'))}

    # API stops indexed by normalized name.  Several physical stops can share the
    # same name (opposite directions, or different villages); keep all candidates
    # and disambiguate each route section geometrically with dynamic programming.
    api_by_norm = defaultdict(list)
    for s in stops_api:
        if 'position' in s and s['position']:
            api_by_norm[norm_name(s['name'])].append(s)
    for k in api_by_norm:
        api_by_norm[k].sort(key=lambda s: (bool(re.search(r'-\d+$', s.get('nameShort', ''))), s['id']))

    # Overrides for stops present in PDFs but missing from the API stop list.
    # Canas de Senhorim - Piscinas: OSM node 12959827801 (ref NLS_1207).
    overrides = {
        'CANAS DE SENHORIM - PISCINAS': {
            'id': 'NLS_1207_OSM',
            'name': 'CANAS DE SENHORIM - PISCINAS',
            'nameShort': 'NLS_1207',
            'position': {'lat': 40.5062414, 'lon': -7.8993244},
            'source': 'OSM node 12959827801 (ref NLS_1207); ausente da API /api/stops em 30/12/2026',
        }
    }
    for key, ov in overrides.items():
        api_by_norm[key].append(ov)

    def haversine(p1, p2):
        lat1, lon1 = p1
        lat2, lon2 = p2
        r = 6371000.0
        p1r, p2r = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1r) * math.cos(p2r) * math.sin(dl / 2) ** 2
        return 2 * r * math.asin(math.sqrt(a))

    def stop_sid(s):
        return 'VDL_' + re.sub(r'[^A-Za-z0-9_]', '_', str(s['id']))

    def choose_section_stops(rows):
        """DP: choose one candidate stop per row minimising consecutive distance."""
        n = len(rows)
        cands = []
        for r in rows:
            key = norm_name(r['name'])
            cs = api_by_norm.get(key)
            if not cs:
                raise SystemExit(f'Unresolved stop in PDF: {r["name"]!r}')
            cands.append(cs)
        coords = [[(c['position']['lat'], c['position']['lon']) for c in cs] for cs in cands]
        # costs[j] for choosing candidate j at current row
        costs = [0.0] * len(cands[0])
        prev = [[None] * len(cands[0])]
        for i in range(1, n):
            new_costs = []
            back = []
            for j, cj in enumerate(coords[i]):
                best = None
                best_k = 0
                for k, ck in enumerate(coords[i - 1]):
                    d = haversine(ck, cj)
                    val = costs[k] + d
                    if best is None or val < best:
                        best = val
                        best_k = k
                new_costs.append(best)
                back.append(best_k)
            costs = new_costs
            prev.append(back)
        # backtrack
        chosen_idx = [0] * n
        chosen_idx[-1] = min(range(len(costs)), key=lambda j: costs[j])
        for i in range(n - 1, 0, -1):
            chosen_idx[i - 1] = prev[i][chosen_idx[i]]
        return [cands[i][chosen_idx[i]] for i in range(n)]

    stop_meta = {}  # sid -> (name, lat, lon, desc)
    stop_rows = []
    for doc in parsed['docs']:
        for sec in doc['sections']:
            rows = sec['rows']
            chosen = choose_section_stops(rows)
            for r, c in zip(rows, chosen):
                sid = stop_sid(c)
                if sid not in stop_meta:
                    desc = c.get('source', '')
                    stop_meta[sid] = (r['name'].strip(),
                                      c['position']['lat'], c['position']['lon'], desc)
                r['stop_id'] = sid

    for sid, (name, lat, lon, desc) in sorted(stop_meta.items()):
        stop_rows.append([sid, name, desc, f'{lat:.7f}', f'{lon:.7f}', '', '0', '', 'Europe/Lisbon', '0'])

    # Build routes and trips from parsed sections.
    route_rows = []
    trip_rows = []
    stop_time_rows = []
    used_codes = sorted({c for doc in parsed['docs'] for sec in doc['sections'] for c in sec['codes']})
    route_meta = {}
    for doc in parsed['docs']:
        short = doc['short']
        cid = str(int(short)) if short.isdigit() else short
        rapi = routes_api.get(cid, {})
        cmsi = cms.get(cid, {})
        long_name = doc.get('long') or cmsi.get('name') or rapi.get('name') or short
        long_name = long_name.strip()
        route_id = f'VDL_{short}'
        route_meta[route_id] = {'short': short, 'long': long_name}
        color = rapi.get('color', '0BA852')
        if not re.match(r'^[0-9A-Fa-f]{6}$', color or ''):
            color = '0BA852'
        r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)
        text_color = '000000' if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else 'FFFFFF'
        route_rows.append([route_id, 'VDL', short, long_name, '', '3', '', color, text_color])

        for sec in doc['sections']:
            codes = sec['codes']
            rows = sec['rows']
            direction = sec['direction']
            for ci, code in enumerate(codes):
                stops = []
                for r in rows:
                    cell = r['cells'][ci]
                    if cell and re.match(r'^\d{1,2}:\d{2}$', cell):
                        stops.append((r['stop_id'], cell))
                if not stops:
                    continue
                trip_id = f'VDL_{short}_{direction}_{code}_{len(trip_rows)+1:05d}'
                last_name = None
                for r in reversed(rows):
                    cell = r['cells'][ci]
                    if cell and re.match(r'^\d{1,2}:\d{2}$', cell):
                        last_name = r['name'].strip()
                        break
                headsign = last_name or long_name
                trip_rows.append([route_id, code, trip_id, headsign, str(direction), ''])
                for seq, (sid, t) in enumerate(stops, 1):
                    hh, mm = map(int, t.split(':'))
                    secs = hh * 3600 + mm * 60
                    ts = f'{secs // 3600:02d}:{(secs % 3600) // 60:02d}:{secs % 60:02d}'
                    stop_time_rows.append([trip_id, ts, ts, sid, str(seq), '', '0', '0', '', '1'])

    # Calendars: one service per code; calendar.txt base + calendar_dates exceptions.
    cal_rows = []
    cal_date_rows = []
    summary_services = {}
    for code in used_codes:
        dates = service_dates(code)
        if not dates:
            raise SystemExit(f'service {code} has no operating dates')
        dset = set(dates)
        dmin, dmax = dates[0], dates[-1]
        weekday_mask = [0] * 7
        for d in dates:
            weekday_mask[d.weekday()] = 1
        cal_rows.append([code] + [str(x) for x in weekday_mask] + [dmin.strftime('%Y%m%d'), dmax.strftime('%Y%m%d')])
        d = dmin
        while d <= dmax:
            if weekday_mask[d.weekday()] and d not in dset:
                cal_date_rows.append([code, d.strftime('%Y%m%d'), '2'])
            d += datetime.timedelta(days=1)
        summary_services[code] = {'dates': len(dates), 'first': dmin.isoformat(), 'last': dmax.isoformat()}

    cal_date_rows.sort(key=lambda r: (r[0], r[1]))

    os.makedirs(OUT, exist_ok=True)
    write_csv(os.path.join(OUT, 'agency.txt'),
              ['agency_id', 'agency_name', 'agency_url', 'agency_timezone', 'agency_lang', 'agency_phone'],
              [['VDL', 'VDL Mobilidade — MobiViseuDãoLafões (recolha pessoal não oficial)',
                'https://mobiviseudaolafoes.pt/', 'Europe/Lisbon', 'pt', '232811175']])
    write_csv(os.path.join(OUT, 'stops.txt'),
              ['stop_id', 'stop_name', 'stop_desc', 'stop_lat', 'stop_lon', 'zone_id',
               'location_type', 'parent_station', 'stop_timezone', 'wheelchair_boarding'],
              stop_rows)
    write_csv(os.path.join(OUT, 'routes.txt'),
              ['route_id', 'agency_id', 'route_short_name', 'route_long_name', 'route_desc',
               'route_type', 'route_url', 'route_color', 'route_text_color'],
              route_rows)
    write_csv(os.path.join(OUT, 'trips.txt'),
              ['route_id', 'service_id', 'trip_id', 'trip_headsign', 'direction_id', 'block_id'],
              trip_rows)
    write_csv(os.path.join(OUT, 'stop_times.txt'),
              ['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence',
               'stop_headsign', 'pickup_type', 'drop_off_type', 'shape_dist_traveled', 'timepoint'],
              stop_time_rows)
    write_csv(os.path.join(OUT, 'calendar.txt'),
              ['service_id', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday',
               'start_date', 'end_date'],
              cal_rows)
    write_csv(os.path.join(OUT, 'calendar_dates.txt'),
              ['service_id', 'date', 'exception_type'],
              cal_date_rows)
    write_csv(os.path.join(OUT, 'feed_info.txt'),
              ['feed_publisher_name', 'feed_publisher_url', 'feed_lang', 'feed_start_date', 'feed_end_date',
               'feed_version', 'feed_contact_url'],
              [['Recolha pessoal não oficial — MobiViseuDãoLafões (brutemaps-data)',
                'https://github.com/bquelhas/brutemaps-data/tree/main/gtfs/mobi-viseu-dl',
                'pt', START.strftime('%Y%m%d'), END.strftime('%Y%m%d'), FEED_VERSION,
                'https://github.com/bquelhas/brutemaps-data/issues']])
    write_csv(os.path.join(OUT, 'attributions.txt'),
              ['organization_name', 'is_producer', 'is_operator', 'is_authority', 'attribution_url', 'attribution_email', 'attribution_phone'],
              [['MobiViseuDãoLafões / VDL Mobilidade — CIM Viseu Dão Lafões (horários publicados em mobiviseudaolafoes.pt)',
                '1', '1', '0', 'https://mobiviseudaolafoes.pt/', '', '']])

    # Zip deterministically
    with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(OUT)):
            if fn.endswith('.txt'):
                info = zipfile.ZipInfo(fn, date_time=(2026, 12, 30, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, open(os.path.join(OUT, fn), 'rb').read())

    # Summary for README/provenance
    print('routes', len(route_rows))
    print('stops', len(stop_rows))
    print('trips', len(trip_rows))
    print('stop_times', len(stop_time_rows))
    print('services', len(cal_rows), 'calendar_dates', len(cal_date_rows))
    print('services detail:', json.dumps(summary_services, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
