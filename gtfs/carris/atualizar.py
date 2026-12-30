#!/usr/bin/env python3
"""Actualiza o feed derivado da Carris a partir do GTFS oficial diário.

Descarrega o GTFS oficial (CC-BY-4.0), corre o gerador (`gerar_tracados_carris.py`)
com o snapshot OSRM versionado em `fonte/osrm-carris.json.gz` (pede à rede só os
padrões que faltem, com throttle >=1 s), valida internamente e com o MobilityData
GTFS Validator 9.0.1 (`-c PT`, exige 0 erros) e, com `--publicar`, actualiza
`gtfs/carris/` (zip, relatórios, snapshot OSRM). Se algum padrão falhar, as
restantes viagens são publicadas e a falha fica documentada no relatório.

Uso (na torre):
  python3 gtfs/carris/atualizar.py --validator /root/gtfs-validator.jar \
      --validate-source --publicar
  python3 gtfs/carris/atualizar.py --workdir /tmp/brutemaps/carris --reuse-feeds
"""
import argparse
import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
GTFS_DIR = HERE.parent
REPO = GTFS_DIR.parent
GEN = HERE / "gerar_tracados_carris.py"
FONTE_DIR = HERE / "fonte"
SOURCE_URL = "https://gateway.carris.pt/gateway/gtfs/api/v2.8/GTFS"
UA = "brutemaps-data-carris-shapes/1.0 (+https://github.com/bquelhas/brutemaps-data)"
SOURCE_FILE = "carris-oficial.zip"


def log(msg):
    print(f"[{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}] {msg}", flush=True)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest, ua):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    log(f"descarregar {url}")
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=180) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        got = 0
        last = time.time()
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
            got += len(chunk)
            if time.time() - last > 20:
                log(f"  {got / 1e6:.1f} MB" + (f" / {total / 1e6:.1f} MB" if total else ""))
                last = time.time()
    os.replace(tmp, dest)
    log(f"  ok {dest.stat().st_size} B sha256={sha256_file(dest)}")


def summarize_mobility_report(report_path):
    d = json.loads(Path(report_path).read_text(encoding="utf-8"))
    by_code = {}
    totals = {"errors": 0, "warnings": 0, "infos": 0}
    for n in d.get("notices", []):
        sev = (n.get("severity") or "").upper()
        total = int(n.get("totalNotices") or len(n.get("sampleNotices") or []) or 1)
        code = n.get("code") or ""
        key = (sev, code)
        if key not in by_code:
            by_code[key] = {"severity": sev, "total": 0}
        by_code[key]["total"] += total
        if sev == "ERROR":
            totals["errors"] += total
        elif sev == "WARNING":
            totals["warnings"] += total
        elif sev == "INFO":
            totals["infos"] += total
    ordered = {code: {"severity": sev, "total": by_code[(sev, code)]["total"]}
               for sev, code in sorted(by_code)}
    return {**totals, "by_code": ordered}


def validate_mobility(zip_path, jar, workdir, label, allow_errors=False):
    vd = Path(workdir) / "validation" / label
    if vd.exists():
        shutil.rmtree(vd)
    vd.mkdir(parents=True, exist_ok=True)
    cmd = ["java", "-Xmx5g", "-jar", str(jar), "-i", str(zip_path), "-o", str(vd), "-c", "PT"]
    log(f"MobilityData {label}: {' '.join(cmd)}")
    r = subprocess.run(cmd, text=True, capture_output=True)
    rp = vd / "report.json"
    if not rp.exists():
        raise SystemExit(f"MobilityData sem report.json ({label}): {r.stderr[-800:]}")
    summ = summarize_mobility_report(rp)
    log(f"MobilityData {label}: {summ['errors']} erros, {summ['warnings']} avisos, {summ['infos']} infos")
    if summ["errors"] and not allow_errors:
        errors = [f"{c} x{v['total']}" for c, v in summ["by_code"].items() if v["severity"] == "ERROR"]
        raise SystemExit(f"MobilityData: {summ['errors']} erros em {label}: {', '.join(errors)}")
    return summ


def count_zip_counts(path):
    with zipfile.ZipFile(path) as z:
        def nrows(name):
            if name not in z.namelist():
                return 0
            return max(0, sum(1 for _ in z.open(name)) - 1)
        trips = nrows("trips.txt")
        shapes = set()
        if "shapes.txt" in z.namelist():
            import csv
            import io
            with z.open("shapes.txt") as f:
                rd = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))
                h = next(rd)
                i = h.index("shape_id")
                for r in rd:
                    if r:
                        shapes.add(r[i])
        return trips, len(shapes)


