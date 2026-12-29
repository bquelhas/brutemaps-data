#!/usr/bin/env python3
"""Build personal non-official GTFS for Flores from the official UTC PDF
(utc.pt/wp-content/uploads/2021/10/Horário-Ilha-das-Flores.pdf, Oct 2021; still linked
from utc.pt/horario-flores/ and reported current in Dec 2026)."""
import datetime
from gtfs_common import (geocode, load_cache, save_cache, build_feed, HOLIDAYS_2027)

FEED_START = datetime.date(2026, 12, 29)
FEED_END = datetime.date(2027, 12, 31)
PREFIX = 'FLW'
JUL1 = datetime.date(2027, 7, 1)
AUG31 = datetime.date(2027, 8, 31)

QUERIES = {
    'Santa Cruz': ['Santa Cruz das Flores, Azores, Portugal'],
    'Monte': ['Monte, Santa Cruz das Flores, Azores, Portugal'],
    'Fazenda': ['Fazenda, Santa Cruz das Flores, Azores, Portugal', 'Fazenda, Flores, Azores, Portugal'],
    'Cedros': ['Cedros, Santa Cruz das Flores, Azores, Portugal'],
    'Ponta Ruiva': ['Ponta Ruiva, Santa Cruz das Flores, Azores, Portugal', 'Ponta Ruiva, Flores, Azores, Portugal'],
    'Ponta Delgada': ['Ponta Delgada, Santa Cruz das Flores, Azores, Portugal'],
    'Ribeira dos Barqueiros': ['Ribeira dos Barqueiros, Flores, Azores, Portugal'],
    'Boavista': ['Boavista, Lajes das Flores, Azores, Portugal', 'Boavista, Flores, Azores, Portugal'],
    'Ribeira da Aresta': ['Ribeira da Aresta, Lajes das Flores, Azores, Portugal', 'Ribeira da Aresta, Flores, Azores, Portugal'],
    'Caveira': ['Caveira, Lajes das Flores, Azores, Portugal', 'Caveira, Flores, Azores, Portugal'],
    'Lomba': ['Lomba, Lajes das Flores, Azores, Portugal'],
    'Lajes': ['Lajes das Flores, Azores, Portugal'],
    'Costa do Lajedo': ['Costa do Lajedo, Lajes das Flores, Azores, Portugal', 'Costa do Lajedo, Flores, Azores, Portugal'],
    'Lajedo': ['Lajedo, Lajes das Flores, Azores, Portugal'],
    'Mosteiro': ['Mosteiro, Lajes das Flores, Azores, Portugal'],
    'Fajãzinha': ['Fajãzinha, Lajes das Flores, Azores, Portugal'],
    'Cuada': ['Cuada, Lajes das Flores, Azores, Portugal', 'Cuada, Flores, Azores, Portugal'],
    'Fajã Grande': ['Fajã Grande, Lajes das Flores, Azores, Portugal'],
}

TRIPS = []
def add(route, svc, direction, headsign, stops):
    # stops list of (name, "HH:MM" or None timed marker)
    TRIPS.append({'route_id': route, 'service_id': svc, 'direction': direction,
                  'headsign': headsign,
                  'stops': [(nm, t + ':00', t + ':00', 1) for nm, t in stops]})

# Linha 1: Santa Cruz - Ponta Delgada
add('FLW_R1', 'A', 0, 'Ponta Delgada', [
    ('Santa Cruz','07:05'),('Monte','07:18'),('Fazenda','07:20'),('Cedros','07:28'),('Ponta Delgada','07:58')])
add('FLW_R1', 'E', 0, 'Fazenda', [
    ('Santa Cruz','08:30'),('Monte','08:34'),('Fazenda','08:37')])
add('FLW_R1', 'B', 0, 'Ponta Delgada', [
    ('Santa Cruz','13:00'),('Monte','13:12'),('Fazenda','13:16'),('Cedros','13:24'),('Ponta Ruiva','13:35'),('Ponta Delgada','13:50')])
add('FLW_R1', 'E', 0, 'Fazenda', [
    ('Santa Cruz','15:00'),('Monte','15:04'),('Fazenda','15:07')])
add('FLW_R1', 'A', 0, 'Ponta Delgada', [
    ('Santa Cruz','16:50'),('Monte','17:06'),('Fazenda','17:09'),('Cedros','17:18'),('Ponta Ruiva','17:30'),('Ponta Delgada','17:54')])
