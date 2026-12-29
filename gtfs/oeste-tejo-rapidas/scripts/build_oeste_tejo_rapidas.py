#!/usr/bin/env python3
"""Build a partial personal (unofficial) GTFS feed for the current RDO/RodoLezíria
Rápidas timetables extracted from the official PDFs in pdf/rdo and pdf/tejo:
Rápida Verde, Azul, Rosa, Laranja and Vermelha.
"""
import csv, io, json, os, re, sys, unicodedata, zipfile
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)

FEED_START = date(2026, 12, 29)
FEED_END = date(2027, 12, 31)
HOLIDAYS = {
    date(2027, 1, 1), date(2027, 3, 26), date(2027, 4, 25), date(2027, 5, 1),
    date(2027, 5, 27), date(2027, 6, 10), date(2027, 8, 15), date(2027, 10, 5),
    date(2027, 11, 1), date(2027, 12, 1), date(2027, 12, 8), date(2027, 12, 25),
}

# canonical stop -> (lat, lon, source)
STOPS = {
    "Caldas da Rainha (Terminal)": (39.406175, -9.134227, "STePP/RDO Caldas da Rainha (Terminal)"),
    "Caldas da Rainha (Expoeste)": (39.412792, -9.145614, "STePP/RDO Expoeste (Rápida)"),
    "Óbidos": (39.359141, -9.157408, "STePP/RDO Óbidos (Rua do Mercado)"),
    "Bombarral": (39.266072, -9.155194, "STePP/RDO Bombarral (Terminal Rodoviário)"),
    "Lisboa (Campo Grande)": (38.760262, -9.158486, "STePP/RDO Terminal Campo Grande"),
    "Cadaval": (39.240483, -9.103556, "STePP/RDO Cadaval (Av. Dr. Francisco Sá Carneiro)"),
    "Alcobaça": (39.550169, -8.975556, "STePP/RDO Terminal Rodoviário Alcobaça"),
    "Nazaré": (39.596724, -9.068757, "STePP/RDO Terminal Nazaré"),
    "Peniche (Gare)": (39.360301, -9.375065, "STePP/RDO Gare R.T. Peniche"),
    "Peniche (Tribunal)": (39.360980, -9.379971, "STePP/RDO Peniche Tribunal"),
    "Geraldes": (39.315161, -9.329303, "STePP/RDO Geraldes (Largo Nossa Sra. da Conceição)"),
    "Alto do Veríssimo": (39.301295, -9.318277, "STePP/RDO Alto do Veríssimo (N247)"),
    "Praia da Areia Branca": (39.266052, -9.329995, "STePP/RDO Praia da Areia Branca (Av. do Paimogo)"),
    "Lourinhã": (39.241582, -9.309391, "STePP/RDO Terminal Rodoviário Lourinhã"),
    "Marteleira": (39.212725, -9.283954, "STePP/RDO Marteleira (N8-2)"),
    "Carrasqueira": (39.193640, -9.274532, "STePP/RDO Carrasqueira (Av. da República)"),
    "Alfeizerão": (39.499694, -9.102695, "STePP/RDO Alfeizerão (Rua 25 de Abril, centro)"),
    "São Martinho do Porto": (39.513531, -9.133591, "OSM/Nominatim São Martinho do Porto"),
    "Famalicão": (39.536887, -9.082770, "STePP/RDO Famalicão (Rua Heróis do Ultramar)"),
    "Valado dos Frades": (39.584140, -9.022830, "STePP/RDO Valado dos Frades (Praça 25 de Abril)"),
    "Leiria (IPL)": (39.737285, -8.811284, "OSM/Nominatim Instituto Politécnico de Leiria"),
    "Leiria (Capuchos)": (39.742574, -8.811356, "STePP/RDO Leiria (Capuchos)"),
    "Leiria Gare": (39.745491, -8.805441, "STePP/RDO Leiria (Gare)"),
    "Alpiarça": (39.259935, -8.584514, "OSM/Nominatim Alpiarça (centro, aprox.)"),
    "Almeirim": (39.206992, -8.621374, "STePP/RDO Almeirim (Praça Francisco Henriques)"),
    "Santarém": (39.236073, -8.687618, "STePP/RDO Terminal Santarém"),
    "Cartaxo": (39.161946, -8.786322, "OSM/Nominatim Cartaxo (centro, aprox.)"),
    "Rio Maior": (39.342791, -8.932426, "STePP/RDO Rio Maior (Terminal Novo)"),
    "Vale Judeus (X)": (39.230819, -8.958991, "OSM/Nominatim Bairro dos Funcionários de Vale de Judeus (aprox.)"),
    "Alcoentre": (39.208433, -8.958494, "STePP/RDO Alcoentre (Rua Conselheiro Arouca)"),
    "Gare do Oriente": (38.767819, -9.099221, "OSM/Nominatim Gare do Oriente, Lisboa"),
}

