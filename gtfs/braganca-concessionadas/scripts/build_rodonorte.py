#!/usr/bin/env python3
"""Build personal unofficial GTFS feeds for Rodonorte group lines from
myinfo.4cloud.pt/IP/MotorBusca/rodonorte Horario.aspx pages (current Dec 2026).

Two feeds are produced by the wrapper copy in each feed folder:
  cim-douro-rodonorte: CIM Douro remaining Rodonorte-group lines (28)
  braganca-concessionadas: Bragança municipal Rodonorte concession lines (7;
  Inter 2000 lines remain pending/requested, see README)
"""
import hashlib, json, os, re, sys, unicodedata
from collections import Counter, defaultdict
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G
import myinfo

PREFIX = 'ROD_'
FEED_START = G.FEED_START
FEED_END = G.FEED_END
FEED_NAME = os.environ.get('RODONORTE_FEED', 'cim-douro-rodonorte')
EVIDENCE = os.environ.get('RODONORTE_EVIDENCE', '')

# Lines in the Dec-2026 myinfo list (all 35 total)
BRAGANCA = {'C_3003', 'C_3004', 'C_3005', 'C_3007', 'C_3008', 'C_3010', 'C_3030'}
CIM = {'C_Moncorvo2', 'C_Moncorvo7', 'C_106', 'C_126', 'C_1000', 'C_1028', 'C_1030',
       'C_1034', 'C_1036', 'C_1055', 'C_1085', 'C_1088', 'C_4017', 'C_4019', 'C_4022',
       'C_4023', 'C_4024', 'C_5000', 'C_5003', 'C_5005', 'C_5019', 'C_6002', 'C_6003',
       'C_6004', 'C_6005', 'C_6006', 'C_6009', 'C_6016'}

AGENCIES = {
    'RODONORTE': ('Rodonorte — Transportes Portugueses, S.A. (Grupo Santos; recolha pessoal não oficial)', 'https://www.rodonorte.pt/'),
    'AAS': ('António Augusto Santos, Lda. (Grupo Santos; recolha pessoal não oficial)', 'https://www.santosviagensturismo.pt/'),
    'ALF': ('Empresa Alfandeguense, Lda. (Grupo Santos; recolha pessoal não oficial)', 'https://www.rodonorte.pt/'),
    'STCVF': ('Sociedade de Transportes Carrazeda – Vila Flor, Lda. (Grupo Santos; recolha pessoal não oficial)', 'https://www.rodonorte.pt/'),
}

def agency_for(code):
    if code in BRAGANCA:
        return 'RODONORTE'
    if code in ('C_6002', 'C_6003', 'C_6004', 'C_6005', 'C_6006', 'C_6009', 'C_6016'):
        return 'STCVF'
    if code in ('C_4019', 'C_4022', 'C_4023', 'C_4024'):
        return 'ALF'
    if code in ('C_Moncorvo2', 'C_Moncorvo7', 'C_4017', 'C_5000', 'C_5003', 'C_5005', 'C_5019'):
        return 'AAS'
    return 'RODONORTE'

def _slug(name):
    s = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode()
    s = re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_')
    return s[:60]

def _fmt(mins):
    return f'{mins // 60:02d}:{mins % 60:02d}'

def working_day(d, direction):
    """Carrazeda fair adjustment: weekends/holidays moved to nearest working day."""
    # direction: -1 previous, +1 next, or 0 handling per regulation
    d = d
    tries = 0
    while (d.weekday() >= 5 or d in G.HOLIDAYS) and tries < 10:
        if direction < 0:
            d -= timedelta(days=1)
        else:
            d += timedelta(days=1)
        tries += 1
    return d

def fair_dates():
    """Carrazeda de Ansiães fair days: days 10, 20 and last day of month
    (regulation; August defined separately, here approximated the same).
    Weekend/national-holiday coincidences moved per regulation."""
    out = set()
    for y in (2026, 2027):
        for m in range(1, 13):
            # last day
            if m == 12:
                last = date(y, 12, 31)
            else:
                last = date(y, m + 1, 1) - timedelta(days=1)
            for day, is_last in [(10, False), (20, False), (last.day, True)]:
                d0 = date(y, m, day)
                if is_last:
                    d = working_day(d0, -1)
                elif d0.weekday() == 5:  # Saturday -> previous working day
                    d = working_day(d0, -1)
                elif d0.weekday() == 6:  # Sunday -> next working day
                    d = working_day(d0, 1)
                elif d0 in G.HOLIDAYS:  # holiday -> previous working day, else next after holiday
                    prev = working_day(d0 - timedelta(days=1), -1)
                    if prev >= d0 - timedelta(days=3) and prev.weekday() < 5 and (d0 - prev).days == 1:
                        d = prev
                    else:
                        d = working_day(d0 + timedelta(days=1), 1)
                else:
                    d = d0
                if FEED_START <= d <= FEED_END:
                    out.add(d)
    return out

