#!/usr/bin/env python3
"""Personal (unofficial) GTFS for Vendas Novas "Mais Perto" (3 lines A/B/C).

Times transcribed from the official municipal PDF
https://www.cm-vendasnovas.pt/wp-content/uploads/2025/07/Mais-Perto-horarios-set24.pdf
(page "Mais Perto - Vendas Novas em Movimento", updated 04/05/2026).
The service runs Monday-Friday only (no Saturdays, Sundays or holidays).
Stop coordinates are geocoded with OSM/Nominatim and cached in
raw/geocode_cache.json (approximate street-level positions).
"""
import json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
from datetime import date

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
VIEWBOX = "-8.53,38.65,-8.39,38.75"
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
    params = {"q": query + ", Portugal", "format": "jsonv2", "limit": 3,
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
        la, lo = 38.6783, -8.4534  # Vendas Novas town centre fallback
        _cache[name] = {"lat": la, "lon": lo, "query": query, "approx": True,
                        "desc": "APROXIMADA — sem resultado OSM/Nominatim"}
        print("  APPROX", name)
    else:
        # prefer bus_stop or address hit inside town
        res_sorted = sorted(res, key=lambda x: (0 if x.get("type") == "bus_stop" else 1,
                                               0 if 38.64 < float(x["lat"]) < 38.72
                                               and -8.52 < float(x["lon"]) < -8.39 else 1))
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
# Canonical stop names (typos/variants from the PDF normalised to one stop).
CANON = {
    "Av. Mar.Craveiro Lopes/R. Vasco da Gama": "Av. Mar. Craveiro Lopes / R. Vasco da Gama",
    "Av. Mar. Craveiro Lopes R. Vasco da Gama": "Av. Mar. Craveiro Lopes / R. Vasco da Gama",
    "Av. República (Câmara)": "Av. República (Câmara Municipal)",
    "Parque Industrial (Rotunda Sul)": "Parque Industrial (Rotunda Sul)",
}


def c(name):
    return CANON.get(name, name)


QUERIES = {
    "Parque Industrial (Rotunda Sul)": "Parque Industrial, Vendas Novas",
    "Cemitério/Gestamp": "Cemitério Municipal, Vendas Novas",
    "Rotunda Artilharia": "Rotunda da Artilharia, Vendas Novas",
    "R. José Pinto Ferreira": "Rua José Pinto Ferreira, Vendas Novas",
    "Centro de Saúde": "Centro de Saúde, Vendas Novas",
    "Serviço de Finanças": "Serviço de Finanças, Vendas Novas",
    "Av. República (Câmara Municipal)": "Câmara Municipal, Vendas Novas",
    "Largo Serpa Pinto": "Largo Serpa Pinto, Vendas Novas",
    "R. Alexandre Braga": "Rua Alexandre Braga, Vendas Novas",
    "Av. Mar. Craveiro Lopes": "Avenida Marechal Craveiro Lopes, Vendas Novas",
    "Av. Mar. Craveiro Lopes / R. Vasco da Gama": "Avenida Marechal Craveiro Lopes, Vendas Novas",
    "B.º 7 de Setembro": "Bairro 7 de Setembro, Vendas Novas",
    "Escola Básica da Misericórdia": "Escola Básica da Misericórdia, Vendas Novas",
    "B.º António Sérgio": "Bairro António Sérgio, Vendas Novas",
    "R. Bocage": "Rua Bocage, Vendas Novas",
    "R. Mar. Francisco da Costa Gomes": "Rua Marechal Francisco da Costa Gomes, Vendas Novas",
    "B.º 20 de Maio": "Bairro 20 de Maio, Vendas Novas",
    "R. José Francisco Fragoso sul": "Rua José Francisco Fragoso, Vendas Novas",
    "Afeiteira (Santa)": "Igreja da Afeiteira, Vendas Novas",
    "Afeiteira (Rest. A Fonte)": "Restaurante A Fonte, Afeiteira, Vendas Novas",
    "Afeiteira (Sede)": "Afeiteira, Vendas Novas",
    "Afeiteira (R. 1º Maio)": "Rua 1º de Maio, Afeiteira, Vendas Novas",
    "Afeiteira (Escola)": "Escola, Afeiteira, Vendas Novas",
    "Av. Mar. Craveiro Lopes / R. Vasco da Gama_": None,
    "R. Capitão Custódio Janeiro Santana": "Rua Capitão Custódio Janeiro Santana, Vendas Novas",
    "Fórum Cultural “A Praça”": "Fórum Cultural A Praça, Vendas Novas",
    "Estação Rodoviária/Centro de Saúde": "Estação Rodoviária, Vendas Novas",
    "Estação Rodoviária": "Estação Rodoviária, Vendas Novas",
    "Estádio/Piscinas": "Estádio Municipal, Vendas Novas",
    "Av. 25 de Abril/R. Vasco da Gama": "Avenida 25 de Abril, Vendas Novas",
    "R. Bartolomeu Dias": "Rua Bartolomeu Dias, Vendas Novas",
    "Panificadora": "Panificadora, Vendas Novas",
    "R. António Sardinha": "Rua António Sardinha, Vendas Novas",
    "Boavista": "Boavista, Vendas Novas",
    "Entrada Poente": "Bombel, Vendas Novas",
    "Rot. Estrada de Canha": "Estrada de Canha, Vendas Novas",
    "Infantes": "Infantes, Vendas Novas",
    "Escola dos Infantes": "Escola dos Infantes, Vendas Novas",
    "Rest. Terraço": "Restaurante Terraço, Vendas Novas",
    "Monte Branco": "Monte Branco, Vendas Novas",
    "Bombel Nascente": "Bombel Nascente, Vendas Novas",
    "R. 18 de Outubro": "Rua 18 de Outubro, Bombel, Vendas Novas",
    "R. 8 de Março": "Rua 8 de Março, Bombel, Vendas Novas",
    "Bombel": "Bombel, Vendas Novas",
    "R. Fernando Lopes Graça (N4)": "Rua Fernando Lopes Graça, Vendas Novas",
    "R. Fernando Lopes Graça/R. Almada Negreiros": "Rua Fernando Lopes Graça, Vendas Novas",
    "R. Carlos Pacheco/R. Almada Negreiros": "Rua Carlos Pacheco, Vendas Novas",
    "R. Timor/R. Almada Negreiros": "Rua Timor, Vendas Novas",
    "R. Almada Negreiros": "Rua Almada Negreiros, Vendas Novas",
    "R. Luís António Firmino/R. Almada Negreiros": "Rua Luís António Firmino, Vendas Novas",
    "R. Almirante Gago Coutinho": "Rua Almirante Gago Coutinho, Vendas Novas",
    "R. da Boavista (E.N. 4)": "Rua da Boavista, Vendas Novas",
    "GNR": "GNR, Vendas Novas",
    "Escola da Extensão": "Escola da Extensão, Vendas Novas",
    "Av. República (Câmara Municipal) ": None,
    "R. S. João Deus": "Rua São João de Deus, Vendas Novas",
    "B. José Dias Coelho": "Bairro José Dias Coelho, Vendas Novas",
    "Polígono": "Polígono Industrial, Vendas Novas",
    "Escola Campos da Rainha": "Escola Campos da Rainha, Vendas Novas",
    "R. António Filipe Silva Janeiro": "Rua António Filipe Silva Janeiro, Vendas Novas",
    "Parque Industrial (R. Mário Varanda)": "Rua Mário Varanda, Vendas Novas",
    "Bº Dr. Luís Viana de Sá": "Bairro Dr. Luís Viana de Sá, Vendas Novas",
    "Av. Mar. Craveiro Lopes R. Vasco da Gama": "Avenida Marechal Craveiro Lopes, Vendas Novas",
}
QUERIES = {k: v for k, v in QUERIES.items() if v}

# Each row: (stop, [trip1, trip2, trip3, trip4])
A_IDA = [
    ("Parque Industrial (Rotunda Sul)", ["7:24", "9:30", "14:45", "17:23"]),
    ("Cemitério/Gestamp", ["7:25", "9:31", "14:46", "17:24"]),
    ("Rotunda Artilharia", ["7:26", "9:32", "14:47", "17:25"]),
    ("R. José Pinto Ferreira", ["7:27", "9:33", "14:48", "17:26"]),
    ("Centro de Saúde", ["7:27", "9:33", "14:48", "17:26"]),
    ("Serviço de Finanças", ["7:28", "9:34", "14:49", "17:27"]),
    ("Av. República (Câmara Municipal)", ["7:28", "9:34", "14:49", "17:27"]),
    ("Largo Serpa Pinto", ["7:30", "9:36", "14:51", "17:29"]),
    ("R. Alexandre Braga", ["7:31", "9:37", "14:52", "17:30"]),
    ("Av. Mar. Craveiro Lopes", ["7:32", "9:38", "14:53", "17:31"]),
    ("Av. Mar.Craveiro Lopes/R. Vasco da Gama", ["7:32", "9:38", "14:53", "17:31"]),
    ("B.º 7 de Setembro", ["7:34", "9:40", "14:54", "17:33"]),
    ("Escola Básica da Misericórdia", ["7:35", "9:41", "14:55", "17:34"]),
    ("B.º António Sérgio", ["7:36", "9:42", "14:55", "17:35"]),
    ("R. Bocage", ["7:37", "9:43", "14:56", "17:36"]),
    ("R. Mar. Francisco da Costa Gomes", ["7:38", "9:44", "14:56", "17:37"]),
    ("B.º 20 de Maio", ["7:39", "9:45", "14:57", "17:38"]),
    ("R. José Francisco Fragoso sul", ["7:41", "9:47", "14:57", "17:40"]),
    ("Afeiteira (Santa)", ["7:41", "9:47", "14:58", "17:40"]),
    ("Afeiteira (Rest. A Fonte)", ["7:42", "9:48", "14:58", "17:41"]),
    ("Afeiteira (Sede)", ["7:43", "9:49", "14:59", "17:42"]),
    ("Afeiteira (R. 1º Maio)", ["7:45", "9:51", "14:59", "17:44"]),
    ("Afeiteira (Escola)", ["7:46", "9:52", "15:00", "17:45"]),
]

A_VOLTA = [
    ("Afeiteira (Escola)", ["7:50", "10:00", "15:00", "17:50"]),
    ("Afeiteira (R. 1º Maio)", ["7:51", "10:01", "15:01", "17:51"]),
    ("Afeiteira (Sede)", ["7:52", "10:02", "15:02", "17:52"]),
    ("Afeiteira (Rest. A Fonte)", ["7:53", "10:03", "15:03", "17:53"]),
    ("Afeiteira (Santa)", ["7:54", "10:04", "15:04", "17:54"]),
    ("R. José Francisco Fragoso sul", ["7:54", "10:04", "15:04", "17:54"]),
    ("B.º 20 de Maio", ["7:56", "10:06", "15:06", "17:56"]),
    ("R. Mar. Francisco da Costa Gomes", ["7:57", "10:07", "15:07", "17:57"]),
    ("R. Bocage", ["7:58", "10:08", "15:08", "17:58"]),
    ("B.º António Sérgio", ["7:59", "10:09", "15:09", "17:59"]),
    ("Escola Misericórdia", ["8:00", "10:10", "15:10", "18:00"]),
    ("B.º 7 de Setembro", ["8:02", "10:12", "15:12", "18:02"]),
    ("Av. Mar.Craveiro Lopes/R. Vasco da Gama", ["8:03", "10:13", "15:13", "18:03"]),
    ("Av. Mar. Craveiro Lopes", ["8:04", "10:14", "15:14", "18:04"]),
    ("R. Capitão Custódio Janeiro Santana", ["8:05", "10:15", "15:15", "18:05"]),
    ("Fórum Cultural “A Praça”", ["8:06", "10:16", "15:16", "18:06"]),
    ("Largo Serpa Pinto", ["8:07", "10:17", "15:17", "18:07"]),
    ("Av. República (Câmara)", ["8:08", "10:18", "15:18", "18:08"]),
    ("Serviço de Finanças", ["8:08", "10:18", "15:18", "18:08"]),
    ("Estação Rodoviária/Centro de Saúde", ["8:09", "10:19", "15:19", "18:09"]),
    ("R. José Pinto Ferreira", ["8:09", "10:19", "15:19", "18:09"]),
    ("Rotunda Artilharia", ["8:10", "10:20", "15:20", "18:10"]),
    ("Cemitério/Gestamp", ["8:11", "10:21", "15:21", "18:11"]),
    ("Parque Industrial (Rotunda Sul)", ["8:13", "10:23", "15:23", "18:13"]),
]

B_IDA = [
    ("Estação Rodoviária", ["8:35", "11:00", "16:00", "18:35"]),
    ("Estádio/Piscinas", ["8:36", "11:01", "16:01", "18:36"]),
    ("Av. 25 de Abril/R. Vasco da Gama", ["8:37", "11:02", "16:02", "18:37"]),
    ("R. Bartolomeu Dias", ["8:38", "11:03", "16:03", "18:38"]),
    ("Panificadora", ["8:39", "11:04", "16:04", "18:39"]),
    ("R. António Sardinha", ["8:39", "11:04", "16:04", "18:39"]),
    ("Boavista", ["8:41", "11:06", "16:06", "18:41"]),
    ("Entrada Poente", ["8:42", "11:07", "16:07", "18:42"]),
    ("Rot. Estrada de Canha", ["8:42", "11:07", "16:07", "18:42"]),
    ("Infantes", ["8:43", "11:08", "16:08", "18:43"]),
    ("Escola dos Infantes", ["8:45", "11:10", "16:10", "18:45"]),
    ("Rest. Terraço", ["8:48", "11:13", "16:13", "18:48"]),
    ("Monte Branco", ["8:48", "11:13", "16:13", "18:48"]),
    ("Bombel Nascente", ["8:49", "11:14", "16:14", "18:49"]),
    ("R. 18 de Outubro", ["8:51", "11:16", "16:16", "18:51"]),
    ("R. 8 de Março", ["8:52", "11:17", "16:17", "18:52"]),
    # PDF lists Bombel 1 minute earlier than the previous stop (8:51/11:16/16:16/18:51);
    # kept non-decreasing (same time as R. 8 de Março) per GTFS rule.
    ("Bombel", ["8:52", "11:17", "16:17", "18:52"]),
]

B_VOLTA = [
    ("Bombel", ["8:55", "11:20", "16:20", "18:55"]),
    ("Bombel Nascente", ["8:56", "11:21", "16:21", "18:56"]),
    ("Monte Branco", ["8:57", "11:22", "16:22", "18:57"]),
    ("R. Fernando Lopes Graça (N4)", ["8:58", "11:23", "16:23", "18:58"]),
    ("R. Fernando Lopes Graça/R. Almada Negreiros", ["8:58", "11:23", "16:23", "18:58"]),
    ("R. Carlos Pacheco/R. Almada Negreiros", ["8:59", "11:24", "16:24", "18:59"]),
    ("R. Timor/R. Almada Negreiros", ["9:00", "11:25", "16:25", "19:00"]),
    ("R. Almada Negreiros", ["9:01", "11:26", "16:26", "19:01"]),
    ("R. Luís António Firmino/R. Almada Negreiros", ["9:03", "11:28", "16:28", "19:03"]),
    ("Panificadora", ["9:04", "11:29", "16:29", "19:04"]),
    ("R. Bartolomeu Dias", ["9:05", "11:30", "16:30", "19:05"]),
    ("Av. 25 de Abril/R. Vasco da Gama", ["9:06", "11:31", "16:31", "19:06"]),
    ("Estádio/Piscinas", ["9:07", "11:32", "16:32", "19:07"]),
    ("Estação Rodoviária", ["9:08", "11:33", "16:33", "19:08"]),
]

C_IDA = [
    ("Estação Rodoviária", ["9:10", "11:35", "14:15", "16:55"]),
    ("R. Almirante Gago Coutinho", ["9:11", "11:36", "14:16", "16:56"]),
    ("Av. Mar. Craveiro Lopes", ["9:12", "11:37", "14:17", "16:57"]),
    ("Av. Mar. Craveiro Lopes/R. Vasco da Gama", ["9:13", "11:38", "14:18", "16:58"]),
    ("R. Bartolomeu Dias", ["9:14", "11:39", "14:19", "16:59"]),
    ("Panificadora", ["9:15", "11:40", "14:20", "17:00"]),
    ("R. António Sardinha", ["9:15", "11:40", "14:20", "17:00"]),
    ("Boavista", ["9:16", "11:41", "14:21", "17:01"]),
    ("R. da Boavista (E.N. 4)", ["9:17", "11:42", "14:22", "17:02"]),
    ("GNR", ["9:18", "11:43", "14:23", "17:03"]),
    ("Escola da Extensão", ["9:18", "11:43", "14:23", "17:03"]),
    ("Largo Serpa Pinto", ["9:19", "11:44", "14:24", "17:04"]),
    ("Av. República (Câmara)", ["9:21", "11:46", "14:26", "17:06"]),
    ("R. S. João Deus", ["9:21", "11:46", "14:26", "17:06"]),
    ("B. José Dias Coelho", ["9:22", "11:47", "14:27", "17:07"]),
    ("Polígono", ["9:23", "11:48", "14:28", "17:08"]),
    ("Escola Campos da Rainha", ["9:24", "11:49", "14:29", "17:09"]),
    ("R. António Filipe Silva Janeiro", ["9:25", "11:50", "14:30", "17:10"]),
    ("Parque Industrial (R. Mário Varanda)", ["9:26", "11:51", "14:31", "17:11"]),
    ("Parque Industrial (Rotunda Sul)", ["9:27", "11:52", "14:32", "17:12"]),
]

C_VOLTA = [
    ("Parque Industrial (Rotunda Sul)", ["8:15", "10:30", "15:35", "18:15"]),
    ("Parque Industrial (R. Mário Varanda)", ["8:16", "10:31", "15:36", "18:16"]),
    ("R. António Filipe Silva Janeiro", ["8:17", "10:32", "15:37", "18:17"]),
    ("Escola Campos da Rainha", ["8:17", "10:32", "15:37", "18:17"]),
    ("Polígono", ["8:18", "10:33", "15:38", "18:18"]),
    ("B. José Dias Coelho", ["8:19", "10:34", "15:39", "18:19"]),
    ("Av. República (Câmara)", ["8:21", "10:36", "15:41", "18:21"]),
    ("Largo Serpa Pinto", ["8:22", "10:37", "15:42", "18:22"]),
    ("GNR", ["8:24", "10:39", "15:44", "18:24"]),
    ("Bº Dr. Luís Viana de Sá", ["8:25", "10:40", "15:45", "18:25"]),
    ("Boavista", ["8:26", "10:41", "15:46", "18:26"]),
    ("R. António Sardinha", ["8:26", "10:41", "15:46", "18:26"]),
    ("Panificadora", ["8:27", "10:42", "15:47", "18:27"]),
    ("R. Bartolomeu Dias", ["8:27", "10:42", "15:47", "18:27"]),
    ("Av. Mar. Craveiro Lopes R. Vasco da Gama", ["8:28", "10:43", "15:48", "18:28"]),
    ("Av. Mar. Craveiro Lopes", ["8:29", "10:44", "15:49", "18:29"]),
    ("R. Almirante Gago Coutinho", ["8:30", "10:45", "15:50", "18:30"]),
    ("Estação Rodoviária", ["8:32", "10:47", "15:52", "18:32"]),
]

ROUTES = [
    ("A", "Linha A — Parque Industrial ↔ Afeiteira", A_IDA, A_VOLTA),
    ("B", "Linha B — Estação Rodoviária ↔ Bombel", B_IDA, B_VOLTA),
    ("C", "Linha C — Estação Rodoviária ↔ Parque Industrial", C_IDA, C_VOLTA),
]


def fmt_time(t):
    h, m = t.split(":")
    return f"{int(h):02d}:{int(m):02d}"


def build():
    feed = G.Feed("VNMP")
    feed.agency("MN", "Município de Vendas Novas — Mais Perto",
                "https://www.cm-vendasnovas.pt/municipe/areas-de-acao/transportes/mais-perto-vendas-novas-em-movimento")
    # Monday-Friday, excluding national holidays; no weekend service per municipal page.
    wd = {d for d in G.all_days() if d.weekday() < 5 and d not in G.HOLIDAYS}
    feed.service("WD", wd)

    stop_ids = {}

    def get_stop(name):
        canon = c(name)
        if canon in stop_ids:
            return stop_ids[canon]
        q = QUERIES.get(canon, canon)
        la, lo = geocode(canon, q)
        sid = "VN_" + re.sub(r"[^A-Za-z0-9]+", "_", unicodedata.normalize("NFD", canon)
                             .encode("ascii", "ignore").decode()).strip("_")[:55]
        base = sid
        k = 1
        while sid in feed.stops and feed.stops[sid]["stop_name"] != canon:
            k += 1
            sid = f"{base}_{k}"
        feed.stop(sid, canon, la, lo)
        stop_ids[canon] = sid
        return sid

    for code, long_name, ida, volta in ROUTES:
        rid = "VN_" + code
        feed.route(rid, "Linha " + code, long_name)
        for direction, table in ((0, ida), (1, volta)):
            ntrips = len(table[0][1])
            for j in range(ntrips):
                stops = [(get_stop(row[0]), fmt_time(row[1][j])) for row in table]
                feed.trip(rid, direction, "WD", stops)

    out_zip = os.path.join(OUT, "vendas-novas-mais-perto.zip")
    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Município de Vendas Novas / Mais Perto (PDF oficial)",
        "feed_publisher_url": "https://www.cm-vendasnovas.pt/municipe/areas-de-acao/transportes/mais-perto-vendas-novas-em-movimento",
        "feed_lang": "pt",
        "feed_start_date": "20261230",
        "feed_end_date": "20271231",
        "feed_version": "2026-12-30-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://www.cm-vendasnovas.pt/municipe/areas-de-acao/transportes/mais-perto-vendas-novas-em-movimento",
    }
    attr = [{"attribution_id": "VNMP", "agency_id": "MN",
             "organization_name": "Município de Vendas Novas — Mais Perto (recolha pessoal não oficial de PDF público)",
             "attribution_url": "https://www.cm-vendasnovas.pt/municipe/areas-de-acao/transportes/mais-perto-vendas-novas-em-movimento",
             "is_producer": 1, "is_operator": 0, "is_authority": 1}]
    stats = feed.write(out_zip, feed_info, attr)
    stats["approx_stops"] = [k for k, v in _cache.items() if v.get("approx")]
    with open(os.path.join(OUT, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print("WROTE", out_zip, stats)


if __name__ == "__main__":
    build()
