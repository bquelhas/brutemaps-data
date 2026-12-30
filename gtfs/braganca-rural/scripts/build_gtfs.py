#!/usr/bin/env python3
"""Build personal unofficial GTFS for STUB Bragança rural lines R1-R7, R9-R14 and LI
from raw/ capture of the bus.cm-braganca.pt platform.

Each rural route has two platform line sequences (11 = outbound, 12 = return).
Schedules were captured for the reference week 2027-01-04..2027-01-10 and are
published as Monday-Sunday services over 2026-12-29..2027-08-31.
"""
import csv, json, os, zipfile, datetime
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
OUT = os.path.join(ROOT, "out", "braganca-rural")
ZIP = os.path.join(ROOT, "braganca-rural.zip")
START = datetime.date(2027, 1, 4)
END = datetime.date(2027, 8, 31)
REF_DATES = ["2027-01-04","2027-01-05","2027-01-06","2027-01-07","2027-01-08","2027-01-09","2027-01-10"]
HOLIDAYS = {datetime.date(2027, 1, 1), datetime.date(2027, 3, 26), datetime.date(2027, 6, 10)}
WD_NAMES = ["monday","tuesday","wednesday","thursday","friday","saturday","sunday"]
SERVICE = {i: f"WD_{WD_NAMES[i].upper()}" for i in range(7)}

ROUTE_LONG = {
    "R1": "Rural Bragança – Rebordãos",
    "R2": "Rural Bragança – Castrelos",
    "R3": "Rural Bragança – Alfaião",
    "R4": "Rural Bragança – Gondesende",
    "R5": "Rural Bragança – Rio de Onor",
    "R6": "Rural Bragança – Terroso",
    "R7": "Rural Bragança – Portelo",
    "R9": "Rural Bragança – Serapicos",
    "R10": "Rural Bragança – Sanceriz",
    "R11": "Rural Bragança – Sendas",
    "R12": "Rural Bragança – Laviados",
    "R13": "Rural Bragança – Pombares",
    "R14": "Rural Bragança – Refóios",
    "LI": "Zona Industrial Baçal",
}
STOP_NAME_FIX = {
    "AVENIDA CIDADE DE ZAMORA": "Avenida Cidade de Zamora",
    "ROTUNDA DO PASTOR": "Rotunda do Pastor",
    "RETA REBORDÃOS 3": "Reta de Rebordãos 3",
    "RETA DA MOSCA 2": "Reta da Mosca 2",
}

def write_csv(name, header, rows):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def parse_t(t):
    h,m = t.split(":")
    return int(h)*60 + int(m)

