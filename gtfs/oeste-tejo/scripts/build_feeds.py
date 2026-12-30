#!/usr/bin/env python3
"""Build unofficial personal GTFS feeds for the Oeste/Tejo group operators
(Rodoviária do Oeste, RodoLezíria, Rodoviária do Tejo if present) from the collected
Bitcliq engine data (circ_tasks.json + intermediates.json + stop_coords.json)."""
import csv, io, json, os, re, sys, unicodedata, zipfile, hashlib
from collections import defaultdict, Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import norm, ROOT

FEED_START = date(2026, 12, 30)
FEED_END = date(2027, 12, 31)

# Portuguese national holidays in the feed window (2027); 2026-12-30..31 none.
HOLIDAYS = {
    date(2027, 1, 1), date(2027, 3, 26), date(2027, 3, 28), date(2027, 4, 25),
    date(2027, 5, 1), date(2027, 5, 27), date(2027, 6, 10), date(2027, 8, 15),
    date(2027, 10, 5), date(2027, 11, 1), date(2027, 12, 1), date(2027, 12, 8),
    date(2027, 12, 25),
}

# School/vacation calendar used by the engine DB (confirmed against RDO notes and
# live date probes: school ends 15 Dec 2026, vacation starts 16 Dec 2026).
SCHOOL_RANGES = [
    (date(2026, 9, 14), date(2026, 12, 15)),
    (date(2027, 1, 4), date(2027, 3, 19)),
    (date(2027, 4, 5), date(2027, 6, 30)),
    # 2027/2028 approximate (not published at collection date)
    (date(2027, 9, 13), date(2027, 12, 15)),
]
VACATION_RANGES = [
    (date(2026, 12, 16), date(2027, 1, 3)),
    (date(2027, 2, 8), date(2027, 2, 10)),
    (date(2027, 3, 20), date(2027, 4, 4)),
    (date(2027, 7, 1), date(2027, 9, 12)),
    # 2027/2028 approximate
    (date(2027, 12, 16), date(2027, 12, 31)),
]

AGENCIES = {
    'RDO': {
        'agency_id': 'RDO',
        'agency_name': 'Rodoviária do Oeste, Lda.',
        'agency_url': 'https://rodoviariadooeste.pt/',
        'agency_timezone': 'Europe/Lisbon',
        'agency_lang': 'pt',
        'ops': ['RDO', 'RV', 'RA', 'RR'],
    },
    'RLZ': {
        'agency_id': 'RLZ',
        'agency_name': 'RodoLezíria — Transportes Rodoviários de Passageiros, Unipessoal, Lda.',
        'agency_url': 'https://rodoleziria.pt/',
        'agency_timezone': 'Europe/Lisbon',
        'agency_lang': 'pt',
        'ops': ['RZ', 'RL', 'RE', 'RCS'],
    },
    'RT': {
        'agency_id': 'RT',
        'agency_name': 'Rodoviária do Tejo, SA',
        'agency_url': 'https://www.rodotejo.pt/',
        'agency_timezone': 'Europe/Lisbon',
        'agency_lang': 'pt',
        'ops': ['RT'],
    },
}

def daterange(a, b):
    d = a
    while d <= b:
        yield d
        d += timedelta(days=1)

def in_ranges(d, ranges):
    return any(a <= d <= b for a, b in ranges)

def parse_time(t):
    if not t: return None
    t = t.strip()
    m = re.match(r'^(\d{1,2}):(\d{2})(?::(\d{2}))?$', t)
    if not m: return None
    return int(m.group(1)) * 60 + int(m.group(2))

def fmt_time(minutes):
    h, m = divmod(int(minutes), 60)
    return f'{h:02d}:{m:02d}:00'

def parse_intermediates(s):
    out = []
    if not s: return out
    for part in s.split('|'):
        part = part.strip()
        if not part: continue
        m = re.match(r'^(\d{1,2}:\d{2})\s+(.+)$', part)
        if m:
            out.append((m.group(1), m.group(2).strip()))
    return out

