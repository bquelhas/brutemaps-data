#!/usr/bin/env python3
"""Geocode canonical stop names using cached OSM bus stops + Nominatim (1 req/s)."""
import json, re, time, unicodedata, difflib, urllib.parse, urllib.request, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
CACHE = BASE / 'cache'
NOM_CACHE_PATH = CACHE / 'nominatim.json'
UA = 'AveiroBusPersonalGTFS/1.0 (personal research; not affiliated with AveiroBus; OSM geocoding)'
VIEWBOX = '-8.90,40.48,-8.42,40.82'

# Manual aliases: canonical name -> OSM bus_stop exact name (when fuzzy differs)
OSM_ALIASES = {
    'Sarrazola - Largo S. Bartolomeu': 'Largo São Bartolomeu',
    'Travessa Eucalipto': 'Eucalipto',
    'Escola EB23 de Aradas': 'EB 23 Aradas',
    'Loja do Cidadão A': 'Forca - Loja do Cidadão',
    'Loja do Cidadão B': 'Forca - Loja do Cidadão',
    'Hospital / Universidade A': 'Hospital / Universidade',
    'Hospital / Universidade B': 'Hospital / Universidade B',
    'Eixo - Praça J. Magalhães Lima A': 'Praça J. Magalhães Lima A',
    'Eixo - Praça J. Magalhães Lima B': 'Praça J. Magalhães Lima B',
    'Av. Dr. Lourenço Peixinho - CTT A': 'Av. Dr. Lourenço Peixinho - CTT A',
    'Av. Dr. Lourenço Peixinho - CTT B': 'Av. Dr. Lourenço Peixinho - CTT B',
    'Av. Dr. Lourenço Peixinho - Oita A': 'Av. Dr. Lourenço Peixinho - Oita',
    'Av. Dr. Lourenço Peixinho - Oita B': 'Av. Dr. Lourenço Peixinho - Oita',
    'Av. Dr. Lourenço Peixinho - Capitania A': 'Av. Dr. L. Peixinho - Capitania A',
    'Av. Dr. Lourenço Peixinho - Capitania B': 'Av. Dr. L. Peixinho - Capitania B',
    'Av. Dr. Mário Sacramento - Centro Saúde A': 'Rua Doutor Mário Sacramento - Centro de Saúde A',
    'Av. Dr. Mário Sacramento - Centro Saúde B': 'Rua Doutor Mário Sacramento - Centro de Saúde B',
    'R. Dr. Mário Sacramento A': 'R. Dr. Mário Sacramento',
    'R. Dr. Mário Sacramento B': 'R. Dr. Mário Sacramento',
    'Junta de Freguesia de São Bernardo A': 'Junta Freguesia de São Bernardo',
    'Junta de Freguesia de São Bernardo B': 'Junta Freguesia de São Bernardo',
    'Rotunda São Bernardo A': 'Rotunda São Bernardo',
    'Rotunda São Bernardo B': 'Rotunda São Bernardo',
    'EB23 Castro Matoso A': 'EB23 Castro Matoso',
    'EB23 Castro Matoso B': 'EB23 Castro Matoso',
    'Escolas de Póvoa do Paço A': 'Escolas de Póvoa do Paço',
    'Escolas de Póvoa do Paço B': 'Escolas de Póvoa do Paço',
    'Escola de Mataduços A': 'Escola de Mataduços',
    'Escola de Mataduços B': 'Escola de Mataduços',
    'Olho de Água A': 'Olho de Água',
    'Olho de Água B': 'Olho de Água',
    'Lavadouros de Sarrazola B': 'Lavadouros de Sarrazola',
    'Capela de Aradas A': 'Capela de Aradas',
    'Capela de Aradas B': 'Capela de Aradas',
    'Largo Manuel Mateus Ventura A': 'Largo Manuel Mateus Ventura',
    'Igreja de Taboeira A': 'Igreja de Taboeira',
    'Igreja de Taboeira B': 'Igreja de Taboeira',
    'Taboeira A': 'Taboeira',
    'Taboeira B': 'Taboeira',
    'Zona Industrial 4 A': 'Zona Industrial 4',
    'Zona Industrial 4 B': 'Zona Industrial 4',
    'R. da Liberdade / R. da Paz B': 'R. da Liberdade / R. da Paz',
    'Carregal - Areosa A': 'Carregal - Areosa',
    'Carregal - Areosa B': 'Carregal - Areosa',
    'Requeixo A': 'Requeixo',
    'Requeixo B': 'Requeixo',
    'Escola de Eirol A': 'Escola de Eirol',
    'Escola de Eirol B': 'Escola de Eirol',
    'R. Solposto A': 'R. Solposto',
    'R. Solposto B': 'R. Solposto',
    'R. do Viso 1 A': 'R. do Viso 1',
    'R. do Viso 1 B': 'R. do Viso 1',
    'Escolas Velhas Oliveirinha A': 'Escolas Velhas Oliveirinha',
    'Escolas Velhas Oliveirinha B': 'Escolas Velhas Oliveirinha',
    'Granja - Bica': 'Granja - Bica',
    'Escolas Solposto A': 'Escolas Solposto',
    'Escolas Solposto B': 'Escolas Solposto',
    'Av. 25 de Abril - Escola José Estêvão A': 'Av. 25 de Abril - Escola José Estevão',
    'Av. 25 de Abril - Escola José Estêvão B': 'Av. 25 de Abril - Escola José Estevão',
    'Av. 25 de Abril - Escola Mário Sacramento A': 'Av. 25 de Abril - Escola Mário Sacramento',
    'Av. 25 de Abril - Escola Mário Sacramento B': 'Av. 25 de Abril - Escola Mário Sacramento',
    'Glicínias A': 'Glicínias',
    'Glicínias B': 'Glicínias',
    'Qt do Torto Nascente A': 'Quinta do Torto Nascente',
    'Qt do Torto Nascente B': 'Quinta do Torto Nascente',
    'Caçadores 10 - Misericórdia': 'R. Caçadores 10 - Misericórdia',
    'Mamodeiro Centro': None,
    'R. de Ovar - Urbanização Santiago': None,
    'R. do Padrão A': None,
    'R. do Padrão B': None,
    'R. Direita do Carregal A': None,
    'R. Direita do Carregal B': None,
    'Av. Adelino Amaro da Costa A': None,
    'Av. Adelino Amaro da Costa B': None,
    'São Bento - Póvoa do Valado A': None,
    'São Bento - Póvoa do Valado B': None,
    'Cruz Alta A': None,
    'Cruz Alta B': None,
    'R. de José Rosas': None,
    'Sra. das Febres A': None,
    'Sra. das Febres B': None,
    'Arco do Comércio': None,
    'R. Calouste Gulbenkian A': None,
    'R. Calouste Gulbenkian B': None,
    'Parque da Cidade A': None,
    'Parque da Cidade B': None,
    'Centro de Saúde A': None,
    'Centro de Saúde B': None,
    'Escola nº1 - A': None,
    'Escola nº1 - B': None,
    'Cais da Fonte Nova A': None,
    'Cais da Fonte Nova B': None,
    'Forca - Hospital A': None,
    'Forca - Hospital B': None,
    'R. Neves Amado A': None,
    'R. Neves Amado B': None,
    'Ciência Viva': None,
    'Segurança Social': None,
    'São Jacinto': None,
    'Forte da Barra (Ferry)': None,
    'R. 25 de Abril A': None,  # extras if any
}