def main():
    routes = json.load(open(os.path.join(RAW, "routes.json"), encoding="utf-8"))
    stops = json.load(open(os.path.join(RAW, "stops.json"), encoding="utf-8"))
    shapes = json.load(open(os.path.join(RAW, "shapes.json"), encoding="utf-8"))
    schedules = json.load(open(os.path.join(RAW, "schedules.json"), encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    for fn in os.listdir(OUT):
        os.remove(os.path.join(OUT, fn))

    used_stop_ids = set()
    trips, stop_times, shape_rows, warnings = [], [], [], []
    trip_seq = defaultdict(int)

    # services calendar (one per weekday) over platform window; national holidays removed
    cal_rows, caldate_rows = [], []
    dates_by_wd = defaultdict(list)
    d = START
    while d <= END:
        if d not in HOLIDAYS:
            dates_by_wd[d.weekday()].append(d)
        d += datetime.timedelta(days=1)
    for wd in range(7):
        ds = dates_by_wd[wd]
        if not ds: continue
        start, end = ds[0], ds[-1]
        flags = [1 if i == wd else 0 for i in range(7)]
        cal_rows.append([SERVICE[wd]] + flags + [start.strftime("%Y%m%d"), end.strftime("%Y%m%d")])
        cur = start
        while cur <= end:
            if cur.weekday() == wd and cur in HOLIDAYS:
                caldate_rows.append([SERVICE[wd], cur.strftime("%Y%m%d"), 2])
            cur += datetime.timedelta(days=1)
    # also represent removed national holidays as explicit removals for their weekday service
    for h in sorted(HOLIDAYS):
        caldate_rows.append([SERVICE[h.weekday()], h.strftime("%Y%m%d"), 2])
    seen_cd = set()
    caldate_rows = [r for r in caldate_rows if not (tuple(r) in seen_cd or seen_cd.add(tuple(r)))]

    for rid in sorted(routes, key=lambda x: (routes[x]["code"])):
        r = routes[rid]
        code = r["code"]
        for ln in sorted(r["lines"], key=int):
            stops_line = r["lines"][ln]
            if not stops_line: continue
            # trips by weekday
            for wd, ds in enumerate(REF_DATES):
                dsched = schedules[rid].get(ds, {}).get(ln, {})
                if not dsched: continue
                nt = None
                counts = {}
                for idx in range(len(stops_line)):
                    entry = dsched.get(str(idx))
                    times = entry.get("times", []) if entry else []
                    counts[idx] = times
                    if times:
                        if nt is None: nt = len(times)
                        elif len(times) != nt:
                            warnings.append(f"{rid}/{ln}/{ds} idx{idx} has {len(times)} times vs {nt}")
                if nt is None or nt == 0: continue
                # build trips k=0..nt-1; require all stops have time at k (or report)
                for k in range(nt):
                    seq = []
                    for idx, st in enumerate(stops_line):
                        times = counts.get(idx, [])
                        if k >= len(times):
                            raise RuntimeError(f"missing time {rid} {ln} {ds} idx{idx} k{k}/{nt}: {times}")
                        seq.append((st["stop_id"], st["name"], times[k]))
                    # enforce non-decreasing; if decreasing, treat as source anomaly -> fail for review
                    prev = -1
                    for _, nm, t in seq:
                        mins = parse_t(t)
                        if mins < prev:
                            raise RuntimeError(f"decreasing time {rid} {ln} {ds} {nm} {t}")
                        prev = mins
                    trip_seq[(code, ln, wd)] += 1
                    tid = f"{code}_{ln}_{WD_NAMES[wd][:3].upper()}_{trip_seq[(code,ln,wd)]:02d}"
                    dest = seq[-1][1]
                    shape_id = f"{code}_{ln}_shape"
                    trips.append([tid, code, SERVICE[wd], f"{r['name']} — {dest}", 0 if ln == "11" else 1, shape_id])
                    for i, (sid, nm, t) in enumerate(seq, 1):
                        used_stop_ids.add(str(sid))
                        stop_times.append([tid, f"{t}:00", f"{t}:00", f"BRG_{int(sid):03d}", i, 1])
            # shapes (one per route/line)
            skey = f"{rid}_{ln}"
            if skey not in shapes or not shapes[skey].get("points"):
                raise RuntimeError(f"missing shape {skey}")
            shape_id = f"{code}_{ln}_shape"
            cleaned = []
            for p in shapes[skey]["points"]:
                lat, lon = p["dLat"], p["dLong"]
                if cleaned and abs(cleaned[-1][0]-lat) < 1e-9 and abs(cleaned[-1][1]-lon) < 1e-9:
                    continue
                cleaned.append((lat, lon))
            for seqno, (lat, lon) in enumerate(cleaned, 1):
                shape_rows.append([shape_id, lat, lon, seqno])

    # agency
    write_csv("agency.txt", ["agency_id","agency_name","agency_url","agency_timezone","agency_lang"],
              [["STUB","STUB — Serviço de Transportes Urbanos de Bragança (Município de Bragança)",
                "https://bus.cm-braganca.pt/","Europe/Lisbon","pt"]])
    # stops
    stop_rows = []
    for sid in sorted(used_stop_ids, key=int):
        st = stops[sid]
        if st["lat"] is None or st["lon"] is None:
            raise RuntimeError(f"missing coords for stop {sid}")
        name = STOP_NAME_FIX.get(st["name"], st["name"])
        stop_rows.append([f"BRG_{int(sid):03d}", st.get("code") or "", name, st["lat"], st["lon"], 0])
    write_csv("stops.txt", ["stop_id","stop_code","stop_name","stop_lat","stop_lon","location_type"], stop_rows)
    # routes
    route_rows = []
    for rid in sorted(routes, key=lambda x: routes[x]["code"]):
        r = routes[rid]
        code = r["code"]
        color = (r.get("color") or "").strip("#").upper()
        route_rows.append([code, "STUB", code, ROUTE_LONG.get(code, r["name"]),
                           "Recolha pessoal não oficial dos horários públicos do STUB em bus.cm-braganca.pt (30/12/2026); linha rural.", 3,
                           color, "FFFFFF" if color else ""])
    write_csv("routes.txt", ["route_id","agency_id","route_short_name","route_long_name","route_desc","route_type","route_color","route_text_color"], route_rows)
    used_services = {t[2] for t in trips}
    cal_rows = [r for r in cal_rows if r[0] in used_services]
    caldate_rows = [r for r in caldate_rows if r[0] in used_services]
    write_csv("calendar.txt", ["service_id","monday","tuesday","wednesday","thursday","friday","saturday","sunday","start_date","end_date"], cal_rows)
    write_csv("calendar_dates.txt", ["service_id","date","exception_type"], caldate_rows)
    write_csv("trips.txt", ["trip_id","route_id","service_id","trip_headsign","direction_id","shape_id"], trips)
    write_csv("stop_times.txt", ["trip_id","arrival_time","departure_time","stop_id","stop_sequence","timepoint"], stop_times)
    write_csv("shapes.txt", ["shape_id","shape_pt_lat","shape_pt_lon","shape_pt_sequence"], shape_rows)
    write_csv("feed_info.txt", ["feed_publisher_name","feed_publisher_url","feed_lang","feed_start_date","feed_end_date","feed_version","feed_contact_url"],
              [["Recolha pessoal não oficial (horários públicos STUB Bragança — linhas rurais)",
                "https://bus.cm-braganca.pt/","pt",START.strftime("%Y%m%d"),END.strftime("%Y%m%d"),"2026-12-30",
                "https://www.cm-braganca.pt/servicos-e-informacoes/logistica-e-mobilidade/mobilidade/stub-servico-de-transportes-urbanos-de-braganca"]])
    write_csv("attributions.txt", ["attribution_id","agency_id","organization_name","is_producer","is_operator","is_authority","attribution_url"],
              [["ATT_STUB_RURAL","STUB","STUB — Serviço de Transportes Urbanos de Bragança / Município de Bragança",0,1,1,"https://bus.cm-braganca.pt/"]])

    if os.path.exists(ZIP): os.remove(ZIP)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(OUT)):
            if fn.endswith(".txt"): z.write(os.path.join(OUT, fn), fn)
    summary = {
        "routes": len({t[1] for t in trips}),
        "stops": len(used_stop_ids),
        "trips": len(trips),
        "stop_times": len(stop_times),
        "shape_points": len(shape_rows),
        "start_date": START.strftime("%Y%m%d"),
        "end_date": END.strftime("%Y%m%d"),
        "services": [r[0] for r in cal_rows],
        "trips_by_route": {c: sum(1 for t in trips if t[1]==c) for c in sorted({t[1] for t in trips})},
        "warnings": warnings,
    }
    json.dump(summary, open(os.path.join(ROOT, "data", "feed_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False))

if __name__ == "__main__":
    main()
