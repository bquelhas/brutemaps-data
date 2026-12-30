#!/usr/bin/env python3
"""Resumo final do zip (incluindo shapes) e do relatório de validação."""
import collections
import csv
import io
import json
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ZIP = os.path.join(ROOT, "tumg.zip")
DATA = os.path.join(ROOT, "data")


def rows(z, n):
    return list(csv.DictReader(io.TextIOWrapper(z.open(n), "utf-8-sig")))


def main():
    with zipfile.ZipFile(ZIP) as z:
        names = set(z.namelist())
        routes = rows(z, "routes.txt")
        trips = rows(z, "trips.txt")
        stops = rows(z, "stops.txt")
        st = rows(z, "stop_times.txt")
        cal = rows(z, "calendar.txt")
        cd = rows(z, "calendar_dates.txt")
        shapes = rows(z, "shapes.txt") if "shapes.txt" in names else []
        agencies = rows(z, "agency.txt")
    summary = {
        "agencies": len(agencies),
        "routes": len(routes),
        "stops": len(stops),
        "trips": len(trips),
        "stop_times": len(st),
        "services": len(cal),
        "calendar_exceptions": len(cd),
        "shapes": len({s["shape_id"] for s in shapes}),
        "shape_points": len(shapes),
        "start_date": min(c["start_date"] for c in cal),
        "end_date": max(c["end_date"] for c in cal),
        "routes_by_id": {r["route_id"]: r["route_short_name"] for r in routes},
        "trips_per_route": dict(sorted(collections.Counter(t["route_id"] for t in trips).items())),
        "services_by_id": [c["service_id"] for c in cal],
        "summer_window_assumed": ["2027-06-29", "2027-08-31"],
        "holidays": [
            "2027-01-01", "2027-03-26", "2027-03-28", "2027-04-25", "2027-05-01",
            "2027-05-06", "2027-05-27", "2027-06-10", "2027-08-15", "2027-10-05",
            "2027-11-01", "2027-12-01", "2027-12-08", "2027-12-25",
        ],
    }
    rep = os.path.join(ROOT, "validation", "report.json")
    if os.path.exists(rep):
        r = json.load(open(rep, encoding="utf-8"))
        summary["validation"] = {
            "validator": "MobilityData GTFS Validator 9.0.1 -c PT",
            "counts": r["summary"]["counts"],
            "errors": sum(n["totalNotices"] for n in r["notices"] if n["severity"] == "ERROR"),
            "warnings": {n["code"]: n["totalNotices"] for n in r["notices"]
                         if n["severity"] == "WARNING"},
            "infos": {n["code"]: n["totalNotices"] for n in r["notices"]
                      if n["severity"] == "INFO"},
        }
    with open(os.path.join(DATA, "feed_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
