#!/usr/bin/env python3
"""Build personal non-official GTFS for Santa Maria from the official TSM PDFs
(transportesdesantamaria.com/Schedule; 1.pdf, 2.pdf, 3.pdf, 5.pdf, PDFs dated 2021-2022)
and the official network map mapa_de_rede.pdf (2023) for stop sequences.
Route 4 is omitted: its PDF says it will not run (2021) and has no timetable."""
import datetime, json, re
from collections import defaultdict
from gtfs_common import (geocode, load_cache, save_cache, interpolate_times, build_feed, parse_hm, HOLIDAYS_2027)

FEED_START = datetime.date(2026, 12, 29)
FEED_END = datetime.date(2027, 12, 31)
PREFIX = 'SMA'
JUL1 = datetime.date(2027, 7, 1)
AUG31 = datetime.date(2027, 8, 31)
SEP15 = datetime.date(2027, 9, 15)

# ---------- parse stop sequences from official map bbox ----------
def parse_map_lists():
    s = open('raw/santamaria/mapa_bbox.html', encoding='utf-8').read()
    ws = []
    for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', s):
        ws.append((float(m.group(1)), float(m.group(2)), m.group(5)))
    def lines(xmin, xmax, ymin=70, ymax=820):
        items = sorted((y, x, t) for x, y, t in ws if xmin <= x < xmax and ymin <= y <= ymax)
        out, cur, last = [], [], None
        for y, x, t in items:
            if last is None or abs(y - last) > 5:
                if cur:
                    out.append(' '.join(cur))
                cur = [t]; last = y
            else:
                cur.append(t)
        if cur:
            out.append(' '.join(cur))
        return out
    r1 = lines(55, 150)
    r3 = lines(315, 410)
    r5 = lines(485, 600, ymin=70, ymax=450)
    return r1, r3, r5

def clean_stop(n):
    n = n.strip()
    fixes = [
        ('FONTE DE J ORDÃO', 'FONTE DE JORDÃO'),
        ('CHÃ J OÃO TOMÉ', 'CHÃ JOÃO TOMÉ'),
        ('FONTE DE J OÃO LUÍS', 'FONTE DE JOÃO LUÍS'),
        ('SÃO J OSÉ', 'SÃO JOSÉ'),
        ('J OSÉ CARVALHO', 'JOSÉ CARVALHO'),
        ('J.LEANDRES', 'J. LEANDRES'),
        ('J . LEANDRES', 'J. LEANDRES'),
        ('RUA J . LEANDRES', 'RUA J. LEANDRES'),
        ('IGREJ A', 'IGREJA'),
        ('ENTRADA BAIRRO NOVODA LOMBA', 'ENTRADA BAIRRO NOVO DA LOMBA'),
    ]
    for a, b in fixes:
        n = n.replace(a, b)
    n = re.sub(r'\s+', ' ', n)
    return n

r1_raw, r3_raw, r5_raw = parse_map_lists()
R1 = [clean_stop(n) for n in r1_raw]
R3 = [clean_stop(n) for n in r3_raw]
R5 = [clean_stop(n) for n in r5_raw]
assert len(R1) == 79 and R1[40] == 'SANTA BÁRBARA CENTRO' and R1[-1] == 'FARMÁCIA', (len(R1), R1[40], R1[-1])
assert len(R3) == 77 and R3[43] == 'PAUL', (len(R3), R3[43])
assert len(R5) == 36 and R5[0] == 'PRAIA' and R5[-1] == 'ANJOS', (len(R5), R5[0], R5[-1])
R2 = R1[40:]

