#!/usr/bin/env python3
"""Shared helpers for the personal Azores GTFS feeds."""
import csv, datetime, json, math, os, time, urllib.parse, urllib.request, zipfile

CACHE_PATH = 'data/geocode_cache.json'
ISLAND_BBOX = {
    'pico': (38.35, 38.60, -28.60, -27.90),
    'flores': (39.35, 39.55, -31.30, -31.05),
    'graciosa': (38.98, 39.15, -28.10, -27.90),
    'santamaria': (36.90, 37.05, -25.25, -24.90),
}
ISLAND_NAMES = {
    'pico': 'Pico, Azores, Portugal',
    'flores': 'Flores, Azores, Portugal',
    'graciosa': 'Graciosa, Azores, Portugal',
    'santamaria': 'Santa Maria, Azores, Portugal',
}

def load_cache():
    if os.path.exists(CACHE_PATH):
        return json.load(open(CACHE_PATH, encoding='utf-8'))
    return {}

def save_cache(c):
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    json.dump(c, open(CACHE_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

def geocode(name, island, queries=None, cache=None, own_cache=False, append_fallback=True):
    if cache is None:
        cache = load_cache()
    if queries is None:
        queries = []
    if append_fallback:
        queries = list(queries) + [f'{name}, {ISLAND_NAMES[island]}', f'{name}, Azores, Portugal']
    else:
        queries = list(queries)
    # de-duplicate preserving order
    seen = set(); qs = []
    for q in queries:
        if q not in seen:
            seen.add(q); qs.append(q)
    queries = qs
    bbox = ISLAND_BBOX[island]
    for q in queries:
        key = f'{island}|{q}'
        if key in cache:
            res = cache[key]
            if res is None:
                continue
            return res
        url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode({
            'q': q, 'format': 'jsonv2', 'limit': 5, 'addressdetails': 1, 'countrycodes': 'pt'
        })
        req = urllib.request.Request(url, headers={'User-Agent': 'acores-ilhas-gtfs-personal/1.0 (personal transit research; contact: local)'})
        data = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = json.load(r)
                break
            except Exception as e:
                print('geocode retry', q, e)
                time.sleep(2)
        time.sleep(1.1)
        chosen = None
        inside = []
        for item in data or []:
            lat, lon = float(item['lat']), float(item['lon'])
            if bbox[0] <= lat <= bbox[1] and bbox[2] <= lon <= bbox[3]:
                inside.append({'lat': lat, 'lon': lon, 'display_name': item.get('display_name', ''),
                               'category': item.get('category', ''), 'type': item.get('type', '')})
        if inside:
            # prefer actual settlements (place=village/town/hamlet/locality) over boundaries/amenities
            pref = [x for x in inside if x['category'] == 'place']
            chosen = (pref or inside)[0]
        cache[key] = chosen
        if own_cache:
            save_cache(cache)
        if chosen:
            return chosen
    return None

def haversine(a, b):
    lat1, lon1 = math.radians(a[0]), math.radians(a[1])
    lat2, lon2 = math.radians(b[0]), math.radians(b[1])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))

def parse_hm(s):
    if s is None:
        return None
    s = s.strip().replace('h', ':').replace('H', ':')
    if ':' not in s:
        return None
    h, m = s.split(':')[:2]
    return int(h) * 60 + int(m)

def fmt_hm(minutes):
    minutes = int(round(minutes))
    return f'{minutes // 60:02d}:{minutes % 60:02d}:00'

def interpolate_times(stop_names, coords, anchors):
    """anchors: dict index -> minutes (must include 0 and len-1).
    Distribute time between consecutive anchors by cumulative straight-line distance
    between successive stops (documented as approximate intermediate times)."""
    n = len(stop_names)
    anchors = dict(anchors)
    if 0 not in anchors:
        anchors[0] = min(anchors.values())
    if n - 1 not in anchors:
        anchors[n - 1] = max(anchors.values())
    idxs = sorted(anchors)
    # cumulative distance
    cum = [0.0]
    for i in range(1, n):
        d = haversine(coords[stop_names[i - 1]], coords[stop_names[i]])
        cum.append(cum[-1] + d)
    times = [None] * n
    for i in idxs:
        times[i] = float(anchors[i])
    for a, b in zip(idxs, idxs[1:]):
        ta, tb = anchors[a], anchors[b]
        total = cum[b] - cum[a]
        for i in range(a + 1, b):
            if total > 1e-9:
                frac = (cum[i] - cum[a]) / total
            else:
                frac = (i - a) / (b - a)
            times[i] = ta + (tb - ta) * frac
    return [fmt_hm(t) for t in times], [1 if i in anchors else 0 for i in range(n)]

