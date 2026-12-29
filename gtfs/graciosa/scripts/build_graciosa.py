#!/usr/bin/env python3
"""Build personal non-official GTFS for Graciosa from the two official timetable images
published by ECTIG at etcigraciosa.com/serviços-services (Zona 1 Praia-Luz-Guadalupe and
Zona 2 Almas-Ribeirinha-Vitória). Only departure/arrival times at Santa Cruz (plus Praia
09:00 in one Thursday trip) are printed; intermediate times are distance-interpolated
and marked timepoint=0 (documented limitation)."""
import datetime, json
from collections import defaultdict
from gtfs_common import (geocode, load_cache, save_cache, interpolate_times, build_feed, parse_hm)

FEED_START = datetime.date(2026, 12, 29)
FEED_END = datetime.date(2027, 12, 31)
PREFIX = 'GRA'

QUERIES = {
    'Santa Cruz': ['Santa Cruz da Graciosa, Açores'],
    'Praia': ['Praia, São Mateus, Santa Cruz da Graciosa, Açores'],
    'Canada Longa': ['Canada Longa, Graciosa, Açores'],
    'Luz': ['Luz, Santa Cruz da Graciosa, Açores'],
    'Guadalupe': ['Guadalupe, Santa Cruz da Graciosa, Açores'],
    'Lagoa': ['Lagoa, Vila da Praia, Santa Cruz da Graciosa, Açores'],
    'Fenais': ['Fenais, Vila da Praia, Santa Cruz da Graciosa, Açores'],
    'Limeira': ['Limeira, Luz, Santa Cruz da Graciosa, Açores'],
    'Pedras Brancas': ['Pedras Brancas, Canada Longa, Santa Cruz da Graciosa, Açores'],
    'Carapacho': ['Carapacho, Luz, Santa Cruz da Graciosa, Açores'],
    'Dores': ['Dores, Santa Cruz da Graciosa, Açores'],
    'Bom Jesus': ['Bom Jesus, Santa Cruz da Graciosa, Açores'],
    'Vitória': ['Vitória, Guadalupe, Santa Cruz da Graciosa, Açores'],
    'Ribeirinha': ['Ribeirinha, Guadalupe, Santa Cruz da Graciosa, Açores'],
    'Almas': ['Almas, Guadalupe, Santa Cruz da Graciosa, Açores'],
    'M. Gaspar': ['Caminho Manuel Gaspar, Guadalupe, Santa Cruz da Graciosa, Açores'],
    'Caldeiras': ['Caldeiras, Guadalupe, Graciosa, Açores'],
    'Brasileira': ['Brasileira, Guadalupe, Santa Cruz da Graciosa, Açores'],
    'C. Aberta': ['Aberta, Graciosa, Açores'],
    'C. Meio': ['Caminho do Meio, Guadalupe, Santa Cruz da Graciosa, Açores'],
    'Rebentão': ['Rebentão, Santa Cruz da Graciosa, Açores'],
    'Aeroporto': ['Aeródromo da Ilha Graciosa, Açores'],
    'Corpo Santo': ['Rua do Corpo Santo, Santa Cruz da Graciosa, Açores'],
}

# Raw trips: (route, service, direction, headsign, stop sequence, anchors {index: 'HH:MM'})
TRIPS_RAW = []
def add(route, svc, direction, headsign, seq, anchors):
    TRIPS_RAW.append((route, svc, direction, headsign, seq, anchors))

Z1A = ['Santa Cruz','Praia','Canada Longa','Luz','Guadalupe','Santa Cruz']
Z1B = ['Santa Cruz','Guadalupe','Luz','Canada Longa','Praia','Santa Cruz']
# ---- Zona 1 (Praia - Luz - Guadalupe) ----
add('GRA_R1','MF',0,'Santa Cruz',Z1A,{0:'07:30',5:'08:20'})
add('GRA_R1','THU',0,'Santa Cruz',['Santa Cruz','Praia','Fenais','Lagoa','Santa Cruz'],{0:'08:30',1:'09:00',4:'09:30'})
add('GRA_R1','MF',0,'Santa Cruz',Z1A,{0:'08:30',5:'09:20'})
add('GRA_R1','MF_NS',0,'Santa Cruz',Z1B,{0:'10:30',5:'11:20'})
add('GRA_R1','SUMMER_MF',0,'Santa Cruz',['Santa Cruz','Guadalupe','Luz','Canada Longa','Praia','Carapacho','Santa Cruz'],{0:'10:30',6:'11:20'})
add('GRA_R1','MF',0,'Santa Cruz',Z1B,{0:'11:30',5:'12:20'})
add('GRA_R1','MF_NOTHU',0,'Santa Cruz',Z1B,{0:'12:30',5:'13:20'})
add('GRA_R1','THU',0,'Santa Cruz',Z1A,{0:'12:30',5:'13:20'})
add('GRA_R1','MF_NS',0,'Santa Cruz',['Santa Cruz','Lagoa','Praia','Fenais','Luz','Limeira','Pedras Brancas','Guadalupe','Santa Cruz'],{0:'15:45',8:'16:50'})
add('GRA_R1','SUMMER_MF',0,'Santa Cruz',['Santa Cruz','Lagoa','Praia','Fenais','Carapacho','Luz','Limeira','Pedras Brancas','Guadalupe','Santa Cruz'],{0:'15:45',9:'16:50'})
add('GRA_R1','MF',0,'Santa Cruz',Z1B,{0:'17:00',5:'17:50'})
add('GRA_R1','SAT',0,'Santa Cruz',Z1A,{0:'08:30',5:'09:15'})
add('GRA_R1','SAT',0,'Santa Cruz',Z1B,{0:'12:30',5:'13:15'})

