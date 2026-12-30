#!/usr/bin/env python3
"""Geocode Ribatejana stop labels via Nominatim (OSM), cached."""
import json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import ribatejana_pdf as P

CACHE = os.path.join(ROOT, 'raw', 'geocode_cache.json')
UA = 'brutemaps-data personal non-official GTFS research (https://github.com/bquelhas/brutemaps-data)'

# Explicit aliases for abbreviated / street-level labels. Value is the query sent to Nominatim.
ALIASES = {
    'S. Magos': 'Salvaterra de Magos, Santarém, Portugal',
    'F. Salvaterra': 'Foros de Salvaterra, Salvaterra de Magos, Portugal',
    'F. Salvaterra (Farmácia)': 'Foros de Salvaterra, Salvaterra de Magos, Portugal',
    'F. Salvaterra (R. Agricultor)': 'Foros de Salvaterra, Salvaterra de Magos, Portugal',
    'F. Salvaterra (R.S.M. Paredes)': 'Foros de Salvaterra, Salvaterra de Magos, Portugal',
    'F. Salvaterra (R.V. Queimado)': 'Foros de Salvaterra, Salvaterra de Magos, Portugal',
    'S. Correia': 'Samora Correia, Benavente, Portugal',
    'V. F. Xira': 'Vila Franca de Xira, Lisboa, Portugal',
    'V.F. Xira': 'Vila Franca de Xira, Lisboa, Portugal',
    'Vila F. Xira': 'Vila Franca de Xira, Lisboa, Portugal',
    'Mar. (Esc.)': 'Marinhais, Salvaterra de Magos, Portugal',
    'Marinhais (escola)': 'Marinhais, Salvaterra de Magos, Portugal',
    'Marinhais (Escola)': 'Marinhais, Salvaterra de Magos, Portugal',
    'Marinhais (Centro)': 'Marinhais, Salvaterra de Magos, Portugal',
    'Marinhais (Est. Militar)': 'Marinhais, Salvaterra de Magos, Portugal',
    'Marinhais (Qta. Cantoneira)': 'Quinta da Cantoneira, Marinhais, Salvaterra de Magos, Portugal',
    'Marinhais (R. Cartaxeiro)': 'Marinhais, Salvaterra de Magos, Portugal',
    'Marinhais (R. Cerâmica)': 'Marinhais, Salvaterra de Magos, Portugal',
    'Marinhais (R. Furo)': 'Marinhais, Salvaterra de Magos, Portugal',
    'Glória': 'Glória do Ribatejo, Salvaterra de Magos, Portugal',
    'Glória Ribatejo': 'Glória do Ribatejo, Salvaterra de Magos, Portugal',
    'Lisboa': 'Lisboa, Portugal',
    'Lisboa (C. Grande)': 'Campo Grande, Lisboa, Portugal',
    'Santarém (Hospital)': 'Hospital Distrital de Santarém, Santarém, Portugal',
    'Santarém (Terminal)': 'Terminal Rodoviário de Santarém, Portugal',
    'Porto Alto (C. Saúde)': 'Porto Alto, Benavente, Portugal',
    'Porto Alto (EB 2.3)': 'Porto Alto, Benavente, Portugal',
    'Porto Alto (Lidl)': 'Porto Alto, Benavente, Portugal',
    'Samora Correia (Urb. Brejo)': 'Samora Correia, Benavente, Portugal',
    'Cancelas (Intexta)': 'Cancelas, Salvaterra de Magos, Portugal',
    'Café Carocho': 'Cancelas, Salvaterra de Magos, Portugal',
    'Fajarda (Escola)': 'Fajarda, Coruche, Portugal',
    'Fajarda (Monte Alcobias)': 'Fajarda, Coruche, Portugal',
    'Fajarda (Montes Emídios)': 'Fajarda, Coruche, Portugal',
    'Fajarda (Norte)': 'Fajarda, Coruche, Portugal',
    'Canto da Branca (Igreja)': 'Canto da Branca, Coruche, Portugal',
    'Foros do Almada (X)': 'Foros do Almada, Benavente, Portugal',
    'Foros do Biscaínho': 'Biscainho, Benavente, Portugal',
    'Biscaínho (X)': 'Biscainho, Benavente, Portugal',
    'Coutada Velha (X)': 'Coutada Velha, Benavente, Portugal',
    'Santo Estevão (X)': 'Santo Estêvão, Benavente, Portugal',
    'V. N. Sto. Estêvão': 'Santo Estêvão, Benavente, Portugal',
    'Santo Estevão': 'Santo Estêvão, Benavente, Portugal',
    'S. Torcato (X)': 'São Torcato, Coruche, Portugal',
    'S. Torcato (Cruz.)': 'São Torcato, Coruche, Portugal',
    'Q. Grande (Fáb. Tomate)': 'Quinta Grande, Coruche, Portugal',
    'Quinta Grande': 'Quinta Grande, Coruche, Portugal',
    'Coruche (ECC)': 'Coruche, Portugal',
    'Coruche (Escolas)': 'Coruche, Portugal',
    'Coruche (Esc. Secundária)': 'Escola Secundária de Coruche, Portugal',
    'Coruche (Praça Liberdade)': 'Praça da Liberdade, Coruche, Portugal',
    'Coruche (Rua Salvaterra)': 'Coruche, Portugal',
    'Monte do Borral': 'Monte do Borralho, Benavente, Portugal',
    'Monte do Borralho': 'Monte do Borralho, Benavente, Portugal',
    'Foros Arriça (C. Cultural)': 'Foros de Arrão, Ponte de Sor, Portalegre, Portugal',
    'Muge (estª.)': 'Muge, Salvaterra de Magos, Portugal',
    'Várzea Fresca': 'Várzea Fresca, Salvaterra de Magos, Portugal',
    'Malhadinhas': 'Malhadinhas, Salvaterra de Magos, Portugal',
    'Aldeia do Peixe': 'Aldeia do Peixe, Salvaterra de Magos, Portugal',
    'Intermarché': 'Coruche, Portugal',
    'Casal dos Ossos': 'Casal dos Ossos, Coruche, Portugal',
    'Foros de Vale Mansos': 'Foros de Vale de Mansos, Coruche, Portugal',
    'Foros Valverde': 'Foros de Valverde, Coruche, Portugal',
    'Retiro Erra': 'Retiro da Erra, Coruche, Portugal',
    'Erra': 'Erra, Coruche, Portugal',
    'Santo Antonino': 'Santo Antonino, Coruche, Portugal',
    'Azerveira': 'Azerveira, Coruche, Portugal',
    'Zebrinho': 'Zebrinho, Coruche, Portugal',
    'Ovelhas': 'Ovelhas, Coruche, Portugal',
    'Feixe': 'Feixe, Coruche, Portugal',
    'Lamarosa': 'Lamarosa, Coruche, Portugal',
    'Ameixial': 'Ameixial, Coruche, Portugal',
    'Delgada': 'Delgada, Coruche, Portugal',
    'Salgueira': 'Salgueira, Coruche, Portugal',
    'Pinhãocel': 'Pinhão, Sabrosa, Vila Real, Portugal',
    'Benfica': 'Benfica do Ribatejo, Almeirim, Portugal',
    'Raposa': 'Raposa, Almeirim, Portugal',
    'Raposeira': 'Raposeira, Coruche, Portugal',
    'Courelas': 'Courelas, Coruche, Portugal',
    'Monte da Barca': 'Monte da Barca, Coruche, Portugal',
    'Barrosa': 'Barrosa, Benavente, Portugal',
    'Monte do Gato': 'Monte do Gato, Benavente, Portugal',
    'Cerro do Almada': 'Cerro do Almada, Benavente, Portugal',
    'Foros da Charneca': 'Foros da Charneca, Benavente, Portugal',
    'Agolada': 'Agolada, Almeirim, Santarém, Portugal',
    'Raposa': 'Raposa, Almeirim, Portugal',
    'Arados': 'Arados, Samora Correia, Benavente, Portugal',
    'Murteira': 'Murteira, Benavente, Portugal',
    'Cocharro': 'Cocharro, Glória do Ribatejo, Salvaterra de Magos, Portugal',
    'Granho': 'Granho, Salvaterra de Magos, Portugal',
    'Raret': 'Raret, Glória do Ribatejo, Salvaterra de Magos, Portugal',
    'Muge': 'Muge, Salvaterra de Magos, Portugal',
    'Cancelas': 'Cancelas, Salvaterra de Magos, Portugal',
    'Brejoeira': 'Brejoeira, Coruche, Portugal',
    'Carapuções': 'Carapuções, Coruche, Portugal',
    'Foros do Rebocho': 'Foros do Rebocho, Coruche, Portugal',
    'Santana do Mato': 'Santana do Mato, Coruche, Portugal',
    'Santana Mato': 'Santana do Mato, Coruche, Portugal',
    'Monte da Areia': 'Monte da Areia, Coruche, Portugal',
    'Cabeção': 'Cabeção, Mora, Évora, Portugal',
    'Couço': 'Couço, Coruche, Portugal',
    'Santa Justa': 'Santa Justa, Coruche, Portugal',
    'Foros Lagoiços': 'Foros de Lagoiços, Coruche, Portugal',
    'Volta do Vale': 'Volta do Vale, Coruche, Portugal',
    'Águas Bélinhas': 'Águas Belinhas, Coruche, Portugal',
    'Monte da Venda': 'Monte da Venda, Coruche, Portugal',
    'Azervadinha': 'Azervadinha, Coruche, Portugal',
    'Cortiçadas de Lavre': 'Cortiçadas de Lavre, Montemor-o-Novo, Évora, Portugal',
    'Canha': 'Canha, Montijo, Setúbal, Portugal',
    'Figueira do Lavre': 'Figueira do Lavre, Coruche, Portugal',
    'Canto da Branca': 'Canto da Branca, Coruche, Portugal',
    'Foros da Branca': 'Foros da Branca, Coruche, Portugal',
    'Malhada Alta': 'Malhada Alta, Coruche, Portugal',
    'Fajarda': 'Fajarda, Coruche, Portugal',
    'Mora': 'Mora, Évora, Portugal',
    'Coruche': 'Coruche, Santarém, Portugal',
    'Benavente': 'Benavente, Santarém, Portugal',
    'Salvaterra de Magos': 'Salvaterra de Magos, Santarém, Portugal',
    'Marinhais': 'Marinhais, Salvaterra de Magos, Portugal',
    'Samora Correia': 'Samora Correia, Benavente, Portugal',
    'Porto Alto': 'Porto Alto, Benavente, Portugal',
    'Almeirim': 'Almeirim, Santarém, Portugal',
    'Santarém': 'Santarém, Portugal',
    'Vila Franca de Xira': 'Vila Franca de Xira, Lisboa, Portugal',
    'Couço': 'Couço, Coruche, Portugal',
    'Valverde': 'Valverde, Coruche, Portugal',
    'Aldeia do Peixe': 'Aldeia do Peixe, Salvaterra de Magos, Portugal',
}