# special geocoding query hints
SPECIAL = {
    'ALÉM': ['Malbusca, Vila do Porto, Portugal'],
    'MALBUSCA 1': ['Malbusca, Vila do Porto, Portugal'],
    'MALBUSCA 2': ['Malbusca, Vila do Porto, Portugal'],
    'GLÓRIA (ENTRADA)': ['Glória, Vila do Porto, Portugal'],
    'NOSSA Sª DA GLÓRIA': ['Nossa Senhora da Glória, Vila do Porto, Portugal'],
    'PRAIA': ['Praia Formosa, Vila do Porto, Portugal'],
    'CAIS VILA PORTO': ['Câmara Municipal de Vila do Porto, Açores'],
    'ENTRADA DA MARINA': ['Mercado Municipal de Vila do Porto, Açores'],
    'FARMÁCIA': ['Farmácia Avenida Santa Maria, Vila do Porto, Portugal'],
    'AEROPORTO': ['Aeroporto de Santa Maria, Vila do Porto, Portugal'],
    'ANJOS': ['Anjos, Vila do Porto, Portugal'],
    'PAUL': ['Paúl, Vila do Porto, Portugal'],
    'SANTA BÁRBARA CENTRO': ['Santa Bárbara, Vila do Porto, Portugal'],
    'SANTO ESPÍRITO CENTRO': ['Santo Espírito, Vila do Porto, Portugal'],
    'SÃO PEDRO': ['São Pedro, Vila do Porto, Portugal'],
    'LARGO DE SÃO PEDRO': ['São Pedro, Vila do Porto, Portugal'],
    'ESCOLA DE SÃO PEDRO': ['São Pedro, Vila do Porto, Portugal'],
    'FETEIRAS DE SÃO PEDRO 1': ['São Pedro, Vila do Porto, Portugal'],
    'FETEIRAS DE SÃO PEDRO 2': ['São Pedro, Vila do Porto, Portugal'],
    'PONTA DELGADA': ['Ponta Delgada, Vila do Porto, Portugal'],
    'VILA DO PORTO': ['Vila do Porto, Portugal'],
    'BELA VISTA': ['Bairro da Bela Vista, Santana, Vila do Porto, Portugal'],
    'SANTANA': ['Santana, Vila do Porto, Portugal'],
    'SÃO JOSÉ': ['São José, Vila do Porto, Portugal'],
    'MÃE DE DEUS': ['Mãe de Deus, Vila do Porto, Portugal'],
    'PEDRAS DE SÃO PEDRO': ['Pedras de São Pedro, Vila do Porto, Portugal'],
    'CARREIRA': ['Carreira, Vila do Porto, Portugal'],
    'COVAS': ['Covas, Vila do Porto, Portugal'],
    'GRAÇA': ['Graça, Vila do Porto, Portugal'],
    'VALVERDE': ['Valverde, Vila do Porto, Portugal'],
    'FONTE NOVA': ['Fonte Nova, Vila do Porto, Portugal'],
    'SAÚDE': ['Centro de Saúde de Vila do Porto, Açores'],
}

# collect unique canonical stop names
stop_names = sorted(set(R1) | set(R3) | set(R5))

