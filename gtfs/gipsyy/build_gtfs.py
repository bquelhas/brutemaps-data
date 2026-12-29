#!/usr/bin/env python3
"""Converte os dados Gipsyy (API pública gipsyy.com) num GTFS pessoal.

Só entram os serviços operados pela própria Gipsyy (company_name == "GIPSYY") que tocam
Portugal: corredor Lisboa/Cascais - Badajoz/Mérida - Madrid e corredor
Porto - Aveiro - Viseu - Salamanca - Madrid. As ligações domésticas vendidas no site
(Lisboa-Porto, Lisboa-Faro, etc.) são operadas pela Rede Expressos e não entram neste feed.

Horas: a API dá horas locais de cada paragem (Portugal WET/WEST, Espanha CET/CEST +1h).
O GTFS usa agency_timezone Europe/Lisbon; por isso as horas das paragens espanholas são
convertidas -1h. As durações relativas ficam iguais às da API.
"""
import csv, gzip, json, zipfile
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / 'raw_gipsyy' / 'trips_lis_por_madrid.json.gz'
START, END = '2026-12-29', '2027-03-31'
AGENCY_ID = 'GIPSYY'
AGENCY_NAME = 'Gipsyy'
AGENCY_URL = 'https://gipsyy.com/pt'

STOPS = [
    # stop_id, Gipsyy code, name, desc, lat, lon, tz
    ('GIP_CASCAIS', 'CAT', 'Cascais', 'Br. São João, R. Selões, Alcabideche (Cascais)', 38.737605, -9.394938, 'Europe/Lisbon'),
    ('GIP_LIS_SETE_RIOS', 'LST', 'Lisboa (Sete Rios)', 'Praça Marechal Humberto Delgado, Sete Rios, Lisboa', 38.741715, -9.166017, 'Europe/Lisbon'),
    ('GIP_LIS_ORIENTE', 'LIS', 'Lisboa (Oriente)', 'Lisboa Oriente - Plataforma 51', 38.767528, -9.100702, 'Europe/Lisbon'),
    ('GIP_LIS_AEROPORTO', 'LAIX', 'Lisboa (Aeroporto)', 'Alameda das Comunidades Portuguesas, Lisboa', 38.76701, -9.127865, 'Europe/Lisbon'),
    ('GIP_SETUBAL', 'STBL', 'Setúbal', 'Terminal de Autocarros de Setúbal, Av. dos Ciprestes 23A', 38.530341, -8.885915, 'Europe/Lisbon'),
    ('GIP_EVORA', 'EVXX', 'Évora', 'Terminal Rodoviário de Évora, Av. Túlio Espanca', 38.568015, -7.917368, 'Europe/Lisbon'),
    ('GIP_POR_AEROPORTO', 'AFSC', 'Porto (Aeroporto)', 'Aeroporto Francisco Sá Carneiro, Vila Nova da Telha', 41.235615, -8.669864, 'Europe/Lisbon'),
    ('GIP_POR_CAMPANHA', 'OPO', 'Porto (Campanhã)', 'Terminal Intermodal de Campanhã, R. de Bonjóia, Porto', 41.15177, -8.58288, 'Europe/Lisbon'),
    ('GIP_AVEIRO', 'AVE', 'Aveiro', 'R. Artur de Almeida Eça, Aveiro - Cais 10', 40.6447, -8.639466, 'Europe/Lisbon'),
    ('GIP_VISEU', 'VIS', 'Viseu', 'Terminal Rodoviário de Viseu', 40.661902, -7.915721, 'Europe/Lisbon'),
    ('GIP_VILAR_FORMOSO', 'VLFCM', 'Vilar Formoso', 'Parque Rodoviário em frente ao hotel Lusitano', 40.607566, -6.828194, 'Europe/Lisbon'),
    ('GIP_BADAJOZ', 'BAD', 'Badajoz', 'Estación de autobuses de Badajoz, C. José Rebollo López, 2', 38.866478, -6.975163, 'Europe/Madrid'),
    ('GIP_MERIDA', 'MERI', 'Mérida', 'Estación de autobuses de Mérida', 38.914708, -6.357813, 'Europe/Madrid'),
    ('GIP_SALAMANCA', 'SAL', 'Salamanca', 'Av. de Filiberto Villalobos, 71, Salamanca', 40.970715, -5.674464, 'Europe/Madrid'),
    ('GIP_MAD_SUR', 'MAD', 'Madrid (Estación Sur)', 'C. de Méndez Álvaro, Madrid (Estación Sur)', 40.39476, -3.67777, 'Europe/Madrid'),
    ('GIP_MAD_AEROPUERTO', 'AMAD', 'Madrid (Aeropuerto T4)', 'Aeropuerto Adolfo Suárez Madrid-Barajas, Terminal 4', 40.49552, -3.59515, 'Europe/Madrid'),
]
STOP_TZ = {s[0]: s[6] for s in STOPS}