ALIASES = {
    "Caldas da Rainha": "Caldas da Rainha (Terminal)",
}


def canon(name):
    return ALIASES.get(name, name)


def sid(name):
    s = unicodedata.normalize("NFD", name)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return "OE_" + re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def write_csv(rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def to_min(t):
    h, m = map(int, t.split(":"))
    return h * 60 + m


def norm_trip(stops):
    """Make times non-decreasing across midnight by adding 24h after wrap."""
    out = []
    offset = 0
    prev = None
    for s in stops:
        m = to_min(s["time"]) + offset
        if prev is not None and m < prev:
            offset += 24 * 60
            m = to_min(s["time"]) + offset
        prev = m
        hh, mm = divmod(m, 60)
        out.append({"stop": canon(s["stop"]), "arrival": f"{hh:02d}:{mm:02d}:00",
                    "departure": f"{hh:02d}:{mm:02d}:00"})
    return out


def make_service(dates, svc, cal_rows, cd_rows):
    dates = sorted(d for d in dates if FEED_START <= d <= FEED_END)
    mask = {d.weekday() for d in dates}
    start, end = dates[0], dates[-1]
    cal_rows.append({
        "service_id": svc,
        **{w: int(i in mask) for i, w in enumerate(["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"])},
        "start_date": start.strftime("%Y%m%d"), "end_date": end.strftime("%Y%m%d"),
    })
    active = set(dates)
    d = start
    while d <= end:
        if d.weekday() in mask and d not in active:
            cd_rows.append({"service_id": svc, "date": d.strftime("%Y%m%d"), "exception_type": "2"})
        d += timedelta(days=1)


def main():
    # services
    util = set()
    fds = set()
    d = FEED_START
    while d <= FEED_END:
        if d.weekday() < 5 and d not in HOLIDAYS:
            util.add(d)
        if d.weekday() >= 5 or d in HOLIDAYS:
            fds.add(d)
        d += timedelta(days=1)
    noturno = set()
    d = FEED_START
    while d <= FEED_END:
        if d.weekday() in (1, 2, 3, 4, 5) and d not in HOLIDAYS and (d - timedelta(days=1)) not in HOLIDAYS:
            noturno.add(d)
        d += timedelta(days=1)
    cal_rows, cd_rows = [], []
    make_service(util, "OE_UTIL", cal_rows, cd_rows)
    make_service(fds, "OE_FDS", cal_rows, cd_rows)
    make_service(noturno, "OE_NOTURNO", cal_rows, cd_rows)

    agencies = [
        {"agency_id": "RDO", "agency_name": "Rodoviária do Oeste, Lda.", "agency_url": "https://rodoviariadooeste.pt/",
         "agency_timezone": "Europe/Lisbon", "agency_lang": "pt"},
        {"agency_id": "RT", "agency_name": "RodoLezíria — Transportes Rodoviários de Passageiros, Unipessoal, Lda. (Grupo Rodoviária do Tejo)",
         "agency_url": "https://rodoleziria.pt/", "agency_timezone": "Europe/Lisbon", "agency_lang": "pt"},
    ]
    attributions = [
        {"attribution_id": "RDO_SRC", "agency_id": "RDO", "organization_name": "Rodoviária do Oeste, Lda.",
         "attribution_url": "https://rodoviariadooeste.pt/", "is_producer": 1, "is_operator": 1, "is_authority": 0},
        {"attribution_id": "RT_SRC", "agency_id": "RT", "organization_name": "RodoLezíria / Grupo Rodoviária do Tejo",
         "attribution_url": "https://rodoleziria.pt/", "is_producer": 1, "is_operator": 1, "is_authority": 0},
    ]

    route_defs = [
        ("verde", "RDO", "RDO_RV", "RV", "Rápida Verde — Caldas da Rainha — Lisboa (Campo Grande)"),
        ("azul", "RDO", "RDO_RA", "RA", "Rápida Azul — Peniche — Lisboa (Campo Grande)"),
        ("rosa", "RDO", "RDO_RR", "RR", "Rápida Rosa — Caldas da Rainha — Leiria"),
        ("laranja", "RT", "RT_RL", "RL", "Rápida Laranja — Alpiarça/Almeirim/Santarém — Lisboa (Campo Grande)"),
        ("vermelha", "RT", "RT_RVM", "RVM", "Rápida Vermelha — Rio Maior — Lisboa (Campo Grande)"),
    ]
    routes, trips, st_rows = [], [], []
    used = set()
    tn = 0
    for fname, ag, rid, short, long in route_defs:
        data = json.load(open(os.path.join(ROOT, "raw", "oeste-tejo", fname + ".json")))
        routes.append({"route_id": rid, "agency_id": ag, "route_short_name": short,
                       "route_long_name": long, "route_type": 3})
        for key, trip_list in data["trips"].items():
            direction = 0 if key.endswith("_out") else 1
            for idx, raw_stops in enumerate(trip_list):
                stops = norm_trip(raw_stops)
                if len(stops) < 2:
                    continue
                if key.startswith("wd"):
                    svc = "OE_UTIL"
                else:
                    svc = "OE_FDS"
                if fname == "azul" and key == "wd_ret" and raw_stops[0]["time"] == "00:30":
                    svc = "OE_NOTURNO"
                tn += 1
                tid = f"{rid}_T{tn:04d}"
                dest = stops[-1]["stop"]
                trips.append({"route_id": rid, "service_id": svc, "trip_id": tid,
                              "trip_headsign": dest, "direction_id": direction})
                for seq, s in enumerate(stops):
                    used.add(s["stop"])
                    st_rows.append({"trip_id": tid, "arrival_time": s["arrival"],
                                    "departure_time": s["departure"], "stop_id": sid(s["stop"]),
                                    "stop_sequence": seq})
    missing = used - set(STOPS)
    if missing:
        raise KeyError(f"missing stop coords: {missing}")
    stop_rows = [{"stop_id": sid(n), "stop_name": n, "stop_lat": f"{STOPS[n][0]:.6f}",
                  "stop_lon": f"{STOPS[n][1]:.6f}", "stop_code": "", "stop_desc": STOPS[n][2]}
                 for n in sorted(used)]
    url = "https://rodoviariadooeste.pt/"
    feed_info = [{
        "feed_publisher_name": "Recolha pessoal não oficial — RDO / RodoLezíria Rápidas (PDFs oficiais)",
        "feed_publisher_url": url, "feed_lang": "pt",
        "feed_start_date": FEED_START.strftime("%Y%m%d"), "feed_end_date": FEED_END.strftime("%Y%m%d"),
        "feed_version": "2026-12-29-recolha-pessoal-nao-oficial", "feed_contact_url": url,
    }]
    files = {
        "agency.txt": write_csv(agencies, ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang"]),
        "stops.txt": write_csv(stop_rows, ["stop_id", "stop_name", "stop_lat", "stop_lon", "stop_code", "stop_desc"]),
        "routes.txt": write_csv(routes, ["route_id", "agency_id", "route_short_name", "route_long_name", "route_type"]),
        "trips.txt": write_csv(trips, ["route_id", "service_id", "trip_id", "trip_headsign", "direction_id"]),
        "stop_times.txt": write_csv(st_rows, ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"]),
        "calendar.txt": write_csv(cal_rows, ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"]),
        "calendar_dates.txt": write_csv(cd_rows, ["service_id", "date", "exception_type"]),
        "attributions.txt": write_csv(attributions, ["attribution_id", "agency_id", "organization_name", "attribution_url", "is_producer", "is_operator", "is_authority"]),
        "feed_info.txt": write_csv(feed_info, ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version", "feed_contact_url"]),
    }
    zp = os.path.join(OUT, "oeste-tejo-rapidas.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, content in files.items():
            z.writestr(fn, content)
    stats = {"routes": len(routes), "trips": len(trips), "stops": len(stop_rows),
             "stop_times": len(st_rows), "services": len(cal_rows)}
    print("wrote", zp, stats)
    json.dump(stats, open(os.path.join(OUT, "stats_oeste_tejo_rapidas.json"), "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