cache = load_cache()
stops = {}
GENERIC = {
    'FARMÁCIA','POLICIA','MASCOTE','TERREIRO','IGREJA MATRIZ','ESCOLA BÁSICA','ESCOLA PRIMÁRIA',
    'ENTRADA DA MARINA','PARQUE INFANTIL','HOTEL DE SANTA MARIA','CENTRO DE SAÚDE','COOPERATIVA',
    'COOPERATIVA 1','COOPERATIVA 2','IGREJA DO AEROPORTO','RUA DAS FORMIGAS','CINEMA DO AEROPORTO',
    'BAIRRO NAV','RUA ANGRA DO HEROÍSMO','BAIRRO DOS AMERICANOS','ZONA INDUSTRIAL','AÇUCAREIRO',
    'RUA J. LEANDRES CHAVES','SAÚDE','POSTO AGRICOLA','FONTE DE JOÃO LUÍS','FONTE NOVA',
    'LADEIRAS DO NASCENTE','CASA DOS PICOS','TIRA','RAMAL','SANTANA 1','SANTANA 2',
    'CALHETA 1','CALHETA 2','VELA 1','AZENHA 1','AZENHA 2','LOURAL 1','LOURAL 2','LOURAL 3',
    'PEDRAS DE SÃO PEDRO','PONTE NOVA','CURVA DAS PATAS','TERRAS DE RAPOSO',
    'MONTE TERRAS DE RAPOSO','CILINDRO','FONTE DE JORDÃO','LAVADORES','POÇO GRANDE 1','LAGOINHAS',
    'FETEIRAS DE SANTA BÁRBARA 1','FETEIRAS DE SANTA BÁRBARA 2',
    'ARREBENTÃO 1','ARREBENTÃO 2',
    'ENTRADA DO NORTE',
    'ENTRADA BAIRRO NOVO DA LOMBA','RUA DA LOMBA (ESCOLA PRIMÁRIA)','JOSÉ CARVALHO',
    'LARGO PE SERAFIM DE CHAVES','CLOTILDE','ALMAGRINHA (ENTRADA)','Nossa Sª','BREJO',
    'BREJO DO MEIO','CRUZAMENTO DE MALBUSCA',
    
}
def query_variants(nm):
    if nm in SPECIAL:
        return SPECIAL[nm]
    base = re.sub(r' \(\w+\)$', '', nm)
    base = re.sub(r' \d+$', '', base)
    x = base if base != nm else nm
    return [f'{x}, Vila do Porto, Portugal']

for nm in stop_names:
    if nm in GENERIC and nm not in SPECIAL:
        continue
    qs = query_variants(nm)
    g = geocode(nm, 'santamaria', queries=qs, cache=cache, own_cache=True, append_fallback=False)
    if g:
        stops[nm] = {'lat': g['lat'], 'lon': g['lon'],
                     'desc': f'Coordenadas aproximadas via Nominatim/OSM ({g["display_name"]}); paragem sem coordenada oficial.'}
save_cache(cache)
unresolved = [nm for nm in stop_names if nm not in stops]

# iterative neighbour-average resolution along route sequences
routes_seq_for_fallback = [R1, list(reversed(R1)), R2, list(reversed(R2)), R3, R5,
                           list(reversed(R5[:35])), list(reversed(R5[10:]))]
progress = True
while unresolved and progress:
    progress = False
    for nm in list(unresolved):
        pts = []
        for seq in routes_seq_for_fallback:
            for i, x in enumerate(seq):
                if x == nm:
                    for j in (i - 1, i + 1):
                        if 0 <= j < len(seq) and seq[j] in stops:
                            pts.append((stops[seq[j]]['lat'], stops[seq[j]]['lon']))
        if pts:
            stops[nm] = {'lat': sum(p[0] for p in pts) / len(pts),
                         'lon': sum(p[1] for p in pts) / len(pts),
                         'desc': 'Coordenadas aproximadas: média de paragens vizinhas na mesma rota (não localizada via Nominatim/OSM).'}
            unresolved.remove(nm)
            progress = True
print('unresolved after neighbour pass:', unresolved)
for nm in unresolved:
    stops[nm] = {'lat': 36.9497, 'lon': -25.1040,
                 'desc': 'Coordenadas de recurso no centro de Vila do Porto (paragem não localizada); NÃO usar para navegação.'}