ROUTES = {
    'GIP_LIS_MAD': dict(short='Lis-Mad', long='Cascais / Lisboa – Badajoz / Mérida – Madrid',
                        headsign='Madrid', direction='0', color='16438B'),
    'GIP_MAD_LIS': dict(short='Mad-Lis', long='Madrid – Badajoz / Mérida – Lisboa / Cascais',
                        headsign='Lisboa', direction='1', color='16438B'),
    'GIP_POR_MAD': dict(short='Por-Mad', long='Porto – Aveiro – Viseu – Salamanca – Madrid',
                        headsign='Madrid', direction='0', color='16438B'),
    'GIP_MAD_POR': dict(short='Mad-Por', long='Madrid – Salamanca – Viseu – Aveiro – Porto',
                        headsign='Porto', direction='1', color='16438B'),
}

# stop entries: (stop_id, arrival_local or None, departure_local or None, day_offset)
# local times are as reported by the Gipsyy API (Portugal local / Spain local).
TRIPS = [
    # ---- Lisboa/Cascais -> Madrid ----
    dict(route='GIP_LIS_MAD', sched='131000915', variant='', shape='GIP_SHAPE_LIS_MAD_131000915', stops=[
        ('GIP_CASCAIS', None, '08:50', 0),
        ('GIP_LIS_SETE_RIOS', None, '09:45', 0),
        ('GIP_LIS_ORIENTE', None, '10:15', 0),
        ('GIP_MERIDA', '14:40', None, 0),
        ('GIP_MAD_SUR', '19:09', None, 0),
        ('GIP_MAD_AEROPUERTO', '19:40', None, 0),
    ]),
    dict(route='GIP_LIS_MAD', sched='133001215', variant='', shape='GIP_SHAPE_LIS_MAD_133001215', stops=[
        ('GIP_CASCAIS', None, '12:15', 0),
        ('GIP_LIS_SETE_RIOS', None, '12:45', 0),
        ('GIP_LIS_ORIENTE', None, '13:15', 0),
        ('GIP_SETUBAL', None, '13:45', 0),
        ('GIP_EVORA', None, '15:00', 0),
        ('GIP_BADAJOZ', '17:14', '17:15', 0),
        ('GIP_MERIDA', '18:00', '18:30', 0),
        ('GIP_MAD_SUR', '22:15', '23:00', 0),
        ('GIP_MAD_AEROPUERTO', '23:29', None, 0),
    ]),
    dict(route='GIP_LIS_MAD', sched='131002130', variant='', shape='GIP_SHAPE_LIS_MAD_131002130', stops=[
        ('GIP_CASCAIS', None, '21:10', 0),
        ('GIP_LIS_SETE_RIOS', None, '22:00', 0),
        ('GIP_LIS_AEROPORTO', None, '22:15', 0),
        ('GIP_LIS_ORIENTE', None, '22:30', 0),
        ('GIP_MAD_SUR', '06:59', None, 1),
        ('GIP_MAD_AEROPUERTO', '07:30', None, 1),
    ]),
    dict(route='GIP_LIS_MAD', sched='131012115', variant='', shape='GIP_SHAPE_LIS_MAD_131012115', stops=[
        ('GIP_LIS_AEROPORTO', None, '21:15', 0),
        ('GIP_LIS_ORIENTE', None, '21:30', 0),
        ('GIP_BADAJOZ', '01:09', None, 1),
        ('GIP_MAD_SUR', '05:44', None, 1),
        ('GIP_MAD_AEROPUERTO', '06:00', None, 1),
    ]),
    # ---- Madrid -> Lisboa/Cascais ----
    dict(route='GIP_MAD_LIS', sched='131011000', variant='', shape='GIP_SHAPE_MAD_LIS_131011000', stops=[
        ('GIP_MAD_AEROPUERTO', None, '09:00', 0),
        ('GIP_MAD_SUR', None, '09:45', 0),
        ('GIP_MERIDA', None, '14:15', 0),
        ('GIP_LIS_ORIENTE', '16:39', None, 0),
        ('GIP_LIS_SETE_RIOS', '17:04', None, 0),
        ('GIP_CASCAIS', '17:50', None, 0),
    ]),
    dict(route='GIP_MAD_LIS', sched='131012315', variant='', shape='GIP_SHAPE_MAD_LIS_131012315', stops=[
        ('GIP_MAD_AEROPUERTO', None, '23:00', 0),
        ('GIP_MAD_SUR', None, '23:45', 0),
        ('GIP_LIS_ORIENTE', '06:14', None, 1),
        ('GIP_LIS_AEROPORTO', '06:29', None, 1),
        ('GIP_LIS_SETE_RIOS', '06:44', None, 1),
        ('GIP_CASCAIS', '07:15', None, 1),
    ]),
    dict(route='GIP_MAD_LIS', sched='131112359', variant='', shape='GIP_SHAPE_MAD_LIS_131112359', stops=[
        ('GIP_MAD_AEROPUERTO', None, '23:59', 0),
        ('GIP_MAD_SUR', None, '00:30', 1),
        ('GIP_BADAJOZ', None, '06:00', 1),
        ('GIP_LIS_ORIENTE', '07:30', None, 1),
        ('GIP_LIS_AEROPORTO', '07:44', None, 1),
    ]),
    dict(route='GIP_MAD_LIS', sched='133011915', variant='A', shape='GIP_SHAPE_MAD_LIS_133011915', stops=[
        ('GIP_MAD_SUR', None, '17:00', 0),
        ('GIP_MERIDA', None, '21:00', 0),
        ('GIP_BADAJOZ', None, '22:00', 0),
        ('GIP_LIS_ORIENTE', '23:27', None, 0),
        ('GIP_LIS_SETE_RIOS', '23:57', None, 0),
        ('GIP_CASCAIS', '00:27', None, 1),
    ]),
    dict(route='GIP_MAD_LIS', sched='133011915', variant='B', shape='GIP_SHAPE_MAD_LIS_133011915', stops=[
        ('GIP_MAD_SUR', None, '17:00', 0),
        ('GIP_MERIDA', None, '21:00', 0),
        ('GIP_BADAJOZ', None, '22:00', 0),
        ('GIP_EVORA', '22:14', None, 0),
        ('GIP_SETUBAL', '23:29', None, 0),
        ('GIP_LIS_ORIENTE', '23:59', None, 0),
        ('GIP_LIS_SETE_RIOS', '00:29', None, 1),
        ('GIP_CASCAIS', '00:59', None, 1),
    ]),
    # ---- Porto -> Madrid ----
    dict(route='GIP_POR_MAD', sched='130000910', variant='', shape='GIP_SHAPE_POR_MAD', stops=[
        ('GIP_POR_AEROPORTO', None, '09:00', 0),
        ('GIP_POR_CAMPANHA', None, '09:45', 0),
        ('GIP_AVEIRO', '10:35', '10:40', 0),
        ('GIP_VISEU', '11:59', '12:00', 0),
        ('GIP_VILAR_FORMOSO', '13:19', '13:20', 0),
        ('GIP_SALAMANCA', '16:29', None, 0),
        ('GIP_MAD_SUR', '18:44', None, 0),
        ('GIP_MAD_AEROPUERTO', '19:15', None, 0),
    ]),
    dict(route='GIP_POR_MAD', sched='130002115', variant='', shape='GIP_SHAPE_POR_MAD', stops=[
        ('GIP_POR_AEROPORTO', None, '21:15', 0),
        ('GIP_POR_CAMPANHA', None, '22:00', 0),
        ('GIP_AVEIRO', '22:50', '22:55', 0),
        ('GIP_VISEU', '23:58', '23:59', 0),
        ('GIP_VILAR_FORMOSO', '01:19', '01:20', 1),
        ('GIP_SALAMANCA', '03:59', None, 1),
        ('GIP_MAD_SUR', '06:29', None, 1),
        ('GIP_MAD_AEROPUERTO', '07:00', None, 1),
    ]),
    # ---- Madrid -> Porto ----
    dict(route='GIP_MAD_POR', sched='130010915', variant='', shape='GIP_SHAPE_MAD_POR', stops=[
        ('GIP_MAD_AEROPUERTO', None, '09:15', 0),
        ('GIP_MAD_SUR', None, '10:00', 0),
        ('GIP_SALAMANCA', None, '12:30', 0),
        ('GIP_VILAR_FORMOSO', '13:30', '13:30', 0),
        ('GIP_VISEU', '14:49', '14:50', 0),
        ('GIP_AVEIRO', '15:54', '15:55', 0),
        ('GIP_POR_CAMPANHA', '16:54', None, 0),
        ('GIP_POR_AEROPORTO', '17:45', None, 0),
    ]),
    dict(route='GIP_MAD_POR', sched='130012300', variant='', shape='GIP_SHAPE_MAD_POR', stops=[
        ('GIP_MAD_AEROPUERTO', None, '23:00', 0),
        ('GIP_MAD_SUR', None, '23:45', 0),
        ('GIP_SALAMANCA', None, '02:15', 1),
        ('GIP_VILAR_FORMOSO', '02:59', '02:59', 1),
        ('GIP_VISEU', '04:19', '04:20', 1),
        ('GIP_AVEIRO', '05:19', '05:20', 1),
        ('GIP_POR_CAMPANHA', '06:14', None, 1),
        ('GIP_POR_AEROPORTO', '06:35', None, 1),
    ]),
]

