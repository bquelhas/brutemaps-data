#!/usr/bin/env python3
"""Validação interna dos GTFS do TML GO Hub (sem dependências)."""
import csv
import io
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
GTFS = HERE.parent
REQ = ["agency.txt", "stops.txt", "routes.txt", "trips.txt", "stop_times.txt", "shapes.txt", "feed_info.txt"]
TIME = re.compile(r"^\d+:[0-5]\d:[0-5]\d$")
DATE = re.compile(r"^\d{8}$")


def rows(z, name):
    if name not in z.namelist():
        return []
    return list(csv.DictReader(io.TextIOWrapper(z.open(name), "utf-8-sig")))


def validar(zip_path: Path):
    erros, avisos = [], []
    with zipfile.ZipFile(zip_path) as z:
        names = set(z.namelist())
        for n in REQ:
            if n not in names:
                erros.append(f"falta {n}")
        agency = rows(z, "agency.txt")
        stops = rows(z, "stops.txt")
        routes = rows(z, "routes.txt")
        trips = rows(z, "trips.txt")
        st = rows(z, "stop_times.txt")
        cal = rows(z, "calendar.txt")
        cd = rows(z, "calendar_dates.txt")
        shapes = rows(z, "shapes.txt")
        info = rows(z, "feed_info.txt")
        transfers = rows(z, "transfers.txt")
        if not cal and not cd:
            erros.append("sem calendar.txt nem calendar_dates.txt")

    ag_ids = {a["agency_id"] for a in agency}
    if len(ag_ids) != len(agency):
        erros.append("agency_id duplicado")
    route_ids = set()
    for r in routes:
        rid = r["route_id"]
        if rid in route_ids:
            erros.append(f"route_id duplicado {rid}")
        route_ids.add(rid)
        if r["agency_id"] not in ag_ids:
            erros.append(f"route {rid}: agency inexistente {r['agency_id']}")
        if not r["route_type"].isdigit():
            erros.append(f"route {rid}: route_type inválido")
        if not r["route_short_name"] and not r["route_long_name"]:
            erros.append(f"route {rid}: sem nome")
    stops_by_id = {}
    for s in stops:
        sid = s["stop_id"]
        if sid in stops_by_id:
            erros.append(f"stop_id duplicado {sid}")
        stops_by_id[sid] = s
        try:
            lat, lon = float(s["stop_lat"]), float(s["stop_lon"])
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError
        except Exception:
            erros.append(f"stop {sid}: coordenadas inválidas")
    trip_service, trip_shape, trip_route = {}, {}, {}
    for t in trips:
        tid = t["trip_id"]
        if tid in trip_service:
            erros.append(f"trip_id duplicado {tid}")
        if t["route_id"] not in route_ids:
            erros.append(f"trip {tid}: route inexistente {t['route_id']}")
        trip_service[tid] = t["service_id"]
        trip_shape[tid] = t.get("shape_id", "")
        trip_route[tid] = t["route_id"]
    services = {c["service_id"] for c in cal} | {c["service_id"] for c in cd}
    for tid, sid in trip_service.items():
        if sid not in services:
            erros.append(f"trip {tid}: service inexistente {sid}")
    for c in cal:
        if not DATE.match(c["start_date"]) or not DATE.match(c["end_date"]):
            erros.append("calendar data inválida")
        for d in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"):
            if c[d] not in ("0", "1"):
                erros.append(f"calendar {c['service_id']}: {d} inválido")
    seen_cd = set()
    for c in cd:
        k = (c["service_id"], c["date"])
        if k in seen_cd:
            erros.append(f"calendar_dates duplicado {k}")
        seen_cd.add(k)
        if not DATE.match(c["date"]) or c["exception_type"] not in ("1", "2"):
            erros.append(f"calendar_dates inválido {c}")
    shapes_ids = set()
    shape_prev = {}
    shape_bad_seq = 0
    for sh in shapes:
        sid = sh["shape_id"]
        shapes_ids.add(sid)
        try:
            lat, lon = float(sh["shape_pt_lat"]), float(sh["shape_pt_lon"])
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError
            seq = int(sh["shape_pt_sequence"])
        except Exception:
            erros.append(f"shape {sid}: ponto inválido")
            continue
        if sid in shape_prev and seq <= shape_prev[sid]:
            shape_bad_seq += 1
        shape_prev[sid] = seq
    if shape_bad_seq:
        erros.append(f"shapes: {shape_bad_seq} sequences não crescentes")
    used_shapes = {s for s in trip_shape.values() if s}
    for s in used_shapes:
        if s not in shapes_ids:
            erros.append(f"shape referenciado inexistente: {s}")
    missing_shapes = sum(1 for s in trip_shape.values() if not s)
    if missing_shapes:
        avisos.append(f"{missing_shapes} viagens sem shape_id")

    by_trip = defaultdict(list)
    for r in st:
        tid = r["trip_id"]
        if tid not in trip_service:
            erros.append(f"stop_time: trip inexistente {tid}")
            continue
        if r["stop_id"] not in stops_by_id:
            erros.append(f"stop_time {tid}: stop inexistente {r['stop_id']}")
            continue
        # GTFS permite arrival_time/departure_time vazios em paragens intermédias não
        # cronometradas (timepoint=0), como nos feeds TRENMO (A Onda): ambos vazios é válido.
        if not r["arrival_time"].strip() and not r["departure_time"].strip():
            continue
        if not TIME.match(r["arrival_time"]) or not TIME.match(r["departure_time"]):
            erros.append(f"stop_time {tid}: hora inválida {r['arrival_time']}/{r['departure_time']}")
            continue
        try:
            seq = int(r["stop_sequence"])
        except ValueError:
            erros.append(f"stop_time {tid}: stop_sequence inválida")
            continue
        by_trip[tid].append((seq, r["arrival_time"], r["departure_time"], r["stop_id"]))

    def secs(t):
        h, m, s = map(int, t.split(":"))
        return h * 3600 + m * 60 + s

    bad_order = bad_time = short = dup_consec = 0
    for tid, arr in by_trip.items():
        arr.sort(key=lambda x: x[0])
        if len(arr) < 2:
            short += 1
            continue
        seqs = [x[0] for x in arr]
        if len(set(seqs)) != len(seqs):
            bad_order += 1
        prev_t = -1
        prev_stop = None
        for seq, a, b, stop in arr:
            ta, tb = secs(a), secs(b)
            if ta < prev_t or tb < ta:
                bad_time += 1
            if stop == prev_stop:
                dup_consec += 1
            prev_t = tb
            prev_stop = stop
    if bad_order:
        erros.append(f"{bad_order} viagens com stop_sequence repetida")
    if bad_time:
        erros.append(f"{bad_time} stop_times com horas fora de ordem")
    if dup_consec:
        avisos.append(f"{dup_consec} paragens consecutivas repetidas")
    if short:
        erros.append(f"{short} viagens com menos de 2 stop_times")
    if len(by_trip) != len(trip_service):
        erros.append(f"viagens sem stop_times: {len(trip_service) - len(by_trip)}")
    for tr in transfers:
        for k in ("from_stop_id", "to_stop_id"):
            if tr.get(k) and tr[k] not in stops_by_id:
                erros.append(f"transfer: stop inexistente {tr[k]}")
    if info:
        fi = info[0]
        hoje = datetime.now().strftime("%Y%m%d")
        if not (fi["feed_start_date"] <= hoje <= fi["feed_end_date"]):
            avisos.append(f"hoje {hoje} fora da janela {fi['feed_start_date']}..{fi['feed_end_date']}")
    routes_com_viagens = set(trip_route.values())
    if route_ids - routes_com_viagens:
        avisos.append(f"{len(route_ids - routes_com_viagens)} rotas sem viagens")
    res = {
        "zip": zip_path.name,
        "ok": not erros,
        "erros": erros[:100],
        "avisos": avisos,
        "contagens": {
            "agency": len(agency), "routes": len(routes), "trips": len(trips), "stops": len(stops),
            "stop_times": len(st), "shapes": len(shapes_ids), "shape_pts": len(shapes),
            "calendar": len(cal), "calendar_dates": len(cd), "transfers": len(transfers),
        },
        "rotas_por_agencia": dict(Counter(r["agency_id"] for r in routes)),
    }
    return res


def main():
    if sys.argv[1:]:
        ids = sys.argv[1:]
    else:
        from build import NETWORKS
        ids = list(NETWORKS)
    rc = 0
    for nid in ids:
        zip_path = GTFS / nid / f"{nid}.zip"
        if not zip_path.is_file():
            print(f"falta {zip_path}", file=sys.stderr)
            rc = 1
            continue
        res = validar(zip_path)
        out = GTFS / nid / "out"
        out.mkdir(parents=True, exist_ok=True)
        (out / "validacao.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if not res["ok"]:
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
