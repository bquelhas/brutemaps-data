"""Suplemento do GTFS UNIR com as linhas que o TML GO Hub não publica (UT6, etc.).

O Tiago Oliveira autorizou o uso dos dados do seu gtfs-api (portolive); esta é a única
parte do feed que vem da API dele — o resto é 100% dos planos oficiais do TML GO Hub.
Usado só para linhas em falta nos planos oficiais (hoje a UT6, 9901/9902), copiando rotas,
paragens, shapes, viagens e horários tal como a API os devolve. As rotas em falta mas sem
viagens em nenhum dia ficam só listadas como o Tiago as lista.
"""
import concurrent.futures
import json
import math
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

TIAGO_API = "https://gtfs-api.tiagoanoliveira.workers.dev"
TIAGO_ORIGIN = "https://portolive.tiagoanoliveira.pt"
UA = "brutemaps-data/unir-gtfs"


def _get_json(path, cache: Path):
    cache.parent.mkdir(parents=True, exist_ok=True)
    if cache.is_file():
        try:
            return json.loads(cache.read_text(encoding="utf-8"))
        except Exception:
            pass
    req = urllib.request.Request(
        TIAGO_API + path,
        headers={"User-Agent": UA, "Origin": TIAGO_ORIGIN, "Accept": "application/json"},
    )
    raw = urllib.request.urlopen(req, timeout=60).read()
    data = json.loads(raw)
    cache.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def _hav(a, b):
    r = 6371000.0
    la1, lo1 = map(math.radians, a)
    la2, lo2 = map(math.radians, b)
    d = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * r * math.asin(min(1.0, math.sqrt(d)))


def _parse_feed_date(s):
    try:
        return datetime.strptime(str(s), "%Y%m%d").date()
    except Exception:
        return date.today()