FAIR = fair_dates()

def service_dates(epoch, daycode):
    days = None
    epoch = (epoch or '').strip()
    daycode = (daycode or '').strip()
    if epoch == 'FC' or daycode == 'FC':
        return set(FAIR)
    # weekday set from daycode
    if daycode == 'D' or not daycode:
        wds = {0, 1, 2, 3, 4}
    elif re.fullmatch(r'[2-6]+', daycode):
        wds = {int(ch) - 2 for ch in daycode}
    elif daycode in ('A', 'PE_C', 'FPE_C'):
        wds = {0, 1, 2, 3, 4}
    else:
        wds = {0, 1, 2, 3, 4}
    if epoch == 'PE_C':
        base = set(G.school_days())
    elif epoch == 'FPE_C':
        base = set(G.non_school_weekdays())
    elif epoch == 'A':
        base = set(G.weekdays())
    elif epoch == 'FC':
        return set(FAIR)
    else:
        # unknown epoch: fall back to annual weekdays
        base = set(G.weekdays())
    days = {d for d in base if d.weekday() in wds}
    return {d for d in days if FEED_START <= d <= FEED_END}

def load_pages():
    pdir = os.path.join(ROOT, 'raw', 'pages')
    manifest = {}
    mp = os.path.join(ROOT, 'raw', 'pages_manifest.json')
    if os.path.exists(mp):
        manifest = json.load(open(mp, encoding='utf-8'))
    pages = {}
    for fn in sorted(os.listdir(pdir)):
        m = re.match(r'^(.+)_(base|ret|go)\.html$', fn)
        if not m:
            continue
        code, direction = m.group(1), m.group(2)
        if direction == 'go':
            direction = 'base'
        path = os.path.join(pdir, fn)
        txt = open(path, encoding='utf-8', errors='ignore').read()
        if 'tableWeekDays' not in txt:
            continue
        if direction == 'ret' and code in pages and pages[code].get('ret'):
            continue
        p = myinfo.parse_page(path)
        if not p:
            continue
        key = f'{code}_{direction}'
        p['source_kind'] = (manifest.get(key) or {}).get('source', 'page')
        pages.setdefault(code, {})[direction] = p
    return pages

