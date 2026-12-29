#!/usr/bin/env python3
"""Gera um GTFS NAO OFICIAL (pessoal) da rede Trevo (Evora) a partir da API JSON publica
do site trevo.com.pt (external-website-bff.api.ubirider.com), recolhida em 2026-12-29.
Uso: python3 gerar_trevo.py [pasta_trevo_api] [saida.zip]
"""
import json, csv, io, sys, os, zipfile, datetime, collections

api_dir = sys.argv[1] if len(sys.argv) > 1 else '/tmp/opencode/redes/trevo_api'
out_zip = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trevo-evora-20261229.zip')
m = json.load(open(os.path.join(api_dir, 'merged.json'), encoding='utf-8'))

# ---------- polyline decoder (Google encoded polyline, precision 5) ----------
def decode_polyline(s):
    pts = []
    i = lat = lng = 0
    while i < len(s):
        for is_lng in (False, True):
            shift = result = 0
            while True:
                if i >= len(s): return pts
                b = ord(s[i]) - 63
                i += 1
                result |= (b & 0x1f) << shift
                shift += 5
                if b < 0x20:
                    break
            d = ~(result >> 1) if (result & 1) else (result >> 1)
            if is_lng: lng += d
            else: lat += d
        pts.append((lat / 1e5, lng / 1e5))
    return pts

# ---------- calendars ----------
cal_by_id = {str(c['id']): c for c in m['calendars'].values()}
# service_id legivel a partir do nome do calendario (A-U, A-S, A-DF)
svc_by_cal = {}
for cid, c in cal_by_id.items():
    svc_by_cal[cid] = c.get('name') or f"CAL_{cid}"
assert len(set(svc_by_cal.values())) == len(svc_by_cal), "service_id duplicado"

def ymd(iso):
    return iso[:10].replace('-', '')

# ---------- ficheiros ----------
def csv_bytes(fieldnames, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator='\n', extrasaction='ignore')
    w.writeheader()
    for r in rows: w.writerow(r)
    return buf.getvalue().encode('utf-8')

routes_out = []
stops_out = []
trips_out = []
stop_times_out = []
shapes_out = []
shape_seen = {}

# paragens: todas as 300 da rede (ordenadas)
for s in sorted(m['stops'], key=lambda x: int(x['id'])):
    stops_out.append({
        'stop_id': str(s['id']), 'stop_name': (s.get('name') or '').strip(),
        'stop_lat': s['lat'], 'stop_lon': s['lng'], 'location_type': 0,
        'wheelchair_boarding': s.get('wheelchairAccessible', 0) or 0,
    })
stop_ids = {s['stop_id'] for s in stops_out}

# rotas
name_short = {7: 'Azul Sul', 12: 'Azul Norte'}
for r in sorted(m['routes'], key=lambda x: int(x['id'])):
    rid = str(r['id'])
    short = (r.get('shortName') or '').strip() or name_short.get(r['id']) or r['name']
    color = (r.get('color') or '').lstrip('#').upper() or None
    tcolor = (r.get('textColor') or '').lstrip('#').upper() or None
    routes_out.append({
        'route_id': rid, 'agency_id': 'TREVO', 'route_short_name': short,
        'route_long_name': (r.get('name') or '').strip(), 'route_type': r.get('type', 3),
        'route_color': color or '', 'route_text_color': tcolor or '',
        'route_sort_order': int(r['id']),
    })

trip_counter = 0
for rid, rp in sorted(m['details'].items(), key=lambda kv: int(kv[0])):
    det = rp['details']
    route = rp['route']
    shapes = det.get('shapes') or {}
    for sid, poly in shapes.items():
        sid_s = str(sid)
        if sid_s not in shape_seen:
            pts = decode_polyline(poly)
            # remove pontos consecutivos identicos
            pts2 = []
            for p in pts:
                if not pts2 or p != pts2[-1]: pts2.append(p)
            shape_seen[sid_s] = len(pts2)
            for seq, (lat, lng) in enumerate(pts2, 1):
                shapes_out.append({'shape_id': sid_s, 'shape_pt_lat': f'{lat:.6f}', 'shape_pt_lon': f'{lng:.6f}', 'shape_pt_sequence': seq})
    for pid, p in sorted(rp['patterns'].items(), key=lambda kv: int(kv[0])):
        stops_pat = [str(x) for x in p['stopSequence']]
        for s in stops_pat:
            if s not in stop_ids:
                raise SystemExit(f'stop {s} em route {rid} pattern {pid} nao existe em stops.txt')
        sid = str(p.get('shapeID') or '')
        headsign = (p.get('name') or det.get('defaultHeadsign') or route.get('defaultHeadsign') or route.get('name') or '').strip()
        for cid, arr in sorted(p['schedules'].items()):
            svc = svc_by_cal[str(cid)]
            for idx, times in enumerate(arr, 1):
                if len(times) != len(stops_pat):
                    raise SystemExit(f'times/stops mismatch route {rid} pat {pid} cal {cid}')
                trip_counter += 1
                tid = f'{rid}-{pid}-{svc}-{idx}'
                trips_out.append({
                    'route_id': rid, 'service_id': svc, 'trip_id': tid,
                    'trip_headsign': headsign, 'shape_id': sid, 'direction_id': 0,
                })
                for seq, (stop_id, t) in enumerate(zip(stops_pat, times), 1):
                    # aceita HH:MM:SS ou H:MM:SS; normaliza para HH:MM:SS
                    parts = str(t).split(':')
                    if len(parts) == 3:
                        hh, mm, ss = parts
                        tt = f'{int(hh):02d}:{int(mm):02d}:{int(ss):02d}'
                    elif len(parts) == 2:
                        hh, mm = parts
                        tt = f'{int(hh):02d}:{int(mm):02d}:00'
                    else:
                        tt = str(t)
                    stop_times_out.append({
                        'trip_id': tid, 'arrival_time': tt, 'departure_time': tt,
                        'stop_id': stop_id, 'stop_sequence': seq,
                    })