def add_missing(
    routes, trips, stoptimes, stops, shapes, calendar_dates, seen, agencies, cache: Path,
    feed_start: str, feed_end: str, log: dict,
):
    cache = cache / "tiago"
    tr = _get_json("/routes/list?operator=unir&limit=all", cache / "routes.json").get("routes", [])
    by_code = {row["stop_code"]: sid for sid, row in stops.items() if row.get("stop_code")}
    missing = sorted({r["route_id"] for r in tr if r["route_id"] not in seen["route"]})
    log["tiago_rotas_em_falta"] = missing
    if not missing:
        return
    d0 = _parse_feed_date(feed_start)
    d1 = _parse_feed_date(feed_end)
    if d1 < d0:
        d1 = d0
    dates = [d0 + timedelta(days=i) for i in range((d1 - d0).days + 1)]
    probe = date.today()
    if not (d0 <= probe <= d1):
        probe = d0
    tr_by_id = {r["route_id"]: r for r in tr}
    added_routes, added_trips, added_sts, empty_routes = 0, 0, 0, []

    def get_shape_for(trip_first, trip_last):
        best, best_d = None, 1e18
        for sid, pts in shape_pts.items():
            if not pts:
                continue
            d = _hav(trip_first, pts[0]) + _hav(trip_last, pts[-1])
            if d < best_d:
                best, best_d = sid, d
        return best or ""

    for rid in missing:
        meta = tr_by_id[rid]
        code = rid.split(":")[0].lower()
        if code not in agencies:
            agencies[code] = {
                "agency_id": code, "agency_name": "UNIR",
                "agency_url": "https://www.unirmobilidade.pt", "agency_timezone": "Europe/Lisbon",
                "agency_lang": "pt", "agency_phone": "+351 226 158 151",
                "agency_fare_url": "https://www.unir.pt/tarifarios",
            }
        routes.append({
            "route_id": rid,
            "agency_id": code,
            "route_short_name": str(meta.get("route_short_name") or ""),
            "route_long_name": str(meta.get("route_long_name") or ""),
            "route_desc": "",
            "route_type": str(meta.get("route_type") or 3),
            "route_url": "",
            "route_color": str(meta.get("route_color") or ""),
            "route_text_color": str(meta.get("route_text_color") or ""),
        })
        seen["route"].add(rid)
        added_routes += 1

        # primeiro vê se há viagens nalgum dia da janela (a maioria das rotas em falta
        # não tem viagens nenhumas no Tiago)
        probe_sch = _get_json(f"/route/{rid}/schedule?date={probe.isoformat()}",
                              cache / f"schedule_{rid.replace(':', '_')}_{probe:%Y%m%d}.json")
        if not probe_sch.get("trips"):
            empty_routes.append(rid)
            continue

        # paragens
        stop_map = {}
        st_data = _get_json(f"/route/{rid}/stops", cache / f"stops_{rid.replace(':', '_')}.json")
        for s in st_data.get("stops", []):
            tid_stop = str(s.get("stop_id") or "")
            local = tid_stop.split(":", 1)[1] if ":" in tid_stop else tid_stop
            our = by_code.get(local)
            if not our:
                our = f"prg:{local}"
                if our not in stops:
                    stops[our] = {
                        "stop_id": our, "stop_name": str(s.get("stop_name") or local),
                        "stop_lat": f"{float(s.get('stop_lat')):.6f}",
                        "stop_lon": f"{float(s.get('stop_lon')):.6f}",
                        "stop_code": local, "location_type": "0", "parent_station": "",
                        "platform_code": "", "zone_id": "", "wheelchair_boarding": "",
                    }
                by_code[local] = our
            stop_map[tid_stop] = our

        # shapes
        sh_data = _get_json(f"/route/{rid}/shape", cache / f"shape_{rid.replace(':', '_')}.json")
        shape_pts = {}
        for sh in sh_data.get("shapes", []):
            sid = str(sh.get("shape_id") or "")
            pts = sh.get("points", [])
            shape_pts[sid] = [(float(p["shape_pt_lat"]), float(p["shape_pt_lon"])) for p in pts]
            if sid in seen["shape"]:
                continue
            seen["shape"].add(sid)
            acc = 0.0
            prev = None
            for p in pts:
                lat, lon = float(p["shape_pt_lat"]), float(p["shape_pt_lon"])
                if prev is not None:
                    acc += _hav(prev, (lat, lon))
                shapes.append({
                    "shape_id": sid, "shape_pt_lat": f"{lat:.6f}", "shape_pt_lon": f"{lon:.6f}",
                    "shape_pt_sequence": str(p["shape_pt_sequence"]),
                    "shape_dist_traveled": f"{acc:.1f}",
                })
                prev = (lat, lon)

        # horários na janela (em cache; 2 linhas x 51 dias = 102 pedidos, 4 em paralelo)
        def fetch(d):
            return d, _get_json(f"/route/{rid}/schedule?date={d.isoformat()}",
                                cache / f"schedule_{rid.replace(':', '_')}_{d:%Y%m%d}.json")

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            scheds = list(ex.map(lambda d: fetch(d), dates))

        service_dates = defaultdict(set)
        for d, sch in scheds:
            for t in sch.get("trips", []):
                tid = str(t.get("trip_id") or "")
                if not tid:
                    continue
                if not tid.lower().startswith(code + ":"):
                    tid = code + ":" + tid
                parts = tid.split(":")
                if len(parts) >= 2 and parts[0].lower() == code:
                    service_id = f"{code}:{parts[1]}"
                else:
                    service_id = f"{code}:tiago"
                seen["service"].add(service_id)
                service_dates[service_id].add(d.strftime("%Y%m%d"))
                if tid in seen["trip"]:
                    continue
                seen["trip"].add(tid)
                t_stops = t.get("stops", [])
                mapped = []
                for st in t_stops:
                    sid_t = str(st.get("stop_id") or "")
                    our = stop_map.get(sid_t)
                    if not our:
                        local = sid_t.split(":", 1)[1] if ":" in sid_t else sid_t
                        our = by_code.get(local, f"prg:{local}")
                    mapped.append((st, our))
                if mapped:
                    first_stop = stops.get(mapped[0][1])
                    last_stop = stops.get(mapped[-1][1])
                    first_pt = (float(first_stop["stop_lat"]), float(first_stop["stop_lon"])) if first_stop else (0, 0)
                    last_pt = (float(last_stop["stop_lat"]), float(last_stop["stop_lon"])) if last_stop else (0, 0)
                else:
                    first_pt = last_pt = (0, 0)
                shape_id = get_shape_for(first_pt, last_pt)
                trips.append({
                    "route_id": rid,
                    "service_id": service_id,
                    "trip_id": tid,
                    "trip_headsign": str(t.get("trip_headsign") or ""),
                    "trip_short_name": "",
                    "direction_id": "" if t.get("direction_id") is None else str(t.get("direction_id")),
                    "block_id": "",
                    "shape_id": shape_id,
                    "wheelchair_accessible": "",
                    "bikes_allowed": "",
                })
                added_trips += 1
                for st, our in mapped:
                    stoptimes.append({
                        "trip_id": tid,
                        "arrival_time": str(st.get("arrival_time") or st.get("departure_time") or ""),
                        "departure_time": str(st.get("departure_time") or st.get("arrival_time") or ""),
                        "stop_id": our,
                        "stop_sequence": str(st.get("stop_sequence") or ""),
                        "stop_headsign": "",
                        "pickup_type": "0", "drop_off_type": "0",
                        "continuous_pickup": "", "continuous_drop_off": "",
                        "shape_dist_traveled": "", "timepoint": "1",
                    })
                    added_sts += 1
        for service_id, ds in service_dates.items():
            for ds_date in sorted(ds):
                calendar_dates.append({"service_id": service_id, "date": ds_date, "exception_type": "1"})

    log["tiago_rotas_adicionadas"] = added_routes
    log["tiago_rotas_vazias"] = empty_routes
    log["tiago_viagens_adicionadas"] = added_trips
    log["tiago_stop_times_adicionados"] = added_sts
