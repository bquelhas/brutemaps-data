#!/usr/bin/env python3
"""Build unofficial personal GTFS for CIM Alto Minho from transcribed PDF schedules."""
import argparse, csv, datetime as dt, json, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import schedules
import service_rules as SR

START = dt.date(2026, 12, 29)
END = dt.date(2027, 12, 31)
START_S = START.strftime("%Y%m%d")
END_S = END.strftime("%Y%m%d")

# Portuguese national holidays within [START, END] (fixed + Easter 2027 = 28 Mar)
HOLIDAYS = [
    dt.date(2027, 1, 1),   # Ano Novo
    dt.date(2027, 3, 26),  # Sexta-feira Santa
    dt.date(2027, 3, 28),  # Domingo de Páscoa
    dt.date(2027, 4, 25),  # Dia da Liberdade
    dt.date(2027, 5, 1),   # Dia do Trabalhador
    dt.date(2027, 6, 10),  # Dia de Portugal
    dt.date(2027, 8, 15),  # Assunção de Nossa Senhora
    dt.date(2027, 10, 5),  # Implantação da República
    dt.date(2027, 11, 1),  # Todos os Santos
    dt.date(2027, 12, 1),  # Restauração da Independência
    dt.date(2027, 12, 8),  # Imaculada Conceição
    dt.date(2027, 12, 25), # Natal
]
HOLIDAY_SET = set(HOLIDAYS)

# Service patterns.  Each maps to weekday flags and a set of removed dates.
SERVICE_DEFS = {
    # calendar id: (mon,tue,wed,thu,fri,sat,sun)
    "SVC_WEEKDAY": (1,1,1,1,1,0,0),
    "SVC_WEEKDAY_NO_AUG": (1,1,1,1,1,0,0),
    "SVC_WEEKDAY_SCHOOL": (1,1,1,1,1,0,0),
    "SVC_WED_SCHOOL": (0,0,1,0,0,0,0),
    "SVC_SAT": (0,0,0,0,0,1,0),
    "SVC_DAILY": (1,1,1,1,1,1,1),
    "SVC_WEEKDAY_INTER13": (1,1,1,1,1,0,0),
    "SVC_SAT_INTER13": (0,0,0,0,0,1,0),
}
SERVICE_MAP = {
    "weekday_no_holiday": "SVC_WEEKDAY",
    "weekday_all_year": "SVC_WEEKDAY",
    "weekday_no_august": "SVC_WEEKDAY_NO_AUG",
    "weekday_school": "SVC_WEEKDAY_SCHOOL",
    "wednesday_school": "SVC_WED_SCHOOL",
    "saturday_no_holiday": "SVC_SAT",
    "daily_all_year": "SVC_DAILY",
}
# INTER_13 needs route-specific services to carry the extra date exclusions.
ROUTE_SERVICE_OVERRIDE = {
    ("INTER_13", "SVC_WEEKDAY"): "SVC_WEEKDAY_INTER13",
    ("INTER_13", "SVC_SAT"): "SVC_SAT_INTER13",
}

def daterange(a, b):
    d = a
    while d <= b:
        yield d
        d += dt.timedelta(days=1)

def weekday_ok(flags, d):
    # weekday(): Mon=0..Sun=6
    return flags[d.weekday()] == 1

def removed_dates_for(svc):
    flags = SERVICE_DEFS[svc]
    out = set()
    for d in daterange(START, END):
        if not weekday_ok(flags, d):
            continue
        remove = False
        if svc != "SVC_DAILY":
            if d in HOLIDAY_SET:
                remove = True
        if svc in ("SVC_WEEKDAY_SCHOOL", "SVC_WED_SCHOOL"):
            if d.month in (7, 8):
                remove = True
        if svc == "SVC_WEEKDAY_NO_AUG":
            if d.month == 8:
                remove = True
        if svc in ("SVC_WEEKDAY_INTER13", "SVC_SAT_INTER13"):
            # Nota do PDF: não se realiza na 3.ª feira de Carnaval, 24 e 31 de dezembro
            if d in {dt.date(2027, 2, 9), dt.date(2027, 12, 24), dt.date(2027, 12, 31)}:
                remove = True
        if remove:
            out.add(d)
    return sorted(out)

def hhmm(t):
    h, m = t.split(":")
    return f"{int(h):02d}:{int(m):02d}:00"

def canonical_stop(s):
    return schedules.STOP_ALIASES.get(s, s)

