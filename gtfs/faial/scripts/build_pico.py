#!/usr/bin/env python3
"""Build personal non-official GTFS for Pico from the official UTC Pico PDFs
(downloads.utcpico.pt/schedules/Linha_1.pdf and Linha_2.pdf; PDF creation 2026-09-02).
Times transcribed from the PDF images (OCR + visual verification)."""
import datetime, json
from collections import defaultdict
from gtfs_common import (geocode, load_cache, save_cache, build_feed, HOLIDAYS_2027)

FEED_START = datetime.date(2026, 12, 29)
FEED_END = datetime.date(2027, 12, 31)
PREFIX = 'PIC'

QUERIES = {
    'Piedade': ['Piedade, Lajes do Pico, Azores, Portugal', 'Piedade, São Roque do Pico, Azores, Portugal'],
    'Ribeirinha': ['Ribeirinha, Pico, Azores, Portugal'],
    'Terra Alta': ['Terra Alta, Pico, Azores, Portugal'],
    'Santo Amaro': ['Santo Amaro, Pico, Azores, Portugal'],
    'Rossio': ['Rossio, Pico, Azores, Portugal'],
    'Prainha de Baixo': ['Prainha de Baixo, Pico, Azores, Portugal'],
    'Prainha de Cima': ['Prainha de Cima, Pico, Azores, Portugal'],
    'São Miguel Arcanjo': ['São Miguel Arcanjo, Pico, Azores, Portugal'],
    'São Roque': ['São Roque do Pico, Azores, Portugal'],
    'Cais do Pico': ['Cais do Pico, São Roque do Pico, Azores, Portugal'],
    'Santo António': ['Santo António, Pico, Azores, Portugal'],
    'São Vicente': ['São Vicente, Pico, Azores, Portugal'],
    'Santana': ['Santana, Pico, Azores, Portugal'],
    'Santa Luzia': ['Santa Luzia, Pico, Azores, Portugal'],
    'Aeroporto': ['Aeroporto da Ilha do Pico, Portugal'],
    'Bandeiras': ['Bandeiras, Madalena, Pico, Azores, Portugal'],
    'Cabeço Chão': ['Cabeço Chão, Pico, Azores, Portugal'],
    'Madalena': ['Madalena, Pico, Azores, Portugal'],
    'Calheta': ['Calheta de Nesquim, Lajes do Pico, Azores, Portugal', 'Calheta do Nesquim, Pico, Azores, Portugal'],
    'Pontas Negras': ['Pontas Negras, Pico, Azores, Portugal'],
    'Santa Cruz': ['Santa Cruz, Pico, Azores, Portugal'],
    'Santa Bárbara': ['Santa Bárbara, Pico, Azores, Portugal'],
    'Arrife': ['Arrife, Pico, Azores, Portugal'],
    'Lajes': ['Lajes do Pico, Azores, Portugal'],
    'Ribeira do Meio': ['Ribeira do Meio, Pico, Azores, Portugal'],
    'Silveira': ['Silveira, Pico, Azores, Portugal'],
    'São João': ['São João, Lajes do Pico, Azores, Portugal'],
    'Terra do Pão': ['Terra do Pão, São Caetano, Madalena, Azores, Portugal'],
    'São Caetano': ['São Caetano, Madalena, Azores, Portugal'],
    'São Mateus': ['São Mateus, Madalena, Azores, Portugal'],
    'Ramal das Relvas': ['Ramal das Relvas, Pico, Azores, Portugal'],
    'Mirateca': ['Mirateca, Pico, Azores, Portugal'],
    'Candelária': ['Candelária, Pico, Azores, Portugal'],
    'Monte': ['Monte, Pico, Azores, Portugal'],
    'Criação Velha': ['Criação Velha, Pico, Azores, Portugal'],
}

L1_N = ['Piedade', 'Ribeirinha', 'Terra Alta', 'Santo Amaro', 'Rossio', 'Prainha de Baixo',
        'Prainha de Cima', 'São Miguel Arcanjo', 'São Roque', 'Cais do Pico', 'Santo António',
        'São Vicente', 'Santana', 'Santa Luzia', 'Aeroporto', 'Bandeiras', 'Cabeço Chão', 'Madalena']