# pairs in the raw scrape used to know which service runs on which dates
CAL_PAIRS = {
    'GIP_LIS_MAD': '52592->52641',
    'GIP_MAD_LIS': '52641->52592',
    'GIP_POR_MAD': '52591->52641',
    'GIP_MAD_POR': '52641->52591',
}


def gtfstime(day, hhmm, tz):
    h, m = map(int, hhmm.split(':')[:2])
    mins = day * 1440 + h * 60 + m - (60 if tz == 'Europe/Madrid' else 0)
    if mins < 0:
        mins += 1440  # defensive; not expected
    return f'{mins // 60:02d}:{(mins % 60):02d}:00'


def decode_polyline(s, precision=5):
    coords = []; idx = 0; lat = 0; lon = 0; factor = 10 ** precision
    while idx < len(s):
        for which in (0, 1):
            shift = 0; result = 0
            while True:
                b = ord(s[idx]) - 63; idx += 1
                result |= (b & 0x1f) << shift; shift += 5
                if b < 0x20:
                    break
            d = ~(result >> 1) if (result & 1) else (result >> 1)
            if which == 0:
                lat += d
            else:
                lon += d
        coords.append((lat / factor, lon / factor))
    return coords


def load_dates():
    raw = json.load(gzip.open(RAW, 'rt', encoding='utf-8'))
    dates_by_service = defaultdict(set)
    for d, recs in raw.items():
        for route, pair in CAL_PAIRS.items():
            rec = recs.get(pair) or {}
            if rec.get('status') != 200:
                continue
            for t in rec.get('trips', []):
                if t.get('company_name') != 'GIPSYY':
                    continue
                sched = str(t.get('control_number_dailyschedule'))
                if sched == '133011915':
                    # split the two timetable variants by arrival time at Lisboa Oriente
                    variant = 'A' if t['arrival_time'] == '23:27:00' else 'B'
                    key = f'{route}:{sched}:{variant}'
                else:
                    key = f'{route}:{sched}'
                dates_by_service[key].add(d)
    return dates_by_service