json.dump(stops, open('data/coords_santamaria.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

coords = {nm: (s['lat'], s['lon']) for nm, s in stops.items()}

TRIPS = []
def add(route, svc, direction, headsign, seq, dep, arr):
    anchors = {0: parse_hm(dep), len(seq) - 1: parse_hm(arr)}
    times, tps = interpolate_times(seq, coords, anchors)
    st = [(nm, tm, tm, tp) for nm, tm, tp in zip(seq, times, tps)]
    TRIPS.append({'route_id': route, 'service_id': svc, 'direction': direction,
                  'headsign': headsign, 'stops': st})

R1_FWD = R1
R1_REV = list(reversed(R1))
R2_FWD = R2
R2_REV = list(reversed(R2))
R3_OUT = R3[0:44]
R3_BACK = R3[43:77]
R5_05 = R5
R5_05A = list(reversed(R5[0:35]))
R5_05B = list(reversed(R5[10:36]))

# Route 1: Malbusca - Vila do Porto
for svc, dep, arr in [('ESC','07:00','08:00'),('ESC','13:50','14:45'),('ESC','17:15','18:15'),
                      ('NORM','07:00','08:00'),('NORM','13:50','14:45'),('SAT','07:00','08:00')]:
    add('SMA_R1', svc, 0, 'Vila do Porto', R1_FWD, dep, arr)
for svc, dep, arr in [('ESC','12:40','13:40'),('ESC','16:10','17:10'),('ESC','18:30','19:30'),
                      ('NORM','12:40','13:40'),('NORM','18:30','19:30'),('SAT','12:40','13:40')]:
    add('SMA_R1', svc, 1, 'Malbusca', R1_REV, dep, arr)

# Route 2: Santa Bárbara - Vila do Porto (school period)
add('SMA_R2', 'ESC', 0, 'Vila do Porto', R2_FWD, '07:30', '08:00')
add('SMA_R2', 'ESC_WED', 1, 'Santa Bárbara', R2_REV, '13:40', '14:40')
add('SMA_R2', 'ESC_NOTWED', 1, 'Santa Bárbara', R2_REV, '16:10', '16:40')

# Route 3: Cais de Vila do Porto - Paul (weekdays and Saturdays)
for dep, arr in [('07:30','07:55'),('08:30','08:55'),('10:30','10:55'),('11:30','11:55'),
                 ('12:30','12:55'),('13:30','13:55'),('14:30','14:55'),('16:30','16:55'),
                 ('17:30','17:55')]:
    add('SMA_R3', 'ESC', 0, 'Paul', R3_OUT, dep, arr)
for dep, arr in [('08:05','08:30'),('09:05','09:30'),('11:05','11:30'),('12:05','12:30'),
                 ('13:05','13:30'),('14:05','14:30'),('15:05','15:30'),('17:05','17:30'),
                 ('18:05','18:30')]:
    add('SMA_R3', 'ESC', 1, 'Cais de Vila do Porto', R3_BACK, dep, arr)
for dep, arr in [('07:30','07:55'),('08:30','08:55'),('10:30','10:55'),('11:30','11:55'),('12:30','12:55')]:
    add('SMA_R3', 'SAT', 0, 'Paul', R3_OUT, dep, arr)
for dep, arr in [('08:05','08:30'),('09:05','09:30'),('11:05','11:30'),('12:05','12:30'),('13:05','13:30')]:
    add('SMA_R3', 'SAT', 1, 'Cais de Vila do Porto', R3_BACK, dep, arr)

# Route 5 variants: July 1 - September 15, every day
for dep, arr in [('10:30','11:10'),('14:00','14:40'),('18:30','19:10')]:
    add('SMA_R5', 'SUMMER', 0, 'Anjos', R5_05, dep, arr)
for dep, arr in [('09:45','10:25'),('13:15','13:55'),('17:45','18:25')]:
    add('SMA_R5A', 'SUMMER', 0, 'Praia', R5_05A, dep, arr)
for dep, arr in [('11:15','11:50'),('14:45','15:20'),('19:15','19:50')]:
    add('SMA_R5B', 'SUMMER', 0, 'Quatro Canadas', R5_05B, dep, arr)

ROUTES = [
    {'id':'SMA_R1','short':'1','long':'Malbusca - Vila do Porto (01/01A)','type':3,'color':'00708C','text':'FFFFFF',
     'desc':'TSM linha 1/01A (PDF oficial 2021). Horários intermédios interpolados por distância (timepoint=0).'},
    {'id':'SMA_R2','short':'2','long':'Santa Bárbara - Vila do Porto','type':3,'color':'00708C','text':'FFFFFF',
     'desc':'TSM linha 2, só período escolar (PDF oficial 2021).'},
    {'id':'SMA_R3','short':'3','long':'Cais de Vila do Porto - Paul (03/03A)','type':3,'color':'00708C','text':'FFFFFF',
     'desc':'TSM linha 3/03A; 03A via Valverde; PDF oficial 2022.'},
    {'id':'SMA_R5','short':'5','long':'Praia - Anjos','type':3,'color':'00708C','text':'FFFFFF',
     'desc':'TSM linha 5 (1 Jul - 15 Set, todos os dias); PDF oficial 2021.'},
    {'id':'SMA_R5A','short':'5A','long':'Paul - Praia','type':3,'color':'00708C','text':'FFFFFF',
     'desc':'TSM linha 5A (1 Jul - 15 Set, todos os dias); PDF oficial 2021.'},
    {'id':'SMA_R5B','short':'5B','long':'Anjos - Quatro Canadas','type':3,'color':'00708C','text':'FFFFFF',
     'desc':'TSM linha 5B (1 Jul - 15 Set, todos os dias); PDF oficial 2021.'},
]

services = {
    'ESC': {'days':{0,1,2,3,4}, 'start':FEED_START, 'end':FEED_END},
    'NORM': {'days':{0,1,2,3,4}, 'start':JUL1, 'end':AUG31},
    'SAT': {'days':{5}, 'start':FEED_START, 'end':FEED_END},
    'ESC_WED': {'days':{2}, 'start':FEED_START, 'end':FEED_END},
    'ESC_NOTWED': {'days':{0,1,3,4}, 'start':FEED_START, 'end':FEED_END},
    'SUMMER': {'days':{0,1,2,3,4,5,6}, 'start':JUL1, 'end':SEP15},
}
cal_dates = []
# school-period services do not run in July/August
d = JUL1
while d <= AUG31:
    for sv in ('ESC','ESC_WED','ESC_NOTWED'):
        if d.weekday() in services[sv]['days']:
            cal_dates.append([sv, d.strftime('%Y%m%d'), '2'])
    d += datetime.timedelta(days=1)
# national holidays 2027: no service on Sundays/holidays (byacores/TSM); remove weekday/Saturday services
for h in HOLIDAYS_2027:
    for sv, c in services.items():
        if sv == 'SUMMER':
            continue
        if h.weekday() in c['days']:
            cal_dates.append([sv, h.strftime('%Y%m%d'), '2'])

stats = build_feed('santamaria', PREFIX, {
    'id':'TSM','name':'TSM — Transportes de Santa Maria (Auto Viação Micaelense, Caetano Raposo e Pereiras, Varela & Cª)',
    'url':'https://transportesdesantamaria.com','island_label':'Santa Maria','phone':'+351 296 882 115','email':'tsm@bensaude.pt'},
    'https://transportesdesantamaria.com/Schedule',
    'TSM (horários oficiais PDF em transportesdesantamaria.com)', ROUTES, stops, services, TRIPS,
    stop_ids={nm:f'SMA_S{i:03d}' for i,nm in enumerate(stop_names,1)},
    calendar_dates=cal_dates,
    stats_extra={'unresolved_stops':unresolved,
                 'source':'PDFs oficiais TSM 1,2,3,5 (2021-2022) + mapa_de_rede.pdf (2023)',
                 'notes':['Route 4 omitted: PDF says it will not run (2021) and has no timetable.',
                          'Only endpoint times are published for routes 1,2,3,5; intermediate times are distance-interpolated with timepoint=0.',
                          'School period (ESC) modeled as weekdays excluding July-August; NORM as July-August weekdays.',
                          'Route 5 variants run every day July 1 - September 15.']})
import os
os.replace('out/santamaria.zip', 'out/santa-maria.zip')