def write_csv(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def make_zip(out_dir, zip_path):
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(out_dir)):
            z.write(os.path.join(out_dir, fn), fn)

def write_common(out_dir, island_prefix, agency, feed_url, feed_start, feed_end, collect, attribution):
    agency_rows = [[agency['id'], agency['name'], agency['url'], 'Atlantic/Azores', 'pt',
                    agency.get('phone', ''), '', agency.get('email', '')]]
    feed_rows = [[
        f'GTFS pessoal não oficial — {agency["name"]} ({agency["island_label"]}, Açores), '
        f'compilado de horários públicos do operador',
        feed_url, 'pt', feed_start.strftime('%Y%m%d'), feed_end.strftime('%Y%m%d'),
        f'{collect}-personal-1', '', feed_url
    ]]
    attr_rows = [[
        f'{island_prefix}-DATA', agency['id'], '', '', attribution + '; feed GTFS pessoal não oficial',
        '1', '1', '0', agency['url'], '', ''
    ]]
    write_csv(f'{out_dir}/agency.txt', ['agency_id', 'agency_name', 'agency_url', 'agency_timezone', 'agency_lang', 'agency_phone', 'agency_fare_url', 'agency_email'], agency_rows)
    write_csv(f'{out_dir}/feed_info.txt', ['feed_publisher_name', 'feed_publisher_url', 'feed_lang', 'feed_start_date', 'feed_end_date', 'feed_version', 'feed_contact_email', 'feed_contact_url'], feed_rows)
    write_csv(f'{out_dir}/attributions.txt', ['attribution_id', 'agency_id', 'route_id', 'trip_id', 'organization_name', 'is_producer', 'is_operator', 'is_authority', 'attribution_url', 'attribution_email', 'attribution_phone'], attr_rows)

HOLIDAYS_2027 = [
    datetime.date(2027, 1, 1), datetime.date(2027, 3, 26), datetime.date(2027, 4, 25),
    datetime.date(2027, 5, 1), datetime.date(2027, 5, 27), datetime.date(2027, 6, 10),
    datetime.date(2027, 8, 15), datetime.date(2027, 10, 5), datetime.date(2027, 11, 1),
    datetime.date(2027, 12, 1), datetime.date(2027, 12, 8), datetime.date(2027, 12, 25),
]

