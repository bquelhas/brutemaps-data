#!/usr/bin/env python3
"""Personal (unofficial) GTFS for the Gouveia urban service "Estrelinha".

Times and stop order are transcribed from the official fold-out PDF
https://www.cm-gouveia.pt/wp-content/uploads/2024/06/Estrelinha-Desdobravel.pdf
(Município de Gouveia; operator Marques, Lda.), linked from the municipal page
https://www.cm-gouveia.pt/transportes-urbanos. Only weekdays are modelled
(weekday urban route; public holidays excluded).

Stop coordinates are geocoded with OSM/Nominatim and cached in
raw/geocode_cache.json (street-level approximations).
"""
import json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G

OUT = os.path.join(ROOT, "out")
RAW = os.path.join(ROOT, "raw")
CACHE_PATH = os.path.join(RAW, "geocode_cache.json")
os.makedirs(OUT, exist_ok=True)
os.makedirs(RAW, exist_ok=True)

UA = "BruteMapsPersonalGTFS/1.0 (personal research; unofficial; OSM Nominatim)"
VIEWBOX = "-7.64,40.46,-7.53,40.54"
_calls = [0]


def _load_cache():
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


_cache = _load_cache()


def geocode(name, query):
    if name in _cache:
        return _cache[name]["lat"], _cache[name]["lon"]
    params = {"q": query + ", Gouveia, Portugal", "format": "jsonv2", "limit": 3,
              "countrycodes": "pt", "accept-language": "pt",
              "viewbox": VIEWBOX, "bounded": 1}
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            res = json.load(r)
    except Exception as e:
        print("  nominatim error", name, e)
        res = []
    if _calls[0]:
        time.sleep(1.1)
    _calls[0] += 1
    if not res:
        la, lo = 40.4935, -7.5947
        _cache[name] = {"lat": la, "lon": lo, "query": query, "approx": True,
                        "desc": "APROXIMADA — sem resultado OSM/Nominatim"}
        print("  APPROX", name)
    else:
        res_sorted = sorted(res, key=lambda x: (0 if x.get("type") == "bus_stop" else 1,
                                               0 if 40.47 < float(x["lat"]) < 40.52
                                               and -7.63 < float(x["lon"]) < -7.54 else 1))
        r = res_sorted[0]
        la, lo = float(r["lat"]), float(r["lon"])
        _cache[name] = {"lat": la, "lon": lo, "query": query,
                        "display_name": r.get("display_name", ""),
                        "type": r.get("type")}
        print("  geocoded", name, la, lo)
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(_cache, f, ensure_ascii=False, indent=1)
    return _cache[name]["lat"], _cache[name]["lon"]


