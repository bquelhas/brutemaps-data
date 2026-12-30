#!/usr/bin/env python3
"""Build the unofficial personal Transdev Interior (Beira Baixa) GTFS feed.

Sources:
  * raw/transdev/parsed_schedules.json — 20 official PDF timetables from
    https://www.transdev.pt/horarios/beira-baixa (19 regular lines + seasonal
    Boom Festival 1052, excluded from the regular feed)
  * stop coordinates: STePP 2024 (operator 37 Rodoviária da Beira Interior and
    1097 Transdev Interior), Mobicab platform API, OSM bus stops, Nominatim
    cache (raw/nominatim_cache.json)
"""
import csv
import datetime
import json
import math
import os
import re
import unicodedata
import zipfile
from collections import defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'raw')
OUT = os.path.join(BASE, 'out', 'gtfs')
ZIP = os.path.join(BASE, 'transdev-beira-baixa.zip')

START = datetime.date(2026, 12, 30)
END = datetime.date(2027, 12, 31)
FEED_VERSION = '2026-12-30'

HOLIDAYS = {
    datetime.date(2027, 1, 1): 'Ano Novo',
    datetime.date(2027, 3, 26): 'Sexta-feira Santa',
    datetime.date(2027, 4, 25): 'Dia da Liberdade',
    datetime.date(2027, 5, 1): 'Dia do Trabalhador',
    datetime.date(2027, 5, 27): 'Corpo de Deus',
    datetime.date(2027, 6, 10): 'Dia de Portugal',
    datetime.date(2027, 8, 15): 'Assunção de Nossa Senhora',
    datetime.date(2027, 10, 5): 'Implantação da República',
    datetime.date(2027, 11, 1): 'Todos os Santos',
    datetime.date(2027, 12, 1): 'Restauração da Independência',
    datetime.date(2027, 12, 8): 'Imaculada Conceição',
    datetime.date(2027, 12, 25): 'Natal',
}
SCHOOL_TERMS = [
    (datetime.date(2026, 9, 11), datetime.date(2026, 12, 15)),
    (datetime.date(2027, 1, 4), datetime.date(2027, 3, 19)),
    (datetime.date(2027, 4, 5), datetime.date(2027, 6, 11)),
    (datetime.date(2027, 9, 13), datetime.date(2027, 12, 17)),
]
SCHOOL_BREAKS = [
    (datetime.date(2026, 12, 16), datetime.date(2026, 12, 31)),
    (datetime.date(2027, 2, 8), datetime.date(2027, 2, 10)),
    (datetime.date(2027, 3, 22), datetime.date(2027, 4, 2)),
    (datetime.date(2027, 12, 20), datetime.date(2027, 12, 31)),
]
WEEKDAY_DIGIT = {'2': 0, '3': 1, '4': 2, '5': 3, '6': 4}
EXCLUDED_ROUTES = {'1052'}  # seasonal Boom Festival


def norm_name(s, strip_x=False):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper()
    s = re.sub(r'\s+', ' ', s).strip().replace('’', "'")
    if strip_x:
        s = re.sub(r'\s*\(X\)\s*$', '', s).strip()
    return s


def is_holiday(d):
    return d in HOLIDAYS


def in_ranges(d, ranges):
    return any(a <= d <= b for a, b in ranges)


def is_weekday(d):
    return d.weekday() < 5


def is_school_day(d):
    if not is_weekday(d) or is_holiday(d):
        return False
    if not in_ranges(d, SCHOOL_TERMS):
        return False
    return not in_ranges(d, SCHOOL_BREAKS)


def is_school_holiday_weekday(d):
    return is_weekday(d) and not is_holiday(d) and not is_school_day(d)


def last_thursday_of_month(d):
    return d.weekday() == 3 and 22 <= d.day <= 31


def second_thursday_of_month(d):
    return d.weekday() == 3 and 8 <= d.day <= 14


