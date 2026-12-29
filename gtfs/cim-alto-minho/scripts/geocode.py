#!/usr/bin/env python3
"""Geocode CIM Alto Minho bus stops with Nominatim (OSM), cached and rate-limited."""
import json, os, sys, time, urllib.parse
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import schedules

CACHE = os.path.join(ROOT, "raw", "geocode_cache.json")
OUT = os.path.join(ROOT, "data", "stops_coords.json")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

# stop -> explicit Nominatim query (PT).  Hints based on the line/municipality.
QUERIES = {
    "Afife": "Afife, Caminha, Portugal",
    "Agrup. Esc. Muralhas do Minho": "Escola Secundária de Monção, Monção, Portugal",
    "Albergaria": "Albergaria, Monção, Portugal",
    "Alvaredo": "Alvaredo, Melgaço, Portugal",
    "Arcos de Valdevez": "Arcos de Valdevez, Viana do Castelo, Portugal",
    "Arcozelo": "Arcozelo, Ponte de Lima, Portugal",
    "Argela": "Argela, Caminha, Portugal",
    "Arão": "Arão, Valença, Portugal",
    "Azevedo": "Azevedo, Caminha, Portugal",
    "Balugães": "Balugães, Barcelos, Portugal",
    "Barbeita": "Barbeita, Monção, Portugal",
    "Barroselas": "Barroselas, Viana do Castelo, Portugal",
    "Bela": "Bela, Monção, Portugal",
    "Braga": "Braga, Portugal",
    "Bravães": "Bravães, Ponte da Barca, Portugal",
    "Bárrio": "Bárrio, Ponte de Lima, Portugal",
    "C.C.T. Monção": "Terminal Rodoviário de Monção, Monção, Portugal",
    "CCT Melgaço": "Terminal Rodoviário de Melgaço, Melgaço, Portugal",
    "Caminha": "Caminha, Viana do Castelo, Portugal",
    "Campos": "Campos, Vila Nova de Cerveira, Portugal",
    "Cardielos": "Cardielos, Viana do Castelo, Portugal",
    "Carvoeiro": "Carvoeiro, Viana do Castelo, Portugal",
    "Centro Saúde Monção": "Centro de Saúde de Monção, Monção, Portugal",
    "Correlhã": "Correlhã, Ponte de Lima, Portugal",
    "Corvos": "Corvos, Vila Verde, Portugal",
    "Coura Seixas": "Seixas, Caminha, Portugal",
    "Covas": "Covas, Vila Nova de Cerveira, Portugal",
    "Cruzeiro": "Vilar de Mouros, Caminha, Portugal",
    "Darque": "Darque, Viana do Castelo, Portugal",
    "Dedo": "Dedo, Viana do Castelo, Portugal",
    "EBS Vale do Âncora": "Escola Básica e Secundária do Vale do Âncora, Vila Praia de Âncora, Portugal",
    "Ferreira": "Ferreira, Paredes de Coura, Portugal",
    "Fontoura - S. Miguel": "Fontoura, Valença, Portugal",
    "Freixo": "Freixo, Vila Verde, Portugal",
    "Friestas": "Friestas, Valença, Portugal",
    "Gandra": "Gandra, Valença, Portugal",
    "Ganfei": "Ganfei, Valença, Portugal",
    "Gondarém": "Gondarém, Vila Nova de Cerveira, Portugal",
    "Lanhelas": "Lanhelas, Caminha, Portugal",
    "Lanheses": "Lanheses, Viana do Castelo, Portugal",
    "Linhares": "Linhares, Paredes de Coura, Portugal",
    "Loivo": "Loivo, Vila Nova de Cerveira, Portugal",
    "Melgaço": "Melgaço, Viana do Castelo, Portugal",
    "Moledo": "Moledo, Caminha, Portugal",
    "Monção": "Monção, Viana do Castelo, Portugal",
    "Paredes de Coura": "Paredes de Coura, Viana do Castelo, Portugal",
    "Penso": "Penso, Melgaço, Portugal",
    "Pereiro": "Pereiro, Paredes de Coura, Portugal",
    "Peso": "Peso, Monção, Portugal",
    "Ponte da Barca": "Ponte da Barca, Viana do Castelo, Portugal",
    "Ponte de Lima": "Ponte de Lima, Viana do Castelo, Portugal",
    "Prado": "Prado, Vila Verde, Portugal",
    "Reboreda": "Reboreda, Vila Nova de Cerveira, Portugal",
    "Refóios": "Refóios do Lima, Ponte de Lima, Portugal",
    "Riba de Âncora": "Riba de Âncora, Caminha, Portugal",
    "S. Bento": "São Bento, Paredes de Coura, Portugal",
    "S. Bento da Lagoa": "São Bento da Lagoa, Paredes de Coura, Portugal",
    "S. Bento da Porta Aberta": "São Bento da Porta Aberta, Paredes de Coura, Portugal",
    "S. M Geraz do Lima": "Geraz do Lima, Ponte de Lima, Portugal",
    "S. Martinho": "São Martinho, Ponte da Barca, Portugal",
    "S. Paio": "São Paio, Arcos de Valdevez, Portugal",
    "S. Pedro Torre - Cruzamento": "São Pedro da Torre, Valença, Portugal",
    "S. Pedro da Torre": "São Pedro da Torre, Valença, Portugal",
    "Seixas": "Seixas, Caminha, Portugal",
    "Sopo - Cima": "Sopo, Vila Nova de Cerveira, Portugal",
    "Sr.ª da Lapa": "Vilar de Mouros, Caminha, Portugal",
    "Terminal Esc. Sec. Monção": "Escola Secundária de Monção, Monção, Portugal",
    "Távora": "Távora, Arcos de Valdevez, Portugal",
    "Valadares": "Valadares, Monção, Portugal",
    "Valença": "Valença, Viana do Castelo, Portugal",
    "Valença C.C.T.": "Valença, Viana do Castelo, Portugal",
    "Valença CP": "Estação de Caminhos de Ferro de Valença, Valença, Portugal",
    "Valença Terminal": "Valença, Viana do Castelo, Portugal",
    "Valinha": "Valinha, Monção, Portugal",
    "Venade": "Venade, Caminha, Portugal",
    "Verdoejo": "Verdoejo, Valença, Portugal",
    "Viana do Castelo": "Viana do Castelo, Portugal",
    "Vila Mea": "Vila Meã, Vila Nova de Cerveira, Portugal",
    "Vila Nova de Cerveira": "Vila Nova de Cerveira, Viana do Castelo, Portugal",
    "Vila Praia de Âncora": "Vila Praia de Âncora, Caminha, Portugal",
    "Vilar": "Vilar, Paredes de Coura, Portugal",
    "Vilar de Mouros": "Vilar de Mouros, Caminha, Portugal",
    "Vilarelho": "Vilarelho, Caminha, Portugal",
    "Âncora": "Âncora, Caminha, Portugal",
}