add('FLW_R1', 'A', 1, 'Santa Cruz', [
    ('Ponta Delgada','08:00'),('Ponta Ruiva','08:16'),('Cedros','08:26'),('Fazenda','08:47'),('Monte','08:49'),('Santa Cruz','09:00')])
add('FLW_R1', 'E', 1, 'Santa Cruz', [
    ('Fazenda','08:40'),('Monte','08:43'),('Santa Cruz','08:52')])
add('FLW_R1', 'B', 1, 'Santa Cruz', [
    ('Ponta Delgada','14:00'),('Cedros','14:19'),('Fazenda','14:29'),('Monte','14:31'),('Santa Cruz','14:35')])
add('FLW_R1', 'E', 1, 'Santa Cruz', [
    ('Fazenda','15:10'),('Monte','15:14'),('Santa Cruz','15:23')])
add('FLW_R1', 'A', 1, 'Santa Cruz', [
    ('Ponta Delgada','17:45'),('Ponta Ruiva','18:05'),('Cedros','18:17'),('Fazenda','18:27'),('Monte','18:30'),('Santa Cruz','18:38')])

# Linha 2: Santa Cruz - Lajes
add('FLW_R2', 'E', 0, 'Lajes', [
    ('Lomba','08:45'),('Fazenda','08:48'),('Lajes','08:52')])
add('FLW_R2', 'E', 0, 'Lajes', [
    ('Santa Cruz','09:00'),('Ribeira dos Barqueiros','09:02'),('Boavista','09:03'),('Ribeira da Aresta','09:04'),
    ('Caveira','09:12'),('Lomba','09:20'),('Fazenda','09:25'),('Lajes','09:31')])
add('FLW_R2', 'A1', 0, 'Lajes', [
    ('Santa Cruz','10:00'),('Ribeira dos Barqueiros','10:02'),('Boavista','10:03'),('Ribeira da Aresta','10:04'),
    ('Caveira','10:12'),('Lomba','10:20'),('Fazenda','10:25'),('Lajes','10:31')])
add('FLW_R2', 'C', 0, 'Lajes', [
    ('Santa Cruz','13:00'),('Ribeira dos Barqueiros','13:02'),('Boavista','13:03'),('Ribeira da Aresta','13:04'),
    ('Caveira','13:12'),('Lomba','13:20'),('Fazenda','13:25'),('Lajes','13:31')])
add('FLW_R2', 'E', 0, 'Lajes', [
    ('Santa Cruz','15:45'),('Ribeira dos Barqueiros','15:47'),('Boavista','15:48'),('Ribeira da Aresta','15:49'),
    ('Caveira','15:57'),('Lomba','16:05'),('Fazenda','16:08'),('Lajes','16:15')])
add('FLW_R2', 'E', 0, 'Lajes', [
    ('Lomba','17:00'),('Fazenda','17:10'),('Lajes','17:15')])
add('FLW_R2', 'A', 0, 'Lajes', [
    ('Santa Cruz','16:50'),('Ribeira dos Barqueiros','17:02'),('Boavista','17:03'),('Ribeira da Aresta','17:04'),
    ('Caveira','17:14'),('Lomba','17:21'),('Fazenda','17:26'),('Lajes','17:37')])
# Volta Lajes -> Santa Cruz
add('FLW_R2', 'E', 1, 'Santa Cruz', [
    ('Lajes','08:00'),('Fazenda','08:07'),('Lomba','08:16'),('Santa Cruz','08:36')])  # PDF prints 18:16 at Lomba (typo)
add('FLW_R2', 'E', 1, 'Santa Cruz', [
    ('Fazenda','08:40'),('Lomba','08:45'),('Santa Cruz','08:52')])
add('FLW_R2', 'A', 1, 'Santa Cruz', [
    ('Lajes','09:00'),('Fazenda','09:08'),('Lomba','09:12'),('Caveira','09:17'),('Ribeira da Aresta','09:22'),
    ('Boavista','09:24'),('Ribeira dos Barqueiros','09:26'),('Santa Cruz','09:33')])
add('FLW_R2', 'C', 1, 'Santa Cruz', [
    ('Lajes','14:00'),('Fazenda','14:05'),('Lomba','14:11'),('Caveira','14:20'),('Ribeira da Aresta','14:26'),
    ('Boavista','14:27'),('Ribeira dos Barqueiros','14:29'),('Santa Cruz','14:34')])
add('FLW_R2', 'A', 1, 'Santa Cruz', [
    ('Lajes','16:00'),('Fazenda','16:05'),('Lomba','16:12'),('Caveira','16:20'),('Ribeira da Aresta','16:28'),
    ('Boavista','16:29'),('Ribeira dos Barqueiros','16:30'),('Santa Cruz','16:32')])
