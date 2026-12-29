#!/usr/bin/env python3
"""Build personal (unofficial) GTFS for current Rodoviária do Alentejo PDF lines:
8902 Évora — Setúbal (16/08/2025), 8205 Arraiolos — Évora (09/11/2026) and
8975 Cabrela — Vendas Novas (01/04/2025)."""
import csv, io, json, os, re, sys, unicodedata, zipfile
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_rules as GR

OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)
FEED_START = date(2026, 12, 29)
FEED_END = date(2027, 12, 31)
HOLIDAYS = {
    date(2027, 1, 1), date(2027, 3, 26), date(2027, 4, 25), date(2027, 5, 1),
    date(2027, 5, 27), date(2027, 6, 10), date(2027, 8, 15), date(2027, 10, 5),
    date(2027, 11, 1), date(2027, 12, 1), date(2027, 12, 8), date(2027, 12, 25),
}
CARNIVAL_TUE = date(2027, 2, 9)

STOPS = {
    "Évora": (38.568300, -7.917904, "STePP Rodoviária do Alentejo — Évora Terminal Rodoviário"),
    "Montemor-O-Novo": (38.648393, -8.211791, "STePP Rodoviária do Alentejo — Montemor (Largo de São Francisco)"),
    "Cabrela (Cruzamento)": (38.649612, -8.361518, "STePP Rodoviária do Alentejo — Cabrela Cruztº. (linha 8902)"),
    "Fábrica MAN": (38.667989, -8.436464, "STePP Rodoviária do Alentejo — Fábrica MAN (linha 8902)"),
    "Vendas Novas": (38.674205, -8.457586, "STePP Rodoviária do Alentejo — Vendas Novas Terminal"),
    "Pegões (Cruzamento)": (38.683197, -8.607912, "STePP Rodoviária do Alentejo — Pegões Cruztº. (linha 8902)"),
    "Pegões (Estação)": (38.664939, -8.618426, "STePP Rodoviária do Alentejo — Pegões Est. - Gare (linha 8902)"),
    "Landeira": (38.594203, -8.648632, "STePP Rodoviária do Alentejo — Landeira (Largo Luís de Camões)"),
    "Águas Moura": (38.584018, -8.691184, "STePP Rodoviária do Alentejo — Águas Moura (linha 8902)"),
    "Setúbal": (38.525715, -8.889621, "STePP Rodoviária do Alentejo — Setúbal (Av. Dr. Manuel de Arriaga)"),
    # E205 Arraiolos — Évora (por Igrejinha)
    "Arraiolos": (38.722669, -7.984575, "STePP Rodoviária do Alentejo — Arraiolos (linha 8205)"),
    "Cerâmica": (38.740575, -7.947582, "STePP Rodoviária do Alentejo — Cerâmica (linha 8205)"),
    "Igrejinha": (38.709899, -7.897897, "STePP Rodoviária do Alentejo — Igrejinha (linha 8205)"),
    "Chaínha": (38.685273, -7.906215, "STePP Rodoviária do Alentejo — Monte Chainha (linha 8205)"),
    "Monte Oliveirinha": (38.641215, -7.941403, "STePP Rodoviária do Alentejo — Monte Oliveirinha (linha 8205)"),
    "Louredo": (38.621306, -7.927767, "STePP Rodoviária do Alentejo — Louredo (linha 8205)"),
    # E975 Cabrela — Vendas Novas
    "Cabrela": (38.599932, -8.460866, "STePP Rodoviária do Alentejo — Cabrela (linha 8975)"),
}


