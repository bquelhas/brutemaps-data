#!/usr/bin/env python3
"""Personal (unofficial) GTFS for VAIeVEM — Seia urban circuits.

Times and stop order transcribed from the two official timetable images on the
municipal page https://cm-seia.pt/viver/mobilidade/vaievem:
- raw/imagens/horario-final.jpg     (Circuito Urbano - Seia / São Romão, 11 trips)
- raw/imagens/horario-final_2.jpg   (Circuito Urbano - Seia, 15 trips; school period)

The municipality states that VAIeVEM operates Monday-Friday; the "Circuito Urbano -
Seia" is interrupted during school holidays. Stop coordinates are geocoded with
OSM/Nominatim and cached in raw/geocode_cache.json (approximate street positions).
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
VIEWBOX = "-7.74,40.37,-7.63,40.45"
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
        la, lo = 40.4155, -7.7084
        _cache[name] = {"lat": la, "lon": lo, "query": query, "approx": True,
                        "desc": "APROXIMADA — sem resultado OSM/Nominatim"}
        print("  APPROX", name)
    else:
        res_sorted = sorted(res, key=lambda x: (0 if x.get("type") == "bus_stop" else 1,
                                               0 if 40.37 < float(x["lat"]) < 40.45
                                               and -7.74 < float(x["lon"]) < -7.63 else 1))
        r = res_sorted[0]
        la, lo = float(r["lat"]), float(r["lon"])
        _cache[name] = {"lat": la, "lon": lo, "query": query,
                        "display_name": r.get("display_name", ""),
                        "type": r.get("type")}
        print("  geocoded", name, la, lo)
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(_cache, f, ensure_ascii=False, indent=1)
    return _cache[name]["lat"], _cache[name]["lon"]


QUERIES = {
    "Av. Terras de Sena (Estaleiro)": "Avenida Terras de Sena, Seia",
    "Av. Terras de Sena (Quintela)": "Avenida Terras de Sena, Seia",
    "Central de Camionagem": "Central de Camionagem, Seia",
    "Av. 1º de Maio (Ascendente)": "Avenida 1º de Maio, Seia",
    "Av. 1º de Maio (Descendente)": "Avenida 1º de Maio, Seia",
    "Porta da Estrela (HUB)": "Porta da Estrela, Seia",
    "Barroca da Fonte": "Barroca da Fonte, Seia",
    "Quintela (CISE)": "Quintela, Seia",
    "Centro de Saúde": "Centro de Saúde, Seia",
    "Fisel": "Fisel, Seia",
    "Centro Escolar de Seia": "Centro Escolar de Seia",
    "EB 2,3 Dr. Guilherme C. Carvalho": "Escola EB 2 3 Guilherme Correia de Carvalho, Seia",
    "R. Gaspar Rebelo (Continente)": "Rua Gaspar Rebelo, Seia",
    "Escola Secundária": "Escola Secundária de Seia",
    "Rotunda dos Martinhos": "Rotunda dos Martinhos, Seia",
    "N231 Seia-S.Romão (Intermarché)": "Intermarché, Seia",
    "São Romão (Vila Alzira)": "São Romão, Seia",
    "Escola Evaristo Nogueira": "Escola Evaristo Nogueira, São Romão, Seia",
    "Dorna/Espinhosela": "Dorna, São Romão, Seia",
    "Largo da Esquadra 13": "Largo da Esquadra 13, São Romão, Seia",
    "Largo Stº António": "Largo de Santo António, São Romão, Seia",
    "Igreja Matriz": "Igreja Matriz, São Romão, Seia",
    "Bairro Operário": "Bairro Operário, São Romão, Seia",
    "Fonte dos Namorados/Casal Novo": "Fonte dos Namorados, São Romão, Seia",
    "Junta de Freguesia": "Junta de Freguesia, São Romão, Seia",
    "N231 S.Romão-Seia (Intermarché)": "Intermarché, Seia",
    "Urbanização Martinhos": "Urbanização Martinhos, Seia",
    "R. L. Pessoa Homem (Raposeira)": "Rua Lopes Pessoa Homem, Raposeira, Seia",
    "R. Mariana Lencastre (Raposeira)": "Rua Mariana Lencastre, Raposeira, Seia",
    "Av. B. Voluntários / Av. 3 de Julho": "Avenida Bombeiros Voluntários, Seia",
    "Instituto de Emprego": "Instituto de Emprego, Seia",
    "Largo da Câmara": "Largo da Câmara Municipal, Seia",
    "Fonte das 4 Bicas": "Fonte das 4 Bicas, Seia",
    "Bairro São João": "Bairro de São João, Seia",
    "Hospital": "Hospital, Seia",
    "Escola Profissional S. E.": "Escola Profissional, Seia",
    "Praça da República": "Praça da República, Seia",
    "Casa Municipal da Cultura": "Casa Municipal da Cultura, Seia",
    "Av. Terras de Sena (Ara)": "Avenida Terras de Sena, Seia",
    "Av. Terras de Sena (Pingo Doce)": "Pingo Doce, Seia",
    "Av. Terras de Sena (Lidl)": "Lidl, Seia",
    "Av. Luís Vaz de Camões (Tribunal)": "Avenida Luís de Camões, Seia",
    "Conservatório de Música": "Conservatório de Música, Seia",
    "Qta. da Seromana (Arrifana)": "Quinta da Seromana, Seia",
    "EB 2,3 Dr. Abranches Ferrão": "Escola EB 2 3 Abranches Ferrão, Seia",
    "E. S. de Turismo e Hotelaria": "Escola de Turismo e Hotelaria, Seia",
    "R. José Camelo (Muito Menos)": "Rua José Camelo, Seia",
}

# Circuito Urbano - Seia / São Romão (11 columns, image horario-final.jpg)
R1_ROWS = [
    "Av. Terras de Sena (Estaleiro)", "Av. Terras de Sena (Quintela)",
    "Central de Camionagem", "Av. 1º de Maio (Ascendente)", "Porta da Estrela (HUB)",
    "Barroca da Fonte", "Quintela (CISE)", "Centro de Saúde", "Fisel",
    "Centro Escolar de Seia", "EB 2,3 Dr. Guilherme C. Carvalho",
    "R. Gaspar Rebelo (Continente)", "Escola Secundária", "Rotunda dos Martinhos",
    "N231 Seia-S.Romão (Intermarché)", "São Romão (Vila Alzira)",
    "Escola Evaristo Nogueira", "Dorna/Espinhosela", "Largo da Esquadra 13",
    "Largo Stº António", "Igreja Matriz", "Bairro Operário",
    "Fonte dos Namorados/Casal Novo", "Junta de Freguesia",
    "N231 S.Romão-Seia (Intermarché)", "Urbanização Martinhos",
    "R. L. Pessoa Homem (Raposeira)", "R. Mariana Lencastre (Raposeira)",
    "Av. B. Voluntários / Av. 3 de Julho", "Instituto de Emprego",
    "Av. 1º de Maio (Descendente)", "Largo da Câmara", "Fonte das 4 Bicas",
    "Bairro São João", "Hospital", "Escola Profissional S. E.",
    "Praça da República", "Casa Municipal da Cultura", "Av. Terras de Sena (Ara)",
    "Av. Terras de Sena (Pingo Doce)", "Av. Terras de Sena (Lidl)",
]
R1_STARTS = ["08:06", "09:06", "10:06", "11:06", "12:06", "13:06", "14:06",
             "15:06", "16:06", "17:06", "18:06"]
R1_M67 = {1, 5, 6, 10}      # rows 6-7 served (cols 2,6,7,11)
R1_M21_23_27_28 = {0, 5, 6, 10}  # rows 21-23, 27-28 served (cols 1,6,7,11)

# Circuito Urbano - Seia (15 columns, image horario-final_2.jpg; school period)
R2_NAMES = [
    "Av. Terras de Sena (Estaleiro)", "Av. Terras de Sena (Quintela)",
    "Porta da Estrela (HUB)", "Av. 1º de Maio (Descendente)",
    "Av. Luís Vaz de Camões (Tribunal)", "Conservatório de Música",
    "Largo da Câmara", "Fonte das 4 Bicas", "Bairro São João",
    "Qta. da Seromana (Arrifana)", "EB 2,3 Dr. Abranches Ferrão",
    "E. S. de Turismo e Hotelaria", "R. José Camelo (Muito Menos)",
    "Av. 1º de Maio (Ascendente)", "Fisel", "Centro Escolar de Seia",
    "EB 2,3 Dr. Guilherme C. Carvalho", "Rotunda dos Martinhos",
    "Urbanização Martinhos", "Av. B. Voluntários / Av. 3 de Julho",
    "Instituto de Emprego",
]
R2_STARTS = ["08:00", "08:30", "09:00", "09:30", "12:00", "12:30", "13:00",
             "13:30", "14:00", "14:30", "15:00", "17:00", "17:30", "18:00", "18:30"]


def hm(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def fmt_minutes(mins):
    if mins < 0:
        raise ValueError(mins)
    return f"{mins // 60:02d}:{mins % 60:02d}"


def build():
    feed = G.Feed("SEIA")
    feed.agency("MS", "Município de Seia — Transportes Urbanos VAIeVEM",
                "https://cm-seia.pt/viver/mobilidade/vaievem")
    wd = {d for d in G.all_days() if d.weekday() < 5 and d not in G.HOLIDAYS}
    sch = G.school_days()
    feed.service("WD", wd)
    feed.service("SCHOOL", sch)

    stop_ids = {}

    def get_stop(name):
        if name in stop_ids:
            return stop_ids[name]
        q = QUERIES.get(name, name)
        la, lo = geocode(name, q)
        sid = "SEIA_" + re.sub(r"[^A-Za-z0-9]+", "_", unicodedata.normalize("NFD", name)
                               .encode("ascii", "ignore").decode()).strip("_")[:55]
        base = sid
        k = 1
        while sid in feed.stops and feed.stops[sid]["stop_name"] != name:
            k += 1
            sid = f"{base}_{k}"
        feed.stop(sid, name, la, lo)
        stop_ids[name] = sid
        return sid

    for nm in set(R1_ROWS) | set(R2_NAMES):
        get_stop(nm)

    # ------------------------------------------------ Route 1: Seia / São Romão
    feed.route("SEIA_CSR", "CSR", "Circuito Urbano — Seia / São Romão")
    for ci, start in enumerate(R1_STARTS):
        t0 = hm(start)
        seq = []
        if ci == 0:
            seq += [(R1_ROWS[0], -4), (R1_ROWS[1], -3), (R1_ROWS[2], -2), (R1_ROWS[3], -1)]
        seq.append((R1_ROWS[4], 0))
        if ci in R1_M67:
            seq += [(R1_ROWS[5], 1), (R1_ROWS[6], 2)]
        # rows 8..20 (indices 7..19)
        off8_20 = [4, 6, 7, 8, 9, 11, 12, 13, 14, 16, 17, 18, 19]
        for idx, off in zip(range(7, 20), off8_20):
            seq.append((R1_ROWS[idx], off))
        if ci in R1_M21_23_27_28:
            seq += [(R1_ROWS[20], 20), (R1_ROWS[21], 21), (R1_ROWS[22], 22)]
        seq += [(R1_ROWS[23], 23), (R1_ROWS[24], 24), (R1_ROWS[25], 26)]
        if ci in R1_M21_23_27_28:
            seq += [(R1_ROWS[26], 27), (R1_ROWS[27], 28)]
        seq += [(R1_ROWS[28], 29), (R1_ROWS[29], 30)]
        seq.append((R1_ROWS[4], 31))
        off31_38 = [32, 33, 34, 35, 36, 37, 38, 39]
        for idx, off in zip(range(30, 38), off31_38):
            seq.append((R1_ROWS[idx], off))
        seq += [(R1_ROWS[38], 41), (R1_ROWS[39], 42), (R1_ROWS[40], 43)]
        # wrap rows 1..5 (indices 0..4) back to HUB
        seq += [(R1_ROWS[0], 45), (R1_ROWS[1], 46), (R1_ROWS[2], 47),
                (R1_ROWS[3], 48), (R1_ROWS[4], 49)]
        feed.trip("SEIA_CSR", 0, "WD",
                  [(stop_ids[nm], fmt_minutes(t0 + off)) for nm, off in seq])

    # ------------------------------------------------ Route 2: Seia (school)
    feed.route("SEIA_CS", "CS", "Circuito Urbano — Seia (período escolar)")
    for ci, start in enumerate(R2_STARTS):
        t0 = hm(start)
        seq = []
        if ci == 0:
            seq += [(R2_NAMES[0], -3), (R2_NAMES[1], -2)]
        seq.append((R2_NAMES[2], 0))   # HUB top
        seq += [(R2_NAMES[3], 1), (R2_NAMES[4], 2), (R2_NAMES[5], 3),
                (R2_NAMES[6], 5), (R2_NAMES[7], 6), (R2_NAMES[8], 8),
                (R2_NAMES[9], 9), (R2_NAMES[10], 10), (R2_NAMES[11], 12),
                (R2_NAMES[12], 13),
                (R2_NAMES[0], 14), (R2_NAMES[1], 17), (R2_NAMES[13], 18),
                (R2_NAMES[2], 19), (R2_NAMES[14], 20), (R2_NAMES[15], 21),
                (R2_NAMES[16], 22), (R2_NAMES[17], 23), (R2_NAMES[18], 24),
                (R2_NAMES[19], 25), (R2_NAMES[20], 26), (R2_NAMES[2], 27)]
        feed.trip("SEIA_CS", 0, "SCHOOL",
                  [(stop_ids[nm], fmt_minutes(t0 + off)) for nm, off in seq])

    out_zip = os.path.join(OUT, "seia-vaievem.zip")
    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Município de Seia / VAIeVEM (imagens oficiais de horário)",
        "feed_publisher_url": "https://cm-seia.pt/viver/mobilidade/vaievem",
        "feed_lang": "pt",
        "feed_start_date": "20261230",
        "feed_end_date": "20271231",
        "feed_version": "2026-12-30-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://cm-seia.pt/viver/mobilidade/vaievem",
    }
    attr = [{"attribution_id": "SEIA", "agency_id": "MS",
             "organization_name": "Município de Seia — Transportes Urbanos VAIeVEM (recolha pessoal não oficial)",
             "attribution_url": "https://cm-seia.pt/viver/mobilidade/vaievem",
             "is_producer": 1, "is_operator": 0, "is_authority": 1}]
    stats = feed.write(out_zip, feed_info, attr)
    stats["approx_stops"] = [k for k, v in _cache.items() if v.get("approx")]
    with open(os.path.join(OUT, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print("WROTE", out_zip, stats)


if __name__ == "__main__":
    build()