# Manual overrides where Nominatim returns a municipality centroid instead of the
# settlement, or where a small locality is absent from OSM.  Values: (lat, lon, note).
OVERRIDES = {
    "Afife": (41.778594, -8.860871, "centro da freguesia (Nominatim)"),
    "Agrup. Esc. Muralhas do Minho": (42.075777, -8.489322, "APROXIMADO: assumido Escola Básica Deu-la-Deu Martins, Monção (OSM)"),
    "Gondarém": (41.919981, -8.763140, "paragem EN13 em Gondarém (OSM stop)"),
    "Arcos de Valdevez": (41.847198, -8.417882, "centro da vila (Nominatim town)"),
    "Arcozelo": (41.769448, -8.598564, "centro da freguesia (Nominatim town)"),
    "Barroselas": (41.647197, -8.701451, "centro da vila (Nominatim town)"),
    "Caminha": (41.875760, -8.838838, "centro da vila (Nominatim census)"),
    "Darque": (41.683106, -8.796185, "centro da vila (Nominatim town)"),
    "Melgaço": (42.113041, -8.259342, "centro da vila (Nominatim town)"),
    "Monção": (42.078702, -8.481390, "centro da vila (Nominatim town)"),
    "Paredes de Coura": (41.913252, -8.557262, "centro da vila (Nominatim census)"),
    "Penso": (42.079846, -8.324161, "lugar (Nominatim hamlet)"),
    "Ponte da Barca": (41.807648, -8.416428, "centro da vila (Nominatim town)"),
    "Ponte de Lima": (41.767502, -8.583099, "centro da vila (Nominatim town)"),
    "Prado": (41.698327, -8.443079, "lugar (Nominatim hamlet)"),
    "Valença": (42.027503, -8.640340, "centro da vila (Nominatim town)"),
    "Valença C.C.T.": (42.022558, -8.642506, "Centro Coordenador de Transportes - Central de Camionagem (OSM bus_stop)"),
    "Valença Terminal": (42.022558, -8.642506, "assumido igual ao Centro Coordenador de Transportes de Valença"),
    "Valença CP": (42.024704, -8.639295, "Estação ferroviária de Valença (OSM station)"),
    "Viana do Castelo": (41.693513, -8.828277, "centro da cidade (Nominatim city)"),
    "Vila Nova de Cerveira": (41.940391, -8.743607, "centro da vila (Nominatim census)"),
    "Vila Praia de Âncora": (41.813537, -8.862468, "centro da vila (Nominatim town)"),
    "S. Bento da Lagoa": (41.995223, -8.662978, "Lagoa, São Pedro da Torre (Valença), aproximado"),
    "Vilar": (41.968479, -8.627645, "Vilar, Cerdal (Valença), aproximado"),
    "S. Bento da Porta Aberta": (41.931979, -8.628866, "Igreja de São Bento da Porta Aberta, Linhares (Paredes de Coura)"),
    "Peso": (42.103836, -8.286915, "Peso, Paderne (Melgaço)"),
    "Pereiro": (41.877000, -8.564000, "APROXIMADO: entre Paredes de Coura e Bárrio; lugar ausente do OSM/Nominatim"),
    "Sr.ª da Lapa": (41.886500, -8.796500, "APROXIMADO: entre Vilar de Mouros e o Cruzeiro; sem ponto OSM inequívoco"),
    "Cruzeiro": (41.883100, -8.799300, "nó OSM 'Cruzeiro' em Vilar de Mouros/Caminha"),
    "Coura Seixas": (41.881800, -8.822500, "APROXIMADO: nó OSM 'Coura' junto a Seixas (Caminha)"),
    "Dedo": (41.691000, -8.742000, "APROXIMADO: entre Geraz do Lima e Darque; lugar ausente do OSM/Nominatim"),
    "Corvos": (41.680000, -8.507000, "APROXIMADO: entre Prado e Freixo (Braga-Viana); lugar ausente do OSM/Nominatim"),
    "Freixo": (41.662000, -8.572000, "APROXIMADO: entre Corvos e Balugães (Braga-Viana); lugar ausente do OSM/Nominatim"),
    "S. Martinho": (41.784370, -8.489063, "APROXIMADO: Rua Foral de São Martinho, Santa Cruz do Lima (Ponte de Lima)"),
}