def sid(name):
    s = unicodedata.normalize("NFD", name)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return "RA_" + re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def write_csv(rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def main():
    data = json.load(open(os.path.join(ROOT, "raw", "rodoviaria-alentejo", "E902E_parsed.json")))
    # calendars / date sets
    util = set()
    d = FEED_START
    while d <= FEED_END:
        if d.weekday() < 5 and d not in HOLIDAYS and d != CARNIVAL_TUE:
            util.add(d)
        d += timedelta(days=1)
    util_ago = {x for x in util if x.month != 8}
    escolar = {x for x in util if x in GR.SCHOOL_DAYS}
    sabado = set()
    d = FEED_START
    while d <= FEED_END:
        if d.weekday() == 5 and d not in HOLIDAYS:
            sabado.add(d)
        d += timedelta(days=1)
    services = {
        "RA_UTIL": util,
        "RA_UTIL_AGO": util_ago,
        "RA_ESCOLAR": escolar,
        "RA_SABADO": sabado,
    }
    # Additional current lines: E205 (Arraiolos–Évora) and E975 (Cabrela–Vendas Novas)
    # School / non-school services; E205 excludes Évora municipal holiday (29 Jun)
    # and Easter Monday in the non-school period; E975 excludes Carnival Tuesday
    # (already excluded from `util`).
    e205_escolar = {d for d in escolar if d != date(2027, 6, 29)}
    nao_escolar = util - GR.SCHOOL_DAYS
    e205_nao = {d for d in nao_escolar if d not in (date(2027, 3, 29), date(2027, 6, 29))}
    e975_escolar = set(escolar)
    e975_nao = set(nao_escolar)
    services.update({
        "RA_E205_ESC": e205_escolar, "RA_E205_NAO": e205_nao,
        "RA_E975_ESC": e975_escolar, "RA_E975_NAO": e975_nao,
    })

    cal_rows, cd_rows = [], []
    for svc, dates in services.items():
        mask = {x.weekday() for x in dates}
        start, end = min(dates), max(dates)
        cal_rows.append({
            "service_id": svc,
            **{w: int(i in mask) for i, w in enumerate(["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"])},
            "start_date": start.strftime("%Y%m%d"), "end_date": end.strftime("%Y%m%d"),
        })
        d = start
        while d <= end:
            if d.weekday() in mask and d not in dates:
                cd_rows.append({"service_id": svc, "date": d.strftime("%Y%m%d"), "exception_type": "2"})
            d += timedelta(days=1)

    route_rows = [
        {"route_id": "RA_8902", "agency_id": "RA", "route_short_name": "8902",
         "route_long_name": "Linha 8902 — Évora — Setúbal", "route_type": 3},
        {"route_id": "RA_8205", "agency_id": "RA", "route_short_name": "8205",
         "route_long_name": "Linha 8205 — Arraiolos — Évora (por Igrejinha)", "route_type": 3},
        {"route_id": "RA_8975", "agency_id": "RA", "route_short_name": "8975",
         "route_long_name": "Linha 8975 — Cabrela — Vendas Novas", "route_type": 3},
    ]
    trip_rows, st_rows, used = [], [], set()
    meta = data
    for direction, key, notes_key in [(0, "top_trips", "top_notes"), (1, "bot_trips", "bot_notes")]:
        notes = meta[notes_key]
        for tr in meta[key]:
            col = tr["col"]
            if col in notes["saturday"]:
                svc = "RA_SABADO"
            elif col in notes.get("b_school", []):
                svc = "RA_ESCOLAR"
            elif col in notes.get("a_no_august", []):
                svc = "RA_UTIL_AGO"
            else:
                svc = "RA_UTIL"
            tid = f"RA_8902_{'G' if direction == 0 else 'R'}_{col+1:02d}"
            dest = tr["stops"][-1]["stop"]
            trip_rows.append({"route_id": "RA_8902", "service_id": svc, "trip_id": tid,
                              "trip_headsign": dest, "direction_id": direction})
            for seq, s in enumerate(tr["stops"]):
                used.add(s["stop"])
                st_rows.append({
                    "trip_id": tid, "arrival_time": s["arrival"] + ":00",
                    "departure_time": s["departure"] + ":00",
                    "stop_id": sid(s["stop"]), "stop_sequence": seq,
                })
    # E205 Arraiolos — Évora (por Igrejinha), PDF effective 2026-11-09
    e205_out = ["Arraiolos", "Cerâmica", "Igrejinha", "Chaínha", "Monte Oliveirinha", "Louredo", "Évora"]
    e205_ret = list(reversed(e205_out))
    # school rows: outbound 06:45..07:30; return 08:15..? and 20:00..19:15
    # In the PDF the two directions share rows:
    # outbound: 06:45,06:51,07:00,07:06,07:16,07:20,07:30
    # return columns: 08:15,08:09,08:00,-,-,-,- (first trip) and 20:00,19:54,19:45,19:39,19:29,19:25,19:15 (second trip)
    e205_school_out = [
        ("06:45", "06:51", "07:00", "07:06", "07:16", "07:20", "07:30"),
    ]
    e205_school_ret = [
        (None, None, None, None, "08:00", "08:09", "08:15"),
        ("19:15", "19:25", "19:29", "19:39", "19:45", "19:54", "20:00"),
    ]
    e205_nonschool_out = [
        ("06:45", "06:51", "07:00", "07:06", "07:16", "07:20", "07:30"),
        ("18:30", "18:36", "18:45", "18:51", "19:01", "19:05", "19:15"),
    ]
    e205_nonschool_ret = [
        ("07:30", "07:40", "07:44", "07:54", "08:00", "08:09", "08:15"),
        ("19:15", "19:25", "19:29", "19:39", "19:45", "19:54", "20:00"),
    ]
    tn = 0
    def add_route_trips(rid, svc, names, rows, direction, prefix):
        nonlocal tn
        for row in rows:
            served = [(n, t) for n, t in zip(names, row) if t]
            if len(served) < 2:
                continue
            tn += 1
            tid = f"{prefix}_T{tn:04d}"
            trip_rows.append({"route_id": rid, "service_id": svc, "trip_id": tid,
                              "trip_headsign": served[-1][0], "direction_id": direction})
            for seq, (n, t) in enumerate(served):
                used.add(n)
                st_rows.append({"trip_id": tid, "arrival_time": t + ":00", "departure_time": t + ":00",
                                "stop_id": sid(n), "stop_sequence": seq})
    for svc, rows in [("RA_E205_ESC", e205_school_out), ("RA_E205_NAO", e205_nonschool_out)]:
        add_route_trips("RA_8205", svc, e205_out, rows, 0, "RA_8205_G")
    for svc, rows in [("RA_E205_ESC", e205_school_ret), ("RA_E205_NAO", e205_nonschool_ret)]:
        add_route_trips("RA_8205", svc, e205_ret, rows, 1, "RA_8205_R")
    # E975 Cabrela — Vendas Novas, PDF effective 2025-04-01
    for svc, fwd, rev in [
        ("RA_E975_ESC", ("07:05", "07:19"), ("19:40", "19:54")),
        ("RA_E975_NAO", ("06:00", "06:14"), ("18:40", "18:54")),
    ]:
        add_route_trips("RA_8975", svc, ["Cabrela", "Vendas Novas"], [fwd], 0, "RA_8975_G")
        add_route_trips("RA_8975", svc, ["Vendas Novas", "Cabrela"], [rev], 1, "RA_8975_R")
    stop_rows = []
    for name in sorted(used):
        lat, lon, src = STOPS[name]
        stop_rows.append({"stop_id": sid(name), "stop_name": name, "stop_lat": f"{lat:.6f}",
                          "stop_lon": f"{lon:.6f}", "stop_code": "", "stop_desc": src})

    url = "https://www.rodalentejo.pt/html/servicos.asp"
    agency = [{"agency_id": "RA", "agency_name": "Rodoviária do Alentejo, S.A.",
               "agency_url": "https://www.rodalentejo.pt/", "agency_timezone": "Europe/Lisbon", "agency_lang": "pt"}]
    attributions = [{"attribution_id": "RA_SRC", "agency_id": "RA",
                     "organization_name": "Rodoviária do Alentejo, S.A.", "attribution_url": url,
                     "is_producer": 1, "is_operator": 1, "is_authority": 0}]
    feed_info = [{
        "feed_publisher_name": "Recolha pessoal não oficial — Rodoviária do Alentejo (linhas 8902, 8205 e 8975; PDFs oficiais)",
        "feed_publisher_url": url, "feed_lang": "pt",
        "feed_start_date": FEED_START.strftime("%Y%m%d"), "feed_end_date": FEED_END.strftime("%Y%m%d"),
        "feed_version": "2026-12-29-recolha-pessoal-nao-oficial", "feed_contact_url": url,
    }]
    files = {
        "agency.txt": write_csv(agency, ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang"]),
        "stops.txt": write_csv(stop_rows, ["stop_id", "stop_name", "stop_lat", "stop_lon", "stop_code", "stop_desc"]),
        "routes.txt": write_csv(route_rows, ["route_id", "agency_id", "route_short_name", "route_long_name", "route_type"]),
        "trips.txt": write_csv(trip_rows, ["route_id", "service_id", "trip_id", "trip_headsign", "direction_id"]),
        "stop_times.txt": write_csv(st_rows, ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"]),
        "calendar.txt": write_csv(cal_rows, ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"]),
        "calendar_dates.txt": write_csv(cd_rows, ["service_id", "date", "exception_type"]),
        "attributions.txt": write_csv(attributions, ["attribution_id", "agency_id", "organization_name", "attribution_url", "is_producer", "is_operator", "is_authority"]),
        "feed_info.txt": write_csv(feed_info, ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version", "feed_contact_url"]),
    }
    zp = os.path.join(OUT, "rodoviaria-alentejo.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, content in files.items():
            z.writestr(fn, content)
    stats = {"routes": len(route_rows), "trips": len(trip_rows), "stops": len(stop_rows),
             "stop_times": len(st_rows), "services": len(cal_rows),
             "service_dates": {k: len(v) for k, v in services.items()}}
    print("wrote", zp, stats)
    json.dump(stats, open(os.path.join(OUT, "stats_rodoviaria_alentejo.json"), "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