L1_S = list(reversed(L1_N))
L2_N = ['Ribeirinha', 'Piedade', 'Calheta', 'Pontas Negras', 'Santa Cruz', 'Santa Bárbara',
        'Arrife', 'Lajes', 'Ribeira do Meio', 'Silveira', 'São João', 'Terra do Pão',
        'São Caetano', 'São Mateus', 'Ramal das Relvas', 'Mirateca', 'Candelária', 'Monte',
        'Criação Velha', 'Madalena']
L2_S = list(reversed(L2_N))

def mk(seq, times):
    assert len(seq) == len(times), (len(seq), len(times), seq, times)
    return list(zip(seq, times))

TRIPS = []
def add(route, svc, direction, headsign, stops):
    TRIPS.append({'route_id': route, 'service_id': svc, 'direction': direction,
                  'headsign': headsign, 'stops': [(nm, t + ':00', t + ':00', 1) for nm, t in stops]})

# ---- Linha 1 (Piedade - São Roque - Madalena) ----
add('PIC_R1', 'MS', 0, 'Madalena', mk(L1_N, [
    '06:15','06:20','06:30','06:41','06:46','06:50','06:55','07:08','07:13','07:16','07:20',
    '07:22','07:24','07:27','07:37','07:41','07:47','08:00']))
add('PIC_R1', 'ESC_MF', 0, 'São Roque', mk(L1_N[2:9], [
    '07:30','07:35','07:40','07:45','07:50','07:55','08:00']))
add('PIC_R1', 'MS', 0, 'Madalena', mk(L1_N, [
    '13:30','13:35','13:45','13:56','14:01','14:05','14:10','14:23','14:28','14:30','14:32',
    '14:37','14:39','14:42','14:52','14:56','15:02','15:15']))
add('PIC_R1', 'MF', 0, 'Madalena', mk(L1_N[8:], [
    '17:00','17:05','17:07','17:14','17:16','17:20','17:32','17:36','17:42','17:50']))
add('PIC_R1', 'DOM', 0, 'Madalena', mk(L1_N, [
    '13:00','13:05','13:15','13:26','13:31','13:35','13:40','13:53','13:58','14:00','14:02',
    '14:07','14:09','14:12','14:22','14:26','14:32','14:50']))
add('PIC_R1', 'MF', 1, 'São Roque', mk(L1_S[0:10], [
    '07:20','07:28','07:31','07:36','07:43','07:53','07:56','07:57','08:04','08:05']))
add('PIC_R1', 'MS', 1, 'Piedade', mk(L1_S, [
    '10:00','10:15','10:18','10:23','10:30','10:40','10:43','10:45','10:52','10:53','10:56',
    '11:04','11:10','11:15','11:17','11:21','11:34','11:45']))
add('PIC_R1', 'MF', 1, 'São Roque', mk(L1_S[0:10], [
    '13:35','13:47','13:52','13:57','14:02','14:07','14:12','14:17','14:27','14:30']))
add('PIC_R1', 'ESC_2346', 1, 'Bandeiras', mk(L1_S[0:3], ['16:30','16:40','16:45']))
add('PIC_R1', 'ESC_MF', 1, 'Terra Alta', mk(L1_S[9:16], [
    '17:00','17:06','17:17','17:25','17:30','17:32','17:40']))
add('PIC_R1', 'MS', 1, 'Piedade', mk(L1_S, [
    '17:45','18:00','18:03','18:08','18:15','18:25','18:28','18:32','18:37','18:38','18:41',
    '18:49','18:55','19:00','19:02','19:06','19:19','19:30']))
add('PIC_R1', 'DOM', 1, 'Piedade', mk(L1_S, [
    '09:15','09:30','09:33','09:38','09:45','09:55','09:58','10:00','10:06','10:08','10:11',
    '10:19','10:25','10:30','10:32','10:36','10:49','11:00']))

# ---- Linha 2 (Ribeirinha - Lajes - Madalena) ----
add('PIC_R2', 'MS', 0, 'Madalena', mk(L2_N, [
    '05:40','05:50','06:00','06:18','06:24','06:30','06:35','06:45','06:46','06:49','07:00',
    '07:13','07:18','07:22','07:27','07:34','07:35','07:44','07:48','08:00']))