# calendar.txt
cal_out = []
for cid, c in sorted(cal_by_id.items(), key=lambda kv: int(kv[0])):
    cal_out.append({
        'service_id': svc_by_cal[cid],
        'monday': 1 if c.get('monday') else 0, 'tuesday': 1 if c.get('tuesday') else 0,
        'wednesday': 1 if c.get('wednesday') else 0, 'thursday': 1 if c.get('thursday') else 0,
        'friday': 1 if c.get('friday') else 0, 'saturday': 1 if c.get('saturday') else 0,
        'sunday': 1 if c.get('sunday') else 0,
        'start_date': ymd(c['startDate']), 'end_date': ymd(c['endDate']),
    })

# calendar_dates: feriados -> calendario indicado na API (A-DF); remove os restantes servicos ativos nesse dia
exc_dates = {}
for k, v in (m['exceptions'].get('dates') or {}).items():
    exc_dates[v[:10]] = str(m['exceptions']['ids'][k])
cd_out = []
wd_keys = ['monday','tuesday','wednesday','thursday','friday','saturday','sunday']
for day, target_cid in sorted(exc_dates.items()):
    dt = datetime.date.fromisoformat(day)
    wd = wd_keys[dt.weekday()]
    ds = day.replace('-', '')
    target_svc = svc_by_cal[target_cid]
    for cid, c in cal_by_id.items():
        svc = svc_by_cal[cid]
        active_normally = (c.get(wd) and ymd(c['startDate']) <= ds <= ymd(c['endDate']))
        if cid == target_cid:
            if not active_normally:
                cd_out.append({'service_id': svc, 'date': ds, 'exception_type': 1})
        else:
            if active_normally:
                cd_out.append({'service_id': svc, 'date': ds, 'exception_type': 2})
# ordenar/desduplicar calendar_dates
seen = set(); cd_final = []
for r in sorted(cd_out, key=lambda x: (x['service_id'], x['date'], x['exception_type'])):
    key = (r['service_id'], r['date'])
    if key in seen: continue
    seen.add(key); cd_final.append(r)

agency_out = [{
    'agency_id': 'TREVO', 'agency_name': 'Trevo - Transportes Rodoviários de Évora',
    'agency_url': 'https://trevo.com.pt/', 'agency_timezone': 'Europe/Lisbon',
    'agency_lang': 'pt', 'agency_phone': '+351 266 106 923', 'agency_email': 'geral@trevo.com.pt',
}]
feed_out = [{
    'feed_publisher_name': 'brutemaps (NAO OFICIAL - API publica do site Trevo)',
    'feed_publisher_url': 'https://trevo.com.pt/', 'feed_lang': 'pt',
    'feed_start_date': '20251215', 'feed_end_date': '20271231',
    'feed_version': 'trevo-api-20261229', 'default_lang': 'pt',
}]

def write_zip(path):
    files = {
        'agency.txt': csv_bytes(['agency_id','agency_name','agency_url','agency_timezone','agency_lang','agency_phone','agency_email'], agency_out),
        'stops.txt': csv_bytes(['stop_id','stop_name','stop_lat','stop_lon','location_type','wheelchair_boarding'], stops_out),
        'routes.txt': csv_bytes(['route_id','agency_id','route_short_name','route_long_name','route_type','route_color','route_text_color','route_sort_order'], routes_out),
        'calendar.txt': csv_bytes(['service_id','monday','tuesday','wednesday','thursday','friday','saturday','sunday','start_date','end_date'], cal_out),
        'calendar_dates.txt': csv_bytes(['service_id','date','exception_type'], cd_final),
        'shapes.txt': csv_bytes(['shape_id','shape_pt_lat','shape_pt_lon','shape_pt_sequence'], shapes_out),
        'trips.txt': csv_bytes(['route_id','service_id','trip_id','trip_headsign','shape_id','direction_id'], trips_out),
        'stop_times.txt': csv_bytes(['trip_id','arrival_time','departure_time','stop_id','stop_sequence'], stop_times_out),
        'feed_info.txt': csv_bytes(['feed_publisher_name','feed_publisher_url','feed_lang','feed_start_date','feed_end_date','feed_version','default_lang'], feed_out),
    }
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            zi = zipfile.ZipInfo(name, date_time=(2026, 12, 29, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data)
    print(f'escrito {path}: {len(routes_out)} rotas, {len(trips_out)} viagens, {len(stops_out)} paragens, {len(shapes_out)} pts de shapes, {len(cal_out)} servicos, {len(cd_final)} calendar_dates')

if __name__ == '__main__':
    write_zip(out_zip)
