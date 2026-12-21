#!/usr/bin/env python3
"""GTFS da rede UNIR (Área Metropolitana do Porto) a partir dos planos oficiais do TML GO Hub.

Fonte (oficial, CC BY 4.0 — dados do TML GO Hub; TMP não declara licença própria):
  GET https://go.tmlmobilidade.pt/hub/api/v1/53JAZ/plans
  -> planos ativos (UT1..UT6; atualmente UT1..UT5) com operation_gtfs_normalized_url

O GO já normaliza os planos operador a operador; aqui juntam-se os planos ativos num só
GTFS standard (sem colunas/ficheiros proprietários do GO/TML), com IDs prefixados por
operador para não colidirem, feed_info e attributions. Em falta nos planos oficiais (UT6 e
entradas vazias UT4/UT5), `fonte_AMP.py` completa com a API do Tiago Oliveira (autorizada).
O zip final fica em `unir.zip`; os CSV em `out/`. Gera também `unir-tml.zip`, a mesma rede
com os `trip_id`/`route_id`/`shape_id` no formato do GTFS-RT do GO Hub (`[plano][agência]…` e
`[agência]…`) para o Transitous cruzar o RT oficial sem reescrever os IDs.

Uso:
  python3 build.py                 # descarrega os planos ativos (cache em ~/.cache/brutemaps/unir)
  python3 build.py --cache DIR
  python3 build.py --fonte-dir DIR # usa zips já descarregados (modo offline)
"""
import argparse
import csv
import hashlib
import io
import json
import os
import sys
import urllib.request
import zipfile
from collections import Counter
from datetime import date, datetime
from pathlib import Path
import fonte_AMP

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
ZIP_OUT = HERE / "unir.zip"
ZIP_TML_OUT = HERE / "unir-tml.zip"
API_PLANS = "https://go.tmlmobilidade.pt/hub/api/v1/53JAZ/plans"
ORG_ID = "53JAZ"
AGENCY_CODES = ["UT1", "UT2", "UT3", "UT4", "UT5", "UT6"]
UA = {"User-Agent": "brutemaps-data/unir-gtfs (+https://github.com/bquelhas/brutemaps-data)"}


def read_csv(path_or_bytes, encoding="utf-8-sig"):
    if isinstance(path_or_bytes, (bytes, bytearray)):
        text = io.StringIO(path_or_bytes.decode(encoding, "replace"))
    else:
        text = open(path_or_bytes, encoding=encoding, newline="")
    with text as fh:
        return list(csv.DictReader(fh))


def zip_rows(z, name):
    try:
        raw = z.read(name)
    except KeyError:
        return []
    return read_csv(raw)


def fetch_plans(cache: Path):
    cache.mkdir(parents=True, exist_ok=True)
    meta = cache / "plans.json"
    req = urllib.request.Request(API_PLANS, headers=UA)
    raw = urllib.request.urlopen(req, timeout=30).read()
    meta.write_bytes(raw)
    data = json.loads(raw)
    if str(data.get("status_code", "200")) != "200" and data.get("error"):
        raise SystemExit(f"API plans: {data.get('status_code')} {data.get('error')}")
    return data["data"]


def pick_active(plans):
    out = []
    for p in plans:
        if not p.get("is_active"):
            continue
        if p.get("agency_code") not in AGENCY_CODES:
            continue
        if not p.get("operation_gtfs_normalized_url"):
            continue
        out.append(p)
    out.sort(key=lambda p: p["agency_code"])
    return out


def download_plan(p, cache: Path):
    code = p["agency_code"]
    pid = p["_id"]
    fn = cache / f"{code}_{pid}.zip"
    if fn.is_file() and fn.stat().st_size > 1024:
        return fn
    url = p["operation_gtfs_normalized_url"]
    data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()
    if not data.startswith(b"PK"):
        raise SystemExit(f"{code}: resposta não é zip ({len(data)} B)")
    fn.write_bytes(data)
    return fn


def prefix(code, value):
    if not value:
        return value
    low = code.lower()
    if value.lower().startswith(low + ":"):
        return value
    return f"{low}:{value}"


