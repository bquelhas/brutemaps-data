#!/usr/bin/env python3
"""Converte os JSONs da pesquisa Rede Expressos em GTFS pessoal.

As rotas e os pares de paragens estão em routes.json; lê raw_*.json, rede_itineraries.json
(paragens intermédias quando existem), osrm_*.json (shapes) e stop_coords.json (cache de
geocodificação). Gera rede-expressos.zip na mesma pasta.
"""
import csv, io, json, math, re, sys, time, unicodedata, urllib.parse, urllib.request, zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
START, END = '2026-12-29', '2027-03-31'
ENDPOINTS = {
    'Lisboa (Sete Rios)': ('RE_LIS_SR', 38.7418596, -9.1660970),
    'Porto (Campanhã)': ('RE_POR_CA', 41.1517313, -8.5831745),
    'Coimbra': ('RE_COIMBRA', 40.2165033, -8.4376456),
    'Faro': ('RE_FARO', 37.0174119, -7.9380765),
    'Braga': ('RE_BRAGA', 41.5555000, -8.4258210),
    'Évora': ('RE_EVORA', 38.5678970, -7.9179091),
    'Viseu': ('RE_VISEU', 40.6613104, -7.9160660),
    'Vila Real': ('RE_VILA_REAL', 41.2997036, -7.7499407),
    'Albufeira': ('RE_ALBUFEIRA', 37.0990015, -8.2454026),
    'Portimão': ('RE_PORTIMAO', 37.1471485, -8.5348869),
    'Lagos': ('RE_LAGOS', 37.1072310, -8.6763912),
    'Setúbal': ('RE_SETUBAL', 38.5297119, -8.8857581),
    'Leiria': ('RE_LEIRIA', 39.7459884, -8.8047618),
    'Aveiro': ('RE_AVEIRO', 40.6437672, -8.6385639),
    'Fátima': ('RE_FATIMA', 39.6312487, -8.6807893),
    'Viana do Castelo': ('RE_VIANA_CASTELO', 41.6952925, -8.8320229),
    'Chaves': ('RE_CHAVES', 41.7456580, -7.4681144),
    'Bragança': ('RE_BRAGANCA', 41.8106032, -6.7612138),
    'Guimarães': ('RE_GUIMARAES', 41.4417677, -8.2955712),
    'Guarda': ('RE_GUARDA', 40.5345190, -7.2634114),
    'Beja': ('RE_BEJA', 38.0090048, -7.8584608),
    'Castelo Branco': ('RE_CASTELO_BRANCO', 39.9767583, -7.4460599),
    'Covilhã': ('RE_COVILHA', 40.2804021, -7.5041910),
    'Portalegre': ('RE_PORTALEGRE', 39.2076447, -7.7215134),
    'Elvas': ('RE_ELVAS', 38.8748757, -7.1607497),
    'Caldas da Rainha': ('RE_CALDAS_DA_RAINHA', 39.4071857, -9.1346004),
}
DIRS = {r['direction_key']: r for r in json.load(open(HERE / 'routes.json'))}
AGENCIES = {
    'Rede Expressos': 'RE',
    'RENEX': 'RENEX',
    'Mundial Turismo': 'MUNDIAL',
}
AGENCY_NAMES = {'RE': 'Rede Expressos', 'RENEX': 'RENEX', 'MUNDIAL': 'Mundial Turismo'}

