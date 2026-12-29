#!/usr/bin/env python3
"""Teste rápido: lista viagens de uma data entre duas paragens a partir do zip GTFS."""
import csv, io, sys, zipfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ZIP = HERE / 'rede-expressos.zip'

def rows(z, name):
    return list(csv.DictReader(io.TextIOWrapper(z.open(name), 'utf-8-sig')))

def active_services(z, d):
    wd = ['monday','tuesday','wednesday','thursday','friday','saturday','sunday'][d.weekday()]
    out = set()
    for c in rows(z, 'calendar.txt'):
        if c['start_date'] <= d.strftime('%Y%m%d') <= c['end_date'] and c[wd] == '1':
            out.add(c['service_id'])
    for c in rows(z, 'calendar_dates.txt'):
        if c['date'] == d.strftime('%Y%m%d'):
            (out.add if c['exception_type'] == '1' else out.discard)(c['service_id'])
    return out

def main():
    d = date.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else '2026-12-23')
    origin = sys.argv[2] if len(sys.argv) > 2 else 'RE_LIS_SR'
    dest = sys.argv[3] if len(sys.argv) > 3 else 'RE_POR_CA'
    with zipfile.ZipFile(ZIP) as z:
        services = active_services(z, d)
        trips = {t['trip_id']: t for t in rows(z, 'trips.txt') if t['service_id'] in services}
        stops = {s['stop_id']: s for s in rows(z, 'stops.txt')}
        routes = {r['route_id']: r for r in rows(z, 'routes.txt')}
        by_trip = {}
        for st in rows(z, 'stop_times.txt'):
            if st['trip_id'] in trips:
                by_trip.setdefault(st['trip_id'], []).append(st)
        res = []
        for tid, sts in by_trip.items():
            sts.sort(key=lambda r: int(r['stop_sequence']))
            names = [r['stop_id'] for r in sts]
            if origin in names and dest in names and names.index(origin) < names.index(dest):
                a = sts[names.index(origin)]; b = sts[names.index(dest)]
                res.append((a['departure_time'], b['arrival_time'], routes[trips[tid]['route_id']]['route_short_name'],
                            trips[tid]['trip_short_name'], len(sts) - 2))
    res.sort()
    print(f'{ZIP.name} {d} {stops[origin]["stop_name"]} -> {stops[dest]["stop_name"]}: {len(res)} viagens')
    for x in res[:20]:
        print(' ', *x)

if __name__ == '__main__':
    main()
