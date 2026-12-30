#!/usr/bin/env python3
"""Build the personal unofficial GTFS feed cim-douro-restantes.

Includes the currently published Transdev Interior SIM services that were not
in transdev-douro.zip:
  - MoimentaSIM / Mobilidade à Beirinha (edition July 2026)
  - ArmamarSIM (edition January 2018, still linked from the official page)

Auto Viação do Tâmega (AVT) CIM Douro lines are documented as pending in the
README: no current public timetable source was found.  Times below are copied
from the official PDFs; nothing is invented.
"""
import json, os, sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G

ALIAS = {
    'CENTRO SAUDE': 'CENTRO DE SAÚDE',
    'STA CASA MISERICÓRDIA': 'SANTA CASA MISERICÓRDIA',
    'AV REPUBLICA': 'AV. REPUBLICA',
}

SERVICE_NAMES = {
    (0,): 'MON', (1,): 'TUE', (2,): 'WED', (3,): 'THU', (4,): 'FRI',
    (0, 1, 2, 3, 4): 'MTWTF',
}

def service_dates(days):
    out = set()
    d = G.FEED_START
    while d <= G.FEED_END:
        if d.weekday() in days and d not in G.HOLIDAYS:
            out.add(d)
        d += timedelta(days=1)
    return out

def fmt_hhmm(t):
    h, m = t.split(':')
    return f'{int(h):02d}:{int(m):02d}'

def main():
    coords = json.load(open(os.path.join(ROOT, 'fonte', 'stops_coords.json'), encoding='utf-8'))
    sources = [
        json.load(open(os.path.join(ROOT, 'fonte', 'moimenta_sim_2026-07.json'), encoding='utf-8')),
        json.load(open(os.path.join(ROOT, 'fonte', 'armamar_sim_2018-01.json'), encoding='utf-8')),
    ]
    feed = G.Feed('CDR')
    feed.agency('TRANSDEV', 'Transdev Interior, S.A. — SIM Armamar/Moimenta (recolha pessoal não oficial)',
                'https://www.transdev.pt/horarios/douro')

    # Create all stops up-front, deterministic by canonical name.
    used = set()
    for src in sources:
        for r in src['routes']:
            for t in r['trips']:
                for name, _ in t['stops']:
                    used.add(ALIAS.get(name, name))
    stop_ids = {}
    for i, name in enumerate(sorted(used), 1):
        c = coords[name]
        sid = f'CDR_{i:04d}'
        stop_ids[name] = sid
        desc = 'Coordenadas aproximadas (geocodificação por contexto)' if c['source'] == 'approx' else ''
        feed.stop(sid, name, c['lat'], c['lon'], desc=desc)

    # Services
    for days, sid in SERVICE_NAMES.items():
        feed.service(sid, service_dates(days))

    for src in sources:
        is_moim = src['id'] == 'moimenta-sim'
        for r in src['routes']:
            code = r['code']
            rid = ('MOIM_' if is_moim else 'ARM_') + code.replace('-', '_')
            days = tuple(sorted(r['days']))
            svc = SERVICE_NAMES[days]
            long_name = ('MoimentaSIM — ' if is_moim else 'ArmamarSIM — ') + r['name']
            if is_moim and code.startswith('3646'):
                long_name = 'MoimentaSIM — ' + r['name']
            short = 'AS-QUEIM' if code == 'AS-QUEIMADELA' else code
            feed.route(rid, short, long_name, rtype=3, agency_id='TRANSDEV')
            circular = is_moim and code.startswith('3646')
            for trip in r['trips']:
                stops = [(stop_ids[ALIAS.get(n, n)], fmt_hhmm(t)) for n, t in trip['stops']]
                headsign = r['name'] if circular else None
                feed.trip(rid, trip['direction'], svc, stops, headsign=headsign)

    feed_info = {
        'feed_publisher_name': 'Recolha pessoal não oficial — Transdev SIM Armamar/Moimenta',
        'feed_publisher_url': 'https://www.transdev.pt/horarios/douro',
        'feed_lang': 'pt',
        'feed_start_date': G.FEED_START.strftime('%Y%m%d'),
        'feed_end_date': G.FEED_END.strftime('%Y%m%d'),
        'feed_version': '2026-12-30',
        'feed_contact_url': 'https://www.transdev.pt/horarios/douro',
    }
    attributions = [{
        'attribution_id': 'TRANSDEV',
        'agency_id': 'TRANSDEV',
        'organization_name': 'Transdev Portugal / Transdev Interior, S.A. — horários públicos em transdev.pt/horarios/douro',
        'attribution_url': 'https://www.transdev.pt/horarios/douro',
        'is_producer': 0,
        'is_operator': 1,
        'is_authority': 0,
    }]
    out = os.path.join(ROOT, 'cim-douro-restantes.zip')
    stats = feed.write(out, feed_info, attributions)
    print('OUT', out)
    print('STATS', json.dumps(stats, ensure_ascii=False))

if __name__ == '__main__':
    main()
