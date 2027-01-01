#!/usr/bin/env python3
"""Recolhe horários Gipsyy (serviços operados pela Gipsyy que tocam Portugal) via API pública.

Não precisa de browser: a API api.gipsyy.com/api/trips responde diretamente (Cloudflare não
desafia pedidos GET normais). Recolhe os quatro pares origem->destino que cobrem todas as
partidas Gipsyy que chegam/saem de Portugal (Lisboa Oriente <-> Madrid Estación Sur e
Porto Campanhã <-> Madrid Estación Sur).

Uso:
  python3 scrape.py                          # 2026-12-29..2027-03-31 (completa datas em falta)
  python3 scrape.py --from 2027-01-01 --to 2027-01-31 --no-build
"""
import argparse, concurrent.futures, gzip, json, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / 'raw_gipsyy' / 'trips_lis_por_madrid.json.gz'
DEFAULT_START, DEFAULT_END = '2027-01-01', '2027-03-31'
PAIRS = [(52592, 52641), (52641, 52592), (52591, 52641), (52641, 52591)]
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'


def fetch(job):
    date, a, b = job
    url = f'https://api.gipsyy.com/api/trips?departureLocation={a}&arrivalLocation={b}&departureDate={date}'
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'X-API-VERSION': '2'})
            with urllib.request.urlopen(req, timeout=45) as r:
                return date, f'{a}->{b}', r.status, json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 + attempt * 5)
                continue
            return date, f'{a}->{b}', e.code, None
        except Exception:
            time.sleep(1 + attempt)
    return date, f'{a}->{b}', 0, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='de', default=DEFAULT_START, help='aaaa-mm-dd')
    ap.add_argument('--to', dest='ate', default=DEFAULT_END, help='aaaa-mm-dd')
    ap.add_argument('--no-build', action='store_true')
    args = ap.parse_args()
    import datetime
    d0 = datetime.date.fromisoformat(args.de)
    d1 = datetime.date.fromisoformat(args.ate)
    dates = [(d0 + datetime.timedelta(days=k)).isoformat() for k in range((d1 - d0).days + 1)]
    RAW.parent.mkdir(exist_ok=True)
    raw = json.load(gzip.open(RAW, 'rt', encoding='utf-8')) if RAW.exists() else {}
    # datas já completas (status 200 nos 4 pares) não se repetem
    missing = []
    for d in dates:
        rec = raw.get(d) or {}
        if any((rec.get(f'{a}->{b}') or {}).get('status') != 200 for a, b in PAIRS):
            missing.append(d)
    print(f'{len(missing)}/{len(dates)} datas em falta', flush=True)
    jobs = [(d, a, b) for d in missing for a, b in PAIRS]
    if jobs:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            for date, pair, status, data in ex.map(fetch, jobs):
                raw.setdefault(date, {})
                if status == 200 and isinstance(data, list):
                    raw[date][pair] = {'status': 200, 'trips': data}
                else:
                    raw[date][pair] = {'status': status}
                    print('FAIL', date, pair, status, flush=True)
                print(date, pair, status, len(data) if isinstance(data, list) else 0, flush=True)
        with gzip.open(RAW, 'wt', encoding='utf-8') as f:
            json.dump(raw, f, ensure_ascii=False)
        print('raw actualizado:', RAW, flush=True)
    if not args.no_build:
        import subprocess
        subprocess.run([sys.executable, str(HERE / 'build_gtfs.py')], check=True)


if __name__ == '__main__':
    main()
