#!/usr/bin/env python3
"""Build unofficial personal GTFS feed for Ribatejana (Barraqueiro group)
covering Coruche, Benavente, Salvaterra de Magos, Alpiarça area etc.

Sources: official PDF timetables published at https://ribatejana.pt/horarios-em-pdf/
(collected 2026-12-30; files dated Nov 2026, some lines older editions).
Coordinates: raw/geocode_cache.json (Nominatim/OSM) + manual fallback.
"""
import hashlib, json, os, re, sys, unicodedata
from collections import Counter, defaultdict
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G
import ribatejana_pdf as P

PREFIX = 'RIB_'
FEED_START = G.FEED_START
FEED_END = G.FEED_END
ASCENSION = date(2027, 5, 6)
CORUCHE_FAIR = date(2027, 8, 17)
LISBOA_HOL = date(2027, 6, 13)

FALLBACK = {}


def _slug(name):
    s = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode()
    s = re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_')
    return s[:60]


def _fmt(mins):
    return f'{mins // 60:02d}:{mins % 60:02d}'


def service_dates(daykind, code):
    chars = set((code or '').upper())
    school = bool(chars & {'A', 'B', 'C'})
    nonschool = 'D' in chars
    days = set()
    if daykind == 'weekday':
        if school:
            days = set(G.school_days())
            if 'B' in chars:
                days = {d for d in days if d.weekday() != 2}
            if 'C' in chars:
                days = {d for d in days if d.weekday() == 2}
            if 'A' in chars and ('B' in chars or 'C' in chars):
                # A with B/C unusually combined: keep school days with B/C restriction
                pass
        elif nonschool:
            days = set(G.non_school_weekdays())
        else:
            days = set(G.weekdays())
    else:
        base = set()
        if daykind in ('weekend_hol',):
            base |= {d for d in G.all_days() if d.weekday() == 5}
        if daykind in ('weekend_hol', 'sun_hol'):
            base |= {d for d in G.all_days() if d.weekday() == 6}
            base |= set(G.HOLIDAYS)
        if daykind == 'sat':
            base = {d for d in G.all_days() if d.weekday() == 5 and d not in G.HOLIDAYS}
        if daykind == 'sun':
            base = {d for d in G.all_days() if d.weekday() == 6}
        days = base
        # if school/nonschool code appears on weekend (rare), ignore period restriction
    if 'L' in chars:
        days.discard(ASCENSION)
    if 'M' in chars:
        days.discard(CORUCHE_FAIR)
    if 'K' in chars:
        days.discard(LISBOA_HOL)
    if 'J' in chars:
        days = {d for d in days if d.month != 8}
    return {d for d in days if FEED_START <= d <= FEED_END}