VIEWBOX = '-9.55,39.75,-7.55,38.25'  # lon_min,lat_max,lon_max,lat_min (Ribatejo + Lisboa)

def clean(s):
    s = re.sub(r'\s*\([^)]*\)', '', s).strip()
    return s

def query_for(label):
    if label in ALIASES:
        return ALIASES[label]
    c = clean(label)
    # common expansions
    return c + ', Portugal'

def geocode(label):
    q = query_for(label)
    params = {
        'format': 'json', 'limit': 3, 'countrycodes': 'pt',
        'viewbox': VIEWBOX, 'bounded': 1, 'q': q,
        'email': 'brutemaps-data@example.invalid' if False else '',
    }
    params = {k: v for k, v in params.items() if v}
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'pt-PT,pt;q=0.9'})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    if not data:
        return None
    x = data[0]
    return {'lat': float(x['lat']), 'lon': float(x['lon']),
            'display_name': x.get('display_name'),
            'source': 'Nominatim/OSM', 'query': q}

def main():
    cache = {}
    if os.path.exists(CACHE):
        cache = json.load(open(CACHE, encoding='utf-8'))
    pdf_dir = os.path.join(ROOT, 'raw', 'pdf')
    trips, stops, warns = P.parse_all(pdf_dir)
    labels = sorted(stops)
    for i, lab in enumerate(labels):
        if lab in cache and cache[lab]:
            continue
        try:
            res = geocode(lab)
        except Exception as e:
            print('ERR', lab, e, flush=True)
            res = None
        cache[lab] = res
        print(f'{i+1}/{len(labels)} {lab} -> {res and (res["lat"],res["lon"])}', flush=True)
        json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        time.sleep(1.1)
    missing = [x for x in labels if not cache.get(x)]
    print('DONE missing', len(missing), missing)

if __name__ == '__main__':
    main()
