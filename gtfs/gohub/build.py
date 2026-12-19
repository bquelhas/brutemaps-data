#!/usr/bin/env python3
"""GTFS de redes regionais a partir dos planos normalizados do TML GO Hub.

Cada rede é um plano `operation_gtfs_normalized` activo publicado pelo TML GO Hub
(`https://go.tmlmobilidade.pt/hub/api/v1/<org>/plans`), com dados do GO sob CC BY 4.0.
O plano já vem normalizado; aqui limpam-se apenas colunas proprietárias do GO, removem-se
`shape_dist_traveled` (opcional, com arredondamentos que o validador assinala), juntam-se
serviços/calendário sem chaves duplicadas, filtram-se shapes não usados e geram-se
`feed_info.txt`/`attributions.txt` próprios. O zip é determinístico.

Uso:
  python3 build.py                 # todas as redes
  python3 build.py flaviamobil     # só uma
  python3 build.py --cache DIR
"""
import argparse
import csv
import io
import json
import urllib.request
import zipfile
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
GTFS = HERE.parent  # brutemaps-data/gtfs
UA = {"User-Agent": "brutemaps-data/gohub-gtfs (+https://github.com/bquelhas/brutemaps-data)"}
API = "https://go.tmlmobilidade.pt/hub/api/v1/{org}/plans"

# Redes: plano do GO Hub (id do plano e organizações onde o procurar) e metadados do feed.
NETWORKS = {
    "flaviamobil": dict(
        id="flaviamobil",
        name="Flaviamobil",
        agency_codes=["59"],  # plano activo: 1XTTM (2026-01-02..2027-02-28)
        orgs=["Y4FLB", "QCY2N"],
        licence="CC-BY 4.0 (TML GO Hub)",
    ),
    "rmtejo-ii": dict(
        id="rmtejo-ii",
        name="RMTejo II",
        agency_codes=["24"],  # plano activo: DHDVR (2026-10-01..2027-12-31)
        orgs=["Y4FLB"],
        licence="CC-BY 4.0 (TML GO Hub)",
    ),
}


def read_csv(raw):
    text = io.StringIO(raw.decode("utf-8-sig", "replace"))
    return list(csv.DictReader(text))


def zip_rows(z, name):
    try:
        return read_csv(z.read(name))
    except KeyError:
        return []


def fetch_plans(org, cache: Path):
    cache.mkdir(parents=True, exist_ok=True)
    fn = cache / f"plans_{org}.json"
    req = urllib.request.Request(API.format(org=org), headers=UA)
    raw = urllib.request.urlopen(req, timeout=60).read()
    fn.write_bytes(raw)
    data = json.loads(raw)
    if str(data.get("status_code", "200")) != "200" and data.get("error"):
        raise SystemExit(f"API plans {org}: {data.get('status_code')} {data.get('error')}")
    return data.get("data", [])


def find_plan(net, cache: Path):
    """Escolhe o plano activo do operador no GO Hub (o id do plano muda quando o
    operador publica um plano novo; o código de agência mantém-se, ex. Flaviamobil 59)."""
    codes = set(net["agency_codes"])
    candidatos, vistos = [], {}
    for org in net["orgs"]:
        for p in fetch_plans(org, cache):
            if str(p.get("agency_code") or "") not in codes:
                continue
            vistos[p.get("_id")] = p
            if p.get("is_active") and p.get("operation_gtfs_normalized_url"):
                key = p.get("_id")
                if key not in {c[1].get("_id") for c in candidatos}:
                    candidatos.append((org, p))
    if not candidatos:
        ids = ", ".join(f"{k} (active={v.get('is_active')}, {v.get('active_from')}..{v.get('active_until')})"
                        for k, v in sorted(vistos.items()))
        raise SystemExit(f"{net['id']}: nenhum plano activo com código de agência {sorted(codes)} "
                         f"nas orgs {net['orgs']}; encontrados: {ids or 'nenhum'}")
    # se houver mais de um activo, escolhe o de vigência mais recente que cubra hoje
    hoje = date.today().strftime("%Y%m%d")
    def rank(item):
        p = item[1]
        a, b = str(p.get("active_from") or ""), str(p.get("active_until") or "")
        dentro = a <= hoje <= b
        return (dentro, a, b)
    candidatos.sort(key=rank, reverse=True)
    if len(candidatos) > 1:
        print(f"  Aviso: {len(candidatos)} planos activos para {net['name']}: "
              f"{[p.get('_id') for _, p in candidatos]} — usado {candidatos[0][1].get('_id')}")
    return candidatos[0]