def service_prefix(code, value):
    if not value:
        return value
    low = code.lower()
    # os planos já usam ut1:, ut2:, ...; garantir o prefixo mesmo quando não usam
    if value.lower().startswith(low + ":"):
        return value
    return f"{low}:{value}"


def fmt_date(d: date) -> str:
    return d.strftime("%Y%m%d")


def build(planos, cache: Path, fonte_dir: Path | None = None, com_tiago: bool = True):
    OUT.mkdir(parents=True, exist_ok=True)
    agencies = {}
    routes, trips, stoptimes, stops, shapes, calendar, cal_dates = [], [], [], {}, [], [], []
    seen = {k: set() for k in ("route", "trip", "shape", "service")}
    conflicts = []

    for p in planos:
        code = p["agency_code"].upper()
        low = code.lower()
        fn = None
        if fonte_dir:
            cand = sorted(Path(fonte_dir).glob(f"{code}_*.zip"))
            if cand:
                fn = cand[-1]
        if fn is None:
            fn = download_plan(p, cache)
        with zipfile.ZipFile(fn) as z:
            names = set(z.namelist())
            ag = zip_rows(z, "agency.txt")
            for a in ag:
                agencies[low] = {
                    "agency_id": low,
                    "agency_name": "UNIR",
                    "agency_url": "https://www.unirmobilidade.pt",
                    "agency_timezone": "Europe/Lisbon",
                    "agency_lang": "pt",
                    "agency_phone": "+351 226 158 151",
                    "agency_fare_url": "https://www.unir.pt/tarifarios",
                }
            # routes
            for r in zip_rows(z, "routes.txt"):
                rid = prefix(code, r.get("route_id", "").strip())
                if rid in seen["route"]:
                    conflicts.append(f"route_id duplicado {rid} ({code})")
                seen["route"].add(rid)
                routes.append({
                    "route_id": rid,
                    "agency_id": low,
                    "route_short_name": r.get("route_short_name", "").strip(),
                    "route_long_name": r.get("route_long_name", "").strip(),
                    "route_desc": r.get("route_desc", "").strip(),
                    "route_type": r.get("route_type", "3").strip() or "3",
                    "route_url": r.get("route_url", "").strip(),
                    "route_color": r.get("route_color", "").strip(),
                    "route_text_color": r.get("route_text_color", "").strip(),
                })
            # trips
            for t in zip_rows(z, "trips.txt"):
                tid = prefix(code, t.get("trip_id", "").strip())
                rid = prefix(code, t.get("route_id", "").strip())
                sid = service_prefix(code, t.get("service_id", "").strip())
                shp = prefix(code, (t.get("shape_id") or "").strip())
                if tid in seen["trip"]:
                    conflicts.append(f"trip_id duplicado {tid} ({code})")
                seen["trip"].add(tid)
                trips.append({
                    "route_id": rid,
                    "service_id": sid,
                    "trip_id": tid,
                    "trip_headsign": t.get("trip_headsign", "").strip(),
                    "trip_short_name": t.get("trip_short_name", "").strip(),
                    "direction_id": t.get("direction_id", "").strip(),
                    "block_id": t.get("block_id", "").strip(),
                    "shape_id": shp,
                    "wheelchair_accessible": t.get("wheelchair_accessible", "").strip(),
                    "bikes_allowed": t.get("bikes_allowed", "").strip(),
                })
            # stop_times
            for st in zip_rows(z, "stop_times.txt"):
                tid = prefix(code, st.get("trip_id", "").strip())
                stoptimes.append({
                    "trip_id": tid,
                    "arrival_time": st.get("arrival_time", "").strip(),
                    "departure_time": st.get("departure_time", "").strip(),
                    "stop_id": st.get("stop_id", "").strip(),
                    "stop_sequence": st.get("stop_sequence", "").strip(),
                    "stop_headsign": st.get("stop_headsign", "").strip(),
                    "pickup_type": st.get("pickup_type", "").strip(),
                    "drop_off_type": st.get("drop_off_type", "").strip(),
                    "continuous_pickup": st.get("continuous_pickup", "").strip(),
                    "continuous_drop_off": st.get("continuous_drop_off", "").strip(),
                    "timepoint": st.get("timepoint", "").strip() or "1",
                })
            # stops: union by stop_id; os planos partilham a mesma lista
            for s in zip_rows(z, "stops.txt"):
                sid = s.get("stop_id", "").strip()
                if not sid:
                    continue
                try:
                    lat = f"{float(s.get('stop_lat', '')):.6f}"
                    lon = f"{float(s.get('stop_lon', '')):.6f}"
                except ValueError:
                    lat, lon = s.get("stop_lat", "").strip(), s.get("stop_lon", "").strip()
                row = {
                    "stop_id": sid,
                    "stop_name": s.get("stop_name", "").strip(),
                    "stop_lat": lat,
                    "stop_lon": lon,
                    "stop_code": s.get("stop_code", "").strip(),
                    "location_type": s.get("location_type", "").strip() or "0",
                    "parent_station": s.get("parent_station", "").strip(),
                    "platform_code": s.get("platform_code", "").strip(),
                    "zone_id": s.get("zone_id", "").strip(),
                    "wheelchair_boarding": s.get("wheelchair_boarding", "").strip(),
                }
                old = stops.get(sid)
                if old is None:
                    stops[sid] = row
                else:
                    if (old["stop_lat"], old["stop_lon"], old["stop_name"]) != (row["stop_lat"], row["stop_lon"], row["stop_name"]):
                        conflicts.append(f"stop_id {sid} com valores diferentes entre planos ({code})")
            # calendar
            for c in zip_rows(z, "calendar.txt"):
                sid = service_prefix(code, c.get("service_id", "").strip())
                if sid in seen["service"]:
                    continue
                seen["service"].add(sid)
                calendar.append({
                    "service_id": sid,
                    "monday": c.get("monday", "0").strip() or "0",
                    "tuesday": c.get("tuesday", "0").strip() or "0",
                    "wednesday": c.get("wednesday", "0").strip() or "0",
                    "thursday": c.get("thursday", "0").strip() or "0",
                    "friday": c.get("friday", "0").strip() or "0",
                    "saturday": c.get("saturday", "0").strip() or "0",
                    "sunday": c.get("sunday", "0").strip() or "0",
                    "start_date": c.get("start_date", "").strip(),
                    "end_date": c.get("end_date", "").strip(),
                })
            for c in zip_rows(z, "calendar_dates.txt"):
                sid = service_prefix(code, c.get("service_id", "").strip())
                seen["service"].add(sid)
                cal_dates.append({
                    "service_id": sid,
                    "date": c.get("date", "").strip(),
                    "exception_type": c.get("exception_type", "").strip(),
                })
        # shapes são recolhidos abaixo, por plano, com controlo por shape_id
    shapes = []
    seen_shape_ids = set()
    for p in planos:
        code = p["agency_code"].upper()
        fn = None
        if fonte_dir:
            cand = sorted(Path(fonte_dir).glob(f"{code}_*.zip"))
            if cand:
                fn = cand[-1]
        if fn is None:
            fn = download_plan(p, cache)
        with zipfile.ZipFile(fn) as z:
            for sh in zip_rows(z, "shapes.txt"):
                shp = prefix(code, sh.get("shape_id", "").strip())
                seen_shape_ids.add(shp)
                shapes.append({
                    "shape_id": shp,
                    "shape_pt_lat": sh.get("shape_pt_lat", "").strip(),
                    "shape_pt_lon": sh.get("shape_pt_lon", "").strip(),
                    "shape_pt_sequence": sh.get("shape_pt_sequence", "").strip(),
                    "shape_dist_traveled": sh.get("shape_dist_traveled", "").strip(),
                })

    # Datas de serviço publicadas pelo GO (planos ativos)
    starts = [str(p.get("active_from")) for p in planos if p.get("active_from")]
    ends = [str(p.get("active_until")) for p in planos if p.get("active_until")]
    feed_start = min(starts) if starts else date.today().strftime("%Y%m%d")
    feed_end = max(ends) if ends else date.today().strftime("%Y%m%d")
    today = date.today()

    extra_log = {}
    if com_tiago:
        fonte_AMP.add_missing(
            routes, trips, stoptimes, stops, shapes, cal_dates, seen, agencies,
            cache, feed_start, feed_end, extra_log,
        )
    versao = "unir-tml-" + "+".join(f"{p['agency_code']}:{p['_id']}" for p in planos)
    if extra_log.get("tiago_viagens_adicionadas"):
        versao += "+tiago"

    # o validador MobilityData exige chaves (service_id,date) únicas e não quer distâncias
    # de shape arredondadas acima do último ponto; removemos shape_dist_traveled (opcional)
    # e ficamos só com shapes usados por viagens.
    uniq_cd = {}
    for c in cal_dates:
        uniq_cd[(c["service_id"], c["date"])] = c
    cal_dates = sorted(uniq_cd.values(), key=lambda c: (c["service_id"], c["date"]))
    used_shapes = {t.get("shape_id", "") for t in trips if t.get("shape_id")}
    shapes = [x for x in shapes if x["shape_id"] in used_shapes]

    def write(name, header, rows):
        with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=header, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    write("agency.txt", ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang", "agency_phone", "agency_fare_url"],
          [agencies[k] for k in sorted(agencies)])
    write("routes.txt", ["route_id", "agency_id", "route_short_name", "route_long_name", "route_desc", "route_type", "route_url", "route_color", "route_text_color"], routes)
    write("trips.txt", ["route_id", "service_id", "trip_id", "trip_headsign", "trip_short_name", "direction_id", "block_id", "shape_id", "wheelchair_accessible", "bikes_allowed"], trips)
    write("stops.txt", ["stop_id", "stop_name", "stop_lat", "stop_lon", "stop_code", "location_type", "parent_station", "platform_code", "zone_id", "wheelchair_boarding"],
          [stops[k] for k in sorted(stops)])
    write("stop_times.txt", ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence", "stop_headsign", "pickup_type", "drop_off_type", "continuous_pickup", "continuous_drop_off", "timepoint"], stoptimes)
    write("calendar.txt", ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"], calendar)
    write("calendar_dates.txt", ["service_id", "date", "exception_type"], cal_dates)
    write("shapes.txt", ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"], shapes)
    write("feed_info.txt", ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version", "feed_contact_url"],
          [{
              "feed_publisher_name": "brute maps (dados oficiais TMP via TML GO Hub; não oficial)",
              "feed_publisher_url": "https://github.com/bquelhas/brutemaps-data",
              "feed_lang": "pt",
              "feed_start_date": feed_start,
              "feed_end_date": feed_end,
              "feed_version": versao,
              "feed_contact_url": "https://github.com/bquelhas/brutemaps-data/issues",
          }])
    write("attributions.txt", ["attribution_id", "agency_id", "organization_name", "is_producer", "is_operator", "is_authority", "attribution_url", "attribution_email", "attribution_phone"],
          [{
              "attribution_id": "tml-go-hub",
              "agency_id": "",
              "organization_name": "TMP — Transportes Metropolitanos do Porto (dados via TML GO Hub)",
              "is_producer": "1", "is_operator": "1", "is_authority": "1",
              "attribution_url": "https://go.tmlmobilidade.pt",
              "attribution_email": "go@tmlmobilidade.pt",
              "attribution_phone": "",
          }])

    # Guardar relatório de fontes (útil para a validação posterior)
    meta_out = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "fonte": API_PLANS,
        "organizacao": ORG_ID,
        "planos": [{"agency_code": p["agency_code"], "agency_name": p.get("agency_name"), "plan_id": p["_id"],
                    "active_from": p.get("active_from"), "active_until": p.get("active_until"),
                    "feed_version": p.get("hash")} for p in planos],
        "agencias_em_falta": [c for c in AGENCY_CODES if c not in {p["agency_code"] for p in planos}],
        "conflitos": conflicts,
        "tiago": extra_log,
        "contagens": {"agencies": len(agencies), "routes": len(routes), "trips": len(trips), "stops": len(stops),
                      "stop_times": len(stoptimes), "shapes": len({x["shape_id"] for x in shapes}), "calendar": len(calendar), "calendar_dates": len(cal_dates)},
    }
    (OUT / "relatorio.json").write_text(json.dumps(meta_out, ensure_ascii=False, indent=2), encoding="utf-8")

    # zip determinístico (mesmos planos -> mesmos bytes; datas fixas nos membros)
    with zipfile.ZipFile(ZIP_OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(OUT.glob("*.txt")):
            info = zipfile.ZipInfo(f.name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, f.read_bytes())
    write_tml_rt_zip(planos)
    print(f"UNIR GTFS: {len(routes)} rotas, {len(trips)} viagens, {len(stops)} paragens, {len(stoptimes)} stop_times, {len({x['shape_id'] for x in shapes})} shapes")
    if extra_log:
        print(f"Tiago: +{extra_log.get('tiago_rotas_adicionadas', 0)} rotas, +{extra_log.get('tiago_viagens_adicionadas', 0)} viagens, "
              f"vazias={len(extra_log.get('tiago_rotas_vazias', []))}")
    if meta_out["agencias_em_falta"]:
        print("Aviso: agências sem plano ativo publicado pelo GO:", ", ".join(meta_out["agencias_em_falta"]))
    if conflicts:
        print(f"Aviso: {len(conflicts)} conflitos (ver out/relatorio.json)")
    return meta_out




def write_tml_rt_zip(planos):
    """Copia `out/` para `unir-tml.zip` com os IDs das viagens/rotas/shapes iguais aos do
    GTFS-RT do GO Hub (`[plano][agência]` à frente, `[agência]` nas rotas), mantendo os
    `stop_id` `prg:...` que o RT também usa. A UT6 (suplemento Tiago) fica com os IDs `ut6:`."""
    trip_prefix, route_prefix = {}, {}
    for p in planos:
        code = p["agency_code"].lower()
        plan_id = p["_id"]
        agency_id = p.get("agency_id") or ""
        if agency_id:
            trip_prefix[code] = f"[{plan_id}][{agency_id}]"
            route_prefix[code] = f"[{agency_id}]"

    def remap(mapping, value):
        if not value or ":" not in value:
            return value
        pref, rest = value.split(":", 1)
        return mapping[pref] + rest if pref in mapping else value

    rules = {
        "routes.txt": {"route_id": route_prefix},
        "trips.txt": {"route_id": route_prefix, "trip_id": trip_prefix, "shape_id": trip_prefix},
        "stop_times.txt": {"trip_id": trip_prefix},
        "shapes.txt": {"shape_id": trip_prefix},
    }
    with zipfile.ZipFile(ZIP_TML_OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(OUT.glob("*.txt")):
            with open(f, encoding="utf-8", newline="") as fh:
                reader = csv.DictReader(fh)
                header = list(reader.fieldnames or [])
                rows = list(reader)
            for r in rows:
                for col, mapping in rules.get(f.name, {}).items():
                    r[col] = remap(mapping, r.get(col, ""))
                if f.name == "feed_info.txt":
                    r["feed_version"] = (r.get("feed_version", "") + "+rtids").strip("+")
            buf = io.StringIO()
            w = csv.DictWriter(buf, fieldnames=header, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
            info = zipfile.ZipInfo(f.name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, buf.getvalue().encode("utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(Path.home() / ".cache" / "brutemaps" / "unir"))
    ap.add_argument("--fonte-dir", default=None)
    ap.add_argument("--sem-tiago", action="store_true", help="só planos oficiais do TML GO Hub")
    args = ap.parse_args()
    cache = Path(args.cache)
    if args.fonte_dir:
        # modo offline: usa os planos que estiverem em --fonte-dir
        fonte = Path(args.fonte_dir)
        plans = []
        for fn in sorted(fonte.glob("*.zip")):
            plans.append({"agency_code": fn.name.split("_")[0], "_id": fn.stem, "operation_gtfs_normalized_url": str(fn),
                          "is_active": True})
        build(plans, cache, fonte_dir=fonte, com_tiago=not args.sem_tiago)
    else:
        plans = pick_active(fetch_plans(cache))
        if not plans:
            raise SystemExit("nenhum plano ativo na API")
        print("Planos ativos:", ", ".join(f"{p['agency_code']}:{p['_id']} ({p['active_from']}..{p['active_until']})" for p in plans))
        build(plans, cache, com_tiago=not args.sem_tiago)


if __name__ == "__main__":
    main()
