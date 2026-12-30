#!/usr/bin/env python3
"""Actualiza os feeds derivados com traçados OSM (Metro Lisboa e Metro Porto).

Por omissão usa o snapshot versionado `fonte/osm-relacoes-metro.json.gz`
(extraído de um PBF fresco da Geofabrik; ver `fonte/osm-relacoes-metro.meta.json`)
e descarrega os GTFS oficiais actuais. Com `--refresh-osm` descarrega um PBF
fresco de https://download.geofabrik.de/europe/portugal-latest.osm.pbf, extrai as
relações com pyosmium e actualiza o snapshot.

Só publica o zip novo se:
  * o gerador validar todas as paragens ≤150 m e as invariantes (ficheiros/IDs/
    calendários intactos, shapes referenciados);
  * a validação interna (`validar.py`) passar;
  * se `--validator JAR` for dado, o MobilityData GTFS Validator 9.0.1 (`-c PT`)
    der 0 erros;
  * a contagem de viagens não colapsar (>50 % de queda face ao zip publicado).

Uso:
  python3 gtfs/tracados-osm/atualizar.py                 # constrói em /tmp, sem publicar
  python3 gtfs/tracados-osm/atualizar.py --publicar
  python3 gtfs/tracados-osm/atualizar.py --refresh-osm --validator /root/gtfs-validator.jar --publicar
  python3 gtfs/tracados-osm/atualizar.py --reuse-feeds --feeds metro-porto
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
GTFS_DIR = HERE.parent
REPO = GTFS_DIR.parent
GEN = HERE / "gerar_tracados_osm.py"
EXTRACT = HERE / "extract_osm.py"
VALIDAR = HERE / "validar.py"
FONTE_DIR = HERE / "fonte"

sys.path.insert(0, str(HERE))
import validar  # noqa: E402

FEEDS = {
    "metro-lisboa": {
        "url": "https://www.metrolisboa.pt/google_transit/googleTransit.zip",
        "ua": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
        "file": "metro-lisboa.zip",
    },
    "metro-porto": {
        "url": "https://www.metrodoporto.pt/metrodoporto/uploads/document/file/794/google_transit.zip",
        "ua": "brutemaps-data-tracados-osm/1.0 (+https://github.com/bquelhas/brutemaps-data)",
        "file": "metro-porto.zip",
    },
    "cp": {
        "url": "https://publico.cp.pt/gtfs/gtfs.zip",
        "ua": "brutemaps-data-tracados-osm/1.0 (+https://github.com/bquelhas/brutemaps-data)",
        "file": "cp.zip",
    },
}
PBF_URL = "https://download.geofabrik.de/europe/portugal-latest.osm.pbf"
PBF_UA = "brutemaps-data-tracados-osm/1.0 (+https://github.com/bquelhas/brutemaps-data)"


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
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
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
    log(f"  ok {dest.stat().st_size} B")


def relation_matches(feed, r):
    route = r.get("route")
    op = r.get("operator") or ""
    net = r.get("network") or ""
    nm = r.get("name") or ""
    if feed == "cp":
        return route == "train" and (
            "Comboios de Portugal" in op or "CP " in (nm + " ")
            or "CP Urbanos" in net or "CP Regional" in net or "CP Longo Curso" in net
        )
    if feed == "metro-lisboa":
        return route == "subway" and ("Metropolitano de Lisboa" in op or "Metropolitano de Lisboa" in net)
    if feed == "metro-porto":
        return route == "light_rail" and (
            "Metropolitano do Porto" in net or "ViaPorto" in op or "Metro do Porto" in op
        )
    return False


# Cada feed usa o seu snapshot versionado em fonte/ (metro-lisboa e metro-porto
# partilham osm-relacoes-metro; cp usa osm-relacoes-cp). Assim `--feeds
# metro-lisboa,metro-porto,cp --refresh-osm` continua a actualizar os dois
# snapshots canónicos em vez de criar um ficheiro combinado duplicado.
SNAPSHOT_STEM = {
    "metro-lisboa": "osm-relacoes-metro",
    "metro-porto": "osm-relacoes-metro",
    "cp": "osm-relacoes-cp",
}


def snapshot_stem_for(feed_id):
    return SNAPSHOT_STEM.get(feed_id, "osm-relacoes-" + feed_id)


def snapshot_stem(feed_ids):
    stems = {snapshot_stem_for(fid) for fid in feed_ids}
    if len(stems) == 1:
        return next(iter(stems))
    return "osm-relacoes-" + "-".join(sorted(f.split("osm-relacoes-", 1)[-1] for f in stems))


def refresh_osm(workdir, feed_ids):
    pbf = workdir / "pbf" / "portugal-latest.osm.pbf"
    download(PBF_URL, pbf, PBF_UA)
    all_json = workdir / "osm" / "osm_routes.json.gz"
    all_json.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([sys.executable, str(EXTRACT), "--pbf", str(pbf), "--out", str(all_json)], text=True)
    if r.returncode != 0:
        raise SystemExit("extract_osm.py falhou")
    with gzip.open(all_json, "rt", encoding="utf-8") as f:
        rels = json.load(f)
    pbf_meta = {
        "file": "portugal-latest.osm.pbf",
        "url": PBF_URL,
        "bytes": pbf.stat().st_size,
        "sha256": sha256_file(pbf),
        "date": datetime.fromtimestamp(pbf.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    grupos = {}
    for fid in feed_ids:
        grupos.setdefault(snapshot_stem_for(fid), []).append(fid)
    saida = {}
    for stem, fids in grupos.items():
        sel = [x for x in rels if any(relation_matches(fid, x) for fid in fids)]
        snap = workdir / "osm" / f"{stem}.json.gz"
        data = json.dumps(sel, ensure_ascii=False, separators=(",", ":")).encode()
        with open(snap, "wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as f:
                f.write(data)
        filtro = "; ".join(
            {
                "metro-lisboa": "route=subway (Metropolitano de Lisboa)",
                "metro-porto": "route=light_rail (Metropolitano do Porto/ViaPorto/Metro do Porto)",
                "cp": "route=train (Comboios de Portugal/CP Urbanos/Regional/Longo Curso)",
            }.get(fid, fid)
            for fid in fids
        )
        meta = {
            "pbf": pbf_meta,
            "extracted_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "filtro": filtro,
            "relacoes": len(sel),
            "ids": [x["id"] for x in sel],
            "licenca": "ODbL-1.0 © OpenStreetMap contributors",
        }
        meta_path = workdir / "osm" / f"{stem}.meta.json"
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        log(f"OSM {stem}: {len(sel)} relações ({snap.stat().st_size} B) do PBF "
            f"{pbf_meta['bytes']} B sha256={pbf_meta['sha256'][:16]}…")
        saida[stem] = (snap, meta, meta_path)
    return saida


def trips_count(zip_path):
    with zipfile.ZipFile(zip_path) as z:
        if "trips.txt" not in z.namelist():
            return 0
        txt = z.read("trips.txt").decode("utf-8-sig")
        return max(0, len(list(csv.DictReader(io.StringIO(txt, newline="")))))


def validate_mobility(zip_path, jar, workdir, feed):
    vd = workdir / "validation" / feed
    if vd.exists():
        shutil.rmtree(vd)
    vd.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["java", "-Xmx2g", "-jar", str(jar), "-i", str(zip_path), "-o", str(vd), "-c", "PT"],
                       text=True, capture_output=True)
    rp = vd / "report.json"
    if not rp.exists():
        raise SystemExit(f"MobilityData sem report.json ({feed}): {r.stderr[-500:]}")
    d = json.loads(rp.read_text(encoding="utf-8"))
    errors = sum(int(n.get("totalNotices") or len(n.get("sampleNotices") or []) or 1)
                 for n in d.get("notices", []) if n.get("severity") == "ERROR")
    if errors:
        raise SystemExit(f"MobilityData: {errors} erros em {feed}")
    log(f"MobilityData {feed}: 0 erros")
    return rp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feeds", default="metro-lisboa,metro-porto")
    ap.add_argument("--workdir", default=os.path.join(tempfile.gettempdir(), "brutemaps-tracados-osm"))
    ap.add_argument("--refresh-osm", action="store_true")
    ap.add_argument("--reuse-feeds", action="store_true")
    ap.add_argument("--validator", default=None, help="gtfs-validator.jar do MobilityData")
    ap.add_argument("--publicar", action="store_true", help="escreve nos caminhos do repositório")
    ap.add_argument("--osm-json", default=None)
    ap.add_argument("--osm-meta", default=None)
    args = ap.parse_args()
    workdir = Path(args.workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    feed_ids = [x.strip() for x in args.feeds.split(",") if x.strip()]
    for fid in feed_ids:
        if fid not in FEEDS:
            raise SystemExit(f"feed desconhecido: {fid}")

    # 1. snapshots OSM (um por grupo: metro-lisboa/metro-porto e cp)
    refreshes = refresh_osm(workdir, feed_ids) if args.refresh_osm else {}
    snaps = {}
    for fid in feed_ids:
        stem = snapshot_stem_for(fid)
        fonte_snap = FONTE_DIR / f"{stem}.json.gz"
        fonte_meta = FONTE_DIR / f"{stem}.meta.json"
        if args.refresh_osm:
            snap, meta, meta_path = refreshes[stem]
        elif args.osm_json:
            snap = Path(args.osm_json)
            meta_path = Path(args.osm_meta) if args.osm_meta else None
            if not snap.exists():
                raise SystemExit(f"snapshot OSM em falta: {snap}")
            if meta_path and meta_path.exists():
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
            else:
                meta = {"pbf": {"sha256": "", "bytes": 0, "date": "", "file": ""}, "extracted_utc": ""}
        else:
            snap = fonte_snap
            if not snap.exists():
                raise SystemExit(f"snapshot OSM em falta: {snap} (correr com --refresh-osm ou ver README)")
            if fonte_meta.exists():
                meta = json.loads(fonte_meta.read_text(encoding="utf-8"))
            else:
                meta = {"pbf": {"sha256": "", "bytes": 0, "date": "", "file": ""}, "extracted_utc": ""}
        if not snap.exists():
            raise SystemExit(f"snapshot OSM em falta: {snap} (correr com --refresh-osm ou ver README)")
        snaps[fid] = (stem, snap, meta)
        log(f"OSM snapshot {stem} para {fid} ({snap.stat().st_size} B) sha256={sha256_file(snap)}")

    # 2. gerar e validar cada feed em staging
    results = {}
    out_dir = workdir / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    for fid in feed_ids:
        stem, snap, meta = snaps[fid]
        pbf = meta.get("pbf", {})
        cfg = FEEDS[fid]
        src = workdir / "feeds" / cfg["file"]
        if not (args.reuse_feeds and src.exists() and src.stat().st_size > 0):
            download(cfg["url"], src, cfg["ua"])
        log(f"fonte {fid}: {src.stat().st_size} B sha256={sha256_file(src)}")
        out_zip = out_dir / f"{fid}.zip"
        rep_json = out_dir / f"relatorio-{fid}.json"
        rep_csv = out_dir / f"relatorio-{fid}.csv"
        cmd = [
            sys.executable, str(GEN), "--feed", fid,
            "--src-zip", str(src), "--osm-json", str(snap),
            "--out-zip", str(out_zip), "--report-json", str(rep_json), "--report-csv", str(rep_csv),
            "--pbf", str(workdir / "pbf" / "portugal-latest.osm.pbf" if args.refresh_osm else pbf.get("file", "")),
            "--pbf-sha256", pbf.get("sha256", ""),
            "--pbf-bytes", str(pbf.get("bytes", 0)),
            "--pbf-date", str(pbf.get("date", "")),
            "--source-url", cfg["url"],
        ]
        r = subprocess.run(cmd, text=True)
        if r.returncode != 0:
            raise SystemExit(f"gerador falhou para {fid} (rc={r.returncode})")
        rep = json.loads(rep_json.read_text(encoding="utf-8"))
        s = rep["summary"]
        if s.get("stops_over_threshold_total", 0) != 0:
            raise SystemExit(f"{fid}: paragens >150 m ({s['stops_over_threshold_total']})")
        if not all(v for v in rep["invariants"].values() if isinstance(v, bool)):
            raise SystemExit(f"{fid}: invariantes falharam")
        if s.get("failed_proposals", 0):
            log(f"AVISO {fid}: {s['failed_proposals']} propostas falhadas (shapes originais mantidos; ver relatório)")
        iv = validar.validar_zip(out_zip)
        if not iv["ok"]:
            raise SystemExit(f"{fid}: validação interna falhou: {iv['erros'][:5]}")
        log(f"interno {fid}: ok; {iv['contagens']['trips']} viagens, {iv['contagens']['shapes']} shapes, "
            f"máx paragem {iv['geometria']['max_m']} m, >150 m={iv['geometria']['over_threshold']}")
        if args.validator:
            validate_mobility(out_zip, args.validator, workdir, fid)

        # 3. segurança contra colapso de viagens e publicação
        pub_dir = GTFS_DIR / fid
        pub_zip = pub_dir / f"{fid}.zip"
        if pub_zip.exists():
            old_n = trips_count(pub_zip)
            new_n = trips_count(out_zip)
            if old_n > 0 and new_n < old_n * 0.5:
                raise SystemExit(f"{fid}: viagens caíram de {old_n} para {new_n}; mantém-se o zip publicado")
        unchanged = pub_zip.exists() and sha256_file(pub_zip) == sha256_file(out_zip)
        results[fid] = {
            "source": {"url": cfg["url"], "bytes": src.stat().st_size, "sha256": sha256_file(src)},
            "output": {"bytes": out_zip.stat().st_size, "sha256": sha256_file(out_zip)},
            "summary": s,
            "internal_validation": {"ok": iv["ok"], "geometria": iv["geometria"]},
            "unchanged": unchanged,
        }
        if args.publicar:
            pub_dir.mkdir(parents=True, exist_ok=True)
            if not unchanged or not (pub_dir / "relatorio.json").exists():
                shutil.copy2(out_zip, pub_zip)
                # caminhos do relatório publicados relativos ao repositório
                rep_pub = json.loads(rep_json.read_text(encoding="utf-8"))
                rep_pub["osm"]["osm_json"] = f"gtfs/tracados-osm/fonte/{stem}.json.gz"
                if args.refresh_osm:
                    rep_pub["osm"]["pbf_file"] = "portugal-latest.osm.pbf (Geofabrik)"
                (pub_dir / "relatorio.json").write_text(json.dumps(rep_pub, ensure_ascii=False, indent=1), encoding="utf-8")
                shutil.copy2(rep_csv, pub_dir / "relatorio.csv")
                log(f"publicado {pub_zip} ({out_zip.stat().st_size} B sha256={sha256_file(out_zip)[:16]}…)")
            else:
                log(f"{fid}: sem alterações (zip idêntico ao publicado)")

    # 4. publicar snapshots novos (só depois de todos os feeds validados)
    if args.publicar and args.refresh_osm:
        for stem, (snap, meta, meta_path) in refreshes.items():
            fonte_snap = FONTE_DIR / f"{stem}.json.gz"
            fonte_meta = FONTE_DIR / f"{stem}.meta.json"
            new_snap_bytes = snap.read_bytes()
            old_snap_bytes = fonte_snap.read_bytes() if fonte_snap.exists() else None
            if new_snap_bytes != old_snap_bytes:
                fonte_snap.parent.mkdir(parents=True, exist_ok=True)
                fonte_snap.write_bytes(new_snap_bytes)
                fonte_meta.write_text(meta_path.read_text(encoding="utf-8"), encoding="utf-8")
                log(f"snapshot OSM actualizado em {fonte_snap}")
            else:
                log(f"snapshot OSM sem alterações em {fonte_snap}")
    log(json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