def norm_key(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper()
    return re.sub(r'[^A-Z0-9]+', '_', s).strip('_')

def gtfs_time(base_date, d, t):
    h, m = map(int, t.split(':')[:2])
    extra = (date.fromisoformat(d) - date.fromisoformat(base_date)).days
    sec = extra * 86400 + h * 3600 + m * 60
    return f'{sec // 3600:02d}:{(sec % 3600) // 60:02d}:{sec % 60:02d}'

def decode_polyline(s, precision=5):
    coords = []; idx = 0; lat = 0; lon = 0; factor = 10 ** precision
    while idx < len(s):
        for which in (0, 1):
            shift = 0; result = 0
            while True:
                b = ord(s[idx]) - 63; idx += 1
                result |= (b & 0x1f) << shift; shift += 5
                if b < 0x20: break
            d = ~(result >> 1) if (result & 1) else (result >> 1)
            if which == 0: lat += d
            else: lon += d
        coords.append((lat / factor, lon / factor))
    return coords

def load_coords():
    cache_path = HERE / 'stop_coords.json'
    cache = json.load(open(cache_path)) if cache_path.exists() else {}
    for name, (_, la, lo) in ENDPOINTS.items():
        cache[name] = [la, lo]
    return cache, cache_path

def geocode(name, cache, cache_path):
    if name in cache and cache[name]:
        return cache[name]
    query = name + ', Portugal'
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode({'q': query, 'format': 'jsonv2', 'limit': 5})
    req = urllib.request.Request(url, headers={'User-Agent': 'personal-gtfs-rede-expressos/1.0'})
    try:
        data = json.load(urllib.request.urlopen(req, timeout=20))
    except Exception as e:
        print('geocode fail', name, e, file=sys.stderr); data = []
    if not data:
        cache[name] = None; cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1)); return None
    # prefer bus station / terminal entries
    best = next((x for x in data if x.get('type') in ('bus_station', 'station', 'bus_stop')), data[0])
    val = [float(best['lat']), float(best['lon'])]
    cache[name] = val; cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
    time.sleep(1.1)
    return val