MANUAL_COORDS = {
    'R. Direita do Carregal A': (40.5782, -8.5551, 'Rua Direita, Carregal (Nominatim, via)'),
    'R. Direita do Carregal B': (40.5782, -8.5551, 'Rua Direita, Carregal (Nominatim, via)'),
    'Mamodeiro Centro': (40.57681, -8.56876, 'Mamodeiro (Nominatim, localidade)'),
    'Sra. das Febres A': (40.64646, -8.65148, 'Largo Nossa Senhora das Febres (Nominatim)'),
    'Sra. das Febres B': (40.64646, -8.65148, 'Largo Nossa Senhora das Febres (Nominatim)'),
    'Escola nº1 - A': (40.63799, -8.65275, 'Escola Básica do 1º Ciclo da Glória (OSM, aprox.)'),
    'Escola nº1 - B': (40.63799, -8.65275, 'Escola Básica do 1º Ciclo da Glória (OSM, aprox.)'),
    'Parque da Cidade A': (40.63598, -8.65286, 'Parque da Cidade / Buga Estação 09 (Nominatim)'),
    'Parque da Cidade B': (40.63598, -8.65286, 'Parque da Cidade / Buga Estação 09 (Nominatim)'),
    'Centro de Saúde A': (40.63180, -8.64740, 'Centro de Saúde de Aveiro (Nominatim)'),
    'Centro de Saúde B': (40.63180, -8.64740, 'Centro de Saúde de Aveiro (Nominatim)'),
    'São Bento - Póvoa do Valado A': (40.57576, -8.59328, 'Póvoa do Valado (Nominatim, localidade; aprox.)'),
    'São Bento - Póvoa do Valado B': (40.57576, -8.59328, 'Póvoa do Valado (Nominatim, localidade; aprox.)'),
    'EB1 de Eixo': (40.62739, -8.56775, 'Escola Básica de Eixo (Nominatim)'),
    'Igreja Póvoa do Valado': (40.58131, -8.58742, 'Rua da Igreja, Póvoa do Valado (Nominatim)'),
    'R. de Ovar - Urbanização Santiago': (40.62720, -8.64820, 'R. de Ovar (OSM bus stop)'),
    'Forca - Hospital A': (40.63830, -8.63770, 'Forca (Nominatim, aprox.)'),
    'Forca - Hospital B': (40.63830, -8.63770, 'Forca (Nominatim, aprox.)'),
}

