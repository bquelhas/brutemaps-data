#!/usr/bin/env python3
"""Build personal unofficial GTFS for STUB Bragança urban lines U1-U3 from raw/ capture."""
import csv, json, os, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
OUT = os.path.join(ROOT, "out", "braganca")
ZIP = os.path.join(ROOT, "braganca.zip")
START, END = "20261229", "20270831"  # platform planned window observed 2026-12-30
# Portuguese national holidays on weekdays within [START, END]
HOLIDAY_EXCEPTIONS = ["20270101", "20270326", "20270610"]

ROUTE_LONG = {
    "1": "Linha Verde – Circular (Estação Rodoviária)",
    "2": "Linha Amarela – Circular (Estação Rodoviária)",
    "3": "Linha Vermelha – Circular (Estação Rodoviária)",
}
ROUTE_TEXT_COLOR = {"1": "FFFFFF", "2": "000000", "3": "FFFFFF"}
# Official platform labels in ALL CAPS -> mixed case (GTFS recommended field case; same stop)
STOP_NAME_FIX = {
    "AVENIDA CIDADE DE ZAMORA": "Avenida Cidade de Zamora",
    "ROTUNDA DO PASTOR": "Rotunda do Pastor",
}

def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def main():
    routes = json.load(open(os.path.join(RAW, "routes.json"), encoding="utf-8"))
    stops = json.load(open(os.path.join(RAW, "stops.json"), encoding="utf-8"))
    shapes = json.load(open(os.path.join(RAW, "shapes.json"), encoding="utf-8"))
    schedules = json.load(open(os.path.join(RAW, "schedules.json"), encoding="utf-8"))
    meta = json.load(open(os.path.join(RAW, "metadata.json"), encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    for fn in os.listdir(OUT):
        os.remove(os.path.join(OUT, fn))

    def sid_gtfs(n):
        return f"STUB_{int(n):03d}"

    # agency.txt
    write_csv("agency.txt",
              ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang"],
              [["STUB", "STUB — Serviço de Transportes Urbanos de Bragança (Município de Bragança)",
                "https://bus.cm-braganca.pt/", "Europe/Lisbon", "pt"]])

    # stops.txt (only stops used by U1-U3)
    used = set()
    for rid, r in routes.items():
        for st in r["stops"]:
            used.add(str(st["stop_id"]))
    stop_rows = []
    for sid in sorted(used, key=int):
        st = stops[sid]
        if st["lat"] is None or st["lon"] is None:
            raise RuntimeError(f"missing coordinates for stop {sid}")
        name = STOP_NAME_FIX.get(st["name"], st["name"])
        stop_rows.append([sid_gtfs(sid), st.get("code") or "", name, st["lat"], st["lon"], 0])
    write_csv("stops.txt",
              ["stop_id", "stop_code", "stop_name", "stop_lat", "stop_lon", "location_type"],
              stop_rows)

    # routes.txt
    route_rows = []
    for rid in sorted(routes, key=int):
        r = routes[rid]
        color = r["color"].strip("#").upper()
        route_rows.append([r["code"], "STUB", r["code"], ROUTE_LONG[rid],
                           "Recolha pessoal não oficial dos horários públicos do STUB em bus.cm-braganca.pt (2026-12-30); linha urbana circular.",
                           3, color, ROUTE_TEXT_COLOR[rid]])
    write_csv("routes.txt",
              ["route_id", "agency_id", "route_short_name", "route_long_name", "route_desc",
               "route_type", "route_color", "route_text_color"],
              route_rows)

    # calendar.txt + calendar_dates.txt
    write_csv("calendar.txt",
              ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday",
               "saturday", "sunday", "start_date", "end_date"],
              [["WD", 1, 1, 1, 1, 1, 0, 0, START, END]])
    write_csv("calendar_dates.txt", ["service_id", "date", "exception_type"],
              [["WD", d, 2] for d in HOLIDAY_EXCEPTIONS])

    # trips.txt + stop_times.txt
    trips = []
    stop_times = []
    shape_rows = []
    ntrips = None
    for rid in sorted(routes, key=int):
        r = routes[rid]
        code = r["code"]
        sched = schedules[rid]
        n = len(r["stops"])
        counts = []
        times_by_idx = {}
        for idx in range(n):
            entry = sched.get(str(idx))
            if not entry or entry.get("status") or "times" not in entry:
                raise RuntimeError(f"missing schedule {rid} idx {idx}: {entry}")
            times_by_idx[idx] = entry["times"]
            counts.append(len(entry["times"]))
        if len(set(counts)) != 1:
            raise RuntimeError(f"inconsistent trip counts {rid}: {counts}")
        nt = counts[0]
        if ntrips is None:
            ntrips = nt
        if nt != ntrips:
            raise RuntimeError("routes have different trip counts")
        shape_id = f"{code}_shape"
        for k in range(nt):
            trip_id = f"{code}_{k+1:02d}"
            trips.append([trip_id, code, "WD", "Estação Rodoviária de Bragança", 0, shape_id])
            prev = None
            for idx, st in enumerate(r["stops"]):
                t = times_by_idx[idx][k]
                h, m = t.split(":")
                mins = int(h) * 60 + int(m)
                if prev is not None and mins < prev:
                    raise RuntimeError(f"decreasing time {rid} {trip_id} idx {idx}")
                prev = mins
                stop_times.append([trip_id, f"{h}:{m}:00", f"{h}:{m}:00",
                                   sid_gtfs(st["stop_id"]), idx + 1, 1])
        pts = shapes[str(rid)]["points"]
        cleaned = []
        for p in pts:
            if cleaned and abs(cleaned[-1][0] - p["dLat"]) < 1e-9 and abs(cleaned[-1][1] - p["dLong"]) < 1e-9:
                continue
            cleaned.append((p["dLat"], p["dLong"]))
        for seq, (lat, lon) in enumerate(cleaned, start=1):
            shape_rows.append([shape_id, lat, lon, seq])

    write_csv("trips.txt",
              ["trip_id", "route_id", "service_id", "trip_headsign", "direction_id", "shape_id"],
              trips)
    write_csv("stop_times.txt",
              ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence", "timepoint"],
              stop_times)
    write_csv("shapes.txt",
              ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"],
              shape_rows)

    # feed_info.txt
    write_csv("feed_info.txt",
              ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date",
               "feed_end_date", "feed_version", "feed_contact_url"],
              [["Recolha pessoal não oficial (horários públicos STUB Bragança)",
                "https://bus.cm-braganca.pt/", "pt", START, END, "2026-12-30",
                "https://www.cm-braganca.pt/servicos-e-informacoes/logistica-e-mobilidade/mobilidade/stub-servico-de-transportes-urbanos-de-braganca"]])

    # attributions.txt
    write_csv("attributions.txt",
              ["attribution_id", "agency_id", "organization_name", "is_producer",
               "is_operator", "is_authority", "attribution_url"],
              [["ATT_STUB", "STUB",
                "STUB — Serviço de Transportes Urbanos de Bragança / Município de Bragança",
                0, 1, 1, "https://bus.cm-braganca.pt/"]])

    # zip
    if os.path.exists(ZIP):
        os.remove(ZIP)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(OUT)):
            if fn.endswith(".txt"):
                z.write(os.path.join(OUT, fn), fn)

    summary = {
        "routes": len(routes),
        "stops": len(used),
        "trips": len(trips),
        "stop_times": len(stop_times),
        "shape_points": len(shape_rows),
        "start_date": START,
        "end_date": END,
        "holiday_exceptions": HOLIDAY_EXCEPTIONS,
        "reference_weekday": meta["reference_weekday"],
        "trips_per_route": ntrips,
    }
    json.dump(summary, open(os.path.join(ROOT, "data", "feed_summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False))

if __name__ == "__main__":
    main()