def main():
    dates_by_service = load_dates()
    expected_keys = set()
    for t in TRIPS:
        key = f"{t['route']}:{t['sched']}:{t['variant']}" if t['variant'] else f"{t['route']}:{t['sched']}"
        expected_keys.add(key)
    missing = expected_keys - set(dates_by_service)
    if missing:
        raise SystemExit(f'serviços sem datas no raw: {missing}')
    extra = set(dates_by_service) - expected_keys
    if extra:
        print('aviso: serviços no raw fora dos templates:', sorted(extra))

    trips_rows, stop_times_rows, cal_rows, cal_dates_rows = [], [], [], []
    wd = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    for tmpl in TRIPS:
        route = tmpl['route']
        sched = tmpl['sched']; variant = tmpl['variant']
        key = f'{route}:{sched}:{variant}' if variant else f'{route}:{sched}'
        dates = sorted(d for d in dates_by_service[key] if START <= d <= END)
        if not dates:
            print('aviso: sem datas para', key); continue
        suffix = f'_{variant}' if variant else ''
        trip_id = f"GIP_{route[4:]}_{sched}{suffix}"
        service_id = trip_id
        r = ROUTES[route]
        trips_rows.append(dict(
            route_id=route, service_id=service_id, trip_id=trip_id,
            trip_headsign=r['headsign'], trip_short_name='',
            direction_id=r['direction'], block_id='', shape_id=tmpl['shape'],
            wheelchair_accessible='', bikes_allowed='',
        ))
        # stop_times
        stops = tmpl['stops']
        for i, (sid, arr, dep, day) in enumerate(stops):
            if arr is None and dep is None:
                raise ValueError((trip_id, sid))
            if arr is None:
                arr = dep
            if dep is None:
                dep = arr
            at = gtfstime(day, arr, STOP_TZ[sid])
            dt = gtfstime(day, dep, STOP_TZ[sid])
            if i == 0 and stops[0][0] == sid:
                at = dt
            if i == len(stops) - 1:
                dt = at
            if dt < at:
                dt = at
            stop_times_rows.append(dict(
                trip_id=trip_id, arrival_time=at, departure_time=dt,
                stop_id=sid, stop_sequence=str(i + 1),
                stop_headsign=r['headsign'] if i == 0 else '',
                pickup_type='1' if i == len(stops) - 1 else '0',
                drop_off_type='1' if i == 0 else '0',
                timepoint='1',
            ))
        # calendar: observed weekdays mask + removals for weekdays in mask that don't run
        observed = set(dates)
        mask = {wd[date.fromisoformat(d).weekday()] for d in dates}
        d0, d1 = date.fromisoformat(dates[0]), date.fromisoformat(dates[-1])
        cal_rows.append(dict(
            service_id=service_id,
            start_date=dates[0].replace('-', ''), end_date=dates[-1].replace('-', ''),
            **{k: ('1' if k in mask else '0') for k in wd},
        ))
        cur = d0
        while cur <= d1:
            ds = cur.isoformat()
            if wd[cur.weekday()] in mask and ds not in observed:
                cal_dates_rows.append(dict(service_id=service_id, date=ds.replace('-', ''), exception_type='2'))
            cur += timedelta(days=1)

    out = HERE / 'gtfs_txt'
    out.mkdir(exist_ok=True)

    def write(name, header, rows):
        with open(out / name, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=header, extrasaction='ignore')
            w.writeheader()
            w.writerows(rows)

    write('agency.txt', ['agency_id', 'agency_name', 'agency_url', 'agency_timezone', 'agency_lang', 'agency_phone'],
          [dict(agency_id=AGENCY_ID, agency_name=AGENCY_NAME, agency_url=AGENCY_URL,
                agency_timezone='Europe/Lisbon', agency_lang='pt', agency_phone='')])
    write('stops.txt', ['stop_id', 'stop_code', 'stop_name', 'stop_desc', 'stop_lat', 'stop_lon', 'location_type', 'stop_timezone'],
          [dict(stop_id=s[0], stop_code=s[1], stop_name=s[2], stop_desc=s[3],
                stop_lat=f'{s[4]:.6f}', stop_lon=f'{s[5]:.6f}', location_type='0', stop_timezone=s[6]) for s in STOPS])
    write('routes.txt', ['route_id', 'agency_id', 'route_short_name', 'route_long_name', 'route_desc', 'route_type',
                         'route_color', 'route_text_color'],
          [dict(route_id=rid, agency_id=AGENCY_ID, route_short_name=r['short'], route_long_name=r['long'],
                route_desc='Serviço operado pela Gipsyy; dados não oficiais recolhidos de gipsyy.com/pt',
                route_type='3', route_color=r['color'], route_text_color='FFFFFF') for rid, r in ROUTES.items()])
    write('trips.txt', ['route_id', 'service_id', 'trip_id', 'trip_headsign', 'trip_short_name', 'direction_id',
                        'block_id', 'shape_id', 'wheelchair_accessible', 'bikes_allowed'], trips_rows)
    write('stop_times.txt', ['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence',
                             'stop_headsign', 'pickup_type', 'drop_off_type', 'timepoint'], stop_times_rows)
    write('calendar.txt', ['service_id', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday',
                           'sunday', 'start_date', 'end_date'], cal_rows)
    write('calendar_dates.txt', ['service_id', 'date', 'exception_type'],
          sorted(cal_dates_rows, key=lambda r: (r['service_id'], r['date'])))
    # shapes
    shapes = {}
    shape_rows = []
    for tmpl in TRIPS:
        shp = tmpl['shape']
        if shp in shapes:
            continue
        p = HERE / f'osrm_{shp}.json'
        if not p.exists():
            continue
        osrm = json.load(open(p))
        pts = decode_polyline(osrm['routes'][0]['geometry'], 5)
        shapes[shp] = pts
        for i, (la, lo) in enumerate(pts, 1):
            shape_rows.append(dict(shape_id=shp, shape_pt_lat=f'{la:.6f}', shape_pt_lon=f'{lo:.6f}',
                                   shape_pt_sequence=str(i)))
    write('shapes.txt', ['shape_id', 'shape_pt_lat', 'shape_pt_lon', 'shape_pt_sequence'], shape_rows)
    write('feed_info.txt', ['feed_publisher_name', 'feed_publisher_url', 'feed_lang', 'feed_start_date',
                            'feed_end_date', 'feed_version', 'feed_contact_url'],
          [dict(feed_publisher_name='personal scrape (Gipsyy site/API)', feed_publisher_url=AGENCY_URL,
                feed_lang='pt', feed_start_date=START.replace('-', ''), feed_end_date=END.replace('-', ''),
                feed_version=START + '_' + END, feed_contact_url=AGENCY_URL)])
    write('attributions.txt', ['attribution_id', 'organization_name', 'is_producer', 'is_operator',
                               'is_authority', 'attribution_url'],
          [dict(attribution_id='gipsyy-site', organization_name='Gipsyy (dados não oficiais recolhidos de gipsyy.com/pt)',
                is_producer='1', is_operator='1', is_authority='0', attribution_url=AGENCY_URL)])

    zip_path = HERE / 'gipsyy.zip'
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(out.glob('*.txt')):
            info = zipfile.ZipInfo(f.name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, f.read_bytes())
    print('trips', len(trips_rows), 'routes', len(ROUTES), 'stops', len(STOPS),
          'stop_times', len(stop_times_rows), 'cal', len(cal_rows), 'cal_dates', len(cal_dates_rows),
          'shapes', len(shapes), 'shape_pts', len(shape_rows), 'zip', zip_path.name, zip_path.stat().st_size)


if __name__ == '__main__':
    main()