# ---- Zona 2 (Almas - Ribeirinha - Vitória) ----
add('GRA_R2','MF',0,'Santa Cruz',['Santa Cruz','Dores','Bom Jesus','Vitória','Ribeirinha','Guadalupe','Santa Cruz'],{0:'07:30',6:'08:15'})
add('GRA_R2','MF',0,'Santa Cruz',['Santa Cruz','Guadalupe','Almas','M. Gaspar','Ribeirinha','Caldeiras','Brasileira','C. Aberta','Guadalupe','Santa Cruz'],{0:'08:20',9:'09:10'})
add('GRA_R2','MF',0,'Santa Cruz',['Santa Cruz','Guadalupe','Ribeirinha','Vitória','Bom Jesus','Aeroporto','Santa Cruz'],{0:'09:30',6:'10:15'})
add('GRA_R2','TUE_THU_FRI',0,'Santa Cruz',['Santa Cruz','Guadalupe','Almas','M. Gaspar','Ribeirinha','C. Aberta','C. Meio','Rebentão','Santa Cruz'],{0:'11:45',8:'12:20'})
add('GRA_R2','THU',0,'Santa Cruz',['Santa Cruz','Aeroporto','Bom Jesus','Vitória','Ribeirinha','Guadalupe','Santa Cruz'],{0:'12:30',6:'13:15'})
add('GRA_R2','MON_WED',0,'Santa Cruz',['Santa Cruz','Aeroporto','Bom Jesus','Vitória','Ribeirinha','M. Gaspar','Almas','Guadalupe','Santa Cruz'],{0:'12:30',8:'13:15'})
add('GRA_R2','TUE_FRI',0,'Santa Cruz',['Santa Cruz','Aeroporto','Bom Jesus','Vitória','Ribeirinha','Brasileira','Guadalupe','Santa Cruz'],{0:'12:30',7:'13:15'})
add('GRA_R2','MF',0,'Santa Cruz',['Santa Cruz','Aeroporto','Bom Jesus','Vitória','Ribeirinha','Guadalupe','Santa Cruz'],{0:'15:00',6:'15:45'})
add('GRA_R2','MF',0,'Santa Cruz',['Santa Cruz','Guadalupe','C. Aberta','Ribeirinha','Vitória','Bom Jesus','Dores','Aeroporto','Corpo Santo','Santa Cruz'],{0:'17:00',9:'17:45'})

ROUTES = [
    {'id':'GRA_R1','short':'1','long':'Zona 1: Praia - Luz - Guadalupe','type':3,'color':'C8102E','text':'FFFFFF',
     'desc':'Zona 1 ECTIG (Santa Cruz - Praia - Canada Longa - Luz - Guadalupe); horários oficiais em imagem (etcigraciosa.com).'},
    {'id':'GRA_R2','short':'2','long':'Zona 2: Almas - Ribeirinha e Vitória','type':3,'color':'1F4E9A','text':'FFFFFF',
     'desc':'Zona 2 ECTIG (Almas, Monte Gaspar, Ribeirinha, Vitória, Bom Jesus, Dores, Aeroporto); horários oficiais em imagem.'},
]

stop_names = sorted({nm for *_, seq, anc in TRIPS_RAW for nm in seq})
cache = load_cache()
stops = {}
unresolved = []
for nm in stop_names:
    qs = QUERIES.get(nm, [f'{nm}, Graciosa, Açores'])
    g = geocode(nm, 'graciosa', queries=qs, cache=cache)
    if g:
        stops[nm] = {'lat':g['lat'],'lon':g['lon'],
                     'desc':f'Coordenadas aproximadas via Nominatim/OSM ({g["display_name"]}); paragem sem coordenada oficial.'}
    else:
        unresolved.append(nm)
