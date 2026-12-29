#!/usr/bin/env python3
"""Build unofficial GTFS for Terceira (MobiAzores) and Faial (Farias) from the official
Ubirider BFF structured network/schedule JSON saved under raw/<island>/api/."""
import csv, datetime, json, os, zipfile
from collections import Counter, defaultdict

FEED_START = datetime.date(2026, 12, 29)
FEED_END = datetime.date(2027, 12, 31)
COLLECT = '2026-12-29'

CONFIG = {
    'terceira': {
        'prefix': 'TER', 'agency_id': 'MOBI', 'agency_name': 'MobiAzores (Empresa de Viação Terceirense)',
        'agency_url': 'https://www.mobiazores.pt', 'route_color_fallback': '0069E4',
        'attribution': 'MobiAzores / Empresa de Viação Terceirense — horários públicos em mobiazores.pt',
    },
    'faial': {
        'prefix': 'FAI', 'agency_id': 'FARIAS', 'agency_name': 'Farias, Lda',
        'agency_url': 'https://www.farias.pt', 'route_color_fallback': '229ECC',
        'attribution': 'Farias, Lda — horários públicos em farias.pt',
    },
}

def decode_polyline(poly, precision=5):
    coords, idx, lat, lon = [], 0, 0, 0
    fac = 10 ** precision
    while idx < len(poly):
        for is_lon in (False, True):
            shift = result = 0
            while True:
                b = ord(poly[idx]) - 63
                idx += 1
                result |= (b & 0x1f) << shift
                shift += 5
                if b < 0x20:
                    break
            d = ~(result >> 1) if (result & 1) else (result >> 1)
            if is_lon:
                lon += d
            else:
                lat += d
        coords.append((lat / fac, lon / fac))
    return coords