def freq_predicate(freq):
    s = norm(freq).lower()
    HOL = HOLIDAYS
    def is_hol(d): return d in HOL
    if s == 'todos os dias':
        return lambda d: True
    if s == 'dias uteis':
        return lambda d: d.weekday() < 5 and d not in HOL
    if s in ('diariamente excepto feriados', 'diariamente excepto feriado'):
        return lambda d: d not in HOL
    if s in ('sabados domingos e feriados', 'sabados domingos feriados'):
        return lambda d: d.weekday() >= 5 or d in HOL
    if s in ('sabados e feriados', 'sabados feriados'):
        return lambda d: d.weekday() == 5 or d in HOL
    if s == 'domingos e feriados':
        return lambda d: d.weekday() == 6 or d in HOL
    if s.startswith('aos sabados'):
        return lambda d: d.weekday() == 5 and d not in HOL
    if s.startswith('excepto sabados e domingos'):
        return lambda d: d.weekday() < 5
    if s == 'dias uteis e sabados excepto se feriado':
        return lambda d: d.weekday() <= 5 and d not in HOL
    if s == '3as a sabados no dia seguinte a feriado nao se efectua':
        return lambda d: (1 <= d.weekday() <= 5) and ((d - timedelta(days=1)) not in HOL)
    if s.startswith('as 6as ou 5as se vespera de feriado'):
        return lambda d: ((d.weekday() == 4 and d not in HOL) or
                          (d.weekday() == 3 and d not in HOL and (d + timedelta(days=1)) in HOL))
    # weekday specific patterns: "as 2as 3as e 5as excepto se feriado"
    if s.startswith('as '):
        days = set(int(x) - 2 for x in re.findall(r'\b([2-6])as\b', s))
        if days:
            excl = 'excepto' in s and 'feriado' in s
            if excl:
                return lambda d, days=days: d.weekday() in days and d not in HOL
            return lambda d, days=days: d.weekday() in days
    raise ValueError(f'unknown Frequency: {freq!r} (norm={s!r})')

def period_predicate(period):
    p = unicodedata.normalize('NFKD', period).encode('ascii', 'ignore').decode().strip().lower()
    if p == 'todo o ano' or p == 'todo ano':
        return lambda d: True
    if p.startswith('periodo esc'):
        return lambda d: in_ranges(d, SCHOOL_RANGES)
    if p.startswith('ferias esc'):
        return lambda d: in_ranges(d, VACATION_RANGES)
    m = re.match(r'^(\d{1,2})/(\d{1,2})\s*a\s*(\d{1,2})/(\d{1,2})$', p)
    if m:
        d1, m1, d2, m2 = map(int, m.groups())
        start = (m1, d1); end = (m2, d2)
        def pred(d, start=start, end=end):
            md = (d.month, d.day)
            if start <= end:
                return start <= md <= end
            return md >= start or md <= end
        return pred
    raise ValueError(f'unknown Period: {period!r}')

def make_service_dates(freq, period):
    fp = freq_predicate(freq); pp = period_predicate(period)
    active = set()
    for d in daterange(FEED_START, FEED_END):
        if fp(d) and pp(d):
            active.add(d)
    return active

def service_defs(used_pairs):
    """Return mapping (freq,period) -> {service_id, active sorted}; calendar rows and calendar_dates."""
    out = {}
    cal_rows = []; cd_rows = []
    for freq, period in sorted(used_pairs):
        active = make_service_dates(freq, period)
        if not active:
            out[(freq, period)] = None
            continue
        h = hashlib.sha1(f'{freq}|{period}'.encode()).hexdigest()[:8].upper()
        sid = f'SVC_{h}'
        dates = sorted(active)
        start, end = dates[0], dates[-1]
        wd_mask = {d.weekday() for d in dates}
        names = ['monday','tuesday','wednesday','thursday','friday','saturday','sunday']
        cal_rows.append({
            'service_id': sid,
            **{names[i]: 1 if i in wd_mask else 0 for i in range(7)},
            'start_date': start.strftime('%Y%m%d'), 'end_date': end.strftime('%Y%m%d'),
        })
        active_set = set(dates)
        for d in daterange(start, end):
            if d.weekday() in wd_mask and d not in active_set:
                cd_rows.append({'service_id': sid, 'date': d.strftime('%Y%m%d'), 'exception_type': '2'})
        out[(freq, period)] = {'service_id': sid, 'active': len(dates), 'start': start, 'end': end}
    return out, cal_rows, cd_rows

