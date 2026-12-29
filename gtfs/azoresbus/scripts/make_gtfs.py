#!/usr/bin/env python3
"""Build the unofficial personal AzoresBus (São Miguel) GTFS feed from data/timetables.json."""
import csv, datetime, json, os, re, sys
from collections import Counter, defaultdict

OUT = 'out/gtfs'
ZIP = 'out/azoresbus.zip'
FEED_START = datetime.date(2026, 12, 29)
FEED_END = datetime.date(2027, 12, 31)
JS_START = datetime.date(2027, 6, 1)
JS_END = datetime.date(2027, 9, 30)

# Portuguese national public holidays in 2027 (observed; municipal/regional holidays not included)
HOLIDAYS_2027 = [
    datetime.date(2027, 1, 1),   # Ano Novo
    datetime.date(2027, 3, 26),  # Sexta-feira Santa (Páscoa 28 Mar 2027)
    datetime.date(2027, 4, 25),  # Dia da Liberdade
    datetime.date(2027, 5, 1),   # Dia do Trabalhador
    datetime.date(2027, 5, 27),  # Corpo de Deus
    datetime.date(2027, 6, 10),  # Dia de Portugal
    datetime.date(2027, 8, 15),  # Assunção
    datetime.date(2027, 10, 5),  # Implantação da República
    datetime.date(2027, 11, 1),  # Todos os Santos
    datetime.date(2027, 12, 1),  # Restauração
    datetime.date(2027, 12, 8),  # Imaculada Conceição
    datetime.date(2027, 12, 25), # Natal
]
HOLIDAYS = [d for d in HOLIDAYS_2027 if FEED_START <= d <= FEED_END]

# service code -> (weekdays set, start, end, description)
WEEKDAY_DIGIT = {2: 0, 3: 1, 4: 2, 5: 3, 6: 4}  # Portuguese ordinal: 2ª=Mon .. 6ª=Fri

def parse_service(code):
    prefix, suffix = code.split('-', 1)
    if suffix == 'U':
        days = {0, 1, 2, 3, 4}
    elif suffix == 'S':
        days = {5}
    elif suffix == 'DF':
        days = {6}
    elif suffix == 'SDF':
        days = {5, 6}
    elif suffix.isdigit():
        days = set()
        for ch in suffix:
            n = int(ch)
            if n not in WEEKDAY_DIGIT:
                raise ValueError(f'unsupported weekday digit {n} in {code}')
            days.add(WEEKDAY_DIGIT[n])
    else:
        raise ValueError(f'unsupported service suffix {code}')
    start, end = FEED_START, FEED_END
    if prefix == 'JS':
        start, end = JS_START, JS_END
    return days, start, end

def write_csv(name, header, rows):
    path = os.path.join(OUT, name)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return path