def download_plan(plan, cache: Path):
    pid = plan["_id"]
    fn = cache / f"{pid}.zip"
    h = plan.get("hash") or ""
    hfn = cache / f"{pid}.sha256"
    if fn.is_file() and fn.stat().st_size > 1024 and hfn.is_file() and hfn.read_text().strip() == h:
        return fn
    url = plan["operation_gtfs_normalized_url"]
    data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()
    if not data.startswith(b"PK"):
        raise SystemExit(f"{pid}: resposta não é zip ({len(data)} B)")
    fn.write_bytes(data)
    hfn.write_text(h)
    return fn


def write(dir_: Path, name, header, rows):
    with open(dir_ / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def build_network(net, cache: Path):
    org, plan = find_plan(net, cache)
    src = download_plan(plan, cache)
    conflicts = []
    with zipfile.ZipFile(src) as z:
        names = set(z.namelist())
        agency_in = zip_rows(z, "agency.txt")
        routes_in = zip_rows(z, "routes.txt")
        trips_in = zip_rows(z, "trips.txt")
        st_in = zip_rows(z, "stop_times.txt")
        stops_in = zip_rows(z, "stops.txt")
        cal_in = zip_rows(z, "calendar.txt")
        cd_in = zip_rows(z, "calendar_dates.txt")
        shapes_in = zip_rows(z, "shapes.txt")
        transfers_in = zip_rows(z, "transfers.txt")

    # agency: mantém a informação do plano, sem emails de exemplo/placeholder
    agencies = []
    seen_ag = set()
    for a in agency_in:
        aid = (a.get("agency_id") or "").strip()
        if not aid or aid in seen_ag:
            continue
        seen_ag.add(aid)
        email = (a.get("agency_email") or "").strip()
        if "@example." in email:
            email = ""
        agencies.append({
            "agency_id": aid,
            "agency_name": (a.get("agency_name") or net["name"]).strip(),
            "agency_url": (a.get("agency_url") or "").strip(),
            "agency_timezone": (a.get("agency_timezone") or "Europe/Lisbon").strip() or "Europe/Lisbon",
            "agency_lang": (a.get("agency_lang") or "pt").strip() or "pt",
            "agency_phone": (a.get("agency_phone") or "").strip(),
            "agency_fare_url": (a.get("agency_fare_url") or "").strip(),
            "agency_email": email,
        })
    if not agencies:
        conflicts.append("agency.txt vazio no plano de origem")

    # routes
    routes = []
    seen_r = set()
    for r in routes_in:
        rid = (r.get("route_id") or "").strip()
        if rid in seen_r:
            conflicts.append(f"route_id duplicado {rid}")
        seen_r.add(rid)
        routes.append({
            "route_id": rid,
            "agency_id": (r.get("agency_id") or "").strip(),
            "route_short_name": (r.get("route_short_name") or "").strip(),
            "route_long_name": (r.get("route_long_name") or "").strip(),
            "route_desc": (r.get("route_desc") or "").strip(),
            "route_type": (r.get("route_type") or "3").strip() or "3",
            "route_url": (r.get("route_url") or "").strip(),
            "route_color": (r.get("route_color") or "").strip(),
            "route_text_color": (r.get("route_text_color") or "").strip(),
        })

    # trips
    trips = []
    seen_t = set()
    used_services = set()
    for t in trips_in:
        tid = (t.get("trip_id") or "").strip()
        sid = (t.get("service_id") or "").strip()
        if tid in seen_t:
            conflicts.append(f"trip_id duplicado {tid}")
        seen_t.add(tid)
        used_services.add(sid)
        trips.append({
            "route_id": (t.get("route_id") or "").strip(),
            "service_id": sid,
            "trip_id": tid,
            "trip_headsign": (t.get("trip_headsign") or "").strip(),
            "trip_short_name": (t.get("trip_short_name") or "").strip(),
            "direction_id": (t.get("direction_id") or "").strip(),
            "block_id": (t.get("block_id") or "").strip(),
            "shape_id": (t.get("shape_id") or "").strip(),
            "wheelchair_accessible": (t.get("wheelchair_accessible") or "").strip(),
            "bikes_allowed": (t.get("bikes_allowed") or "").strip(),
        })

    # stop_times (sem shape_dist_traveled)
    stoptimes = []
    for st in st_in:
        stoptimes.append({
            "trip_id": (st.get("trip_id") or "").strip(),
            "arrival_time": (st.get("arrival_time") or "").strip(),
            "departure_time": (st.get("departure_time") or "").strip(),
            "stop_id": (st.get("stop_id") or "").strip(),
            "stop_sequence": (st.get("stop_sequence") or "").strip(),
            "stop_headsign": (st.get("stop_headsign") or "").strip(),
            "pickup_type": (st.get("pickup_type") or "").strip(),
            "drop_off_type": (st.get("drop_off_type") or "").strip(),
            "continuous_pickup": (st.get("continuous_pickup") or "").strip(),
            "continuous_drop_off": (st.get("continuous_drop_off") or "").strip(),
            "timepoint": (st.get("timepoint") or "").strip() or "1",
        })

    # stops
    stops = {}
    for s in stops_in:
        sid = (s.get("stop_id") or "").strip()
        if not sid:
            continue
        try:
            lat = f"{float(s.get('stop_lat', '')):.6f}"
            lon = f"{float(s.get('stop_lon', '')):.6f}"
        except ValueError:
            lat, lon = (s.get("stop_lat") or "").strip(), (s.get("stop_lon") or "").strip()
        row = {
            "stop_id": sid,
            "stop_name": (s.get("stop_name") or "").strip(),
            "stop_lat": lat,
            "stop_lon": lon,
            "stop_code": (s.get("stop_code") or "").strip(),
            "location_type": (s.get("location_type") or "").strip() or "0",
            "parent_station": (s.get("parent_station") or "").strip(),
            "platform_code": (s.get("platform_code") or "").strip(),
            "zone_id": (s.get("zone_id") or "").strip(),
            "wheelchair_boarding": (s.get("wheelchair_boarding") or "").strip(),
        }
        old = stops.get(sid)
        if old is None:
            stops[sid] = row
        elif (old["stop_lat"], old["stop_lon"], old["stop_name"]) != (row["stop_lat"], row["stop_lon"], row["stop_name"]):
            conflicts.append(f"stop_id {sid} com valores diferentes")

    # calendar
    calendar = []
    seen_svc = set()
    cal_start, cal_end = None, None
    for c in cal_in:
        sid = (c.get("service_id") or "").strip()
        if sid in seen_svc:
            continue
        seen_svc.add(sid)
        start = (c.get("start_date") or "").strip()
        end = (c.get("end_date") or "").strip()
        cal_start = start if cal_start is None else min(cal_start, start)
        cal_end = end if cal_end is None else max(cal_end, end)
        calendar.append({
            "service_id": sid,
            "monday": (c.get("monday") or "0").strip() or "0",
            "tuesday": (c.get("tuesday") or "0").strip() or "0",
            "wednesday": (c.get("wednesday") or "0").strip() or "0",
            "thursday": (c.get("thursday") or "0").strip() or "0",
            "friday": (c.get("friday") or "0").strip() or "0",
            "saturday": (c.get("saturday") or "0").strip() or "0",
            "sunday": (c.get("sunday") or "0").strip() or "0",
            "start_date": start,
            "end_date": end,
        })
    uniq_cd = {}
    for c in cd_in:
        sid = (c.get("service_id") or "").strip()
        d = (c.get("date") or "").strip()
        exc = (c.get("exception_type") or "").strip()
        if sid not in used_services:
            continue
        uniq_cd[(sid, d)] = {"service_id": sid, "date": d, "exception_type": exc}
        d_start = d_end = d
        cal_start = d_start if cal_start is None else min(cal_start, d_start)
        cal_end = d_end if cal_end is None else max(cal_end, d_end)
    cal_dates = sorted(uniq_cd.values(), key=lambda c: (c["service_id"], c["date"]))

    # shapes usados: ordenar por sequência (alguns planos do GO trazem as linhas
    # de um shape fora de ordem) e confirmar que as sequências são únicas
    used_shapes = {t["shape_id"] for t in trips if t["shape_id"]}
    by_shape = {}
    for sh in shapes_in:
        shp = (sh.get("shape_id") or "").strip()
        if shp not in used_shapes:
            continue
        try:
            seq = int(float((sh.get("shape_pt_sequence") or "").strip()))
        except ValueError:
            conflicts.append(f"shape {shp}: sequência inválida {(sh.get('shape_pt_sequence') or '').strip()!r}")
            continue
        by_shape.setdefault(shp, []).append((seq, {
            "shape_id": shp,
            "shape_pt_lat": (sh.get("shape_pt_lat") or "").strip(),
            "shape_pt_lon": (sh.get("shape_pt_lon") or "").strip(),
            "shape_pt_sequence": str(seq),
        }))
    shapes = []
    for shp in sorted(by_shape):
        pts = sorted(by_shape[shp], key=lambda p: p[0])
        seqs = [p[0] for p in pts]
        if len(set(seqs)) != len(seqs):
            conflicts.append(f"shape {shp}: sequências de pontos repetidas")
            # mantém a primeira ocorrência de cada sequência para não gerar shape inválido
            seen_seq = set()
            pts = [(q, r) for q, r in pts if not (q in seen_seq or seen_seq.add(q))]
        shapes.extend(r for _, r in pts)

    # transfers (opcional)
    transfers = []
    for tr in transfers_in:
        transfers.append({k: (tr.get(k) or "").strip() for k in (
            "from_stop_id", "to_stop_id", "from_route_id", "to_route_id",
            "from_trip_id", "to_trip_id", "transfer_type", "min_transfer_time",
        )})

    # janela do feed: datas de serviço reais, limitadas à vigência do plano no GO.
    # (há planos com calendar_dates antigos fora da vigência e planos cujo calendário
    #  acaba antes do fim da vigência; a janela publicada é a intersecção das duas)
    plan_start = str(plan.get("active_from") or "")
    plan_end = str(plan.get("active_until") or "")
    inicio = [d for d in (cal_start, plan_start) if d and len(d) == 8]
    fim = [d for d in (cal_end, plan_end) if d and len(d) == 8]
    feed_start = max(inicio) if inicio else date.today().strftime("%Y%m%d")
    feed_end = min(fim) if fim else date.today().strftime("%Y%m%d")
    versao = f"{net['id']}-tml-{plan['agency_code']}:{plan['_id']}" if plan.get("agency_code") else f"{net['id']}-tml-{plan['_id']}"

    net_dir = GTFS / net["id"]
    out = net_dir / "out"
    out.mkdir(parents=True, exist_ok=True)
    write(out, "agency.txt", ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang", "agency_phone", "agency_fare_url", "agency_email"], agencies)
    write(out, "routes.txt", ["route_id", "agency_id", "route_short_name", "route_long_name", "route_desc", "route_type", "route_url", "route_color", "route_text_color"], routes)
    write(out, "trips.txt", ["route_id", "service_id", "trip_id", "trip_headsign", "trip_short_name", "direction_id", "block_id", "shape_id", "wheelchair_accessible", "bikes_allowed"], trips)
    write(out, "stops.txt", ["stop_id", "stop_name", "stop_lat", "stop_lon", "stop_code", "location_type", "parent_station", "platform_code", "zone_id", "wheelchair_boarding"], [stops[k] for k in sorted(stops)])
    write(out, "stop_times.txt", ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence", "stop_headsign", "pickup_type", "drop_off_type", "continuous_pickup", "continuous_drop_off", "timepoint"], stoptimes)
    if calendar:
        write(out, "calendar.txt", ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"], calendar)
    write(out, "calendar_dates.txt", ["service_id", "date", "exception_type"], cal_dates)
    write(out, "shapes.txt", ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"], shapes)
    if transfers:
        write(out, "transfers.txt", ["from_stop_id", "to_stop_id", "from_route_id", "to_route_id", "from_trip_id", "to_trip_id", "transfer_type", "min_transfer_time"], transfers)
    write(out, "feed_info.txt", ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version", "feed_contact_url"],
          [{
              "feed_publisher_name": "brute maps (dados oficiais TML GO Hub; não oficial)",
              "feed_publisher_url": "https://github.com/bquelhas/brutemaps-data",
              "feed_lang": "pt",
              "feed_start_date": feed_start,
              "feed_end_date": feed_end,
              "feed_version": versao,
              "feed_contact_url": "https://github.com/bquelhas/brutemaps-data/issues",
          }])
    write(out, "attributions.txt", ["attribution_id", "agency_id", "organization_name", "is_producer", "is_operator", "is_authority", "attribution_url", "attribution_email", "attribution_phone"],
          [{
              "attribution_id": "tml-go-hub",
              "agency_id": "",
              "organization_name": "TML GO Hub — Transportes Metropolitanos de Lisboa",
              "is_producer": "1", "is_operator": "1", "is_authority": "1",
              "attribution_url": "https://go.tmlmobilidade.pt",
              "attribution_email": "go@tmlmobilidade.pt",
              "attribution_phone": "",
          }])

    meta = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "rede": net["name"],
        "fonte": API.format(org=org),
        "organizacao": org,
        "plano": {
            "plan_id": plan["_id"], "agency_code": plan.get("agency_code"),
            "agency_name": plan.get("agency_name"), "hash": plan.get("hash"),
            "active_from": plan.get("active_from"), "active_until": plan.get("active_until"),
        },
        "licenca": net["licence"],
        "feed_info": {"feed_start_date": feed_start, "feed_end_date": feed_end, "feed_version": versao},
        "conflitos": conflicts,
        "contagens": {
            "agencies": len(agencies), "routes": len(routes), "trips": len(trips),
            "stops": len(stops), "stop_times": len(stoptimes),
            "shapes": len({x["shape_id"] for x in shapes}), "shape_pts": len(shapes),
            "calendar": len(calendar), "calendar_dates": len(cal_dates),
            "transfers": len(transfers),
        },
    }
    (out / "relatorio.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    zip_out = net_dir / f"{net['id']}.zip"
    with zipfile.ZipFile(zip_out, "w", zipfile.ZIP_DEFLATED) as z:
        files = sorted(p for p in out.glob("*.txt"))
        for f in files:
            info = zipfile.ZipInfo(f.name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, f.read_bytes())
    print(f"{net['name']}: {len(routes)} rotas, {len(trips)} viagens, {len(stops)} paragens, "
          f"{len(stoptimes)} stop_times, {len({x['shape_id'] for x in shapes})} shapes "
          f"({feed_start}..{feed_end})")
    if conflicts:
        print(f"  Aviso: {len(conflicts)} conflitos (ver out/relatorio.json)")
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("redes", nargs="*", help="ids das redes (omissão: todas)")
    ap.add_argument("--cache", default=str(Path.home() / ".cache" / "brutemaps" / "gohub"))
    args = ap.parse_args()
    cache = Path(args.cache)
    ids = args.redes or list(NETWORKS)
    for nid in ids:
        if nid not in NETWORKS:
            raise SystemExit(f"rede desconhecida: {nid} (opções: {', '.join(NETWORKS)})")
        build_network(NETWORKS[nid], cache)


if __name__ == "__main__":
    main()