add('FLW_R2', 'E', 1, 'Lomba', [
    ('Lajes','16:45'),('Fazenda','16:54'),('Lomba','17:00')])  # PDF column ends at Lomba

# Linha 3: Lajes - Fajã Grande
add('FLW_R3', 'A', 0, 'Fajã Grande', [
    ('Lajes','11:00'),('Costa do Lajedo','11:14'),('Lajedo','11:18'),('Mosteiro','11:28'),('Fajãzinha','11:40'),('Cuada','11:44'),('Fajã Grande','11:47')])
add('FLW_R3', 'E', 0, 'Fajã Grande', [
    ('Lajes','16:50'),('Costa do Lajedo','16:54'),('Lajedo','16:58'),('Mosteiro','17:15'),('Fajãzinha','17:30'),('Cuada','17:35'),('Fajã Grande','17:40')])
add('FLW_R3', 'A1', 0, 'Fajã Grande', [
    ('Lajes','18:00'),('Costa do Lajedo','18:04'),('Lajedo','18:18'),('Mosteiro','18:28'),('Fajãzinha','18:40'),('Cuada','18:44'),('Fajã Grande','18:47')])
add('FLW_R3', 'E', 0, 'Lajedo', [
    ('Lajes','17:45'),('Costa do Lajedo','17:59'),('Lajedo','18:05')])
add('FLW_R3', 'E', 1, 'Lajes', [
    ('Lajedo','07:30'),('Costa do Lajedo','07:34'),('Lajes','07:50')])
add('FLW_R3', 'E', 1, 'Lajes', [
    ('Fajãzinha','07:30'),('Fajã Grande','07:45'),('Cuada','07:48'),('Mosteiro','08:00'),('Lajedo','08:12'),('Costa do Lajedo','08:17'),('Lajes','08:29')])  # sai da Fajãzinha
add('FLW_R3', 'A1', 1, 'Lajes', [
    ('Fajã Grande','08:00'),('Cuada','08:02'),('Fajãzinha','08:12'),('Mosteiro','08:24'),('Lajedo','08:36'),('Costa do Lajedo','08:41'),('Lajes','08:53')])
add('FLW_R3', 'A', 1, 'Lajes', [
    ('Fajã Grande','15:00'),('Cuada','15:03'),('Fajãzinha','15:08'),('Mosteiro','15:18'),('Lajedo','15:30'),('Costa do Lajedo','15:35'),('Lajes','15:45')])  # PDF typo 18:08 -> 15:08

# Linha 4: Fajã Grande - Santa Cruz (via Mato), school period
add('FLW_R4', 'E', 0, 'Fajã Grande', [
    ('Santa Cruz','17:00'),('Mosteiro','17:29'),('Fajãzinha','17:45'),('Fajã Grande','17:55')])  # last two cells swapped in PDF (17:55/17:45)
add('FLW_R4', 'E', 1, 'Santa Cruz', [
    ('Fajãzinha','07:50'),('Fajã Grande','08:00'),('Mosteiro','08:17'),('Santa Cruz','08:50')])  # sai da Fajãzinha

# Linha 5: Santa Cruz - Fajã Grande (July and August only)
add('FLW_R5', 'V', 0, 'Fajã Grande', [('Santa Cruz','08:30'),('Fajã Grande','09:10')])
add('FLW_R5', 'V', 0, 'Fajã Grande', [('Santa Cruz','18:00'),('Fajã Grande','18:40')])
add('FLW_R5', 'V', 1, 'Santa Cruz', [('Fajã Grande','09:15'),('Santa Cruz','09:50')])
add('FLW_R5', 'V', 1, 'Santa Cruz', [('Fajã Grande','18:45'),('Santa Cruz','19:20')])

ROUTES = [
    {'id':'FLW_R1','short':'1','long':'Santa Cruz - Ponta Delgada','type':3,'color':'1F4E9A','text':'FFFFFF',
     'desc':'Linha 1 UTC Flores; M.C. = Mini Circuito; só dias úteis.'},
    {'id':'FLW_R2','short':'2','long':'Santa Cruz - Lajes','type':3,'color':'1F4E9A','text':'FFFFFF',
     'desc':'Linha 2 UTC Flores; só dias úteis.'},
    {'id':'FLW_R3','short':'3','long':'Lajes - Fajã Grande','type':3,'color':'1F4E9A','text':'FFFFFF',
     'desc':'Linha 3 UTC Flores; só dias úteis.'},
    {'id':'FLW_R4','short':'4','long':'Fajã Grande - Santa Cruz (via Mato)','type':3,'color':'1F4E9A','text':'FFFFFF',
     'desc':'Linha 4 UTC Flores; período escolar; só dias úteis.'},
    {'id':'FLW_R5','short':'5','long':'Santa Cruz - Fajã Grande','type':3,'color':'1F4E9A','text':'FFFFFF',
     'desc':'Linha 5 UTC Flores; apenas Julho e Agosto; só dias úteis.'},
]