# ---------------------------------------------------------------- source data
# Stop rows in official order (name, geocoding query).
ROWS = [
    ("Central de Camionagem", "Central de Camionagem, Gouveia"),
    ("Rua Labouheyre", "Rua Labouheyre, Gouveia"),
    ("Rua 5 de Outubro", "Rua 5 de Outubro, Gouveia"),
    ("Cemitério Velho", "Cemitério Velho, Gouveia"),
    ("Avenida 25 de Abril", "Avenida 25 de Abril, Gouveia"),
    ("Praça de S. Pedro", "Praça de São Pedro, Gouveia"),
    ("Mercado Municipal", "Mercado Municipal, Gouveia"),
    ("Bairro do Farvão", "Bairro do Farvão, Gouveia"),
    ("Rua Emídio Navarro (escolas)", "Rua Emídio Navarro, Gouveia"),
    ("Cemitério Novo", "Cemitério Novo, Gouveia"),
    ("Estádio Municipal", "Estádio Municipal, Gouveia"),
    ("Rua Luís de Camões", "Rua Luís de Camões, Gouveia"),
    ("Complexo das Piscinas Municipais", "Piscinas Municipais, Gouveia"),
    ("Rua Vergílio Ferreira", "Rua Vergílio Ferreira, Gouveia"),
    ("Rua do Outeiro de S. Miguel", "Rua do Outeiro de São Miguel, Gouveia"),
    ("Rua Miguel Torga", "Rua Miguel Torga, Gouveia"),
    ("Jardim da Ribeira", "Jardim da Ribeira, Gouveia"),
    ("Rua Casimiro de Andrade", "Rua Casimiro de Andrade, Gouveia"),
    ("Lidl", "Lidl, Gouveia"),
    ("Intermarché", "Intermarché, Gouveia"),
    ("Urbanização Mira Serra", "Urbanização Mira Serra, Gouveia"),
    ("Cruzamento de Nespereira", "Nespereira, Gouveia"),
    ("Urbanização Vale Amoroso", "Urbanização Vale Amoroso, Gouveia"),
    ("Zona Industrial 1", "Zona Industrial, Gouveia"),
    ("Zona Industrial 2", "Zona Industrial, Gouveia"),
    ("Rotunda da Estrela 1", "Rotunda da Estrela, Gouveia"),
    ("Rotunda da Estrela 2", "Rotunda da Estrela, Gouveia"),
    ("Zona Industrial 2", "Zona Industrial, Gouveia"),
    ("Urbanização Polins", "Urbanização Polins, Gouveia"),
    ("Cruzamento de Vinhó", "Vinhó, Gouveia"),
    ("Avenida Serra da Estrela", "Avenida Serra da Estrela, Gouveia"),
    ("Intermarché", "Intermarché, Gouveia"),
    ("Guarda Nacional Republicana", "Guarda Nacional Republicana, Gouveia"),
    ("Centro de Saúde", "Centro de Saúde, Gouveia"),
    ("Rua Dr. Mário Gomes Figueira", "Rua Dr. Mário Gomes Figueira, Gouveia"),
    ("Rua Eulália Mendes", "Rua Eulália Mendes, Gouveia"),
    ("Calçada dos Frades", "Calçada dos Frades, Gouveia"),
    ("Rua de S. Miguel do Outeiro", "Rua de São Miguel do Outeiro, Gouveia"),
    ("Segurança Social", "Segurança Social, Gouveia"),
    ("Rua do Outeiro", "Rua do Outeiro, Gouveia"),
    ("Avenida Emídio Navarro", "Avenida Emídio Navarro, Gouveia"),
    ("Entroncamento Cidade Danbury", "Cidade Danbury, Gouveia"),
    ("Avenida dos Bombeiros Voluntários", "Avenida dos Bombeiros Voluntários, Gouveia"),
    ("Rua da Cardia", "Rua da Cardia, Gouveia"),
    ("Loja do Cidadão", "Loja do Cidadão, Gouveia"),
    ("Santa Cruz", "Santa Cruz, Gouveia"),
    ("Praça de São Pedro", "Praça de São Pedro, Gouveia"),
    ("Avenida 25 de Abril", "Avenida 25 de Abril, Gouveia"),
    ("Rampa Monte Calvário", "Rampa do Monte Calvário, Gouveia"),
    ("Rua Fernão Mendes", "Rua Fernão Mendes, Gouveia"),
    ("Urbanização Cabeço de Maria 1", "Urbanização Cabeço de Maria, Gouveia"),
    ("Lar da Santa Casa da Misericórdia", "Santa Casa da Misericórdia, Gouveia"),
    ("Urbanização Cabeço de Maria 2", "Urbanização Cabeço de Maria, Gouveia"),
    ("Bairro Lopes da Costa", "Bairro Lopes da Costa, Gouveia"),
    ("Urbanização Mata Rainha", "Urbanização Mata Rainha, Gouveia"),
    ("Rua Labouheyre", "Rua Labouheyre, Gouveia"),
    ("Central de Camionagem", "Central de Camionagem, Gouveia"),
]

# Row indices (0-based in ROWS without repeated alias rows? use unique stop name mapping)
NAME_TO_QUERY = {}
for nm, q in ROWS:
    NAME_TO_QUERY.setdefault(nm, q)

# Base sequence of 49 first rows (unique names in order; repeats share stop_id)
BASE_NAMES = [
    "Central de Camionagem", "Rua Labouheyre", "Rua 5 de Outubro", "Cemitério Velho",
    "Avenida 25 de Abril", "Praça de S. Pedro", "Mercado Municipal", "Bairro do Farvão",
    "Rua Emídio Navarro (escolas)", "Cemitério Novo", "Estádio Municipal", "Rua Luís de Camões",
    "Complexo das Piscinas Municipais", "Rua Vergílio Ferreira", "Rua do Outeiro de S. Miguel",
    "Rua Miguel Torga", "Jardim da Ribeira", "Rua Casimiro de Andrade", "Lidl", "Intermarché",
    "Urbanização Mira Serra",  # index 20 (offset 20)
    "Cruzamento de Nespereira", "Urbanização Vale Amoroso", "Zona Industrial 1", "Zona Industrial 2",
    "Rotunda da Estrela 1", "Rotunda da Estrela 2", "Zona Industrial 2", "Urbanização Polins",
    "Cruzamento de Vinhó",  # indices 21..29 (offsets 21..29)
    "Avenida Serra da Estrela",  # offset 30 detour / 21 non-detour
    "Intermarché", "Guarda Nacional Republicana", "Centro de Saúde",
    "Rua Dr. Mário Gomes Figueira", "Rua Eulália Mendes", "Calçada dos Frades",
    "Rua de S. Miguel do Outeiro", "Segurança Social", "Rua do Outeiro",
    "Avenida Emídio Navarro", "Entroncamento Cidade Danbury",
    "Avenida dos Bombeiros Voluntários", "Rua da Cardia", "Loja do Cidadão",
    "Santa Cruz", "Praça de São Pedro", "Avenida 25 de Abril",
    "Rampa Monte Calvário",  # index 48
]
SPECIAL_NAMES = [
    "Rua Fernão Mendes", "Urbanização Cabeço de Maria 1",
    "Lar da Santa Casa da Misericórdia", "Urbanização Cabeço de Maria 2",
]
TAIL_NAMES = ["Bairro Lopes da Costa", "Urbanização Mata Rainha", "Rua Labouheyre",
              "Central de Camionagem"]