def main():
    itineraries = json.load(open(HERE / 'rede_itineraries.json')) if (HERE / 'rede_itineraries.json').exists() else {}
    coords, cache_path = load_coords()
    trips, stop_times, cal_rows, cal_dates = [], [], [], []
    stops = {}
    routes = {}
    shapes = {}
    pattern_stats = {}

    for direction, cfg in DIRS.items():
        raw_path = HERE / cfg['raw']
        if not raw_path.exists():
            continue
        raw = json.load(open(raw_path))
        rows = {}
        for rec in raw:
            if rec['direction'] != direction: continue
            r = rec.get('response') or {}
            if r.get('status') not in (200, None): continue
            for kind in ('outgoing', 'next'):
                for s in r.get(kind, []):
                    depdate = s['departureDate'][:10]
                    if not (START <= depdate <= END): continue
                    if s.get('transfersCount', 0) != 0: continue
                    # next-day entries are duplicates of the next queried date; keep within window
                    rows[(depdate, s['scheduleId'])] = s
        by = defaultdict(list)
        carriers = defaultdict(set)
        for (d, sid), s in rows.items():
            carrier0 = s.get('carrier') or 'Rede Expressos'
            key = (s['departureTime'], s['arrivalTime'], s['travelTime'], s['distance'], s['stopsCount'], carrier0)
            by[(sid, carrier0)].append((d, key, s))
            carriers[sid].add(carrier0)
        for (sid, carrier0), v in by.items():
            if len({k for _, k, _ in v}) != 1:
                raise SystemExit(f'{direction}: schedule {sid} ({carrier0}) varies beyond busNumber')
        # shape from OSRM
        shape_id = f"{cfg['route']}_shape"
        osrm_path = HERE / cfg.get('osrm', '')
        if osrm_path.is_file():
            osrm = json.load(open(osrm_path))
            pts = decode_polyline(osrm['routes'][0]['geometry'], 5)
            shapes[shape_id] = pts
        else:
            shape_id = ''
        for sid, carrier in sorted(by, key=lambda x: (len(x[0]), x[0], x[1])):
            dates = sorted(d for d, _, _ in by[(sid, carrier)])
            s = by[(sid, carrier)][0][2]
            agency_id = AGENCIES.setdefault(carrier, norm_key(carrier))
            AGENCY_NAMES.setdefault(agency_id, carrier)
            route_id = f"{cfg['route']}_{agency_id}"
            if route_id not in routes:
                routes[route_id] = dict(route_id=route_id, agency_id=agency_id,
                                        route_short_name=cfg['short'],
                                        route_long_name=f"{cfg['long']}" + ('' if agency_id == 'RE' else f' ({AGENCY_NAMES[agency_id]})'),
                                        route_desc='', route_type='3', route_color='00B3EF', route_text_color='000000')
            trip_id = f"{route_id}_{sid}"
            service_id = f"{cfg['route']}_{sid}" + ("" if len(carriers[sid]) == 1 else f"_{agency_id}")
            trips.append(dict(route_id=route_id, service_id=service_id, trip_id=trip_id,
                              trip_headsign=cfg['headsign'], trip_short_name=s.get('busNumber') or '',
                              direction_id=cfg['direction'], block_id='', shape_id=shape_id,
                              wheelchair_accessible='', bikes_allowed=''))
            # stops/times: itinerary if available and stopsCount>0 and no change of bus
            stop_seq = []
            if s.get('stopsCount', 0) > 0:
                key = f"{direction}:{sid}:{dates[0]}"
                it = itineraries.get(key); it_date = dates[0]
                if not (it and it.get('status') == 200 and it.get('outgoing') and not any(seg.get('needChangeBus') for seg in it['outgoing'])):
                    # o horário do padrão pode estar guardado num dia diferente (a cache é por scheduleId+dia)
                    pref = f"{direction}:{sid}:"
                    found = next(((k, v) for k, v in itineraries.items()
                                  if k.startswith(pref) and v.get('status') == 200 and v.get('outgoing')
                                  and not any(seg.get('needChangeBus') for seg in v['outgoing'])), None)
                    if found:
                        it_date = found[0].rsplit(':', 1)[-1]; it = found[1]
                    else:
                        it = None
                segs = it.get('outgoing', []) if it and it.get('status') == 200 else []
                if segs and not any(seg.get('needChangeBus') for seg in segs):
                    # chain segments: departure stop/time of first; arrival of each at next departure
                    ok = True
                    for i, seg in enumerate(segs):
                        dn = seg['departure']['nameStop']; an = seg['arrival']['nameStop']
                        if i > 0 and stop_seq[-1][0] != dn:
                            ok = False; break
                        # horas relativas à meia-noite do dia do itinerário em cache (o mesmo padrão noutro dia)
                        dep_t = gtfs_time(it_date, seg['departure']['date'], seg['departure']['time'])
                        arr_t = gtfs_time(it_date, seg['arrival']['date'], seg['arrival']['time'])
                        if i == 0:
                            stop_seq.append([dn, dep_t, dep_t])
                        else:
                            stop_seq[-1][2] = dep_t
                        stop_seq.append([an, arr_t, arr_t])
                    if not ok:
                        stop_seq = []
            if not stop_seq:
                dep_t = gtfs_time(dates[0], s['departureDate'][:10], s['departureTime'])
                arr_t = gtfs_time(dates[0], s['arrivalDate'][:10], s['arrivalTime'])
                stop_seq = [[cfg['frm'], dep_t, dep_t], [cfg['to'], arr_t, arr_t]]
            # validate endpoints match
            stop_seq[0][0] = cfg['frm']; stop_seq[-1][0] = cfg['to']
            for i, (name, arr_t, dep_t) in enumerate(stop_seq):
                if name not in stops:
                    if name in ENDPOINTS:
                        sid_stop, la, lo = ENDPOINTS[name]
                    else:
                        sid_stop = 'RE_' + norm_key(name)
                        c = geocode(name, coords, cache_path)
                        if c is None:
                            sid_stop = 'RE_' + norm_key(name); la, lo = 0.0, 0.0
                        else:
                            la, lo = c
                    stops[name] = dict(stop_id=sid_stop, stop_name=name, stop_lat=f'{la:.6f}', stop_lon=f'{lo:.6f}', location_type='0')
                stop_times.append(dict(trip_id=trip_id, arrival_time=arr_t, departure_time=dep_t,
                                       stop_id=stops[name]['stop_id'], stop_sequence=str(i + 1),
                                       stop_headsign=cfg['headsign'] if i == 0 else '',
                                       pickup_type='1' if i == len(stop_seq) - 1 else '0',
                                       drop_off_type='1' if i == 0 else '0', timepoint='1'))
            # calendar regular + exceptions
            d0, d1 = date.fromisoformat(dates[0]), date.fromisoformat(dates[-1])
            observed = set(dates)
            wd = ['monday','tuesday','wednesday','thursday','friday','saturday','sunday']
            mask = {wd[date.fromisoformat(d).weekday()] for d in dates}
            cal_rows.append(dict(service_id=service_id, start_date=dates[0].replace('-', ''), end_date=dates[-1].replace('-', ''),
                                 **{k: ('1' if k in mask else '0') for k in wd}))
            cur = d0
            while cur <= d1:
                ds = cur.isoformat()
                if wd[cur.weekday()] in mask and ds not in observed:
                    cal_dates.append(dict(service_id=service_id, date=ds.replace('-', ''), exception_type='2'))
                cur = date.fromordinal(cur.toordinal() + 1)

    out = HERE / 'gtfs_txt'
    out.mkdir(exist_ok=True)
    def write(name, header, rs):
        with open(out / name, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=header, extrasaction='ignore'); w.writeheader(); w.writerows(rs)
    write('agency.txt', ['agency_id','agency_name','agency_url','agency_timezone','agency_lang','agency_phone'],
          [dict(agency_id=aid, agency_name=AGENCY_NAMES[aid], agency_url='https://rede-expressos.pt', agency_timezone='Europe/Lisbon', agency_lang='pt', agency_phone='') for aid in sorted(AGENCY_NAMES)])
    write('stops.txt', ['stop_id','stop_name','stop_lat','stop_lon','location_type'], sorted(stops.values(), key=lambda x: x['stop_id']))
    write('routes.txt', ['route_id','agency_id','route_short_name','route_long_name','route_desc','route_type','route_color','route_text_color'], sorted(routes.values(), key=lambda x: x['route_id']))
    write('trips.txt', ['route_id','service_id','trip_id','trip_headsign','trip_short_name','direction_id','block_id','shape_id','wheelchair_accessible','bikes_allowed'], trips)
    write('stop_times.txt', ['trip_id','arrival_time','departure_time','stop_id','stop_sequence','stop_headsign','pickup_type','drop_off_type','timepoint'], stop_times)
    write('calendar.txt', ['service_id','monday','tuesday','wednesday','thursday','friday','saturday','sunday','start_date','end_date'], cal_rows)
    write('calendar_dates.txt', ['service_id','date','exception_type'], sorted(cal_dates, key=lambda r: (r['service_id'], r['date'])))
    shape_rows = []
    for shp, pts in shapes.items():
        for i, (la, lo) in enumerate(pts):
            shape_rows.append(dict(shape_id=shp, shape_pt_lat=f'{la:.6f}', shape_pt_lon=f'{lo:.6f}', shape_pt_sequence=str(i)))
    write('shapes.txt', ['shape_id','shape_pt_lat','shape_pt_lon','shape_pt_sequence'], shape_rows)
    write('feed_info.txt', ['feed_publisher_name','feed_publisher_url','feed_lang','feed_start_date','feed_end_date','feed_version','feed_contact_url'],
          [dict(feed_publisher_name='personal scrape (Rede Expressos site)', feed_publisher_url='https://rede-expressos.pt', feed_lang='pt',
                feed_start_date=START.replace('-', ''), feed_end_date=END.replace('-', ''), feed_version=START + '_' + END,
                feed_contact_url='https://rede-expressos.pt')])
    write('attributions.txt', ['attribution_id','organization_name','is_producer','is_operator','is_authority','attribution_url'],
          [dict(attribution_id='rede-expressos-site', organization_name='Rede Expressos / RENEX / Mundial Turismo (dados do site rede-expressos.pt)',
                is_producer='1', is_operator='1', is_authority='0', attribution_url='https://rede-expressos.pt')])

    zip_path = HERE / 'rede-expressos.zip'
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(out.glob('*.txt')):
            info = zipfile.ZipInfo(f.name, date_time=(2026, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16
            z.writestr(info, f.read_bytes())
    print('trips', len(trips), 'routes', len(routes), 'stops', len(stops), 'stop_times', len(stop_times),
          'cal', len(cal_rows), 'cal_dates', len(cal_dates), 'shapes', len(shapes), 'shape_pts', len(shape_rows),
          'zip', zip_path.name, zip_path.stat().st_size)

if __name__ == '__main__':
    main()