def slug(s):
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_')

def canon_line(x):
    x = str(x).strip()
    return str(int(x)) if x.isdigit() else x

def build_line_names():
    names = {}
    # CIMLT RodoLezíria
    rl = json.load(open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'rodoleziria_linhas.json')))
    for e in rl:
        names[('RLZ', canon_line(e['line']))] = e['route']
    # STePP 2024
    for r in csv.DictReader(open(os.path.join(ROOT, 'raw', 'stepp', 'servicos.csv'), encoding='utf-8-sig')):
        opid = r['id_operador']; line = canon_line(r['servico'])
        d = re.sub(r'\s+', ' ', r['designacao'].strip())
        ag = {'34': 'RDO', '102': 'RT', '1033': 'RLZ'}.get(opid)
        if not ag: continue
        key = (ag, line)
        if key not in names or len(d) < len(names[key]):
            names[key] = d
    return names

def write_csv(rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction='ignore', lineterminator='\n')
    w.writeheader()
    for r in rows: w.writerow(r)
    return buf.getvalue()

def load_all(folder=None):
    folder = folder or ROOT
    tasks = json.load(open(os.path.join(folder, 'raw', 'oeste-tejo', 'circ_tasks.json')))['tasks']
    synth = os.path.join(folder, 'raw', 'bitcliq', 'intermediates_synth.json')
    inter_path = synth if os.path.exists(synth) else os.path.join(folder, 'raw', 'bitcliq', 'intermediates.json')
    inter = json.load(open(inter_path))
    stops_master = json.load(open(os.path.join(folder, 'raw', 'bitcliq', 'stops_master.json')))
    coords = json.load(open(os.path.join(folder, 'raw', 'oeste-tejo', 'stop_coords.json')))
    return tasks, inter, stops_master, coords

