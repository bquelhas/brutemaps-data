#!/usr/bin/env python3
"""Recolhe horários Rede Expressos via Chrome com sessão (Cloudflare) e actualiza o GTFS.

As rotas (direções e pares origem/destino) estão em routes.json. Cada direção acumula os dias
pedidos em raw_<direção>.json; datas já presentes não se repetem.

Uso:
  python3 scrape.py                                    # completa a janela START..END de todas as rotas
  python3 scrape.py --from 2026-12-29 --to 2027-01-22 --only por_coi,coi_por --no-itineraries
Requer google-chrome e sessão gráfica (DISPLAY). O perfil fica em ~/.cache/rede-expressos-chrome
(ou REDE_PROFILE) para reaproveitar o cookie do Cloudflare entre execuções.
"""
import argparse, datetime, json, os, re, subprocess, sys, time, urllib.request, websocket
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILE = Path(os.environ.get('REDE_PROFILE') or (Path.home() / '.cache' / 'rede-expressos-chrome'))
PORT = 9223
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
ROUTES = json.load(open(HERE / 'routes.json'))
START, END = datetime.date(2026, 12, 29), datetime.date(2027, 3, 31)
DELAY = 3.6

SEARCH_JS = '''(async (from,to,date)=>{
 const ft=await (await fetch("/api/form-token",{credentials:"include"})).json();
 const r=await fetch("/api/rne/one-way-for-selected-date",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":ft.token,"X-Client-Lang":"pt"},credentials:"include",body:JSON.stringify({from,to,date,campaign:"",isCampaignFirstSearch:false,returnNextMinPrice:false,passengers:[{id:"1",fareTypeId:"1",fareTypesLabel:"1x Adulto (30 a 64)",fareTypeLabel:"Adulto (30 a 64)"}]})});
 const text=await r.text();
 if(!r.ok) return JSON.stringify({status:r.status,error:text.slice(0,300)});
 const d=JSON.parse(text);
 const pick=s=>({date:s.date,scheduleId:s.scheduleId,departureTripId:s.departureTripId,departureTime:s.departureTime,arrivalTime:s.arrivalTime,departureDate:s.departureDate,arrivalDate:s.arrivalDate,travelTime:s.travelTime,distance:s.distance,transfersCount:s.transfersCount,stopsCount:s.stopsCount,frequency:s.frequency,busNumber:s.busNumber,carrier:s.departureCarrier&&s.departureCarrier.name,isPrime:s.isPrime,isFaster:s.isFaster,from:s.from&&{id:s.from.id,name:s.from.name},to:s.to&&{id:s.to.id,name:s.to.name}});
 return JSON.stringify({status:r.status,from:d.from,to:d.to,outgoing:(d.outgoingSchedules||[]).map(pick),next:(d.outgoingSchedulesNextDay||[]).map(pick)});
})'''
ITIN_JS = '''(async (scheduleId,date)=>{
 const ft=await (await fetch("/api/form-token",{credentials:"include"})).json();
 const r=await fetch("/api/rne/one-way-itinerary",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":ft.token,"X-Client-Lang":"pt"},credentials:"include",body:JSON.stringify({scheduleId,date,passengers:[{id:"1",fareTypeId:"1",fareTypesLabel:"1x Adulto (30 a 64)",fareTypeLabel:"Adulto (30 a 64)"}]})});
 const text=await r.text();
 if(!r.ok) return JSON.stringify({status:r.status,error:text.slice(0,300)});
 const d=JSON.parse(text);
 return JSON.stringify({status:r.status,outgoing:d.outgoingItinerary||[]});
})'''


def chrome_tab():
    try:
        tabs = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json', timeout=2))
        for t in tabs:
            if t.get('type') == 'page' and t['url'].startswith('https://rede-expressos'):
                return t
    except Exception:
        pass
    return None