add('PIC_R2', 'ESC_MF', 0, 'Ribeira do Meio', mk(L2_N[0:9], [
    '07:20','07:30','07:40','07:54','08:00','08:05','08:08','08:18','08:19']))
add('PIC_R2', 'MS', 0, 'Madalena', mk(L2_N, [
    '13:10','13:15','13:25','13:35','13:45','13:55','14:00','14:05','14:10','14:15','14:20',
    '14:30','14:40','14:45','14:45','14:50','15:00','15:05','15:10','15:15']))  # Candelária: PDF "15:50" corrected to 15:00
add('PIC_R2', 'DOM', 0, 'Madalena', mk(L2_N, [
    '12:30','12:40','12:50','13:08','13:14','13:20','13:25','13:35','13:36','13:39','13:50',
    '14:03','14:08','14:12','14:17','14:24','14:25','14:34','14:38','14:50']))
add('PIC_R2', 'ESC_MF', 0, 'São João', mk(L2_N[8:11], ['16:10','16:20','16:30']))
add('PIC_R2', 'MF', 0, 'Madalena', mk(L2_N[7:], [
    '17:50','17:51','17:54','18:03','18:10','18:14','18:17','18:22','18:27','18:28','18:34',
    '18:38','18:45']))
add('PIC_R2', 'ESC_MF', 1, 'Ribeira do Meio', mk(L2_S[9:12], ['07:20','07:28','07:38']))
add('PIC_R2', 'MS', 1, 'Ribeirinha', mk(L2_S, [
    '10:00','10:08','10:10','10:17','10:22','10:27','10:29','10:34','10:38','10:46','10:51',
    '10:58','11:01','11:11','11:14','11:19','11:26','11:37','11:44','11:49']))
add('PIC_R2', 'MF', 1, 'Lajes', mk(L2_S[0:13], [
    '13:35','13:41','13:44','13:49','13:52','13:56','13:58','14:01','14:04','14:11','14:15',
    '14:21','14:24']))
add('PIC_R2', 'ESC_MF', 1, 'Ribeirinha', mk(L2_S[11:], [
    '13:55','13:58','14:08','14:11','14:16','14:24','14:36','14:48','14:52']))
add('PIC_R2', 'ESC_MF', 1, 'Ribeirinha', mk(L2_S[11:], [
    '16:10','16:13','16:23','16:26','16:31','16:39','16:51','17:03','17:07']))
add('PIC_R2', 'ESC_2346', 1, 'Terra do Pão', mk(L2_S[0:9], [
    '16:30','16:35','16:38','16:45','16:51','16:55','16:57','17:01','17:06']))
add('PIC_R2', 'ESC_235', 1, 'Ribeirinha', mk(L2_S[11:], [
    '17:50','17:53','18:03','18:06','18:11','18:19','18:31','18:43','18:47']))
add('PIC_R2', 'MS', 1, 'Ribeirinha', mk(L2_S, [
    '17:45','17:53','17:55','18:02','18:07','18:12','18:14','18:19','18:23','18:31','18:36',
    '18:44','18:46','18:56','18:59','19:04','19:11','19:22','19:29','19:34']))
add('PIC_R2', 'DOM', 1, 'Ribeirinha', mk(L2_S, [
    '09:15','09:23','09:25','09:32','09:37','09:42','09:44','09:49','09:53','10:01','10:06',
    '10:13','10:16','10:26','10:29','10:34','10:41','10:52','10:59','11:04']))

ROUTES = [
    {'id': 'PIC_R1', 'short': '1', 'long': 'Madalena - São Roque - Piedade', 'type': 3,
     'color': 'C8102E', 'text': 'FFFFFF', 'desc': 'Linha 1 (norte), UTC Pico; PDF oficial de 02-09-2026.'},
    {'id': 'PIC_R2', 'short': '2', 'long': 'Madalena - Lajes - Ribeirinha', 'type': 3,
     'color': '1F4E9A', 'text': 'FFFFFF', 'desc': 'Linha 2 (sul), UTC Pico; PDF oficial de 02-09-2026.'},
]