def code_dates(code):
    out = []
    d = START
    while d <= END:
        ok = False
        if code in ('A-U', 'DIAS_UTEIS'):
            ok = is_weekday(d) and not is_holiday(d)
        elif code == 'DOMINGOS':
            ok = d.weekday() == 6
        elif code == 'E':
            ok = is_school_day(d)
        elif code == 'FE':
            ok = is_school_holiday_weekday(d)
        elif code == '52UE':
            ok = is_school_day(d) and (d.weekday() == 0 or last_thursday_of_month(d))
        elif code == 'MFE':
            ok = is_school_holiday_weekday(d) and second_thursday_of_month(d)
        elif code == '2345E':
            ok = is_school_day(d) and d.weekday() in {0, 1, 2, 3}
        elif code == '2346E':
            ok = is_school_day(d) and d.weekday() in {0, 1, 2, 4}
        elif code == '2356E':
            ok = is_school_day(d) and d.weekday() in {0, 1, 3, 4}
        elif code == '246E':
            ok = is_school_day(d) and d.weekday() in {0, 2, 4}
        elif code == '46E':
            ok = is_school_day(d) and d.weekday() in {2, 4}
        elif code == '4E':
            ok = is_school_day(d) and d.weekday() == 2
        elif code == '5E':
            ok = is_school_day(d) and d.weekday() == 3
        elif code == '5FE':
            ok = is_school_holiday_weekday(d) and d.weekday() == 3
        elif code == '35':
            ok = is_weekday(d) and d.weekday() in {1, 3} and not is_holiday(d)
        elif code == '5':
            ok = is_weekday(d) and d.weekday() == 3 and not is_holiday(d)
        elif code == '2356':
            ok = is_weekday(d) and d.weekday() in {0, 1, 3, 4} and not is_holiday(d)
        elif code == 'BF':
            ok = False
        else:
            raise ValueError(f'unknown code {code!r}')
        if ok:
            out.append(d)
        d += datetime.timedelta(days=1)
    return out