def build_feed(feed_name, agency_keys, line_names, tasks, inter, stops_master, stop_coords, out_dir):
    ops = set()
    agencies = []
    for ak in agency_keys:
        a = AGENCIES[ak]
        agencies.append({k: a[k] for k in ['agency_id','agency_name','agency_url','agency_timezone','agency_lang']})
        ops |= set(a['ops'])
    # stop registry: key -> info
    stop_info = {}
    def register_stop(name):
        k = norm(name)
        if k not in stop_info:
            c = stop_coords.get(k, {})
            stop_info[k] = {
                'name': c.get('name') or name.strip(),
                'lat': c.get('lat'), 'lon': c.get('lon'),
                'source': c.get('source', 'unknown'),
            }
        return k
    # build trips
    raw_trips = []
    used_pairs = set()
    skipped = []
    for tk, t in sorted(tasks.items()):
        if t['op'] not in ops: continue
        if tk not in inter: continue
        dep = parse_time(t['dep']); arr = parse_time(t['arr'])
        if dep is None or arr is None:
            skipped.append((tk, 'bad endpoint time')); continue
        seq = [(dep, stops_master.get(t['o'], t['o']))]
        for tm, nm in parse_intermediates(inter[tk]):
            m = parse_time(tm)
            if m is not None: seq.append((m, nm))
        seq.append((arr, stops_master.get(t['d'], t['d'])))
        # normalize times: midnight wrap vs small non-monotonic
        offset = 0; prev = None
        norm_seq = []
        for m, nm in seq:
            mm = m + offset
            if prev is not None and mm < prev:
                if prev - mm > 6*60:
                    offset += 24*60; mm = m + offset
                else:
                    mm = prev
            prev = mm
            norm_seq.append((mm, nm))
        if len(norm_seq) < 2: continue
        if norm_seq[-1][0] <= norm_seq[0][0]:  # ensure >? GTFS allows >= but avoid zero-length
            if norm_seq[-1][0] < norm_seq[0][0]: norm_seq[-1] = (norm_seq[0][0], norm_seq[-1][1])
        keys = [register_stop(nm) for _, nm in norm_seq]
        used_pairs.add((t['freq'], t['period']))
        raw_trips.append({'task': t, 'key': tk, 'seq': norm_seq, 'keys': keys})
    svc_map, cal_rows, cd_rows = service_defs(used_pairs)
    # derive route names for rows without a reference designation (most common endpoint pair)
    name_votes = defaultdict(Counter)
    for tr in raw_trips:
        t = tr['task']; crow = canon_line(t['row'])
        key = (t['agency'], crow)
        if key not in line_names:
            a = stops_master.get(t['o'], t['o']); b = stops_master.get(t['d'], t['d'])
            name_votes[key][f'{a} - {b}'] += 1
    for key, cnt in name_votes.items():
        line_names.setdefault(key, cnt.most_common(1)[0][0])
    # stable unique stop ids for all stops used in this feed
    all_used_keys = sorted({k for tr in raw_trips for k in tr['keys']})
    stop_ids = {}
    seen_slug = {}
    for k in all_used_keys:
        base = 'OE_' + slug(k)[:60]
        if base in seen_slug:
            seen_slug[base] += 1
            sid = f'{base}_{seen_slug[base]}'
        else:
            seen_slug[base] = 0; sid = base
        stop_ids[k] = sid
    # trips/routes/stop_times
    routes = {}
    trips_out = []; st_out = []
    route_rows = []
    for tr in raw_trips:
        t = tr['task']; ag = t['agency']; op = t['op']; row = t['row']
        svc = svc_map.get((t['freq'], t['period']))
        if not svc:
            skipped.append((tr['key'], f'no active dates for {t["freq"]}/{t["period"]}'))
            continue
        rid = f'{ag}_{row}'
        if rid not in routes:
            crow = canon_line(row)
            ln = line_names.get((ag, crow))
            if not ln:
                # try any agency (row numbers are shared historically) preferring same-ish region
                for a2 in ('RDO', 'RLZ', 'RT'):
                    if (a2, crow) in line_names:
                        ln = line_names[(a2, crow)]; break
            if not ln:
                ln = f'{stops_master.get(t["o"], t["o"])} - {stops_master.get(t["d"], t["d"])}'
            routes[rid] = {
                'route_id': rid, 'agency_id': ag, 'route_short_name': str(row),
                'route_long_name': ln, 'route_type': 3,
            }
        trip_id = f'{ag}_{op}_{row}_{t["c"]}'
        headsign = stop_info[tr['keys'][-1]]['name']
        trips_out.append({
            'route_id': rid, 'service_id': svc['service_id'], 'trip_id': trip_id,
            'trip_headsign': headsign,
        })
        for i, ((m, _), k) in enumerate(zip(tr['seq'], tr['keys'])):
            sid = stop_ids[k]
            st_out.append({
                'trip_id': trip_id, 'arrival_time': fmt_time(m), 'departure_time': fmt_time(m),
                'stop_id': sid, 'stop_sequence': i + 1,
            })
        tr['route_id'] = rid; tr['trip_id'] = trip_id
    # unique stops actually used
    used_keys = set()
    for tr in raw_trips:
        if 'trip_id' in tr: used_keys.update(tr['keys'])
    stop_rows = []
    for k in all_used_keys:
        info = stop_info[k]
        if info['lat'] is None or info['lon'] is None:
            raise ValueError(f'stop without coordinates: {info["name"]}')
        stop_rows.append({
            'stop_id': stop_ids[k], 'stop_name': info['name'],
            'stop_lat': f'{info["lat"]:.6f}', 'stop_lon': f'{info["lon"]:.6f}',
            'stop_desc': '', 'stop_code': '',
        })
    route_rows = sorted(routes.values(), key=lambda r: (int(r['route_short_name']) if str(r['route_short_name']).isdigit() else 999999, r['route_short_name']))
    feed_info = [{
        'feed_publisher_name': f'Recolha pessoal não oficial — {feed_name} (motor Bitcliq dos sites)',
        'feed_publisher_url': agencies[0]['agency_url'],
        'feed_lang': 'pt',
        'feed_start_date': FEED_START.strftime('%Y%m%d'),
        'feed_end_date': FEED_END.strftime('%Y%m%d'),
        'feed_version': '2026-12-30-recolha-pessoal-nao-oficial',
        'feed_contact_url': agencies[0]['agency_url'],
    }]
    attributions = []
    for a in agencies:
        attributions.append({
            'attribution_id': 'SRC_' + a['agency_id'], 'agency_id': a['agency_id'],
            'organization_name': a['agency_name'], 'attribution_url': a['agency_url'],
            'is_producer': 1, 'is_operator': 1, 'is_authority': 0,
        })
    files = {
        'agency.txt': write_csv(agencies, ['agency_id','agency_name','agency_url','agency_timezone','agency_lang']),
        'stops.txt': write_csv(stop_rows, ['stop_id','stop_name','stop_lat','stop_lon','stop_desc','stop_code']),
        'routes.txt': write_csv(route_rows, ['route_id','agency_id','route_short_name','route_long_name','route_type']),
        'trips.txt': write_csv(trips_out, ['route_id','service_id','trip_id','trip_headsign']),
        'stop_times.txt': write_csv(st_out, ['trip_id','arrival_time','departure_time','stop_id','stop_sequence']),
        'calendar.txt': write_csv(cal_rows, ['service_id','monday','tuesday','wednesday','thursday','friday','saturday','sunday','start_date','end_date']),
        'calendar_dates.txt': write_csv(cd_rows, ['service_id','date','exception_type']),
        'feed_info.txt': write_csv(feed_info, ['feed_publisher_name','feed_publisher_url','feed_lang','feed_start_date','feed_end_date','feed_version','feed_contact_url']),
        'attributions.txt': write_csv(attributions, ['attribution_id','agency_id','organization_name','attribution_url','is_producer','is_operator','is_authority']),
    }
    os.makedirs(out_dir, exist_ok=True)
    zp = os.path.join(out_dir, f'{feed_name}.zip')
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for fn, content in files.items(): z.writestr(fn, content)
    lats = [float(r['stop_lat']) for r in stop_rows]; lons = [float(r['stop_lon']) for r in stop_rows]
    stats = {
        'feed': feed_name, 'routes': len(route_rows), 'trips': len(trips_out),
        'stops': len(stop_rows), 'stop_times': len(st_out), 'services': len(cal_rows),
        'calendar_dates': len(cd_rows), 'skipped': len(skipped),
        'bbox': [min(lats), min(lons), max(lats), max(lons)] if stop_rows else None,
        'agencies': [a['agency_id'] for a in agencies],
    }
    json.dump({'stats': stats, 'skipped': skipped[:200], 'services': {f'{k[0]}|{k[1]}': (v['service_id'] if v else None) for k,v in svc_map.items()}},
              open(os.path.join(out_dir, f'{feed_name}.stats.json'), 'w'), ensure_ascii=False, indent=1)
    print(feed_name, stats)
    return stats