# 11 weekday departures from Central de Camionagem (official PDF)
STARTS = ["07:45", "09:00", "10:00", "11:00", "12:00", "13:00", "14:00",
          "15:00", "16:00", "17:00", "18:00"]
# Columns whose trip extends through the industrial detour (Cruzamento de Nespereira..Cruzamento de Vinhó)
DETOUR = {0, 2, 4, 5, 6, 10}
# Columns with the special Cabeço de Maria detour after Rampa Monte Calvário
SPECIAL = {5, 7}


def fmt_minutes(mins):
    return f"{mins // 60:02d}:{mins % 60:02d}"


def hm(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def build():
    feed = G.Feed("GVE")
    feed.agency("MG", "Município de Gouveia — Transporte Urbano Estrelinha (operador Marques, Lda.)",
                "https://www.cm-gouveia.pt/transportes-urbanos")
    wd = {d for d in G.all_days() if d.weekday() < 5 and d not in G.HOLIDAYS}
    feed.service("WD", wd)

    stop_ids = {}

    def get_stop(name):
        if name in stop_ids:
            return stop_ids[name]
        q = NAME_TO_QUERY.get(name, name)
        la, lo = geocode(name, q)
        sid = "GV_" + re.sub(r"[^A-Za-z0-9]+", "_", unicodedata.normalize("NFD", name)
                             .encode("ascii", "ignore").decode()).strip("_")[:55]
        base = sid
        k = 1
        while sid in feed.stops and feed.stops[sid]["stop_name"] != name:
            k += 1
            sid = f"{base}_{k}"
        feed.stop(sid, name, la, lo)
        stop_ids[name] = sid
        return sid

    feed.route("GV_ESTRELINHA", "Estrelinha", "Percurso Urbano — Circuito Completo")
    # Pre-resolve stops in deterministic order
    all_names = BASE_NAMES + SPECIAL_NAMES + TAIL_NAMES
    for nm in all_names:
        get_stop(nm)

    for ci, start in enumerate(STARTS):
        t0 = hm(start)
        detour = ci in DETOUR
        special = ci in SPECIAL
        delay = 4 if special else 0
        trip = []
        # rows 0..20: offsets 0..20
        for i in range(0, 21):
            trip.append((stop_ids[BASE_NAMES[i]], t0 + i))
        if detour:
            # rows 21..29 offsets 21..29; row30 Avenida Serra offset 30
            for i in range(21, 30):
                trip.append((stop_ids[BASE_NAMES[i]], t0 + i))
            base_off = 30
        else:
            base_off = 21
        # Avenida Serra da Estrela (BASE_NAMES[30]) onward to Rampa (index 48): 19 rows, offsets base_off..base_off+18
        for k, idx in enumerate(range(30, 49)):
            trip.append((stop_ids[BASE_NAMES[idx]], t0 + base_off + k))
        ramp_off = base_off + 18  # index 48
        if special:
            for j, nm in enumerate(SPECIAL_NAMES, 1):
                trip.append((stop_ids[nm], t0 + ramp_off + j))
        # tail offsets: base 49..52 (detour) or 40..43 (non) + delay
        tail_off = (49 if detour else 40) + delay
        for j, nm in enumerate(TAIL_NAMES):
            trip.append((stop_ids[nm], t0 + tail_off + j))
        feed.trip("GV_ESTRELINHA", 0, "WD", [(sid, fmt_minutes(m)) for sid, m in trip])

    out_zip = os.path.join(OUT, "gouveia-estrelinha.zip")
    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Município de Gouveia, Transporte Urbano Estrelinha (PDF oficial)",
        "feed_publisher_url": "https://www.cm-gouveia.pt/transportes-urbanos",
        "feed_lang": "pt",
        "feed_start_date": "20261230",
        "feed_end_date": "20271231",
        "feed_version": "2026-12-30-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://www.cm-gouveia.pt/transportes-urbanos",
    }
    attr = [{"attribution_id": "GVE", "agency_id": "MG",
             "organization_name": "Município de Gouveia — Transporte Urbano Estrelinha (recolha pessoal não oficial de PDF público)",
             "attribution_url": "https://www.cm-gouveia.pt/transportes-urbanos",
             "is_producer": 1, "is_operator": 0, "is_authority": 1}]
    stats = feed.write(out_zip, feed_info, attr)
    stats["approx_stops"] = [k for k, v in _cache.items() if v.get("approx")]
    with open(os.path.join(OUT, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print("WROTE", out_zip, stats)


if __name__ == "__main__":
    build()