def main():
    out_zip = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, FEED_NAME + '.zip')
    geo = json.load(open(os.path.join(ROOT, 'raw', 'geocode_cache_v2.json'), encoding='utf-8'))
    pages = load_pages()
    keep = CIM if FEED_NAME == 'cim-douro-rodonorte' else BRAGANCA
    codes = sorted(keep & set(pages))
    missing_pages = sorted(keep - set(pages))
    if missing_pages:
        print('WARNING missing pages for', missing_pages)
    feed = G.Feed(PREFIX)
    used_ag = sorted({agency_for(c) for c in codes})
    for aid in used_ag:
        name, url = AGENCIES[aid]
        feed.agency(aid, name, url)
    # collect all stops first
    labels = Counter()
    parsed = {}
    for code in codes:
        rec = pages[code]
        pbase = rec.get('base')
        pret = rec.get('ret')
        if not pbase and pret:
            pbase = pret
        title = (pbase or pret or {}).get('name', '') if (pbase or pret) else ''
        # all trips with service dates
        trips = []
        file_order = []
        for direction, p in [('base', pbase), ('ret', pret)]:
            if not p:
                continue
            for tb in p['tables']:
                for tr in tb['trips']:
                    dates = service_dates(tr['epoch'], tr['daycode'])
                    if not dates:
                        print('WARN empty dates', code, direction, tr['epoch'], tr['daycode'], file=sys.stderr)
                        continue
                    key = (tuple(tr['stops']), tuple(sorted(dates)))
                    trips.append({'direction': 0 if direction == 'base' else 1,
                                  'stops': tr['stops'], 'dates': dates,
                                  'epoch': tr['epoch'], 'daycode': tr['daycode'],
                                  'table_kind': tr['table_kind'], 'key': key})
        # dedupe identical trips across tables (FC duplicated in weekend table)
        uniq = {}
        for tr in trips:
            if tr['key'] not in uniq:
                uniq[tr['key']] = tr
        trips = list(uniq.values())
        parsed[code] = {'title': title, 'trips': trips,
                        'base_page': pbase, 'ret_page': pret}
        for tr in trips:
            for lab, _ in tr['stops']:
                labels[lab] += 1
    missing = [lab for lab in sorted(labels) if not geo.get(lab)]
    if missing:
        print('MISSING coords', len(missing), missing)
        raise SystemExit(1)
    label_to_sid = {}
    for lab in sorted(labels):
        g = geo[lab]
        sid = PREFIX + _slug(lab)
        base = sid; k = 1
        while sid in feed.stops:
            k += 1; sid = f'{base}_{k}'
        desc = ''
        src = str(g.get('source', ''))
        if src.startswith('approx') or 'approx' in src or src in ('manual', 'fallback'):
            desc = 'Coordenadas aproximadas — ' + (g.get('note') or src)
        feed.stop(sid, lab, float(g['lat']), float(g['lon']), desc=desc)
        label_to_sid[lab] = sid
    services = {}
    def get_service(dates):
        h = hashlib.sha1('|'.join(d.strftime('%Y%m%d') for d in sorted(dates)).encode()).hexdigest()[:10].upper()
        sid = PREFIX + 'SVC_' + h
        if sid not in services:
            feed.service(sid, dates)
            services[sid] = dates
        return sid
    per_route = Counter()
    for code in codes:
        rec = parsed[code]
        rid = PREFIX + re.sub(r'[^A-Za-z0-9]+', '_', code).strip('_')
        aid = agency_for(code)
        short = code
        long_name = rec['title'] or code
        feed.route(rid, short, long_name, agency_id=aid)
        for tr in rec['trips']:
            svc = get_service(tr['dates'])
            st = [(label_to_sid[lab], _fmt(mins)) for lab, mins in tr['stops']]
            feed.trip(rid, tr['direction'], svc, st, headsign=tr['stops'][-1][0])
            per_route[code] += 1
    feed_info = {
        'feed_publisher_name': 'Recolha pessoal não oficial — ' + ('CIM Douro / Grupo Rodonorte (linhas restantes)' if FEED_NAME == 'cim-douro-rodonorte' else 'Bragança — linhas concessionadas Rodonorte'),
        'feed_publisher_url': 'https://www.rodonorte.pt/',
        'feed_lang': 'pt',
        'feed_start_date': FEED_START.strftime('%Y%m%d'),
        'feed_end_date': FEED_END.strftime('%Y%m%d'),
        'feed_version': '2026-12-30-recolha-pessoal-nao-oficial',
        'feed_contact_url': 'https://www.rodonorte.pt/',
    }
    attributions = []
    for aid in used_ag:
        name, url = AGENCIES[aid]
        attributions.append({
            'attribution_id': aid,
            'agency_id': aid,
            'organization_name': name + '; horários públicos em myinfo.4cloud.pt/IP/MotorBusca/rodonorte/ (sem licença aberta declarada)',
            'attribution_url': url,
            'is_producer': 1, 'is_operator': 1, 'is_authority': 0,
        })
    stats = feed.write(out_zip, feed_info, attributions)
    page_sources = Counter()
    for code in pages:
        for direction, p in pages[code].items():
            if code in keep:
                page_sources[p.get('source_kind', 'page')] += 1
    stats.update({'routes': len(codes), 'trips_built': sum(per_route.values()),
                  'per_route': dict(sorted(per_route.items())), 'services': len(services),
                  'missing_pages': missing_pages, 'page_sources': dict(page_sources),
                  'approx_stops': sum(1 for lab in labels if str((geo.get(lab) or {}).get('source','')).startswith('approx'))})
    with open(os.path.join(ROOT, 'raw', 'build_stats.json'), 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print('WROTE', out_zip)
    print(json.dumps({k: stats[k] for k in ('agencies', 'stops', 'routes', 'trips', 'stop_times', 'services', 'service_exceptions', 'approx_stops', 'page_sources')}, ensure_ascii=False))
    print('per_route', sorted(per_route.items()))

if __name__ == '__main__':
    main()