def main():
    out_zip = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'ribatejana-verde.zip')
    pdf_dir = os.path.join(ROOT, 'raw', 'pdf')
    geo = json.load(open(os.path.join(ROOT, 'raw', 'geocode_cache.json'), encoding='utf-8'))
    trips, stop_counts, warns = P.parse_all(pdf_dir)
    # routes metadata
    route_meta = {}
    for fn, rlist in P.ROUTES.items():
        for num, title in rlist:
            route_meta[num] = title
    feed = G.Feed(PREFIX)
    feed.agency('RIB', 'Ribatejana — Transportes Rodoviários, Lda. (Grupo Barraqueiro; recolha pessoal não oficial)',
                'https://ribatejana.pt/')
    # canonical stop names
    label_counts = Counter()
    for tr in trips:
        for lab, _ in tr['stops']:
            label_counts[lab] += 1
    # map stop label -> stop_id
    label_to_sid = {}
    stop_entities = defaultdict(list)
    missing = []
    approx = []
    for lab in sorted(label_counts):
        g = geo.get(lab) or FALLBACK.get(lab)
        if not g:
            missing.append(lab)
            continue
        lat, lon = float(g['lat']), float(g['lon'])
        # group same label only (not merging distinct labels)
        sid = PREFIX + _slug(lab)
        base = sid; k = 1
        while sid in feed.stops:
            k += 1
            sid = f'{base}_{k}'
        desc = ''
        if g.get('source') in ('manual', 'fallback'):
            desc = 'Coordenadas aproximadas — ' + g.get('note', 'localidade/paragem não geocodificada exatamente')
            approx.append(lab)
        feed.stop(sid, lab, lat, lon, desc=desc)
        label_to_sid[lab] = sid
    if missing:
        raise SystemExit('Missing coordinates: ' + ', '.join(missing))
    services = {}
    def get_service(daykind, code):
        dates = service_dates(daykind, code)
        if not dates:
            raise ValueError(f'empty service {daykind} {code!r}')
        h = hashlib.sha1('|'.join(d.strftime('%Y%m%d') for d in sorted(dates)).encode()).hexdigest()[:10].upper()
        sid = PREFIX + 'SVC_' + h
        if sid not in services:
            feed.service(sid, dates)
            services[sid] = dates
        return sid
    # route order
    def rkey(r):
        return int(re.match(r'\d+', r).group(0))
    for num in sorted(route_meta, key=rkey):
        title = route_meta[num]
        short = num
        if num == '913':
            short = '913/917'
        feed.route(PREFIX + num, short, title, agency_id='RIB')
    # direction heuristic
    def words(s):
        s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
        return set(re.findall(r'[a-z0-9]+', s))
    route_origin_dest = {}
    for num, title in route_meta.items():
        # split on – or > or -
        parts = re.split(r'\s+[–>]\s+|\s+-\s+', title)
        if len(parts) >= 2:
            route_origin_dest[num] = (words(parts[0]), words(parts[-1]))
        else:
            route_origin_dest[num] = (words(title), words(title))
    per_route = Counter()
    for tr in trips:
        num = tr['route']
        title = route_meta[num]
        origin_w, dest_w = route_origin_dest[num]
        first = P.norm_key(tr['stops'][0][0])
        last = P.norm_key(tr['stops'][-1][0])
        def overlaps(label, wset):
            lw = set(P.norm_key(label).split())
            return bool(lw & wset)
        if origin_w and dest_w and origin_w == dest_w:
            direction = 0
        elif overlaps(tr['stops'][-1][0], dest_w):
            direction = 0
        elif overlaps(tr['stops'][-1][0], origin_w):
            direction = 1
        elif overlaps(tr['stops'][0][0], origin_w):
            direction = 0
        else:
            direction = 0
        svc = get_service(tr['day'], tr['code'])
        st = []
        for lab, mins in tr['stops']:
            st.append((label_to_sid[lab], _fmt(mins)))
        feed.trip(PREFIX + num, direction, svc, st, headsign=tr['stops'][-1][0])
        per_route[num] += 1
    feed_info = {
        'feed_publisher_name': 'Recolha pessoal não oficial — Ribatejana (PDFs oficiais ribatejana.pt)',
        'feed_publisher_url': 'https://ribatejana.pt/',
        'feed_lang': 'pt',
        'feed_start_date': FEED_START.strftime('%Y%m%d'),
        'feed_end_date': FEED_END.strftime('%Y%m%d'),
        'feed_version': '2026-12-30-recolha-pessoal-nao-oficial',
        'feed_contact_url': 'https://ribatejana.pt/',
    }
    attribution = [{
        'attribution_id': 'RIB',
        'agency_id': 'RIB',
        'organization_name': 'Ribatejana — Transportes Rodoviários, Lda. (Grupo Barraqueiro); horários publicados em ribatejana.pt/horarios-em-pdf/ (recolha pessoal não oficial, sem licença aberta declarada)',
        'attribution_url': 'https://ribatejana.pt/horarios-em-pdf/',
        'is_producer': 1, 'is_operator': 1, 'is_authority': 0,
    }]
    stats = feed.write(out_zip, feed_info, attribution)
    stats.update({
        'routes': len(route_meta),
        'trips_built': sum(per_route.values()),
        'per_route': dict(sorted(per_route.items())),
        'services': len(services),
        'approx_stops': len(approx),
    })
    with open(os.path.join(ROOT, 'raw', 'build_stats.json'), 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print('WROTE', out_zip)
    print(json.dumps({k: stats[k] for k in ('agencies', 'stops', 'routes', 'trips', 'stop_times', 'services', 'service_exceptions', 'approx_stops')}, ensure_ascii=False))
    print('per_route', sorted(per_route.items(), key=lambda kv: int(re.match(r'\d+', kv[0]).group(0))))

if __name__ == '__main__':
    main()