def main():
    tt = json.load(open('data/timetables.json', encoding='utf-8'))
    career = json.load(open('raw/career.json', encoding='utf-8'))
    career_by_short = {x['nameShort']: x for x in career}
    loc_geo = json.load(open('data/locality_geocode.json', encoding='utf-8'))

    os.makedirs(OUT, exist_ok=True)
    # gather routes and stops
    routes = []  # dict route_id, short, long, doc
    for doc in tt['docs']:
        short = doc['title'].split()[0]
        long_name = doc['title'][len(short):].strip()
        c = career_by_short.get(short)
        route_id = f'AB_{short}'
        routes.append({'route_id': route_id, 'short': short, 'long': long_name, 'doc': doc,
                       'official_name': c['name'] if c else long_name})
    # unique stops
    stop_names = sorted({st['name'] for r in routes for sec in r['doc']['sections'] for st in sec['stops']})
    stop_id = {name: f'AB_S{i+1:04d}' for i, name in enumerate(stop_names)}

    # resolve stop coordinates
    def geocode_for_stop(name):
        if ' (' in name:
            pref = name.split(' (')[0]
            g = loc_geo.get(pref)
            if g:
                return float(g['lat']), float(g['lon']), 'locality_nominatim', g.get('display_name', ''), pref
        g = loc_geo.get(name)
        if g:
            return float(g['lat']), float(g['lon']), 'stop_nominatim', g.get('display_name', ''), name
        return None

    stop_coord = {}
    unresolved = []
    for name in stop_names:
        res = geocode_for_stop(name)
        if res:
            stop_coord[name] = res
        else:
            unresolved.append(name)
    # neighbour approximation for unresolved standalone stops:
    # average coordinates of resolved adjacent stops in all routes where the stop occurs
    if unresolved:
        neighbours = defaultdict(list)
        for r in routes:
            for sec in r['doc']['sections']:
                seq = [st['name'] for st in sec['stops']]
                for i, nm in enumerate(seq):
                    if nm in unresolved:
                        for j in (i - 1, i + 1):
                            if 0 <= j < len(seq) and seq[j] in stop_coord:
                                neighbours[nm].append(stop_coord[seq[j]][:2])
        for nm in unresolved:
            pts = neighbours.get(nm, [])
            if pts:
                lat = sum(p[0] for p in pts) / len(pts)
                lon = sum(p[1] for p in pts) / len(pts)
                stop_coord[nm] = (lat, lon, 'neighbour_average', '', '')
            else:
                # last resort: documented island centre (NOT a real stop location)
                stop_coord[nm] = (37.780, -25.497, 'island_centre_fallback', '', '')

    # stops.txt
    stop_rows = []
    for name in stop_names:
        lat, lon, src, disp, pref = stop_coord[name]
        if src == 'locality_nominatim':
            desc = f'Coordenadas aproximadas do centro da localidade {pref} (Nominatim/OSM); paragem não localizada individualmente.'
        elif src == 'stop_nominatim':
            desc = 'Coordenadas via Nominatim/OSM (pesquisa pelo nome da paragem; verificar precisão).'
        elif src == 'neighbour_average':
            desc = 'Coordenadas aproximadas: média das paragens vizinhas resolvidas na mesma rota (paragem não localizada no OSM).'
        else:
            desc = 'Coordenadas de recurso no centro de São Miguel (paragem não localizada no OSM) - NÃO usar para navegação.'
        stop_rows.append([stop_id[name], name, desc, f'{lat:.7f}', f'{lon:.7f}', '', '0', '', 'Atlantic/Azores', '0'])

    # services and trips
    service_codes = sorted({sv for r in routes for sec in r['doc']['sections'] for sv in sec['services'] if sv})
    cal = {}
    for code in service_codes:
        days, start, end = parse_service(code)
        cal[code] = {'days': days, 'start': start, 'end': end}

    trips = []
    stop_times = []
    trip_warnings = []
    for r in routes:
        doc = r['doc']
        for sec in doc['sections']:
            dl = sec['direction_label'].upper()
            if 'IDA' in dl or 'OUTBOUND' in dl:
                direction = 0
            elif 'VOLTA' in dl or 'INBOUND' in dl:
                direction = 1
            else:
                direction = 0  # unlabeled circular / one-way table
            # per-column trip
            for c in range(sec['ncols']):
                sv = sec['services'][c]
                if not sv:
                    continue
                st_list = []
                for st in sec['stops']:
                    if st['arr'] is not None or st['dep'] is not None:
                        a = st['arr'][c] if st['arr'] is not None else None
                        d = st['dep'][c] if st['dep'] is not None else None
                        a = None if a in (None, '-') else a
                        d = None if d in (None, '-') else d
                        if a is None and d is None:
                            continue
                        arr = a or d
                        dep = d or a
                    else:
                        t = st['cells'][c]
                        if t in (None, '-'):
                            continue
                        arr = dep = t
                    st_list.append((st['name'], arr, dep))
                if not st_list:
                    continue
                # fix after-midnight times within trip (if time decreases vs previous and HH < 12, add 24h)
                fixed = []
                prev_min = -1
                day_off = 0
                for nm, arr, dep in st_list:
                    def to_sec(t, off):
                        hh, mm = map(int, t.split(':'))
                        return (hh + off) * 3600 + mm * 60
                    a_sec, d_sec = to_sec(arr, day_off), to_sec(dep, day_off)
                    if a_sec < prev_min:
                        # try next day
                        a2, d2 = to_sec(arr, day_off + 24), to_sec(dep, day_off + 24)
                        if a2 >= prev_min:
                            day_off += 24
                            a_sec, d_sec = a2, d2
                        else:
                            trip_warnings.append(f'time goes back in {r["short"]} {sec["page"]} col{c} {nm} {arr}')
                    prev_min = max(prev_min, d_sec)
                    fixed.append((nm, a_sec, d_sec))
                trips.append({'route_id': r['route_id'], 'short': r['short'], 'service_id': sv,
                              'direction': direction, 'stops': fixed, 'page': sec['page'], 'col': c})
    # deterministic trip ids: route, direction, service, start time, index
    trips.sort(key=lambda t: (t['short'], t['direction'], t['service_id'], t['stops'][0][1], t['stops'][-1][1], t['page'], t['col']))
    trip_rows = []
    st_rows = []
    for idx, t in enumerate(trips, 1):
        trip_id = f'AB_{t["short"]}_{t["direction"]}_{idx:04d}'
        t['trip_id'] = trip_id
        trip_rows.append([t['route_id'], t['service_id'], trip_id, '0', t['direction'], ''])
        for seq, (nm, a_sec, d_sec) in enumerate(t['stops'], 1):
            def fmt(s):
                return f'{s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}'
            st_rows.append([trip_id, fmt(a_sec), fmt(d_sec), stop_id[nm], str(seq), '', '0', '0', '', '1'])

    # routes.txt
    route_rows = []
    for r in routes:
        route_rows.append([r['route_id'], 'AB', r['short'], r['long'], '', '3', '', '', '', ''])

    # calendar.txt
    weekday_names = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    cal_rows = []
    cal_dates = set()
    for code in service_codes:
        c = cal[code]
        mask = ['1' if i in c['days'] else '0' for i in range(7)]
        cal_rows.append([code] + mask + [c['start'].strftime('%Y%m%d'), c['end'].strftime('%Y%m%d')])
        # holiday adjustments (national holidays only; municipal/regional holidays vary)
        is_df = code.endswith('-DF') or code.endswith('-SDF')
        for h in HOLIDAYS:
            if h < c['start'] or h > c['end']:
                continue
            wd = h.weekday()
            if is_df:
                if wd not in c['days']:
                    cal_dates.add((code, h.strftime('%Y%m%d'), '1'))
            else:
                if wd in c['days']:
                    cal_dates.add((code, h.strftime('%Y%m%d'), '2'))
    cal_date_rows = [[a, b, str(c)] for a, b, c in sorted(cal_dates)]

    # agency, feed_info, attributions
    agency_rows = [['AB', 'AzoresBus', 'https://azoresbus.pt', 'Atlantic/Azores', 'pt', '', '', '']]
    feed_rows = [[
        'GTFS pessoal não oficial - recolha da informação pública ao passageiro de azoresbus.pt (São Miguel, Açores)',
        'https://azoresbus.pt', 'pt', '20261229', '20271231', '2026-12-29-personal-1', '', 'https://azoresbus.pt'
    ]]
    attr_rows = [[
        'AB-DATA', 'AB', '', '', 'AzoresBus (horários publicados em azoresbus.pt); feed GTFS pessoal não oficial compilado a partir dos PDFs públicos',
        '1', '1', '0', 'https://azoresbus.pt', '', ''
    ]]

    write_csv('agency.txt', ['agency_id', 'agency_name', 'agency_url', 'agency_timezone', 'agency_lang', 'agency_phone', 'agency_fare_url', 'agency_email'], agency_rows)
    write_csv('stops.txt', ['stop_id', 'stop_name', 'stop_desc', 'stop_lat', 'stop_lon', 'zone_id', 'location_type', 'parent_station', 'stop_timezone', 'wheelchair_boarding'], stop_rows)
    write_csv('routes.txt', ['route_id', 'agency_id', 'route_short_name', 'route_long_name', 'route_desc', 'route_type', 'route_url', 'route_color', 'route_text_color', 'route_sort_order'], route_rows)
    write_csv('trips.txt', ['route_id', 'service_id', 'trip_id', 'trip_headsign', 'direction_id', 'block_id'], trip_rows)
    write_csv('stop_times.txt', ['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence', 'stop_headsign', 'pickup_type', 'drop_off_type', 'shape_dist_traveled', 'timepoint'], st_rows)
    write_csv('calendar.txt', ['service_id', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday', 'start_date', 'end_date'], cal_rows)
    write_csv('calendar_dates.txt', ['service_id', 'date', 'exception_type'], cal_date_rows)
    write_csv('feed_info.txt', ['feed_publisher_name', 'feed_publisher_url', 'feed_lang', 'feed_start_date', 'feed_end_date', 'feed_version', 'feed_contact_email', 'feed_contact_url'], feed_rows)
    write_csv('attributions.txt', ['attribution_id', 'agency_id', 'route_id', 'trip_id', 'organization_name', 'is_producer', 'is_operator', 'is_authority', 'attribution_url', 'attribution_email', 'attribution_phone'], attr_rows)

    # zip
    import zipfile
    os.makedirs('out', exist_ok=True)
    with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(OUT)):
            z.write(os.path.join(OUT, fn), fn)

    # stats
    coord_src = Counter(v[2] for v in stop_coord.values())
    stats = {
        'routes': len(routes),
        'trips': len(trips),
        'stop_times': len(st_rows),
        'unique_stops': len(stop_names),
        'services': {c: {'weekdays': sorted(cal[c]['days']), 'start': str(cal[c]['start']), 'end': str(cal[c]['end']),
                         'trips': sum(1 for t in trips if t['service_id'] == c)} for c in service_codes},
        'coord_source': dict(coord_src),
        'unresolved_stops': unresolved,
        'trip_warnings': trip_warnings[:200],
        'trip_warning_count': len(trip_warnings),
        'by_route': {r['short']: {
            'name': r['long'], 'trips': sum(1 for t in trips if t['short'] == r['short']),
            'stops': len({nm for sec in r['doc']['sections'] for st in sec['stops'] for nm in [st['name']]}),
            'sections': len(r['doc']['sections']),
        } for r in routes},
    }
    json.dump(stats, open('data/gtfs_stats.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({k: stats[k] for k in ['routes', 'trips', 'stop_times', 'unique_stops', 'coord_source', 'trip_warning_count']}, ensure_ascii=False, indent=1))
    if unresolved:
        print('unresolved stops:', unresolved)
    if trip_warnings:
        print('trip warnings sample:', trip_warnings[:10], file=sys.stderr)

if __name__ == '__main__':
    main()