def write_csv(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def haversine(p1, p2):
    r = 6371000.0
    p1r, p2r = math.radians(p1[0]), math.radians(p2[0])
    dp = math.radians(p2[0] - p1[0])
    dl = math.radians(p2[1] - p1[1])
    a = math.sin(dp / 2) ** 2 + math.cos(p1r) * math.cos(p2r) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def main():
    parsed = json.load(open(os.path.join(RAW, 'transdev', 'parsed_schedules.json'), encoding='utf-8'))
    lines_meta = {x['code']: x for x in json.load(open(os.path.join(RAW, 'transdev', 'lines.json'), encoding='utf-8'))}
    nom_cache = json.load(open(os.path.join(RAW, 'nominatim_cache.json'), encoding='utf-8'))

    # Coordinate candidates by normalized name
    candidates = defaultdict(list)

    def add_cand(key, source, cid, name, lat, lon, desc=''):
        if not key:
            return
        candidates[key].append({'source': source, 'cid': str(cid), 'name': name,
                                'lat': float(lat), 'lon': float(lon), 'desc': desc})

    for fn, src in [('stepp_op37.json', 'STePP37'), ('stepp_transdev_interior.json', 'STePP1097')]:
        p = os.path.join(RAW, fn)
        if os.path.exists(p):
            for pid, s in json.load(open(p, encoding='utf-8'))['stops'].items():
                add_cand(norm_name(s['name']), src, pid, s['name'], s['lat'], s['lon'])
    for s in json.load(open(os.path.join(RAW, 'mobicab_stops.json'), encoding='utf-8')):
        add_cand(norm_name(s['name']), 'MCB', s['id'], s['name'],
                 s['position']['lat'], s['position']['lon'])
    for e in json.load(open(os.path.join(RAW, 'osm_bus_stops_bb.json'), encoding='utf-8'))['elements']:
        t = e.get('tags', {})
        if 'name' in t and 'lat' in e:
            add_cand(norm_name(t['name']), 'OSM', e['id'], t['name'], e['lat'], e['lon'])
    for e in json.load(open(os.path.join(RAW, 'osm_places_bb.json'), encoding='utf-8'))['elements']:
        t = e.get('tags', {})
        if 'name' in t:
            lat = e.get('lat') or e.get('center', {}).get('lat')
            lon = e.get('lon') or e.get('center', {}).get('lon')
            if lat and lon:
                add_cand(norm_name(t['name']), 'OSM', e['id'], t['name'], lat, lon)
    for key, res in nom_cache.items():
        for i, r in enumerate(res):
            add_cand(norm_name(key), 'NOM', f'{norm_name(key)}_{i}', key, r['lat'], r['lon'], r['display'])
            add_cand(norm_name(key, True), 'NOM', f'{norm_name(key)}_{i}', key, r['lat'], r['lon'], r['display'])

    # Manual aliases / coordinates resolved from OSM/Nominatim/STePP for stops whose
    # PDF spelling differs from the source or that need a specific locality.
    aliases = {
        'ALTO DE TORNEIROS': 'ALTO DOS TORNEIROS',
        'CATRAIA DO PINHAL BASTO': 'CATRAIA PINHAL BASTO',
        'GAVIÃO DE RODÃO': 'GAVIÃO DO RÓDÃO',
        'LAMEIRA DA ORDEM': 'LAMEIRA DE ORDEM',
        'MAIXIAIS': 'MAXIAIS',
        'VALE DA BEZERRA': 'VALE DE BEZERRA',
        'VALE POUSADAS': 'VALE DE POUSADAS',
        'ATALAIA': 'ATALAIAS',
    }
    manual = {
        'PICOTEIRA': (39.63971, -7.84705, 'OSM: Picoteira Fundeira (hamlet), via Overpass; nome no PDF pode ser Picoteira'),
        'SÃO MIGUEL D\'ACHA': (40.0157136, -7.3222605, 'Nominatim/OSM: São Miguel d\'Acha (village)'),
        'PENAMACOR (LARGO DO JARDIM)': (40.1689280, -7.1712605, 'Centro de Penamacor (OSM town); paragem específica não localizada'),
        'PENAMACOR (PRAÇA DO CONDE)': (40.1689280, -7.1712605, 'Centro de Penamacor (OSM town); paragem específica não localizada'),
        'PADRÃO DE SÃO PEDRO': (39.60081, -7.81814, 'OSM: Padrão (hamlet), Proença-a-Nova; confirmar correspondência'),
        'VALE DA SENHORA DA PÓVOA': (40.2745876, -7.2024305, 'Nominatim/OSM: Vila de Vale da Senhora da Póvoa (centro)'),
        # aproximações na linha 1007/1032 (localidades não localizadas no OSM; interpolação temporal entre paragens conhecidas)
        'ALTO DO PESSEGUEIRO': (39.9236272, -6.9275007, 'Coordenada aproximada por interpolação temporal/espacial na linha 1007; localidade não localizada no OSM'),
        'RECHOUSO': (39.904, -7.217, 'Coordenada aproximada por interpolação entre Senhora da Graça e Ponte do Aravil (linha 1007)'),
        'SALGUEIRINHO': (39.861, -7.178, 'Coordenada aproximada por interpolação entre Senhora da Graça e Ponte do Aravil (linha 1007)'),
        'SÃO DOMINGOS': (39.889, -7.017, 'Coordenada aproximada por interpolação temporal entre Zebreira/Toulões e Alto do Pessegueiro/Segura (linhas 1007/1032)'),
        'CABEÇO VERMELHO': (39.878, -6.988, 'Coordenada aproximada por interpolação temporal entre Zebreira/Toulões e Alto do Pessegueiro/Segura (linhas 1007/1032)'),
        'PEDRAS BRANCAS': (39.826, -7.838, 'Coordenada aproximada (paragem terminal da linha 1159, junto a Cunqueiros; sem localização no OSM)'),
        # linha 1021: interpolação temporal entre Vila Velha de Ródão (07:29) e Coxerro (07:39)
        'CELULOSE DO TEJO': (39.6654, -7.6532, 'Coordenada aproximada por interpolação temporal entre Vila Velha de Ródão e Coxerro (linha 1021)'),
        'SALGUEIRAL (X)': (39.6690, -7.6469, 'Coordenada aproximada por interpolação temporal entre Vila Velha de Ródão e Coxerro (linha 1021)'),
    }
    for i, (name, (lat, lon, desc)) in enumerate(manual.items()):
        add_cand(norm_name(name), 'MAN', f'MAN_{i}', name, lat, lon, desc)

    def candidates_for(name):
        k = norm_name(name)
        kb = norm_name(name, True)
        keys = {k, kb}
        base = re.sub(r'\s*\((Chegada|Partida)\)\s*$', '', name).strip()
        keys.add(norm_name(base))
        keys.add(norm_name(base, True))
        extra = set()
        for key in keys:
            if key in aliases:
                extra.add(norm_name(aliases[key]))
                extra.add(norm_name(aliases[key], True))
        keys |= extra
        cands_src = []
        for key in keys:
            cands_src.extend(candidates.get(key, []))
        out = []
        for c in cands_src:
            if all(haversine((c['lat'], c['lon']), (o['lat'], o['lon'])) > 25.0 for o in out):
                out.append(c)
        return out

    def choose_section_stops(rows):
        raw_cands = [candidates_for(r['name']) for r in rows]
        resolved = [i for i, cs in enumerate(raw_cands) if cs]
        if not resolved:
            raise SystemExit(f'No resolvable stop in section: {[r["name"] for r in rows][:5]}')
        # DP over resolved rows only (unresolved rows are interpolated afterwards)
        seq = [rows[i] for i in resolved]
        cands = [raw_cands[i] for i in resolved]
        coords = [[(c['lat'], c['lon']) for c in cs] for cs in cands]
        costs = [0.0] * len(cands[0])
        back = [[None] * len(cands[0])]
        for i in range(1, len(seq)):
            nc = []
            bk = []
            for j, cj in enumerate(coords[i]):
                best = None; bestk = 0
                for k, ck in enumerate(coords[i - 1]):
                    val = costs[k] + haversine(ck, cj)
                    if best is None or val < best:
                        best = val; bestk = k
                nc.append(best); bk.append(bestk)
            costs = nc; back.append(bk)
        pick = [0] * len(seq)
        pick[-1] = min(range(len(costs)), key=lambda j: costs[j])
        for i in range(len(seq) - 1, 0, -1):
            pick[i - 1] = back[i][pick[i]]
        chosen_by_row = {}
        for i, ci in enumerate(resolved):
            chosen_by_row[ci] = cands[i][pick[i]]
        # fill unresolved by linear interpolation between nearest resolved neighbours
        for i, cs in enumerate(raw_cands):
            if cs:
                continue
            prev_i = max((j for j in resolved if j < i), default=None)
            next_i = min((j for j in resolved if j > i), default=None)
            if prev_i is not None and next_i is not None:
                p = chosen_by_row[prev_i]
                q = chosen_by_row[next_i]
                frac = (i - prev_i) / (next_i - prev_i)
                lat = p['lat'] + (q['lat'] - p['lat']) * frac
                lon = p['lon'] + (q['lon'] - p['lon']) * frac
                desc = 'Coordenada aproximada por interpolação entre paragens vizinhas na rota'
            else:
                j = prev_i if prev_i is not None else next_i
                p = chosen_by_row[j]
                lat, lon = p['lat'], p['lon']
                desc = 'Coordenada aproximada copiada da paragem vizinha na rota'
            chosen_by_row[i] = {
                'source': 'INTERP', 'cid': f'{re.sub("[^A-Za-z0-9]+", "_", norm_name(rows[i]["name"]))}_{i}',
                'name': rows[i]['name'], 'lat': lat, 'lon': lon, 'desc': desc,
            }

        # Outlier check: a chosen candidate may be a different same-named place far
        # from the route (detour ratio between neighbours). Replace by interpolation.
        for _ in range(4):
            bad = set()
            for i in range(1, len(rows) - 1):
                p = chosen_by_row[i - 1]; c = chosen_by_row[i]; q = chosen_by_row[i + 1]
                d1 = haversine((p['lat'], p['lon']), (c['lat'], c['lon']))
                d2 = haversine((c['lat'], c['lon']), (q['lat'], q['lon']))
                d0 = haversine((p['lat'], p['lon']), (q['lat'], q['lon']))
                detour = (d1 + d2) / max(d0, 100.0)
                if detour > 2.8 and (d1 + d2) > 7000.0:
                    bad.add(i)
            if not bad:
                break
            good = [i for i in range(len(rows)) if i not in bad]
            if not good:
                break
            for i in sorted(bad):
                prev_i = max((j for j in good if j < i), default=None)
                next_i = min((j for j in good if j > i), default=None)
                if prev_i is not None and next_i is not None:
                    p = chosen_by_row[prev_i]; q = chosen_by_row[next_i]
                    frac = (i - prev_i) / (next_i - prev_i)
                    lat = p['lat'] + (q['lat'] - p['lat']) * frac
                    lon = p['lon'] + (q['lon'] - p['lon']) * frac
                    desc = 'Coordenada aproximada por interpolação na rota (coordenada de fonte externa rejeitada por incoerência de percurso)'
                else:
                    j = prev_i if prev_i is not None else next_i
                    p = chosen_by_row[j]
                    lat, lon = p['lat'], p['lon']
                    desc = 'Coordenada aproximada copiada da paragem vizinha (coordenada externa rejeitada por incoerência de percurso)'
                chosen_by_row[i] = {
                    'source': 'INTERP', 'cid': f'{re.sub("[^A-Za-z0-9]+", "_", norm_name(rows[i]["name"]))}_{i}',
                    'name': rows[i]['name'], 'lat': lat, 'lon': lon, 'desc': desc,
                }
        return [chosen_by_row[i] for i in range(len(rows))]

    stop_meta = {}
    occurrences = defaultdict(list)  # norm_name -> list of chosen dicts
    for doc in parsed['docs']:
        code = doc['code']
        if code in EXCLUDED_ROUTES:
            continue
        # fix documented typo in PDF 1109: CARVALHAL Volta col5 printed 19:43, should be 18:43
        if code == '1109':
            for s in doc['sections']:
                if s['page'] == 1 and s['block'] == 1:
                    for r in s['rows']:
                        if r['name'].strip().upper() == 'CARVALHAL':
                            for i, v in enumerate(r['cells']):
                                if v == '19:43':
                                    r['cells'][i] = '18:43'
        for s in doc['sections']:
            chosen = choose_section_stops(s['rows'])
            for r, c in zip(s['rows'], chosen):
                r['_chosen'] = c
                occurrences[norm_name(r['name'])].append(c)

    def make_desc(c):
        if c['source'] == 'NOM':
            return 'Coordenadas via Nominatim/OSM: ' + c['desc'][:180]
        if c['source'] == 'OSM':
            return 'Paragem/localidade OSM: ' + c['name']
        if c['source'] in ('STePP37', 'STePP1097'):
            return f'Coordenadas STePP 2024 ({c["source"]}): ' + c['name']
        if c['source'] == 'MCB':
            return 'Coordenadas da API Mobicab: ' + c['name']
        if c['source'] in ('MAN', 'INTERP'):
            return c['desc']
        return ''

    # Cluster occurrences by name; normally one physical stop per name. If a name
    # truly appears in two distant places (>2 km), keep separate stop_ids.
    name_to_sid = {}  # norm_name -> list of (lat, lon, sid)
    for key, occ in sorted(occurrences.items()):
        clusters = []
        for c in occ:
            for cl in clusters:
                if haversine((cl[0]['lat'], cl[0]['lon']), (c['lat'], c['lon'])) <= 2000.0:
                    cl.append(c)
                    break
            else:
                clusters.append([c])
        if len(clusters) > 1:
            # keep the largest cluster as canonical; small far clusters remain separate
            pass
        entries = []
        for ci, cl in enumerate(clusters):
            # medoid by coordinate (prefer trusted source on ties)
            best = min(cl, key=lambda c: sum(haversine((c['lat'], c['lon']), (o['lat'], o['lon'])) for o in cl))
            sid = f'TD_S_{key}'
            if len(clusters) > 1:
                sid += f'_{ci}'
            sid = re.sub(r'[^A-Za-z0-9_]', '_', sid)
            name = best['name'].strip()
            desc = make_desc(best)
            if len(cl) > 1 and best['source'] == 'INTERP' and any(o['source'] != 'INTERP' for o in cl):
                nb = [o for o in cl if o['source'] != 'INTERP']
                best = nb[0]
                desc = make_desc(best)
            if sid not in stop_meta:
                stop_meta[sid] = (name, best['lat'], best['lon'], desc)
            entries.append((best['lat'], best['lon'], sid))
        name_to_sid[key] = entries

    # assign stop_id to each row by nearest cluster entry of its name
    for doc in parsed['docs']:
        if doc['code'] in EXCLUDED_ROUTES:
            continue
        for s in doc['sections']:
            for r in s['rows']:
                c = r['_chosen']
                entries = name_to_sid[norm_name(r['name'])]
                if len(entries) == 1:
                    r['stop_id'] = entries[0][2]
                else:
                    best = min(entries, key=lambda e: haversine((e[0], e[1]), (c['lat'], c['lon'])))
                    r['stop_id'] = best[2]

    stop_rows = []
    for sid, (name, lat, lon, desc) in sorted(stop_meta.items()):
        stop_rows.append([sid, name, desc, f'{lat:.7f}', f'{lon:.7f}', '', '0', '', 'Europe/Lisbon', '0'])

    route_rows = []
    trip_rows = []
    stop_time_rows = []
    service_cache = {}
    used_services = set()
    warnings = []

    for doc in parsed['docs']:
        short = doc['code']
        if short in EXCLUDED_ROUTES:
            continue
        meta = lines_meta.get(short, {})
        long_name = meta.get('name') or short
        route_id = f'TD_{short}'
        route_rows.append([route_id, 'TD', short, long_name, '', '3', '', 'D72C1E', 'FFFFFF'])
        for sec_idx, sec in enumerate(doc['sections'], 0):
            direction = sec_idx if len(doc['sections']) > 1 else 0
            rows = sec['rows']
            codes = sec['codes']
            hdr_labels = sec.get('header_labels') or ['Dias úteis']
            hdr_x = sec.get('header_label_x') or []
            for ci, col_code in enumerate(codes):
                if col_code is None:
                    # infer default day type from nearest column header label
                    default = 'A-U'
                    if len(hdr_labels) == len(codes) and len(hdr_x) == len(codes):
                        ccenter = sec['cols'][ci]
                        near = min(hdr_x, key=lambda hx: abs(hx[1] - ccenter))
                        if 'Domingos' in near[0]:
                            default = 'DOMINGOS'
                    elif any('Domingos' in h for h in hdr_labels) and len(codes) == len(hdr_labels):
                        default = 'DOMINGOS'
                    col_code = default
                if col_code == 'BF':
                    continue
                stops = []
                for r in rows:
                    cell = r['cells'][ci]
                    if cell and re.match(r'^\d{1,2}:\d{2}$', cell):
                        stops.append((r['stop_id'], cell, r['name']))
                if not stops:
                    continue
                svc_id = 'TD_' + re.sub(r'[^A-Za-z0-9]+', '_', col_code)
                if svc_id not in service_cache:
                    dates = code_dates(col_code)
                    if not dates:
                        warnings.append(f'{short}: service {col_code} no dates')
                        continue
                    service_cache[svc_id] = dates
                used_services.add(svc_id)
                trip_id = f'TD_{short}_{direction}_{len(trip_rows)+1:05d}'
                trip_rows.append([route_id, svc_id, trip_id, stops[-1][2].strip(), str(direction), ''])
                day_off = 0
                prev = -1
                for seq, (sid, t, nm) in enumerate(stops, 1):
                    hh, mm = map(int, t.split(':'))
                    secs = (hh + day_off) * 3600 + mm * 60
                    if secs < prev:
                        alt = (hh + day_off + 24) * 3600 + mm * 60
                        if alt >= prev:
                            day_off += 24
                            secs = alt
                        else:
                            warnings.append(f'{short} {trip_id}: time back {nm} {t}')
                    prev = max(prev, secs)
                    ts = f'{secs // 3600:02d}:{(secs % 3600) // 60:02d}:{secs % 60:02d}'
                    stop_time_rows.append([trip_id, ts, ts, sid, str(seq), '', '0', '0', '', '1'])

    cal_rows = []
    cal_date_rows = []
    for svc_id in sorted(used_services):
        dates = service_cache[svc_id]
        dset = set(dates)
        dmin, dmax = dates[0], dates[-1]
        mask = [0] * 7
        for d in dates:
            mask[d.weekday()] = 1
        cal_rows.append([svc_id] + [str(x) for x in mask] + [dmin.strftime('%Y%m%d'), dmax.strftime('%Y%m%d')])
        d = dmin
        while d <= dmax:
            if mask[d.weekday()] and d not in dset:
                cal_date_rows.append([svc_id, d.strftime('%Y%m%d'), '2'])
            d += datetime.timedelta(days=1)
    cal_date_rows.sort(key=lambda r: (r[0], r[1]))

    os.makedirs(OUT, exist_ok=True)
    write_csv(os.path.join(OUT, 'agency.txt'),
              ['agency_id', 'agency_name', 'agency_url', 'agency_timezone', 'agency_lang'],
              [['TD', 'Transdev Interior — Beira Baixa (recolha pessoal não oficial)',
                'https://www.transdev.pt/horarios/beira-baixa', 'Europe/Lisbon', 'pt']])
    write_csv(os.path.join(OUT, 'stops.txt'),
              ['stop_id', 'stop_name', 'stop_desc', 'stop_lat', 'stop_lon', 'zone_id',
               'location_type', 'parent_station', 'stop_timezone', 'wheelchair_boarding'],
              stop_rows)
    write_csv(os.path.join(OUT, 'routes.txt'),
              ['route_id', 'agency_id', 'route_short_name', 'route_long_name', 'route_desc',
               'route_type', 'route_url', 'route_color', 'route_text_color'], route_rows)
    write_csv(os.path.join(OUT, 'trips.txt'),
              ['route_id', 'service_id', 'trip_id', 'trip_headsign', 'direction_id', 'block_id'],
              trip_rows)
    write_csv(os.path.join(OUT, 'stop_times.txt'),
              ['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence',
               'stop_headsign', 'pickup_type', 'drop_off_type', 'shape_dist_traveled', 'timepoint'],
              stop_time_rows)
    write_csv(os.path.join(OUT, 'calendar.txt'),
              ['service_id', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday',
               'start_date', 'end_date'], cal_rows)
    write_csv(os.path.join(OUT, 'calendar_dates.txt'),
              ['service_id', 'date', 'exception_type'], cal_date_rows)
    write_csv(os.path.join(OUT, 'feed_info.txt'),
              ['feed_publisher_name', 'feed_publisher_url', 'feed_lang', 'feed_start_date', 'feed_end_date',
               'feed_version', 'feed_contact_url'],
              [['Recolha pessoal não oficial — Transdev Interior Beira Baixa (brutemaps-data)',
                'https://github.com/bquelhas/brutemaps-data/tree/main/gtfs/transdev-beira-baixa',
                'pt', START.strftime('%Y%m%d'), END.strftime('%Y%m%d'), FEED_VERSION,
                'https://github.com/bquelhas/brutemaps-data/issues']])
    write_csv(os.path.join(OUT, 'attributions.txt'),
              ['organization_name', 'is_producer', 'is_operator', 'is_authority', 'attribution_url', 'attribution_email', 'attribution_phone'],
              [['Transdev Interior, SA — horários Beira Baixa (transdev.pt/horarios/beira-baixa)',
                '1', '1', '0', 'https://www.transdev.pt/horarios/beira-baixa', '', '']])

    with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(OUT)):
            if fn.endswith('.txt'):
                info = zipfile.ZipInfo(fn, date_time=(2026, 12, 30, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, open(os.path.join(OUT, fn), 'rb').read())

    print('routes', len(route_rows), 'stops', len(stop_rows), 'trips', len(trip_rows),
          'stop_times', len(stop_time_rows), 'services', len(cal_rows),
          'calendar_dates', len(cal_date_rows), 'warnings', len(warnings))
    for w in warnings[:50]:
        print('WARN', w)


if __name__ == '__main__':
    main()