def all_stops():
    s = set()
    for r in schedules.ROUTES:
        for d in r["directions"]:
            for ti, t in enumerate(d["trips"]):
                for x in d.get("partial_stops", {}).get(ti, d["stops"]):
                    s.add(schedules.STOP_ALIASES.get(x, x))
    return sorted(s)

def nom(query):
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({
        "q": query, "format": "jsonv2", "limit": 3, "countrycodes": "pt", "addressdetails": 1,
    })
    r = requests.get(url, headers={"User-Agent": "cim-alto-minho-personal-gtfs/1.0 (personal research)"}, timeout=30)
    r.raise_for_status()
    return r.json()

def main():
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    stops = all_stops()
    out = {}
    for s in stops:
        if s in OVERRIDES:
            lat, lon, note = OVERRIDES[s]
            out[s] = {"lat": lat, "lon": lon, "source": "manual/override", "note": note}
            continue
        q = QUERIES.get(s, s + ", Alto Minho, Portugal")
        if q in cache:
            res = cache[q]
        else:
            # rate limit 1 req/s
            time.sleep(1.1)
            try:
                res = nom(q)
            except Exception as e:
                print("ERR", s, q, e)
                res = []
            cache[q] = res
            json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        if not res:
            # retry simpler query
            q2 = s + ", Portugal"
            if q2 in cache:
                res = cache[q2]
            else:
                time.sleep(1.1)
                try:
                    res = nom(q2)
                except Exception as e:
                    res = []
                cache[q2] = res
                json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            q = q2
        if not res:
            print("MISS", s, q)
            continue
        best = res[0]
        lat, lon = float(best["lat"]), float(best["lon"])
        out[s] = {"lat": lat, "lon": lon, "source": "nominatim:" + q, "display_name": best.get("display_name", ""), "type": best.get("type", "")}
        print(f"{s:32s} {lat:8.4f} {lon:9.4f} {best.get('type',''):15s} {best.get('display_name','')[:80]}")
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("saved", len(out), "of", len(stops), "stops ->", OUT)

if __name__ == "__main__":
    main()