def main(folder=None, out_dir=None):
    folder = folder or ROOT
    out_dir = out_dir or os.path.join(folder, 'out')
    tasks, inter, stops_master, stop_coords = load_all(folder)
    line_names = build_line_names()
    all_stats = {}
    # determine which agencies have tasks
    allops = set(sum((a['ops'] for a in AGENCIES.values()), []))
    present_ag = sorted({t['agency'] for t in tasks.values() if t['op'] in allops})
    print('present agencies', present_ag)
    if 'RDO' in present_ag:
        all_stats['rdo-oeste'] = build_feed('rdo-oeste', ['RDO'], line_names, tasks, inter, stops_master, stop_coords, out_dir)
    if 'RLZ' in present_ag:
        all_stats['rodoleziria'] = build_feed('rodoleziria', ['RLZ'], line_names, tasks, inter, stops_master, stop_coords, out_dir)
    if 'RT' in present_ag:
        all_stats['rodoviaria-do-tejo'] = build_feed('rodoviaria-do-tejo', ['RT'], line_names, tasks, inter, stops_master, stop_coords, out_dir)
    # combined with all present agencies
    if present_ag:
        all_stats['oeste-tejo'] = build_feed('oeste-tejo', present_ag, line_names, tasks, inter, stops_master, stop_coords, out_dir)
    json.dump(all_stats, open(os.path.join(out_dir, 'stats_all.json'), 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--folder', default=None)
    ap.add_argument('--out', default=None)
    args = ap.parse_args()
    main(args.folder, args.out)