def write_osrm_meta(meta_path, snap_bytes, updated_utc=None):
    with gzip.open(io.BytesIO(snap_bytes), "rt", encoding="utf-8") as f:
        snap = json.load(f)
    patterns = snap.get("patterns", {})
    keys = sorted(patterns)
    meta = {
        "feed": "carris",
        "schema": snap.get("schema", 1),
        "profile": snap.get("profile", "driving"),
        "provider": "OSRM (router.project-osrm.org; fallback routing.openstreetmap.de)",
        "urls": snap.get("providers", []),
        "licence": "ODbL-1.0 © OpenStreetMap contributors",
        "coverage": "Lisboa — sequências de paragens das viagens sem shape_id da Carris",
        "snapshot": "osm-carris.json.gz",
        "snapshot_sha256": hashlib.sha256(snap_bytes).hexdigest(),
        "patterns": len(keys),
        "keys": keys,
        "updated_utc": updated_utc or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "notes": "Pedidos OSRM driving com pausa >=1 s por pedido; cache por coordenadas "
                 "(5 casas decimais) evita repetir pedidos; geometria aproximada pelas estradas.",
    }
    Path(meta_path).write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", default="/tmp/brutemaps-carris")
    ap.add_argument("--validator", default=None, help="gtfs-validator.jar do MobilityData 9.0.1")
    ap.add_argument("--validate-source", action="store_true",
                    help="também valida o zip oficial para registar os erros/avisos de base")
    ap.add_argument("--publicar", action="store_true", help="escreve nos caminhos do repositório")
    ap.add_argument("--reuse-feeds", action="store_true")
    ap.add_argument("--src-zip", default=None, help="usa um zip oficial já descarregado")
    ap.add_argument("--no-fetch-osrm", action="store_true",
                    help="não faz pedidos OSRM: só usa o snapshot versionado")
    ap.add_argument("--osrm-json", default=None)
    ap.add_argument("--osrm-meta", default=None)
    args = ap.parse_args()

    workdir = Path(args.workdir)
    out_dir = workdir / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    osrm_json = Path(args.osrm_json) if args.osrm_json else (HERE / "fonte" / "osrm-carris.json.gz")
    osrm_meta = Path(args.osrm_meta) if args.osrm_meta else (HERE / "fonte" / "osrm-carris.meta.json")

    if args.src_zip:
        src = Path(args.src_zip)
        if not src.exists():
            raise SystemExit(f"zip oficial em falta: {src}")
    else:
        src = workdir / "feeds" / SOURCE_FILE
        if not (args.reuse_feeds and src.exists() and src.stat().st_size > 0):
            download(SOURCE_URL, src, UA)
    log(f"fonte: {src} ({src.stat().st_size} B sha256={sha256_file(src)})")

    out_zip = out_dir / "carris.zip"
    rep_json = out_dir / "relatorio.json"
    rep_csv = out_dir / "relatorio.csv"
    tmp_snap = out_dir / "osrm-carris.json.gz"
    cmd = [
        sys.executable, str(GEN),
        "--src-zip", str(src),
        "--osrm-json", str(osrm_json),
        "--out-zip", str(out_zip),
        "--report-json", str(rep_json),
        "--report-csv", str(rep_csv),
        "--source-url", SOURCE_URL,
        "--write-osrm-json", str(tmp_snap),
    ]
    if not args.no_fetch_osrm:
        cmd.append("--fetch-osrm")
    log("gerador: " + " ".join(cmd))
    r = subprocess.run(cmd, text=True)
    if r.returncode != 0:
        raise SystemExit(f"gerador falhou (rc={r.returncode})")
    rep = json.loads(rep_json.read_text(encoding="utf-8"))
    s = rep["summary"]
    inv = rep["invariants"]
    failed_bools = [k for k, v in inv.items() if isinstance(v, bool) and not v]
    if failed_bools:
        raise SystemExit(f"invariantes falharam: {failed_bools}")
    if s.get("stops_over_threshold_total", 0) != 0:
        raise SystemExit(f"paragens >150 m no derivado: {s['stops_over_threshold_total']}")
    if s.get("patterns_failed", 0):
        log(f"AVISO: {s['patterns_failed']} padrões falharam e ficaram sem shape_id "
            f"({s.get('missing_trips_after')} viagens); ver relatório")
    log(f"gerador ok: {s['trips_with_shape_before']} -> {s['trips_with_shape_after']} "
        f"viagens com shape; shapes {s['shapes_before']} -> {s['shapes_after']}; "
        f"máx. novo {s['new_shapes_max_stop_m']} m; oficiais >150 m {s['official_shapes_over_150_after']}")

    # validação interna (validador de tracados-osm)
    sys.path.insert(0, str(HERE))
    import validar as validar_mod
    iv = validar_mod.validar_zip(out_zip)
    if not iv["ok"]:
        raise SystemExit(f"validação interna falhou: {iv['erros'][:5]}")
    log(f"interno ok: {iv['contagens']['trips']} viagens, {iv['contagens']['shapes']} shapes, "
        f"máx {iv['geometria']['max_m']} m, >150 m={iv['geometria']['over_threshold']}")
    rep["internal_validation"] = {"ok": iv["ok"], "geometria": iv["geometria"],
                                  "contagens": iv["contagens"]}

    source_val = None
    derived_val = None
    if args.validator:
        if args.validate_source:
            source_val = validate_mobility(src, args.validator, workdir, "source", allow_errors=True)
        derived_val = validate_mobility(out_zip, args.validator, workdir, "derived", allow_errors=False)
        rep["validation"] = {
            "tool": "MobilityData GTFS Validator 9.0.1",
            "country_code": "PT",
            "source": source_val,
            "derived": derived_val,
        }

    # snapshot OSRM: se o gerador trouxe um novo snapshot, comparar e publicar depois
    new_snap_bytes = tmp_snap.read_bytes() if tmp_snap.exists() else None
    old_snap_bytes = osrm_json.read_bytes() if osrm_json.exists() else None
    if new_snap_bytes is not None:
        rep["osm"]["snapshot_sha256"] = hashlib.sha256(new_snap_bytes).hexdigest()
    else:
        rep["osm"]["snapshot_sha256"] = hashlib.sha256(old_snap_bytes).hexdigest() if old_snap_bytes else ""
    rep["osm"]["snapshot"] = "gtfs/carris/fonte/osrm-carris.json.gz"

    pub_zip = HERE / "carris.zip"
    old_trips, old_shapes = count_zip_counts(pub_zip) if pub_zip.exists() else (0, 0)
    new_trips, new_shapes = count_zip_counts(out_zip)
    if old_trips > 0 and new_trips < old_trips * 0.5:
        raise SystemExit(f"viagens caíram de {old_trips} para {new_trips}; mantém-se o zip publicado")
    if old_shapes > 0 and new_shapes < old_shapes:
        raise SystemExit(f"shapes caíram de {old_shapes} para {new_shapes}; mantém-se o zip publicado")
    unchanged = pub_zip.exists() and sha256_file(pub_zip) == sha256_file(out_zip)
    rep["output"]["bytes"] = out_zip.stat().st_size
    rep["output"]["sha256"] = sha256_file(out_zip)
    rep["unchanged"] = unchanged

    if unchanged:
        log("sem alterações no zip publicado")
    else:
        log(f"derivado pronto: {out_zip.stat().st_size} B sha256={rep['output']['sha256']}")

    if args.publicar:
        HERE.mkdir(parents=True, exist_ok=True)
        # snapshot OSRM/meta
        if new_snap_bytes is not None and new_snap_bytes != old_snap_bytes:
            osrm_json.parent.mkdir(parents=True, exist_ok=True)
            osrm_json.write_bytes(new_snap_bytes)
            write_osrm_meta(osrm_meta, new_snap_bytes)
            log(f"snapshot OSRM actualizado: {osrm_json} ({len(new_snap_bytes)} B)")
        elif not osrm_meta.exists() and old_snap_bytes:
            write_osrm_meta(osrm_meta, old_snap_bytes)
            log(f"meta OSRM criado: {osrm_meta}")
        if not unchanged:
            shutil.copy2(out_zip, pub_zip)
            shutil.copy2(rep_csv, HERE / "relatorio.csv")
            log(f"publicado {pub_zip} ({pub_zip.stat().st_size} B)")
        elif not (HERE / "relatorio.csv").exists():
            shutil.copy2(rep_csv, HERE / "relatorio.csv")
        # relatório com validação (só reescreve quando o zip mudou ou ainda não existe)
        if not unchanged or not (HERE / "relatorio.json").exists():
            (HERE / "relatorio.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n",
                                                 encoding="utf-8")
        if rep.get("validation") is not None:
            val_out = {
                "tool": rep["validation"]["tool"],
                "country_code": rep["validation"]["country_code"],
                "source": rep["validation"]["source"],
                "derived": rep["validation"]["derived"],
            }
            new_val = json.dumps(val_out, ensure_ascii=False, indent=1) + "\n"
            val_path = HERE / "validacao.json"
            if not val_path.exists() or val_path.read_text(encoding="utf-8") != new_val:
                val_path.write_text(new_val, encoding="utf-8")
            log(f"validacao.json escrito (source errors={val_out['source']['errors'] if val_out['source'] else 'n/a'}, "
                f"derived errors={val_out['derived']['errors']})")

    log(json.dumps({
        "output_sha256": rep["output"]["sha256"],
        "output_bytes": rep["output"]["bytes"],
        "trips": [s["trips_with_shape_before"], s["trips_with_shape_after"], s["trips_total"]],
        "missing_after": s["missing_trips_after"],
        "shapes": [s["shapes_before"], s["shapes_after"]],
        "patterns_failed": s["patterns_failed"],
        "unchanged": unchanged,
        "validation": derived_val,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