def norm(s):
    s = unicodedata.normalize('NFD', s.lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    s = s.replace('dr.', 'dr').replace('r.', 'r').replace('av.', 'av')
    s = re.sub(r'[^a-z0-9]+', ' ', s).strip()
    return re.sub(r'\s+', ' ', s)

def load_osm():
    els = json.loads((CACHE / 'osm_bus_stops.json').read_text())['elements']
    out = []
    for e in els:
        name = e.get('tags', {}).get('name')
        if not name:
            continue
        out.append({'id': e['id'], 'lat': float(e['lat']), 'lon': float(e['lon']),
                    'name': name, 'norm': norm(name)})
    return out

def split_ab(name):
    m = re.match(r'^(.*) ([AB])$', name)
    if m:
        return m.group(1), m.group(2)
    return name, None

def osm_match(name, osm):
    if name in OSM_ALIASES and OSM_ALIASES[name]:
        target = OSM_ALIASES[name]
        # exact first, else normalize
        hits = [o for o in osm if o['name'] == target]
        if hits:
            return hits[0], 'osm_alias'
        tn = norm(target)
        hits = [o for o in osm if o['norm'] == tn]
        if hits:
            return hits[0], 'osm_alias'
    base, suf = split_ab(name)
    nb = norm(base)
    exact = [o for o in osm if o['norm'] == nb]
    if suf:
        same_suf = [o for o in exact if o['name'].upper().endswith(' ' + suf)]
        if same_suf:
            return same_suf[0], 'osm_exact'
        if exact:
            # no A/B distinction in OSM: pick first; caller may average later
            return exact[0], 'osm_exact_nosuf'
    elif exact:
        return exact[0], 'osm_exact'
    # fuzzy
    best = None
    for o in osm:
        r = difflib.SequenceMatcher(None, nb, o['norm']).ratio()
        if r > 0.82 and (best is None or r > best[0]):
            # suffix consistency bonus
            if suf and o['name'].upper().endswith(' ' + suf):
                r += 0.03
            best = (r, o)
    if best:
        return best[1], f'osm_fuzzy:{best[0]:.2f}'
    return None, None

def nominatim(query):
    cache = json.loads(NOM_CACHE_PATH.read_text()) if NOM_CACHE_PATH.exists() else {}
    if query in cache:
        return cache[query]
    params = {
        'q': query, 'format': 'jsonv2', 'limit': 5, 'countrycodes': 'pt',
        'accept-language': 'pt', 'viewbox': VIEWBOX, 'bounded': 1,
        'addressdetails': 1,
    }
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
    except Exception as e:
        print('nominatim error', query, e)
        data = []
    cache[query] = data
    NOM_CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
    time.sleep(1.1)
    return data

def nom_geocode(name):
    base, suf = split_ab(name)
    # candidate queries
    queries = [f'{base}, Aveiro, Portugal', f'{base}, Portugal']
    if ' - ' in base:
        left, right = base.split(' - ', 1)
        queries.insert(1, f'{left}, Aveiro, Portugal')
    if name == 'São Jacinto':
        queries = ['Cais de São Jacinto, Aveiro, Portugal', 'São Jacinto, Aveiro, Portugal']
    if name == 'Forte da Barra (Ferry)':
        queries = ['Forte da Barra, Ílhavo, Portugal', 'Cais Forte da Barra, Ílhavo, Portugal']
    for q in queries:
        res = nominatim(q)
        if not res:
            continue
        # prefer bus stop
        res_sorted = sorted(res, key=lambda x: (0 if x.get('type') == 'bus_stop' else 1,
                                               0 if x.get('category') == 'highway' else 1))
        r = res_sorted[0]
        # only accept if within region
        lat, lon = float(r['lat']), float(r['lon'])
        if 40.45 < lat < 40.85 and -8.95 < lon < -8.35:
            return {'lat': lat, 'lon': lon, 'source': 'nominatim',
                    'query': q, 'display_name': r.get('display_name', ''),
                    'category': r.get('category'), 'type': r.get('type')}
    return None

def main():
    canon = json.loads((BASE / 'out' / 'canon_names.json').read_text())['stops']
    osm = load_osm()
    out = {}
    missing = []
    for name in canon:
        if name in out:
            continue
        if name in MANUAL_COORDS:
            lat, lon, note = MANUAL_COORDS[name]
            out[name] = {'lat': lat, 'lon': lon, 'source': 'manual_nominatim_osm',
                         'note': note}
            continue
        o, how = osm_match(name, osm)
        if o is not None:
            out[name] = {'lat': o['lat'], 'lon': o['lon'], 'source': how,
                         'osm_id': o['id'], 'osm_name': o['name']}
        else:
            g = nom_geocode(name)
            if g:
                out[name] = g
            else:
                missing.append(name)
                print('MISSING', name)
    # average coordinates for names that map to same OSM node? keep separate
    (BASE / 'out' / 'stop_coords.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print('geocoded', len(out), 'of', len(canon), 'missing', len(missing))
    from collections import Counter
    print(Counter(v['source'].split(':')[0] for v in out.values()))

if __name__ == '__main__':
    main()