def ensure_chrome():
    if chrome_tab() is None:
        PROFILE.mkdir(parents=True, exist_ok=True)
        subprocess.Popen([
            'google-chrome', '--no-sandbox', '--disable-gpu', '--ignore-certificate-errors',
            '--disable-blink-features=AutomationControlled', f'--user-data-dir={PROFILE}',
            f'--remote-debugging-port={PORT}', '--window-size=1280,900',
            'https://rede-expressos.pt/search',
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    # espera que o desafio Cloudflare desapareça (a sessão anterior costuma passar logo)
    deadline = time.time() + 90
    while time.time() < deadline:
        t = chrome_tab()
        if t and 'Just a moment' not in (t.get('title') or '') and 'Cloudflare' not in (t.get('title') or ''):
            return t
        time.sleep(2)
    raise SystemExit('Cloudflare ainda a bloquear a tab; abre o Chrome e passa o desafio, depois corre outra vez')


class CDP:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=60, suppress_origin=True)
        self.i = 0
    def ev(self, expr, timeout=40):
        self.i += 1
        i = self.i
        self.ws.send(json.dumps({'id': i, 'method': 'Runtime.evaluate',
                                 'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
        t0 = time.time()
        while time.time() - t0 < timeout:
            r = json.loads(self.ws.recv())
            if r.get('id') == i:
                if 'exceptionDetails' in r:
                    raise RuntimeError(str(r['exceptionDetails'])[:400])
                return r['result']['result'].get('value')
        raise TimeoutError('cdp eval')
    def call(self, builder, label, retries=6):
        for _ in range(retries):
            try:
                d = json.loads(self.ev(builder()))
            except Exception as e:
                d = {'status': 0, 'error': str(e)}
            if d.get('status') == 200:
                return d
            m = re.search(r'(\d+)\s*segundo', d.get('error', ''))
            wait = int(m.group(1)) + 2 if m else (15 if d.get('status') == 429 else 5)
            print('retry', label, d.get('status'), 'wait', wait, flush=True)
            time.sleep(wait)
        return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='de', default=None, help='aaaa-mm-dd (por omissão START)')
    ap.add_argument('--to', dest='ate', default=None, help='aaaa-mm-dd (por omissão END)')
    ap.add_argument('--only', default='', help='direções separadas por vírgula (por omissão todas)')
    ap.add_argument('--no-itineraries', action='store_true', help='só pesquisa, sem one-way-itinerary')
    ap.add_argument('--no-build', action='store_true', help='não correr build_gtfs.py no fim')
    args = ap.parse_args()
    d0 = datetime.date.fromisoformat(args.de) if args.de else START
    d1 = datetime.date.fromisoformat(args.ate) if args.ate else END
    dates = [(d0 + datetime.timedelta(days=k)).isoformat() for k in range((d1 - d0).days + 1)]
    only = {x.strip() for x in args.only.split(',') if x.strip()}
    routes = [r for r in ROUTES if not only or r['direction_key'] in only]
    if not routes:
        raise SystemExit('nenhuma rota escolhida')
    tab = ensure_chrome()
    cdp = CDP(tab['webSocketDebuggerUrl'])
    for cfg in routes:
        direction = cfg['direction_key']
        f, t = cfg['from_id'], cfg['to_id']
        path = HERE / cfg.get('raw', f'raw_{direction}.json')
        data = json.load(open(path)) if path.exists() else []
        seen = {r['date'] for r in data if (r.get('response') or {}).get('status') == 200}
        missing = [d for d in dates if d not in seen]
        print(f'{direction}: {len(missing)}/{len(dates)} dias em falta', flush=True)
        for d in missing:
            res = cdp.call(lambda f=f, t=t, d=d: f'({SEARCH_JS})({json.dumps(f)},{json.dumps(t)},{json.dumps(d)})', f'search {direction} {d}')
            if res.get('status') == 200:
                data.append({'direction': direction, 'date': d, 'response': res})
                path.write_text(json.dumps(data, ensure_ascii=False, indent=1))
                print('search', direction, d, len(res.get('outgoing', [])), flush=True)
            else:
                print('search FAIL', direction, d, res, flush=True)
            time.sleep(DELAY)
    if not args.no_itineraries:
        itin_path = HERE / 'rede_itineraries.json'
        cache = json.load(open(itin_path)) if itin_path.exists() else {}
        today = datetime.date.today().isoformat()
        def itin_ok(v):
            return (v.get('status') == 200 and v.get('outgoing')
                    and not any(seg.get('needChangeBus') for seg in v['outgoing']))
        for cfg in routes:
            direction = cfg['direction_key']
            path = HERE / cfg.get('raw', f'raw_{direction}.json')
            raw = json.load(open(path)) if path.exists() else []
            pats = {}
            for rec in raw:
                if rec['direction'] != direction:
                    continue
                r = rec.get('response') or {}
                if r.get('status') not in (200, None):
                    continue
                for k in ('outgoing', 'next'):
                    for s in r.get(k, []):
                        dd = s['departureDate'][:10]
                        if dd < d0.isoformat() or dd > d1.isoformat():
                            continue
                        prev = pats.get(s['scheduleId'])
                        if prev is None:
                            pats[s['scheduleId']] = [s['stopsCount'], s.get('transfersCount', 0), {dd}]
                        else:
                            prev[2].add(dd)
            for sid, (sc, transfers, siddates) in sorted(pats.items()):
                if sc <= 0 or transfers != 0:
                    continue
                pref = f'{direction}:{sid}:'
                # um itinerário válido já serve o padrão, mesmo vindo de outro dia
                if any(k.startswith(pref) and itin_ok(v) for k, v in cache.items()):
                    continue
                all_dates = sorted(siddates)
                # evitar datas já passadas (a API responde 500 a horários de ontem)
                candidates = [d for d in all_dates if d >= today] or all_dates
                for dd in candidates[:4]:
                    key = f'{direction}:{sid}:{dd}'
                    if key in cache and cache[key].get('status') == 200:
                        break
                    res = cdp.call(lambda sid=sid, dd=dd: f'({ITIN_JS})({json.dumps(sid)},{json.dumps(dd)})',
                                   f'itin {direction} {sid} {dd}', retries=2)
                    cache[key] = res
                    itin_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
                    print('itin', key, res.get('status'), len(res.get('outgoing', [])), flush=True)
                    if res.get('status') == 200:
                        break
                    time.sleep(DELAY)
                time.sleep(DELAY)
    print('scrape done; a gerar GTFS...', flush=True)
    if not args.no_build:
        subprocess.run([sys.executable, str(HERE / 'build_gtfs.py')], check=True)

if __name__ == '__main__':
    main()
