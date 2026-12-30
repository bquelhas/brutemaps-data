#!/usr/bin/env python3
"""Constrói o GTFS pessoal (não oficial) da TUMG — Marinha Grande.

Lê data/timetables.json (extraído dos PDFs oficiais por parse_pdfs.py) e
data/stops.json (coordenadas do GTFS TUMG 2025 do NAP #10230 + 2 paragens
geocodificadas em OSM/Nominatim) e escreve gtfs/tumg/tumg.zip.

Calendário (Europe/Lisbon):
  - WD: seg–sex, excluindo feriados nacionais e o feriado municipal
    (Quinta-feira da Ascensão, 2027-05-06);
  - SAT: sábados, excluindo feriados;
  - SAT_SUMMER / SUN_HOL / NIGHT_SUMMER: serviços de Verão da 14V, N, 14N e 16N
    (o site da TUMG diz que funcionam exclusivamente no período de Verão);
    janela de Verão 2027 assumida como 29 jun–31 ago (PDF 14V/N efetivo a 29 de
    junho; calendário do feed oficial 2026: 30 jun–31 ago). O PDF não dá a
    janela de 2027; ver README.
  - as linhas 14V, 14N, 16N e N não circulam no Inverno (dez 2026–jun 2027).
"""
import copy
import csv
import io
import json
import os
import zipfile
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT_ZIP = os.path.join(ROOT, "tumg.zip")

FEED_START = date(2026, 12, 30)
FEED_END = date(2027, 12, 31)
SUMMER_START = date(2027, 6, 29)
SUMMER_END = date(2027, 8, 31)

# Feriados nacionais de Portugal continental + feriado municipal da Marinha Grande
# (Quinta-feira da Ascensão = Páscoa + 39 dias; 2027-05-06) dentro da janela.
HOLIDAYS = {
    date(2027, 1, 1),    # Ano Novo
    date(2027, 3, 26),   # Sexta-feira Santa
    date(2027, 3, 28),   # Domingo de Páscoa
    date(2027, 4, 25),   # Dia da Liberdade
    date(2027, 5, 1),    # Dia do Trabalhador
    date(2027, 5, 6),    # Feriado municipal da Marinha Grande (Ascensão)
    date(2027, 5, 27),   # Corpo de Deus
    date(2027, 6, 10),   # Dia de Portugal
    date(2027, 8, 15),   # Assunção de Nossa Senhora
    date(2027, 10, 5),   # Implantação da República
    date(2027, 11, 1),   # Todos os Santos
    date(2027, 12, 1),   # Restauração da Independência
    date(2027, 12, 8),   # Imaculada Conceição
    date(2027, 12, 25),  # Natal
}


def all_days(start=FEED_START, end=FEED_END):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def service_dates():
    days = list(all_days())
    summer = [d for d in days if SUMMER_START <= d <= SUMMER_END]
    wd = {d for d in days if d.weekday() < 5 and d not in HOLIDAYS}
    sat = {d for d in days if d.weekday() == 5 and d not in HOLIDAYS}
    sat_summer = {d for d in summer if d.weekday() == 5 and d not in HOLIDAYS}
    sun_hol = {d for d in summer if d.weekday() == 6 or d in HOLIDAYS}
    night_summer = {
        d for d in summer
        if d.weekday() in (4, 5) or (d + timedelta(days=1)) in HOLIDAYS
    }
    return {
        "WD": wd,
        "SAT": sat,
        "SAT_SUMMER": sat_summer,
        "SUN_HOL": sun_hol,
        "NIGHT_SUMMER": night_summer,
    }