class FeedWriter:
    def __init__(self, routes, name):
        self.routes = routes
        self.name = name
        self.coords = json.load(open(os.path.join(ROOT, "data", "stops_coords.json"), encoding="utf-8"))
        muni_coords_path = os.path.join(ROOT, "data", "stops_coords_municipal.json")
        if os.path.exists(muni_coords_path):
            self.coords.update(json.load(open(muni_coords_path, encoding="utf-8")))

    def write_files(self, outdir):
        os.makedirs(outdir, exist_ok=True)
        # Collect stops and operators
        used_stops = set()
        def trip_stops(d, ti, t):
            ps = d.get("partial_stops") or {}
            if str(ti) in ps:
                return ps[str(ti)]
            if ti in ps:
                return ps[ti]
            return t.get("partial_stops") or d["stops"]
        self._trip_stops = trip_stops
        for r in self.routes:
            for d in r["directions"]:
                for ti, t in enumerate(d["trips"]):
                    for s in trip_stops(d, ti, t):
                        used_stops.add(canonical_stop(s))
        all_stops = sorted(self.coords.keys())
        stop_id = {s: f"STOP_{i+1:03d}" for i, s in enumerate(all_stops)}
        operators = []
        for r in self.routes:
            if r["operator"] not in operators:
                operators.append(r["operator"])
        op_id = {o: f"OP_{i+1:02d}" for i, o in enumerate(operators)}

        # agency.txt
        with open(os.path.join(outdir, "agency.txt"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang"])
            for o in operators:
                w.writerow([op_id[o], o, "https://www.cim-altominho.pt/pt/transportes-publicos/", "Europe/Lisbon", "pt"])

        # stops.txt
        with open(os.path.join(outdir, "stops.txt"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["stop_id", "stop_name", "stop_desc", "stop_lat", "stop_lon", "location_type"])
            for s in all_stops:
                if s not in used_stops:
                    continue
                c = self.coords[s]
                stop_name = c.get("label", s) if (s.startswith("MUNI") and c.get("label")) else s
                desc = ""
                note = c.get("note", "")
                if "APROXIMADO" in note:
                    desc = "Coordenadas aproximadas (geocodificação OSM/Nominatim): " + note
                elif c.get("source", "").startswith("manual"):
                    desc = note
                elif s.startswith("MUNI"):
                    desc = c.get("display_name", "")[:150].strip()
                w.writerow([stop_id[s], stop_name, desc, f"{c['lat']:.6f}", f"{c['lon']:.6f}", 0])

        # routes.txt
        with open(os.path.join(outdir, "routes.txt"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["route_id", "agency_id", "route_short_name", "route_long_name", "route_desc", "route_type"])
            for r in self.routes:
                desc = f"Horário PDF v{r['version']} ({r['date']}); {r['notes']} Fonte: https://www.cim-altominho.pt/pt/transportes-publicos/"
                w.writerow([r["id"], op_id[r["operator"]], r["short_name"], r["long_name"], desc, 3])

        # trips.txt + stop_times.txt
        trips_rows = []
        st_rows = []
        used_services = set()
        service_meta = {}
        for r in self.routes:
            for di, d in enumerate(r["directions"]):
                for ti, t in enumerate(d["trips"]):
                    raw_svc = t["service"]
                    if raw_svc in SERVICE_MAP:
                        old_svc = SERVICE_MAP[raw_svc]
                        svc = ROUTE_SERVICE_OVERRIDE.get((r["id"], old_svc), old_svc)
                        service_meta[svc] = ("old", old_svc)
                    else:
                        parts = raw_svc.split("+")
                        for k in parts:
                            if k not in SR.RULES:
                                raise RuntimeError(f"Unknown service rule {k!r} in {r['id']}")
                        svc = "SVC_R_" + "__".join(sorted(parts))
                        service_meta[svc] = ("rule", sorted(parts))
                    used_services.add(svc)
                    trip_id = f"{r['id']}_{di+1}_{ti+1:02d}"
                    trips_rows.append([trip_id, r["id"], svc, d["headsign"], di])
                    stops = self._trip_stops(d, ti, t)
                    assert len(stops) == len(t["times"]), (r["id"], di, ti, stops, t["times"])
                    for seq, (s, tm) in enumerate(zip(stops, t["times"]), start=1):
                        cs = canonical_stop(s)
                        assert cs in stop_id, (cs, s)
                        st_rows.append([trip_id, hhmm(tm), hhmm(tm), stop_id[cs], seq, 1])
        with open(os.path.join(outdir, "trips.txt"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["trip_id", "route_id", "service_id", "trip_headsign", "direction_id"])
            w.writerows(trips_rows)
        with open(os.path.join(outdir, "stop_times.txt"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence", "timepoint"])
            w.writerows(st_rows)

        # calendar.txt
        with open(os.path.join(outdir, "calendar.txt"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"])
            for svc in sorted(used_services):
                kind, val = service_meta[svc]
                if kind == "old":
                    flags = SERVICE_DEFS[val]
                else:
                    days = set()
                    for k in val:
                        days |= SR.RULES[k]["days"]
                    flags = tuple(1 if i in days else 0 for i in range(7))
                w.writerow([svc, *flags, START_S, END_S])

        # calendar_dates.txt
        with open(os.path.join(outdir, "calendar_dates.txt"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["service_id", "date", "exception_type"])
            for svc in sorted(used_services):
                kind, val = service_meta[svc]
                if kind == "old":
                    removed = removed_dates_for(val)
                else:
                    active = SR.combined_active_dates(val)
                    days = set()
                    for k in val:
                        days |= SR.RULES[k]["days"]
                    removed = [d for d in daterange(START, END)
                               if d.weekday() in days and d not in active]
                for d in removed:
                    w.writerow([svc, d.strftime("%Y%m%d"), 2])

        # feed_info.txt
        with open(os.path.join(outdir, "feed_info.txt"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version", "feed_contact_url"])
            w.writerow([
                "Recolha pessoal não oficial (horários públicos CIM Alto Minho)",
                "https://www.cim-altominho.pt/pt/transportes-publicos/",
                "pt", START_S, END_S, "2026-12-29",
                "https://www.cim-altominho.pt/pt/transportes-publicos/",
            ])

        # attributions.txt
        with open(os.path.join(outdir, "attributions.txt"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["attribution_id", "agency_id", "organization_name", "is_producer", "is_operator", "is_authority", "attribution_url"])
            w.writerow(["ATT_CIM", "", "CIM Alto Minho / Autoridade de Transportes do Alto Minho", 0, 0, 1,
                        "https://www.cim-altominho.pt/pt/transportes-publicos/"])
            for o in operators:
                w.writerow([f"ATT_{op_id[o]}", op_id[o], o, 0, 1, 0,
                            "https://www.cim-altominho.pt/pt/transportes-publicos/"])
            MUNI_NAMES = {
                "arcos-de-valdevez": "Arcos de Valdevez", "moncao": "Monção",
                "paredes-de-coura": "Paredes de Coura", "ponte-da-barca": "Ponte da Barca",
                "ponte-de-lima": "Ponte de Lima", "valenca": "Valença",
                "viana-do-castelo": "Viana do Castelo", "vila-nova-de-cerveira": "Vila Nova de Cerveira",
                "melgaco": "Melgaço",
            }
            seen_muni = set()
            if any(r["id"].startswith("CAMINHA_") for r in self.routes):
                seen_muni.add("caminha")
                w.writerow(["ATT_MUN_CAMINHA", "", "Município de Caminha", 0, 0, 1,
                            "https://www.cim-altominho.pt/pt/transportes-publicos/"])
            for r in self.routes:
                m = r.get("municipality")
                if m and m not in seen_muni and m in MUNI_NAMES:
                    seen_muni.add(m)
                    w.writerow([f"ATT_MUN_{m.upper().replace('-', '_')}", "", f"Município de {MUNI_NAMES[m]}", 0, 0, 1,
                                "https://www.cim-altominho.pt/pt/transportes-publicos/"])

        stats = {
            "feed": self.name,
            "routes": len(self.routes),
            "stops": len(used_stops),
            "trips": len(trips_rows),
            "stop_times": len(st_rows),
            "services": sorted(used_services),
            "operators": operators,
        }
        return stats

def zip_dir(srcdir, zippath):
    if os.path.exists(zippath):
        os.remove(zippath)
    with zipfile.ZipFile(zippath, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(srcdir)):
            if fn.endswith(".txt"):
                z.write(os.path.join(srcdir, fn), fn)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=os.path.join(ROOT, "gtfs"))
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)
    all_routes = list(schedules.ROUTES)
    muni_path = os.path.join(ROOT, "data", "municipal_routes.json")
    if os.path.exists(muni_path):
        all_routes += json.load(open(muni_path, encoding="utf-8"))["routes"]
    inter = [r for r in all_routes if r["id"].startswith("INTER_")]
    caminha = [r for r in all_routes if r["id"].startswith("CAMINHA_")]
    municipal = [r for r in all_routes if r["id"].startswith("CAMINHA_") or r.get("municipality")]
    sets = [
        ("cim-alto-minho-inter", inter),
        ("cim-alto-minho-caminha", caminha),
        ("cim-alto-minho-inter-caminha", [r for r in all_routes if r["id"].startswith("INTER_") or r["id"].startswith("CAMINHA_")]),
        ("cim-alto-minho-municipais", municipal),
        ("cim-alto-minho-completo", all_routes),
    ]
    # one zip per municipality
    MUNIS = [
        ("cim-alto-minho-arcos-de-valdevez", "arcos-de-valdevez"),
        ("cim-alto-minho-moncao", "moncao"),
        ("cim-alto-minho-paredes-de-coura", "paredes-de-coura"),
        ("cim-alto-minho-ponte-da-barca", "ponte-da-barca"),
        ("cim-alto-minho-ponte-de-lima", "ponte-de-lima"),
        ("cim-alto-minho-valenca", "valenca"),
        ("cim-alto-minho-viana-do-castelo", "viana-do-castelo"),
        ("cim-alto-minho-vila-nova-de-cerveira", "vila-nova-de-cerveira"),
        ("cim-alto-minho-melgaco", "melgaco"),
    ]
    for zname, mslug in MUNIS:
        sets.append((zname, [r for r in all_routes if r.get("municipality") == mslug]))
    summary = []
    for name, routes in sets:
        outdir = os.path.join(args.outdir, name)
        fw = FeedWriter(routes, name)
        stats = fw.write_files(outdir)
        zp = os.path.join(args.outdir, name + ".zip")
        zip_dir(outdir, zp)
        stats["zip"] = zp
        summary.append(stats)
        print(json.dumps(stats, ensure_ascii=False))
    json.dump(summary, open(os.path.join(args.outdir, "build_summary.json"), "w"), ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