stop_names = sorted({nm for t in TRIPS for nm, *_ in t['stops']})
cache = load_cache()
stops = {}
unresolved = []
for nm in stop_names:
    qs = QUERIES.get(nm, [f'{nm}, Pico, Azores, Portugal'])
    g = geocode(nm, 'pico', queries=qs, cache=cache)
    if g:
        stops[nm] = {'lat': g['lat'], 'lon': g['lon'],
                     'desc': f'Coordenadas aproximadas via Nominatim/OSM ({g["display_name"]}); paragem sem coordenada oficial.'}
    else:
        unresolved.append(nm)
save_cache(cache)
# neighbour average fallback for unresolved stops
if unresolved:
    nb = defaultdict(list)
    for t in TRIPS:
        seq = [nm for nm, *_ in t['stops']]
        for i, nm in enumerate(seq):
            if nm in unresolved:
                for j in (i - 1, i + 1):
                    if 0 <= j < len(seq) and seq[j] in stops:
                        nb[nm].append((stops[seq[j]]['lat'], stops[seq[j]]['lon']))
    for nm in unresolved:
        pts = nb.get(nm, [])
        if pts:
            lat = sum(p[0] for p in pts) / len(pts); lon = sum(p[1] for p in pts) / len(pts)
        else:
            lat, lon = 38.47, -28.32
        stops[nm] = {'lat': lat, 'lon': lon,
                     'desc': 'Coordenadas aproximadas (média de paragens vizinhas; não localizada via Nominatim/OSM).'}
print('unresolved Pico:', unresolved)
json.dump({k: v for k, v in stops.items()}, open('data/coords_pico.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# services
services = {
    'MS': {'days': {0,1,2,3,4,5}, 'start': FEED_START, 'end': FEED_END},
    'MF': {'days': {0,1,2,3,4}, 'start': FEED_START, 'end': FEED_END},
    'DOM': {'days': {6}, 'start': FEED_START, 'end': FEED_END},
    'ESC_MF': {'days': {0,1,2,3,4}, 'start': FEED_START, 'end': FEED_END},
    'ESC_2346': {'days': {0,1,2,4}, 'start': FEED_START, 'end': FEED_END},  # 2ª,3ª,4ª,6ª
    'ESC_235': {'days': {0,1,3}, 'start': FEED_START, 'end': FEED_END},     # 2ª,3ª,5ª
}
cal_dates = []
# school services do not run in July/August (PDF note about extraordinary summer schedules)
d = datetime.date(2027, 7, 1)
while d <= datetime.date(2027, 8, 31):
    for sv in ('ESC_MF', 'ESC_2346', 'ESC_235'):
        if d.weekday() in services[sv]['days']:
            cal_dates.append([sv, d.strftime('%Y%m%d'), '2'])
    d += datetime.timedelta(days=1)
# national holidays 2027: Sunday service runs, other services cancelled
for h in HOLIDAYS_2027:
    if h.weekday() != 6:
        cal_dates.append(['DOM', h.strftime('%Y%m%d'), '1'])
    for sv, c in services.items():
        if sv == 'DOM':
            continue
        if h.weekday() in c['days']:
            cal_dates.append([sv, h.strftime('%Y%m%d'), '2'])

# stops without times are already all explicit; adjust desc where typo corrected
stops['Candelária']['desc'] += ' Nota: o PDF imprime 15:50 na viagem das 13:10; corrigido para 15:00 por ser impossível (ordem cronológica).'

stats = build_feed('pico', PREFIX, {
    'id': 'UTC_PICO', 'name': 'UTC Pico — União de Transportes dos Carvalhos, Lda', 'url': 'https://utcpico.pt',
    'island_label': 'Pico', 'phone': '', 'email': ''
}, 'https://utcpico.pt', 'UTC Pico (horários PDF em downloads.utcpico.pt)', ROUTES, stops, services, TRIPS,
    stop_ids={nm: f'PIC_S{i:03d}' for i, nm in enumerate(stop_names, 1)},
    calendar_dates=cal_dates,
    stats_extra={'unresolved_stops': unresolved, 'source': 'PDFs oficiais 2026-09-02'})