# manual official reference coordinate for Santa Cruz (Turismo dos Açores listing)
stops['Santa Cruz'] = {'lat':39.083889,'lon':-28.006407,
                       'desc':'Coordenada de referência de Santa Cruz da Graciosa (Turismo dos Açores / OSM); paragem sem coordenada oficial.'}
save_cache(cache)
if unresolved:
    nb = defaultdict(list)
    for *_, seq, anc in TRIPS_RAW:
        for i, nm in enumerate(seq):
            if nm in unresolved:
                for j in (i-1, i+1):
                    if 0 <= j < len(seq) and seq[j] in stops:
                        nb[nm].append((stops[seq[j]]['lat'], stops[seq[j]]['lon']))
    for nm in unresolved:
        pts = nb.get(nm, [])
        lat = sum(p[0] for p in pts)/len(pts) if pts else 39.06
        lon = sum(p[1] for p in pts)/len(pts) if pts else -28.02
        stops[nm] = {'lat':lat,'lon':lon,
                     'desc':'Coordenadas aproximadas (média de paragens vizinhas; não localizada via Nominatim/OSM).'}
print('unresolved Graciosa:', unresolved)
# fix manual Santa Cruz already stored; save coords
json.dump(stops, open('data/coords_graciosa.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)

coords = {nm:(s['lat'],s['lon']) for nm,s in stops.items()}
trips = []
for route, svc, direction, headsign, seq, anchors in TRIPS_RAW:
    anch = {i: parse_hm(t) for i,t in anchors.items()}
    times, tps = interpolate_times(seq, coords, anch)
    st = [(nm, tm, tm, tp) for nm,tm,tp in zip(seq,times,tps)]
    trips.append({'route_id':route,'service_id':svc,'direction':direction,'headsign':headsign,'stops':st})

services = {
    'MF': {'days':{0,1,2,3,4}, 'start':FEED_START, 'end':FEED_END},
    'THU': {'days':{3}, 'start':FEED_START, 'end':FEED_END},
    'MF_NOTHU': {'days':{0,1,2,4}, 'start':FEED_START, 'end':FEED_END},
    'MF_NS': {'days':{0,1,2,3,4}, 'start':FEED_START, 'end':FEED_END},  # MF except summer Jul1-Sep30
    'SUMMER_MF': {'days':{0,1,2,3,4}, 'start':datetime.date(2027,7,1), 'end':datetime.date(2027,9,30)},
    'SAT': {'days':{5}, 'start':FEED_START, 'end':FEED_END},
    'TUE_THU_FRI': {'days':{1,3,4}, 'start':FEED_START, 'end':FEED_END},
    'MON_WED': {'days':{0,2}, 'start':FEED_START, 'end':FEED_END},
    'TUE_FRI': {'days':{1,4}, 'start':FEED_START, 'end':FEED_END},
}
cal_dates = []
# MF_NS trips (10:30 and 15:45) do not run July 1 - Sep 30 2027 (replaced by Carapacho summer variants)
d = datetime.date(2027,7,1)
while d <= datetime.date(2027,9,30):
    if d.weekday() in services['MF_NS']['days']:
        cal_dates.append(['MF_NS', d.strftime('%Y%m%d'), '2'])
    d += datetime.timedelta(days=1)

stats = build_feed('graciosa', PREFIX, {
    'id':'ECTIG','name':'Empresa de Transportes Colectivos da Ilha Graciosa (ECTIG)',
    'url':'https://www.etcigraciosa.com','island_label':'Graciosa','phone':'+351 295 732 363',
    'email':'etcilhagraciosa@gmail.com'},
    'https://www.etcigraciosa.com/servi%C3%A7os-services',
    'ECTIG (horários oficiais em imagem no site etcigraciosa.com)', ROUTES, stops, services, trips,
    stop_ids={nm:f'GRA_S{i:03d}' for i,nm in enumerate(stop_names,1)},
    calendar_dates=cal_dates,
    stats_extra={'unresolved_stops':unresolved,
                 'source':'Imagens oficiais ECTIG Zona 1 e Zona 2 (site consultado 2026-12-29)',
                 'notes':['Only Santa Cruz departure/arrival times (and Praia 09:00 on one Thursday trip) are printed; intermediate times interpolated by distance, timepoint=0.',
                          'Summer Jul 1-Sep 30 Carapacho detours modeled for 10:30 and 15:45 Zona 1 trips.',
                          '15:45 Thursday note "Lagoa-Fenais" ambiguous; all listed stops included every weekday.',
                          'No Sunday service published.']})