stop_names = sorted({nm for t in TRIPS for nm, *_ in t['stops']})
cache = load_cache()
stops = {}
unresolved = []
for nm in stop_names:
    qs = QUERIES.get(nm, [f'{nm}, Flores, Azores, Portugal'])
    g = geocode(nm, 'flores', queries=qs, cache=cache)
    if g:
        stops[nm] = {'lat': g['lat'], 'lon': g['lon'],
                     'desc': f'Coordenadas aproximadas via Nominatim/OSM ({g["display_name"]}); paragem sem coordenada oficial.'}
    else:
        unresolved.append(nm)
save_cache(cache)
from collections import defaultdict
if unresolved:
    nb = defaultdict(list)
    for t in TRIPS:
        seq = [nm for nm, *_ in t['stops']]
        for i, nm in enumerate(seq):
            if nm in unresolved:
                for j in (i-1, i+1):
                    if 0 <= j < len(seq) and seq[j] in stops:
                        nb[nm].append((stops[seq[j]]['lat'], stops[seq[j]]['lon']))
    for nm in unresolved:
        pts = nb.get(nm, [])
        lat = sum(p[0] for p in pts)/len(pts) if pts else 39.45
        lon = sum(p[1] for p in pts)/len(pts) if pts else -31.20
        stops[nm] = {'lat':lat,'lon':lon,
                     'desc':'Coordenadas aproximadas (média de paragens vizinhas; não localizada via Nominatim/OSM).'}
print('unresolved Flores:', unresolved)
import json
json.dump(stops, open('data/coords_flores.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)

services = {
    'A': {'days':{0,1,2,3,4}, 'start':FEED_START, 'end':FEED_END},
    'B': {'days':{0,2,4}, 'start':FEED_START, 'end':FEED_END},
    'C': {'days':{1,3}, 'start':FEED_START, 'end':FEED_END},
    'E': {'days':{0,1,2,3,4}, 'start':FEED_START, 'end':FEED_END},
    'A1': {'days':{0,1,2,3,4}, 'start':JUL1, 'end':AUG31},
    'V': {'days':{0,1,2,3,4}, 'start':JUL1, 'end':AUG31},
}
cal_dates = []
# E does not run in July/August (school holidays; PDF uses E vs A1)
d = JUL1
while d <= AUG31:
    if d.weekday() in services['E']['days']:
        cal_dates.append(['E', d.strftime('%Y%m%d'), '2'])
    d += datetime.timedelta(days=1)
# national holidays 2027: no service (PDF: only weekdays)
for h in HOLIDAYS_2027:
    for sv, c in services.items():
        if h.weekday() in c['days']:
            cal_dates.append([sv, h.strftime('%Y%m%d'), '2'])

stats = build_feed('flores', PREFIX, {
    'id':'UTC_FLORES','name':'UTC — União de Transportes dos Carvalhos, Lda (Flores)','url':'https://utc.pt/horario-flores/',
    'island_label':'Flores','phone':'','email':''},
    'https://utc.pt/horario-flores/','UTC Flores (horário oficial em utc.pt, PDF Out 2021)',
    ROUTES, stops, services, TRIPS,
    stop_ids={nm:f'FLW_S{i:03d}' for i,nm in enumerate(stop_names,1)},
    calendar_dates=cal_dates,
    stats_extra={'unresolved_stops':unresolved,'source':'PDF oficial UTC 2021-10 (horário Ilha das Flores)',
                 'notes':['PDF typo 18:16 at Lomba (line 2 volta) corrected to 08:16',
                          'PDF typo 18:08 at Fajãzinha (line 3 volta) corrected to 15:08',
                          'Line 4 afternoon Fajãzinha/Fajã Grande values printed 17:55/17:45; modeled as 17:45/17:55',
                          'E modeled as school period (Mon-Fri excluding Jul-Aug); A1 as Jul-Aug; V Jul-Aug']})
