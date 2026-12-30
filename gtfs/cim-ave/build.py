#!/usr/bin/env python3
"""CIM do Ave / Ave Mobilidade — GTFS limpo para 2027 (derivado do feed oficial 2026).

O último GTFS oficial publicado pela CIM do Ave / Associação de Municípios
Pentágono Urbano (Minho Access Point / NAP IMT #10226, CC BY 4.0) é a versão
`gtfs_ave_v9.13_20261103-2.zip` (96 rotas, 3 792 paragens), válida só até
31 dez 2026. A 30 dez 2026 não existia versão 2027 no Minho Access Point, NAP
do IMT, dados.gov.pt nem cim-ave.pt; o site da operadora (avemobilidade.pt /
API Opt.MoveMe) mantém os mesmos horários de 2026 e anuncia alterações pontuais
a partir de 4 jan 2027 (aviso #107, linha 7893).

Este script constrói um feed de recurso para 2027:

  * parte do zip oficial 2026 (CC BY 4.0);
  * remove ficheiros/colunas não standard que causavam os erros do validador
    (`fare_rules.txt` com chaves inválidas, `shape_dist_traveled`,
    `transfers_ami.txt` proprietário);
  * reescreve os calendários para 2027-01-01..2027-12-31, preservando os
    padrões de serviço do feed oficial (anuais, escolares E-*, férias FE-*,
    serviços sazonais de verão/agosto e serviços semanais pontuais) e usando
    o calendário escolar português aproximado de 2027 (o mesmo de
    gtfs/taa/scripts/gtfs_rules.py);
  * aplica a única alteração oficial anunciada para 2027 encontrada no aviso
    da operadora até 30 dez 2026 (linha 7893, viagem 17:05 -> 17:10 a partir
    de 4 jan 2027; +5 min em toda a viagem);
  * gera feed_info.txt e attributions.txt com o aviso de derivado/recolha e a
    atribuição CC BY 4.0 à CIM do Ave / Ave Mobilidade / Minho Access Point.

Uso:
  python3 build.py [--src ZIP] [--out ZIP]
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import os
import sys
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SRC_URL = ("https://minhoaccesspoint.eu/dataset/d4d6e951-1fb5-45f7-a36f-5484cc79a95d/"
           "resource/6c0214b5-cd48-40dd-b62e-47fcacce2af9/download/gtfs_ave_v9.13_20261103-2.zip")
SRC_SHA256 = "8e0f0db32fa3c04df9b17932c39c77462c114671030e947e97e4056f53fd80ba"

START = dt.date(2027, 1, 1)
END = dt.date(2027, 12, 31)

# Feriados nacionais de Portugal continental em 2027 (o feed oficial remove os
# feriados que calham a dia útil das classes A-U e afins; A-D/DF acrescentam
# serviço de domingo nos feriados).
HOLIDAYS = {
    dt.date(2027, 1, 1), dt.date(2027, 3, 26), dt.date(2027, 3, 28),
    dt.date(2027, 4, 25), dt.date(2027, 5, 1), dt.date(2027, 5, 27),
    dt.date(2027, 6, 10), dt.date(2027, 8, 15), dt.date(2027, 10, 5),
    dt.date(2027, 11, 1), dt.date(2027, 12, 1), dt.date(2027, 12, 8),
    dt.date(2027, 12, 25),
}
# Aviso #106 da operadora (15 dez 2026): sem serviço a 25 dez 2026 e 1 jan 2027.
NO_SERVICE = {dt.date(2027, 1, 1), dt.date(2027, 12, 25)}
CARNIVAL_BREAK = {dt.date(2027, 2, 8) + dt.timedelta(days=i) for i in range(3)}


def school_days():
    """Dias letivos aproximados em 2027 (Despacho n.º 8368/2024 e alterações):
    2.º período 04/01–19/03/2027 (interrupção de Carnaval 08–10/02),
    Páscoa 20/03–04/04, 3.º período 05/04–30/06/2027; setembro–dezembro de
    2027 (ano letivo 2027/28 ainda não publicado a 30/12/2026) aproximado a
    13/09–17/12/2027. Feriados nacionais excluídos."""
    out = set()
    periods = [
        (dt.date(2027, 1, 4), dt.date(2027, 3, 19)),
        (dt.date(2027, 4, 5), dt.date(2027, 6, 30)),
        (dt.date(2027, 9, 13), dt.date(2027, 12, 17)),
    ]
    d = START
    while d <= END:
        if d.weekday() < 5 and d not in HOLIDAYS and d not in CARNIVAL_BREAK:
            if any(a <= d <= b for a, b in periods):
                out.add(d)
        d += dt.timedelta(days=1)
    return out


SCHOOL = school_days()
HOLIDAY_WEEKDAYS = {d for d in HOLIDAYS if d.weekday() < 5}
SCHOOL_HOLIDAY_WEEKDAYS = {
    d for d in (START + dt.timedelta(days=i) for i in range((END - START).days + 1))
    if d.weekday() < 5 and d not in HOLIDAYS and d not in SCHOOL
}
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def read_csv(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig", "replace"))))


def zip_rows(z, name):
    try:
        return read_csv(z.read(name))
    except KeyError:
        return []


def old_active(cal, cds, svc, year=2026):
    """Datas ativas do serviço em 2026 no feed oficial (para inferir padrões)."""
    c = cal[svc]
    ex = {}
    for r in cds:
        if r["service_id"] == svc:
            ex[r["date"]] = r["exception_type"]
    out = set()
    d = dt.date(year, 1, 1)
    while d.year == year:
        s = d.strftime("%Y%m%d")
        a = False
        if c["start_date"] <= s <= c["end_date"] and c[WEEKDAYS[d.weekday()]] == "1":
            a = True
        if s in ex:
            a = ex[s] == "1"
        if a:
            out.add(d)
        d += dt.timedelta(days=1)
    return out


def base_dates(flags, year=2027):
    out = set()
    allowed = {i for i, k in enumerate(WEEKDAYS) if flags[i] == "1"}
    d = dt.date(year, 1, 1)
    while d.year == year:
        if d.weekday() in allowed:
            out.add(d)
        d += dt.timedelta(days=1)
    return out


def active_weekdays(dates):
    return {d.weekday() for d in dates}


def periods_from_dates(dates, max_gap=8):
    """Agrupa datas ativas em períodos contíguos (permitindo fins de semana)."""
    if not dates:
        return []
    ds = sorted(dates)
    out = [[ds[0], ds[0]]]
    for d in ds[1:]:
        if (d - out[-1][1]).days <= max_gap:
            out[-1][1] = d
        else:
            out.append([d, d])
    return out


def map_periods(dates, extra_weekdays=None, exclude_holidays=True, flags=None):
    """Transfere períodos (mês/dia) de 2026 para 2027, filtrando pelos dias
    da semana observados (ou calendário base) e feriados."""
    if not dates:
        return set()
    allowed = set(extra_weekdays) if extra_weekdays is not None else active_weekdays(dates)
    if flags is not None:
        fset = {i for i, k in enumerate(WEEKDAYS) if flags[i] == "1"}
        if fset:
            allowed = (allowed & fset) if allowed else fset
    out = set()
    for a, b in periods_from_dates(dates):
        def repl(d):
            day = min(d.day, 28) if d.month == 2 else d.day
            try:
                return dt.date(2027, d.month, day)
            except ValueError:
                return dt.date(2027, d.month, 28)
        x, y = repl(a), repl(b)
        # se o período foi cortado por o ano começar/terminar, preservar extremos
        if a.year == 2026 and a.month == 1 and a.day <= 2:
            x = dt.date(2027, 1, 1)
        if b.year == 2026 and b.month == 12 and b.day >= 30:
            y = dt.date(2027, 12, 31)
        d = x
        while d <= y:
            if d.weekday() in allowed and not (exclude_holidays and d in HOLIDAYS):
                out.add(d)
            d += dt.timedelta(days=1)
    return out


def nth_weekday(year, month, weekday, n):
    d = dt.date(year, month, 1)
    count = 0
    while d.month == month:
        if d.weekday() == weekday:
            count += 1
            if count == n:
                return d
        d += dt.timedelta(days=1)
    return None


def generate_dates(svc, flags, old):
    """Reconstrói as datas ativas de 2027 segundo o padrão oficial de 2026."""
    base_wd = {i for i, k in enumerate(WEEKDAYS) if flags[i] == "1"}
    if svc.startswith("A-") or svc in {"AUM-U"}:
        if svc in {"A-D", "A-DF"}:
            # domingos todo o ano + serviço de domingo nos feriados (menos 1 jan e
            # 25 dez, que o aviso #106 manda suprimir)
            out = set(base_dates(flags))
            for d in HOLIDAYS:
                if d not in NO_SERVICE:
                    out.add(d)
            return out
        if svc == "A-S":
            return base_dates(flags) - HOLIDAYS
        return base_dates(flags) - HOLIDAYS
    if svc in {"E-U", "EUI-U", "NUM-U", "UTAD-6"} or svc.startswith("E-"):
        # dias letivos (e, para UTAD-6, apenas as sextas letivas)
        return {d for d in SCHOOL if d.weekday() in base_wd}
    if svc.startswith("FE-"):
        return {d for d in SCHOOL_HOLIDAY_WEEKDAYS if d.weekday() in base_wd}
    if svc == "UTAD-DF":
        # domingos em período letivo (aproximação de 2026)
        periods = [(dt.date(2027, 1, 4), dt.date(2027, 3, 19)),
                   (dt.date(2027, 4, 5), dt.date(2027, 6, 30)),
                   (dt.date(2027, 9, 13), dt.date(2027, 12, 17))]
        return {d for d in (START + dt.timedelta(days=i) for i in range((END - START).days + 1))
                if d.weekday() == 6 and any(a <= d <= b for a, b in periods) and d not in HOLIDAYS}
    if svc == "AGO-U":
        return {d for d in base_dates(flags) if d.month == 8} - HOLIDAYS
    if svc == "XAGO1-U":
        return {d for d in base_dates(flags) - HOLIDAYS if d.month != 8}
    if svc in {"SB-1107", "SB-D"}:
        # eventos pontuais de julho de 2026 (2.º sábado / 2.º domingo)
        if len(old) == 1:
            d0 = next(iter(old))
            n = (d0.day - 1) // 7 + 1
            return {nth_weekday(2027, d0.month, d0.weekday(), n)}
    # restantes: transferir períodos de 2026 (mês/dia) para 2027
    return map_periods(old, flags=flags)


def shift_time(t, delta_min):
    if not t:
        return t
    parts = t.split(":")
    if len(parts) < 2:
        return t
    h, m = int(parts[0]), int(parts[1])
    s = int(parts[2]) if len(parts) > 2 and parts[2] else 0
    total = h * 3600 + m * 60 + s + delta_min * 60
    return f"{total // 3600:02d}:{(total % 3600) // 60:02d}:{total % 60:02d}"


def get_source(path):
    if path and Path(path).is_file():
        p = Path(path)
    else:
        raw = HERE / "raw"
        raw.mkdir(parents=True, exist_ok=True)
        p = raw / "gtfs_ave_v9.13_20261103-2.zip"
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != SRC_SHA256:
            req = urllib.request.Request(SRC_URL, headers={"User-Agent": "brutemaps-data/cim-ave"})
            data = urllib.request.urlopen(req, timeout=120).read()
            if hashlib.sha256(data).hexdigest() != SRC_SHA256:
                raise SystemExit("sha256 do zip oficial não corresponde ao esperado")
            p.write_bytes(data)
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    print(f"fonte: {p} sha256={sha} bytes={p.stat().st_size}")
    return p


def write_csv(path, name, fields, rows):
    with open(path / name, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (r.get(k) or "").strip() for k in fields})


def build(src, out_zip):
    with zipfile.ZipFile(src) as z:
        agency = zip_rows(z, "agency.txt")
        routes = zip_rows(z, "routes.txt")
        trips = zip_rows(z, "trips.txt")
        stops = zip_rows(z, "stops.txt")
        stop_times = zip_rows(z, "stop_times.txt")
        shapes = zip_rows(z, "shapes.txt")
        calendar = zip_rows(z, "calendar.txt")
        calendar_dates = zip_rows(z, "calendar_dates.txt")
        feed_info = zip_rows(z, "feed_info.txt")

    cal = {r["service_id"]: r for r in calendar}
    used = sorted({t["service_id"] for t in trips})
    missing = [s for s in used if s not in cal]
    if missing:
        raise SystemExit(f"serviços sem calendar.txt: {missing}")

    new_calendar = []
    new_cal_dates = []
    active_counts = {}
    for svc in used:
        c = cal[svc]
        flags = [c[k] for k in WEEKDAYS]
        old = old_active(cal, calendar_dates, svc)
        active = generate_dates(svc, flags, old)
        active = {d for d in active if START <= d <= END}
        if not active:
            # fallback: padrão semanal do calendário base
            active = base_dates(flags)
        if "1" not in flags:
            wds = active_weekdays(active)
            flags = ["1" if i in wds else "0" for i in range(7)]
        active_counts[svc] = len(active)
        new_calendar.append({
            "service_id": svc,
            "monday": flags[0], "tuesday": flags[1], "wednesday": flags[2],
            "thursday": flags[3], "friday": flags[4], "saturday": flags[5],
            "sunday": flags[6], "start_date": "20270101", "end_date": "20271231",
        })
        base = base_dates(flags)
        for d in sorted(base - active):
            new_cal_dates.append({"service_id": svc, "date": d.strftime("%Y%m%d"), "exception_type": "2"})
        for d in sorted(active - base):
            new_cal_dates.append({"service_id": svc, "date": d.strftime("%Y%m%d"), "exception_type": "1"})

    # paragens efetivamente usadas por alguma viagem (limpa parent_station órfão)
    used_stops = {st["stop_id"] for st in stop_times}
    stops = [s for s in stops if s.get("stop_id") in used_stops]
    for s in stops:
        if s.get("parent_station") and s["parent_station"] not in used_stops:
            s["parent_station"] = ""

    # Alteração oficial anunciada a partir de 4 jan 2027 (aviso #107):
    # linha 7893, viagem 17:05 do P. Industrial Cruzeiro passa a 17:10 e
    # Escola Virgínia Moura passa às 17:15 (+5 min em toda a viagem).
    changed = 0
    for st in stop_times:
        if st["trip_id"] == "7893_V3_0_8_1705":
            st["arrival_time"] = shift_time(st["arrival_time"], 5)
            st["departure_time"] = shift_time(st["departure_time"], 5)
            changed += 1

    out_dir = out_zip.parent / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(out_dir, "agency.txt",
              ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang",
               "agency_phone", "agency_fare_url", "agency_email"], agency)
    write_csv(out_dir, "routes.txt",
              ["route_id", "agency_id", "route_short_name", "route_long_name", "route_desc",
               "route_type", "route_url", "route_color", "route_text_color"], routes)
    write_csv(out_dir, "trips.txt",
              ["route_id", "service_id", "trip_id", "trip_headsign", "trip_short_name",
               "direction_id", "block_id", "shape_id", "wheelchair_accessible", "bikes_allowed"], trips)
    write_csv(out_dir, "stops.txt",
              ["stop_id", "stop_name", "stop_lat", "stop_lon", "stop_code", "location_type",
               "parent_station", "platform_code", "zone_id", "wheelchair_boarding"], stops)
    write_csv(out_dir, "stop_times.txt",
              ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence",
               "stop_headsign", "pickup_type", "drop_off_type", "continuous_pickup",
               "continuous_drop_off", "timepoint"], stop_times)
    write_csv(out_dir, "shapes.txt",
              ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"], shapes)
    write_csv(out_dir, "calendar.txt",
              ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday",
               "saturday", "sunday", "start_date", "end_date"], new_calendar)
    write_csv(out_dir, "calendar_dates.txt",
              ["service_id", "date", "exception_type"], new_cal_dates)

    orig_version = (feed_info[0].get("feed_version") if feed_info else "") or "20261103"
    with open(out_dir / "feed_info.txt", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["feed_publisher_name", "feed_publisher_url", "feed_lang",
                                          "feed_start_date", "feed_end_date", "feed_version",
                                          "feed_contact_url"], lineterminator="\n")
        w.writeheader()
        w.writerow({
            "feed_publisher_name": "brute maps — derivado do GTFS oficial CIM do Ave 2026 (não oficial)",
            "feed_publisher_url": "https://github.com/bquelhas/brutemaps-data",
            "feed_lang": "pt",
            "feed_start_date": "20270101",
            "feed_end_date": "20271231",
            "feed_version": f"cim-ave-2027-fallback-{orig_version}",
            "feed_contact_url": "https://github.com/bquelhas/brutemaps-data/issues",
        })
    with open(out_dir / "attributions.txt", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["attribution_id", "agency_id", "organization_name",
                                          "is_producer", "is_operator", "is_authority",
                                          "attribution_url", "attribution_email", "attribution_phone"],
                           lineterminator="\n")
        w.writeheader()
        w.writerow({
            "attribution_id": "cim-ave-source",
            "agency_id": "",
            "organization_name": ("CIM do Ave / Associação de Municípios Pentágono Urbano — Ave Mobilidade "
                                  "(GTFS oficial 2026 CC BY 4.0 via Minho Access Point / NAP #10226; "
                                  "calendário 2027 modelado por brute maps)"),
            "is_producer": "1", "is_operator": "1", "is_authority": "1",
            "attribution_url": "https://minhoaccesspoint.eu/dataset/transporte-publico-cim-ave",
            "attribution_email": "", "attribution_phone": "",
        })

    # zip determinístico
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_zip.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out_dir.glob("*.txt")):
            info = zipfile.ZipInfo(p.name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, p.read_bytes())
    tmp.replace(out_zip)
    print(f"gerado {out_zip} ({out_zip.stat().st_size} B)")
    print(f"rotas={len(routes)} viagens={len(trips)} paragens={len(stops)} "
          f"stop_times={len(stop_times)} calendários={len(new_calendar)} "
          f"calendar_dates={len(new_cal_dates)} shapes={len({x['shape_id'] for x in shapes})} "
          f"alterados_7893={changed}")
    print("serviços 2027:", ", ".join(f"{k}:{active_counts[k]}" for k in used))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src")
    ap.add_argument("--out", default=str(HERE / "cim-ave.zip"))
    a = ap.parse_args()
    src = get_source(a.src or os.environ.get("CIM_AVE_SRC"))
    build(src, Path(a.out))


if __name__ == "__main__":
    main()