def _csv(rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


class Feed:
    def __init__(self):
        self.agencies = []
        self.stops = {}
        self.stop_order = []
        self.routes = []
        self.trips = []
        self.stop_times = []
        self.service_date_sets = {}
        self._trip_counter = {}

    def agency(self, aid, name, url, phone="", email="", tz="Europe/Lisbon", lang="pt"):
        self.agencies.append({
            "agency_id": aid, "agency_name": name, "agency_url": url,
            "agency_timezone": tz, "agency_lang": lang,
            "agency_phone": phone, "agency_email": email,
        })

    def stop(self, sid, name, lat, lon):
        if sid in self.stops:
            return
        self.stops[sid] = {
            "stop_id": sid, "stop_name": name,
            "stop_lat": f"{lat:.6f}", "stop_lon": f"{lon:.6f}",
        }
        self.stop_order.append(sid)

    def route(self, rid, short, long_name, rtype=3):
        self.routes.append({
            "route_id": rid, "agency_id": self.agencies[0]["agency_id"],
            "route_short_name": short, "route_long_name": long_name,
            "route_type": rtype,
        })

    def service(self, sid, dates):
        dates = {d for d in dates if FEED_START <= d <= FEED_END}
        if not dates:
            raise ValueError(f"empty service {sid}")
        self.service_date_sets[sid] = dates

    @staticmethod
    def parse_time(t):
        h, m = t.split(":")[:2]
        return int(h) * 60 + int(m)

    @staticmethod
    def fmt_time(mins):
        return f"{mins // 60:02d}:{mins % 60:02d}"

    def trip(self, rid, direction, sid, stops, headsign):
        norm = [(st, self.parse_time(t)) for st, t in stops]
        if len(norm) < 2:
            raise ValueError(f"trip with <2 stops on {rid}")
        prev = -1
        for st, m in norm:
            if m < prev:
                raise ValueError(f"decreasing time {rid} {st}: {m} < {prev}")
            prev = m
        key = (rid, direction, sid)
        self._trip_counter[key] = self._trip_counter.get(key, 0) + 1
        tid = f"{rid.replace('/', '-')}_{'D0' if direction == 0 else 'D1'}_{sid}_{self._trip_counter[key]:03d}"
        self.trips.append({
            "route_id": rid, "service_id": sid, "trip_id": tid,
            "trip_headsign": headsign, "direction_id": direction,
        })
        for seq, (st, m) in enumerate(norm, 1):
            t = self.fmt_time(m) + ":00"
            self.stop_times.append({
                "trip_id": tid, "arrival_time": t, "departure_time": t,
                "stop_id": st, "stop_sequence": seq,
                "pickup_type": 0, "drop_off_type": 0,
                "timepoint": 1 if seq in (1, len(norm)) else 0,
            })
        return tid

    def write(self, out_path, feed_info, attributions):
        cal_rows, caldate_rows = [], []
        for sid, dates in sorted(self.service_date_sets.items()):
            ds = sorted(dates)
            a, b = ds[0], ds[-1]
            flags = [1 if any(d.weekday() == wd for d in ds) else 0 for wd in range(7)]
            cal_rows.append({
                "service_id": sid,
                "monday": flags[0], "tuesday": flags[1], "wednesday": flags[2],
                "thursday": flags[3], "friday": flags[4], "saturday": flags[5],
                "sunday": flags[6],
                "start_date": a.strftime("%Y%m%d"), "end_date": b.strftime("%Y%m%d"),
            })
            d = a
            while d <= b:
                active_by_weekday = flags[d.weekday()] == 1
                in_set = d in dates
                if active_by_weekday and not in_set:
                    caldate_rows.append({"service_id": sid, "date": d.strftime("%Y%m%d"),
                                         "exception_type": 2})
                elif not active_by_weekday and in_set:
                    caldate_rows.append({"service_id": sid, "date": d.strftime("%Y%m%d"),
                                         "exception_type": 1})
                d += timedelta(days=1)

        files = {
            "agency.txt": _csv(self.agencies, ["agency_id", "agency_name", "agency_url",
                                               "agency_timezone", "agency_lang",
                                               "agency_phone", "agency_email"]),
            "stops.txt": _csv([self.stops[s] for s in self.stop_order],
                              ["stop_id", "stop_name", "stop_lat", "stop_lon"]),
            "routes.txt": _csv(self.routes, ["route_id", "agency_id", "route_short_name",
                                            "route_long_name", "route_type"]),
            "trips.txt": _csv(self.trips, ["route_id", "service_id", "trip_id",
                                           "trip_headsign", "direction_id"]),
            "stop_times.txt": _csv(self.stop_times, ["trip_id", "arrival_time",
                                                     "departure_time", "stop_id",
                                                     "stop_sequence", "pickup_type",
                                                     "drop_off_type", "timepoint"]),
            "calendar.txt": _csv(cal_rows, ["service_id", "monday", "tuesday",
                                            "wednesday", "thursday", "friday",
                                            "saturday", "sunday", "start_date",
                                            "end_date"]),
            "calendar_dates.txt": _csv(caldate_rows, ["service_id", "date", "exception_type"]),
            "feed_info.txt": _csv([feed_info], ["feed_publisher_name", "feed_publisher_url",
                                                "feed_lang", "feed_start_date", "feed_end_date",
                                                "feed_version", "feed_contact_url"]),
            "attributions.txt": _csv(attributions, ["attribution_id", "agency_id",
                                                    "organization_name", "attribution_url",
                                                    "is_producer", "is_operator",
                                                    "is_authority"]),
        }
        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, content in files.items():
                zi = zipfile.ZipInfo(name, date_time=(2026, 12, 30, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                z.writestr(zi, content.encode("utf-8"))
        return {
            "agencies": len(self.agencies),
            "stops": len(self.stop_order),
            "routes": len(self.routes),
            "trips": len(self.trips),
            "stop_times": len(self.stop_times),
            "services": len(self.service_date_sets),
            "calendar_exceptions": len(caldate_rows),
        }


def main():
    timetables = json.load(open(os.path.join(DATA, "timetables.json"), encoding="utf-8"))
    stops = json.load(open(os.path.join(DATA, "stops.json"), encoding="utf-8"))["stops"]

    feed = Feed()
    feed.agency(
        "TUMG",
        "TUMG — Transportes Urbanos da Marinha Grande, E.M., Unipessoal, S.A.",
        "https://www.tumg.pt/",
        phone="+351 244 570 260",
        email="geral@tumg.pt",
    )
    for s in stops:
        feed.stop(s["stop_id"], s["stop_name"], s["stop_lat"], s["stop_lon"])
    dates = service_dates()
    for sid, ds in dates.items():
        feed.service(sid, ds)

    for r in timetables["routes"]:
        feed.route(r["route_id"], r["short_name"], r["long_name"])
        for p in r["patterns"]:
            for t in p["trips"]:
                for svc in t["services"]:
                    feed.trip(r["route_id"], p["direction"], svc,
                              [(sid, tm) for sid, tm in t["stops"]], p["headsign"])

    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — TUMG, Marinha Grande (PDFs oficiais www.tumg.pt)",
        "feed_publisher_url": "https://www.tumg.pt/transportes-urbanos/",
        "feed_lang": "pt",
        "feed_start_date": FEED_START.strftime("%Y%m%d"),
        "feed_end_date": FEED_END.strftime("%Y%m%d"),
        "feed_version": "2026-12-30-recolha-pessoal-nao-oficial-pdfs-14set2026",
        "feed_contact_url": "https://github.com/bquelhas/brutemaps-data/issues",
    }
    attributions = [
        {
            "attribution_id": "TUMG",
            "agency_id": "TUMG",
            "organization_name": "TUMG — Transportes Urbanos da Marinha Grande, E.M., Unipessoal, S.A. "
                                 "(horários oficiais em PDF em www.tumg.pt; conversão pessoal não oficial)",
            "attribution_url": "https://www.tumg.pt/transportes-urbanos/",
            "is_producer": 1, "is_operator": 1, "is_authority": 0,
        },
        {
            "attribution_id": "PERSONAL",
            "agency_id": "",
            "organization_name": "Conversão pessoal não oficial — brutemaps-data (não afiliada à TUMG)",
            "attribution_url": "https://github.com/bquelhas/brutemaps-data/issues",
            "is_producer": 1, "is_operator": 0, "is_authority": 0,
        },
    ]
    stats = feed.write(OUT_ZIP, feed_info, attributions)
    stats["start_date"] = FEED_START.isoformat()
    stats["end_date"] = FEED_END.isoformat()
    stats["summer_window_assumed"] = [SUMMER_START.isoformat(), SUMMER_END.isoformat()]
    stats["holidays"] = sorted(d.isoformat() for d in HOLIDAYS)
    stats["service_days"] = {sid: len(ds) for sid, ds in dates.items()}
    with open(os.path.join(DATA, "feed_summary.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print("WROTE", OUT_ZIP, json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