def write_csv(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def build(island, cfg):
    net = json.load(open(f'raw/{island}/api/network.json', encoding='utf-8'))
    details = json.load(open(f'raw/{island}/api/route_details.json', encoding='utf-8'))
    schedules = json.load(open(f'raw/{island}/api/schedules.json', encoding='utf-8'))
    stops_by_id = {s['id']: s for s in net['stops']}
    routes_by_id = {r['id']: r for r in net['routes']}
    P = cfg['prefix']

    # gather calendars and trip definitions
    all_cals = {}   # cid -> calendar dict (consistent across patterns)
    cal_payloads = defaultdict(set)
    trips = []
    used_stop_ids = set()
    used_shape_ids = set()
    used_route_ids = set()
    skipped_old = 0
    warnings = []
    for r in net['routes']:
        rid = r['id']
        det = details[str(rid)]
        for pid in det['patterns']['ids']:
            p = det['patterns']['entities'][str(pid)]
            seq = p['stopSequence']
            shape = det['shapes'].get(str(p['shapeID']))
            sched = schedules[f'{rid}:{pid}']
            cals = sched.get('calendars', {}) if isinstance(sched, dict) else {}
            for cid, c in cals.items():
                cal_payloads[cid].add(json.dumps(c, sort_keys=True))
                c_start = datetime.date.fromisoformat(c['startDate'][:10])
                c_end = datetime.date.fromisoformat(c['endDate'][:10])
                if not c.get('isActive', True):
                    continue
                if c_end < FEED_START or c_start > FEED_END:
                    continue
                if cid not in all_cals:
                    all_cals[cid] = c
                elif json.dumps(all_cals[cid], sort_keys=True) != json.dumps(c, sort_keys=True):
                    warnings.append(f'inconsistent calendar {cid}')
            for cid, trip_list in sched.get('schedules', {}).items():
                if cid not in all_cals:
                    skipped_old += len(trip_list)
                    continue
                if str(p['shapeID']) not in det['shapes']:
                    warnings.append(f'missing shape {p["shapeID"]} route {rid} pat {pid}')
                    shape = None
                for ti, times in enumerate(trip_list):
                    if len(times) != len(seq):
                        warnings.append(f'len mismatch route {rid} pat {pid} cal {cid}')
                        continue
                    if not shape:
                        continue
                    trips.append({
                        'route_id': rid, 'pattern_id': pid, 'calendar_id': cid,
                        'shape_id': p['shapeID'], 'seq': seq, 'times': times,
                        'headsign': p.get('name') or stops_by_id[seq[-1]]['name'],
                    })
                    used_stop_ids.update(seq)
                    used_shape_ids.add(str(p['shapeID']))
                    used_route_ids.add(rid)

    # sort and assign trip ids
    trips.sort(key=lambda t: (t['route_id'], t['pattern_id'], t['calendar_id'], t['times'][0], t['times'][-1], t['seq'][0], t['seq'][-1]))
    # ensure no duplicate identical trip in same service/pattern/time? keep all but deterministic
    for i, t in enumerate(trips, 1):
        t['trip_id'] = f'{P}_{t["route_id"]:02d}_{t["pattern_id"]:03d}_{t["calendar_id"]}_{i:05d}'

    out = f'out/{island}/gtfs'
    os.makedirs(out, exist_ok=True)
    for fn in os.listdir(out):
        os.remove(os.path.join(out, fn))

    # stops
    stop_rows = []
    for sid in sorted(used_stop_ids):
        s = stops_by_id[sid]
        desc = f'Paragem oficial da rede ({cfg["agency_name"]}); coordenadas fornecidas pelo operador.'
        stop_rows.append([f'{P}_S{sid:04d}', s['name'], desc, f'{s["lat"]:.7f}', f'{s["lng"]:.7f}',
                          '', str(s.get('locationType') or 0), '', 'Atlantic/Azores',
                          str(s.get('wheelchairAccessible') or 0)])

    # routes
    route_rows = []
    for rid in sorted(used_route_ids):
        r = routes_by_id[rid]
        color = (r.get('color') or '').lstrip('#') or cfg['route_color_fallback']
        text = (r.get('textColor') or '').lstrip('#') or 'FFFFFF'
        route_rows.append([f'{P}_R{rid:02d}', cfg['agency_id'], r.get('shortName') or str(rid),
                           r.get('name') or r.get('shortName') or '', '', str(r.get('type') or 3),
                           '', color, text, str(rid)])

    # trips / stop_times
    weekday_names = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    trip_rows, st_rows = [], []
    for t in trips:
        r = routes_by_id[t['route_id']]
        direction = 0 if (t['headsign'] == (r.get('defaultHeadsign') or '')) else 1
        trip_rows.append([f'{P}_R{t["route_id"]:02d}', f'{P}_C{t["calendar_id"]}', t['trip_id'],
                          t['headsign'], str(direction), '', f'{P}_SH{t["shape_id"]}'])
        for i, (sid, tm) in enumerate(zip(t['seq'], t['times']), 1):
            st_rows.append([t['trip_id'], tm, tm, f'{P}_S{sid:04d}', str(i), '', '0', '0', '', '1'])

    # calendar
    cal_rows = []
    service_ids = {}
    for cid in sorted(all_cals, key=lambda x: int(x)):
        c = all_cals[cid]
        start = max(datetime.date.fromisoformat(c['startDate'][:10]), FEED_START)
        end = min(datetime.date.fromisoformat(c['endDate'][:10]), FEED_END)
        sv = f'{P}_C{cid}'
        service_ids[cid] = sv
        mask = ['1' if c.get(d) else '0' for d in weekday_names]
        cal_rows.append([sv] + mask + [start.strftime('%Y%m%d'), end.strftime('%Y%m%d')])

    # calendar_dates: handle Faial 2026-12-31 exception (Saturday service instead of weekday)
    cal_date_rows = []
    exception_payloads = set()
    for key, v in schedules.items():
        e = v.get('exceptions') if isinstance(v, dict) else None
        if e and (e.get('dates') or e.get('ids')):
            exception_payloads.add(json.dumps(e, sort_keys=True))
    exception_notes = []
    for ep in sorted(exception_payloads):
        e = json.loads(ep)
        # dates: exception_id -> ISO date; ids: exception_id -> calendar_id to run
        for eid, datestr in e.get('dates', {}).items():
            date = datetime.date.fromisoformat(datestr[:10])
            if not (FEED_START <= date <= FEED_END):
                continue
            target_cid = e.get('ids', {}).get(eid)
            ymd = date.strftime('%Y%m%d')
            # remove any normally active service that day, then add target calendar service
            for cid, sv in service_ids.items():
                c = all_cals[cid]
                wd = weekday_names[date.weekday()]
                if c.get(wd):
                    cal_date_rows.append([sv, ymd, '2'])
            if target_cid in service_ids:
                cal_date_rows.append([service_ids[target_cid], ymd, '1'])
                exception_notes.append(f'{date.isoformat()}: cal {target_cid} only (exception payload)')
            else:
                exception_notes.append(f'{date.isoformat()}: no target calendar {target_cid}')

    # shapes
    shape_rows = []
    shape_pts_total = 0
    all_shapes = {}
    for det in details.values():
        all_shapes.update(det.get('shapes', {}))
    for sid in sorted(used_shape_ids, key=lambda x: int(x)):
        pts = decode_polyline(all_shapes[sid])
        for i, (lat, lon) in enumerate(pts, 1):
            shape_rows.append([f'{P}_SH{sid}', f'{lat:.7f}', f'{lon:.7f}', str(i)])
        shape_pts_total += len(pts)

    agency_rows = [[cfg['agency_id'], cfg['agency_name'], cfg['agency_url'], 'Atlantic/Azores', 'pt', '', '', '']]
    feed_rows = [[
        f'GTFS pessoal não oficial — {cfg["agency_name"]} ({island.title()}, Açores), a partir da rede/horários públicos do operador',
        cfg['agency_url'], 'pt', FEED_START.strftime('%Y%m%d'), FEED_END.strftime('%Y%m%d'),
        f'{COLLECT}-personal-1', '', cfg['agency_url']
    ]]
    attr_rows = [[
        f'{P}-DATA', cfg['agency_id'], '', '', cfg['attribution'] + '; feed GTFS pessoal não oficial',
        '1', '1', '0', cfg['agency_url'], '', ''
    ]]

    write_csv(f'{out}/agency.txt', ['agency_id', 'agency_name', 'agency_url', 'agency_timezone', 'agency_lang', 'agency_phone', 'agency_fare_url', 'agency_email'], agency_rows)
    write_csv(f'{out}/stops.txt', ['stop_id', 'stop_name', 'stop_desc', 'stop_lat', 'stop_lon', 'zone_id', 'location_type', 'parent_station', 'stop_timezone', 'wheelchair_boarding'], stop_rows)
    write_csv(f'{out}/routes.txt', ['route_id', 'agency_id', 'route_short_name', 'route_long_name', 'route_desc', 'route_type', 'route_url', 'route_color', 'route_text_color', 'route_sort_order'], route_rows)
    write_csv(f'{out}/trips.txt', ['route_id', 'service_id', 'trip_id', 'trip_headsign', 'direction_id', 'block_id', 'shape_id'], trip_rows)
    write_csv(f'{out}/stop_times.txt', ['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence', 'stop_headsign', 'pickup_type', 'drop_off_type', 'shape_dist_traveled', 'timepoint'], st_rows)
    write_csv(f'{out}/calendar.txt', ['service_id', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday', 'start_date', 'end_date'], cal_rows)
    write_csv(f'{out}/calendar_dates.txt', ['service_id', 'date', 'exception_type'], sorted(set(tuple(x) for x in cal_date_rows)))
    write_csv(f'{out}/shapes.txt', ['shape_id', 'shape_pt_lat', 'shape_pt_lon', 'shape_pt_sequence'], shape_rows)
    write_csv(f'{out}/feed_info.txt', ['feed_publisher_name', 'feed_publisher_url', 'feed_lang', 'feed_start_date', 'feed_end_date', 'feed_version', 'feed_contact_email', 'feed_contact_url'], feed_rows)
    write_csv(f'{out}/attributions.txt', ['attribution_id', 'agency_id', 'route_id', 'trip_id', 'organization_name', 'is_producer', 'is_operator', 'is_authority', 'attribution_url', 'attribution_email', 'attribution_phone'], attr_rows)

    zip_path = f'out/{island}.zip'
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(out)):
            z.write(os.path.join(out, fn), fn)

    stats = {
        'island': island, 'agency': cfg['agency_name'],
        'routes': len(route_rows), 'trips': len(trip_rows), 'stop_times': len(st_rows),
        'stops': len(stop_rows), 'shapes': len(used_shape_ids), 'shape_points': shape_pts_total,
        'services': sorted(service_ids.values()),
        'calendars_raw': len(cal_payloads), 'skipped_stale_trips': skipped_old,
        'calendar_dates': len(set(tuple(x) for x in cal_date_rows)),
        'exception_notes': exception_notes,
        'route_names': {r['shortName']: r['name'] for r in net['routes'] if r['id'] in used_route_ids},
        'warnings': warnings[:50], 'warning_count': len(warnings),
    }
    os.makedirs('data', exist_ok=True)
    json.dump(stats, open(f'data/stats_{island}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({k: stats[k] for k in ['island','routes','trips','stop_times','stops','shapes','shape_points','services','skipped_stale_trips','calendar_dates','exception_notes','warning_count']}, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    for island in ('terceira', 'faial'):
        build(island, CONFIG[island])