def build_feed(island, prefix, agency, feed_url, attribution, routes, stops, services, trips,
               stop_ids=None, calendar_dates=None, shapes=None, stats_extra=None):
    """Generic GTFS writer. stops: dict name -> {lat, lon, desc?}; or list of dicts with name,id.
    routes: list {id, short, long, type, color?, text?}
    services: dict svc_id -> {days: set(0..6), start: date, end: date}
    trips: list {route_id, service_id, direction, headsign, stops: [(name, arr, dep, timepoint)]}
    """
    out = f'out/{island}/gtfs'
    os.makedirs(out, exist_ok=True)
    for fn in os.listdir(out):
        os.remove(os.path.join(out, fn))
    if stop_ids is None:
        stop_ids = {name: f'{prefix}_S{i:04d}' for i, name in enumerate(sorted(stops), 1)}
    stop_rows = []
    for name in sorted(stops, key=lambda n: stop_ids[n]):
        s = stops[name]
        desc = s.get('desc') or f'Paragem {name}; coordenadas aproximadas via Nominatim/OSM.'
        stop_rows.append([stop_ids[name], name, desc, f'{s["lat"]:.7f}', f'{s["lon"]:.7f}',
                          '', '0', '', 'Atlantic/Azores', '0'])
    route_rows = []
    for i, r in enumerate(routes, 1):
        route_rows.append([r['id'], agency['id'], r['short'], r['long'], r.get('desc', ''),
                           str(r.get('type', 3)), r.get('url', ''), r.get('color', ''), r.get('text', ''),
                           str(i)])
    weekday_names = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    cal_rows = []
    for sv, c in sorted(services.items()):
        mask = ['1' if i in c['days'] else '0' for i in range(7)]
        cal_rows.append([sv] + mask + [c['start'].strftime('%Y%m%d'), c['end'].strftime('%Y%m%d')])
    trips_sorted = sorted(trips, key=lambda t: (t['route_id'], t['direction'], t['service_id'],
                                                t['stops'][0][1], t['stops'][-1][2], t.get('headsign', '')))
    trip_rows, st_rows = [], []
    route_trip_counts = {}
    for i, t in enumerate(trips_sorted, 1):
        tid = f'{prefix}_{t["route_id"]}_{i:05d}'
        t['trip_id'] = tid
        trip_rows.append([t['route_id'], t['service_id'], tid, t.get('headsign', ''), str(t['direction']), '',
                          t.get('shape_id', '')])
        route_trip_counts[t['route_id']] = route_trip_counts.get(t['route_id'], 0) + 1
        for seq, (nm, arr, dep, tp) in enumerate(t['stops'], 1):
            st_rows.append([tid, arr, dep, stop_ids[nm], str(seq), '', '0', '0', '', str(tp)])
    cd_rows = sorted(set(tuple(x) for x in (calendar_dates or [])))
    shape_rows = []
    shape_pts = 0
    for sid in sorted((shapes or {}).keys()):
        for i, (lat, lon) in enumerate(shapes[sid], 1):
            shape_rows.append([sid, f'{lat:.7f}', f'{lon:.7f}', str(i)])
        shape_pts += len(shapes[sid])
    write_csv(f'{out}/stops.txt', ['stop_id', 'stop_name', 'stop_desc', 'stop_lat', 'stop_lon', 'zone_id', 'location_type', 'parent_station', 'stop_timezone', 'wheelchair_boarding'], stop_rows)
    write_csv(f'{out}/routes.txt', ['route_id', 'agency_id', 'route_short_name', 'route_long_name', 'route_desc', 'route_type', 'route_url', 'route_color', 'route_text_color', 'route_sort_order'], route_rows)
    write_csv(f'{out}/trips.txt', ['route_id', 'service_id', 'trip_id', 'trip_headsign', 'direction_id', 'block_id', 'shape_id'], trip_rows)
    write_csv(f'{out}/stop_times.txt', ['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence', 'stop_headsign', 'pickup_type', 'drop_off_type', 'shape_dist_traveled', 'timepoint'], st_rows)
    write_csv(f'{out}/calendar.txt', ['service_id', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday', 'start_date', 'end_date'], cal_rows)
    write_csv(f'{out}/calendar_dates.txt', ['service_id', 'date', 'exception_type'], [list(x) for x in cd_rows])
    if shape_rows:
        write_csv(f'{out}/shapes.txt', ['shape_id', 'shape_pt_lat', 'shape_pt_lon', 'shape_pt_sequence'], shape_rows)
    if shapes is not None:
        pass
    feed_start = min(c['start'] for c in services.values())
    feed_end = max(c['end'] for c in services.values())
    write_common(out, prefix, agency, feed_url, feed_start, feed_end, '2026-12-29', attribution)
    zip_path = f'out/{island}.zip'
    make_zip(out, zip_path)
    stats = {
        'island': island, 'routes': len(route_rows), 'trips': len(trip_rows),
        'stop_times': len(st_rows), 'stops': len(stop_rows),
        'services': sorted(services.keys()), 'calendar_dates': len(cd_rows),
        'shapes': len((shapes or {})), 'shape_points': shape_pts,
        'trips_by_route': route_trip_counts,
    }
    if stats_extra:
        stats.update(stats_extra)
    json.dump(stats, open(f'data/stats_{island}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(stats, ensure_ascii=False, indent=1))
    return stats
