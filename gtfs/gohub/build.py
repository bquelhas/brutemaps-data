#!/usr/bin/env python3
"""GTFS limpos de redes regionais: planos do TML GO Hub e feeds oficiais existentes.

Para o **TML GO Hub** (`https://go.tmlmobilidade.pt/hub/api/v1/<org>/plans`), cada rede é
o plano `operation_gtfs_normalized` activo do operador (ou vários planos, quando `merge=True`,
como os 4 operadores rodoviários do Tâmega e Sousa). Os dados do GO são CC BY 4.0.

Para **feeds existentes** (`mode="existing"`), descarrega o zip oficial (URL directa ou
recurso mais recente de um dataset dados.gov.pt) e aplica a mesma normalização.

Em ambos os casos: mantêm-se apenas ficheiros GTFS standard (sem colunas proprietárias,
sem `shape_dist_traveled` nem tarifários com chaves inválidas), ordenam-se os pontos dos
shapes, limpam-se inteiros escritos como float (`0.0`), juntam-se calendários/datas sem
chaves duplicadas e descartam-se serviços não usados por viagens. Geram-se `feed_info.txt`
e `attributions.txt` próprios; o zip é determinístico.

Uso:
  python3 build.py                 # todas as redes
  python3 build.py flaviamobil     # só uma
  python3 build.py --cache DIR
"""
import argparse
import csv
import io
import json
import os
import sys
import time
import urllib.request
import zipfile
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
GTFS = HERE.parent  # brutemaps-data/gtfs
UA = {"User-Agent": "brutemaps-data/gohub-gtfs (+https://github.com/bquelhas/brutemaps-data)"}
UA_BROWSER = {"User-Agent": "curl/8 (brutemaps-data)"}  # a Busway recusa UA de browser
API = "https://go.tmlmobilidade.pt/hub/api/v1/{org}/plans"
MINHO = "https://minhoaccesspoint.eu/dataset"

TML_ATTR = {
    "organization_name": "TML GO Hub — Transportes Metropolitanos de Lisboa",
    "attribution_url": "https://go.tmlmobilidade.pt",
    "attribution_email": "go@tmlmobilidade.pt",
    "attribution_phone": "",
}

# Redes: `mode` é "gohub" (omissão) ou "existing".
NETWORKS = {
    "flaviamobil": dict(
        id="flaviamobil",
        name="Flaviamobil",
        agency_codes=["59"],  # plano 2027: E7QUK (2027-03-01..2027-12-31; calendário 2027 completo)
        # o plano 1XTTM ainda é o "activo" no GO mas o calendário normalizado só tem datas até 31 dez 2026;
        # o plano E7QUK, publicado para 2027, traz calendar_dates de 2027 (inclui jan-fev).
        plan_ids=["E7QUK"],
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
    "sit-coimbra": dict(
        id="sit-coimbra",
        name="SIT Metropolitano da Região de Coimbra",
        agency_codes=["sit"],  # plano activo: EF4SZ (2026-12-14..2027-07-31)
        orgs=["Y4FLB"],
        licence="CC-BY 4.0 (TML GO Hub)",
        agency_overrides={"sit": {
            "agency_url": "https://www.sit-regiaodecoimbra.pt/",
            "agency_phone": "",
            "agency_fare_url": "",
        }},
    ),
    "tamega-sousa": dict(
        id="tamega-sousa",
        name="Tâmega e Sousa",
        merge=True,
        agency_codes=["1", "2", "3", "4"],  # planos activos: 1SGLH, 8HNF1, QZJVP, KP59K (2026-12-01..2027-12-31)
        # os códigos 1..4 repetem-se noutras redes na mesma org (Madeira, Lisboa):
        # o nome da agência desambigua (e mantém-se quando o plano roda)
        agency_names=["Transdev", "Expressdiagram", "Etapas Remotas", "Rota da Razão"],
        orgs=["Y4FLB"],
        licence="CC-BY 4.0 (TML GO Hub)",
        agency_overrides={c: {
            "agency_url": "https://linhasdourotamegaesousa.pt/",
            "agency_phone": "",
            "agency_fare_url": "",
        } for c in ("1", "2", "3", "4")},
    ),
    # CIRA: o plano ABV6S do GO perde os serviços de dias especiais (ex.: 25 dez 2026);
    # usa-se o GTFS oficial da Busway (mesmas 107 rotas/2 424 paragens + serviços especiais).
    "cira": dict(
        id="cira",
        name="CIRA Busway",
        mode="existing",
        url="https://gtfs.itbusway.eu/GTFS_CIRA.zip",
        licence="CC-BY 4.0 (Busway)",
        attribution={
            "organization_name": "Busway-CirAveiro S.A — CIRA",
            "attribution_url": "https://www.busway-cira.pt",
            "attribution_email": "",
            "attribution_phone": "",
        },
    ),
    "smtuc": dict(
        id="smtuc",
        name="SMTUC",
        mode="existing",
        # portal oficial gtfs.smtuc.pt -> API estática (o dataset dados.gov.pt ficou pela versão de 16 nov 2026,
        # válida só até 30 dez 2026; este endpoint serve a publicação mais recente, 2026-12-16..2027-01-30)
        url="https://gtfs-api.smtuc.pt/api/static/",
        licence="dados.gov.pt / gtfs.smtuc.pt (licença não especificada)",
        attribution={
            "organization_name": "Serviços Municipalizados de Transportes Urbanos de Coimbra (SMTUC)",
            "attribution_url": "http://www.smtuc.pt",
            "attribution_email": "",
            "attribution_phone": "+351 239 801 100",
        },
    ),
    # CIM Região de Leiria (NAP #10230, pasta Google Drive da CIMRL/TRENMO): 3 feeds válidos.
    # O TUMG (Marinha Grande) ficou de fora: feed de 2025, caducado em set 2026 e com erros.
    "cimrl": dict(
        id="cimrl",
        name="CIM Região de Leiria (Rodoviária do Lis)",
        mode="existing",
        url="https://drive.google.com/uc?export=download&id=1B0i33HpoO_FjkdkguRQYZ9Rm14NNkn38",
        licence="CC-BY 4.0 (CIM Região de Leiria / TRENMO)",
        attribution={
            "organization_name": "CIM Região de Leiria / Rodoviária do Lis — dados via NAP do IMT",
            "attribution_url": "https://cimregiaodeleiria.pt/mobilidade/mobilidade-regiao-de-leiria/",
            "attribution_email": "",
            "attribution_phone": "",
        },
    ),
    "mobilis": dict(
        id="mobilis",
        name="Mobilis (Leiria urbano)",
        mode="existing",
        url="https://drive.google.com/uc?export=download&id=1B2HDu9DQZPvmySjcM4W3lVAn-d9FBAKe",
        licence="CC-BY 4.0 (CIM Região de Leiria / TRENMO)",
        attribution={
            "organization_name": "Mobilis — Transportes Urbanos de Leiria / Rodoviária do Lis",
            "attribution_url": "https://mobilis.pt/",
            "attribution_email": "",
            "attribution_phone": "244 735 735",
        },
    ),
    "pombus": dict(
        id="pombus",
        name="POMBUS (Pombal urbano)",
        mode="existing",
        url="https://drive.google.com/uc?export=download&id=1PRYohuED6BUGrvIZN6kSV7b0XmP50gg4",
        licence="CC-BY 4.0 (CIM Região de Leiria / TRENMO)",
        agency_overrides={"": {"agency_timezone": "Europe/Lisbon"}},
        attribution={
            "organization_name": "POMBUS — Transportes Urbanos de Pombal — dados via NAP do IMT",
            "attribution_url": "https://www.cm-pombal.pt/servicos/pombus",
            "attribution_email": "",
            "attribution_phone": "236 210 500",
        },
    ),
    # Apanha-me! (Loulé urbano): único feed do Algarve com licença aberta confirmada
    # (CC BY 4.0 no NAP #10216, Município de Loulé; dados publicados pela TRENMO).
    "loule": dict(
        id="loule",
        name="Apanha-me! (Loulé urbano)",
        mode="existing",
        url="https://drive.google.com/uc?export=download&id=1w92h129CWNSoImBRZQOWT6KRPzSFwJ42",
        licence="CC-BY 4.0 (Município de Loulé, NAP #10216)",
        attribution={
            "organization_name": "Município de Loulé — Apanha-me! (dados publicados pela TRENMO) — CC BY 4.0",
            "attribution_url": "https://nap-portugal.imt-ip.pt/nap/multimodalsupplydetail/10216",
            "attribution_email": "",
            "attribution_phone": "289 401 080",
        },
    ),
    # Algarve (VAMUS + 6 urbanos): feeds públicos da TRENMO (Google Drive / gtfs.trenmo.com),
    # integrados experimentalmente por decisão do autor enquanto se aguarda confirmação de
    # licença/registo NAP (pedido a AMAL/TRENMO/municípios em gtfs/algarve/README.md).
    # Licença desconhecida (o Transitland indica CC-BY-ND-4.0, não confirmado; sem licença no
    # feed/MDB/NAP); a atribuição e o feed_info levam o aviso de integração experimental.
    "vamus": dict(
        id="vamus",
        name="VAMUS Algarve (regional)",
        mode="existing",
        url="https://drive.google.com/uc?export=download&id=1CM8O4ndsfSJhka42SxFUZ9eB-wE10NqX",
        feed_window="source",
        licence="desconhecida (TRENMO/AMAL; Transitland indica CC-BY-ND-4.0, não confirmado) — feed experimental não oficial",
        feed_publisher="brute maps (dados TRENMO VAMUS Algarve; recolha experimental não oficial; licença desconhecida)",
        attribution={
            "organization_name": "VAMUS Algarve / VIZUR — dados TRENMO — feed experimental não oficial; licença desconhecida (CC-BY-ND-4.0 indicada no Transitland, não confirmada)",
            "attribution_url": "https://gtfs.trenmo.com",
            "attribution_email": "info.gtfs@trenmo.com",
            "attribution_phone": "+351 225 028 579",
        },
    ),
    "algarve-a-onda": dict(
        id="algarve-a-onda",
        name="A Onda — Lagos (urbano)",
        mode="existing",
        url="https://drive.google.com/uc?export=download&id=1aPfsxHqopxxcjV8HlRzImzxh_a6zRxGp",
        feed_window="source",
        licence="desconhecida (TRENMO/AMAL; Transitland indica CC-BY-ND-4.0, não confirmado) — feed experimental não oficial",
        feed_publisher="brute maps (dados TRENMO A Onda Lagos; recolha experimental não oficial; licença desconhecida)",
        attribution={
            "organization_name": "A Onda — Mobilidade Urbana (Lagos) / TRENMO — feed experimental não oficial; licença desconhecida (CC-BY-ND-4.0 indicada no Transitland, não confirmada)",
            "attribution_url": "https://gtfs.trenmo.com",
            "attribution_email": "info.gtfs@trenmo.com",
            "attribution_phone": "+351 225 028 579",
        },
    ),
    "algarve-vai-e-vem": dict(
        id="algarve-vai-e-vem",
        name="Vai e Vem — Portimão (urbano)",
        mode="existing",
        url="https://drive.google.com/uc?export=download&id=1Ii02y25MCOilAaQixsZNs1rcgdvNoYCs",
        feed_window="source",
        licence="desconhecida (TRENMO/AMAL; Transitland indica CC-BY-ND-4.0, não confirmado) — feed experimental não oficial",
        feed_publisher="brute maps (dados TRENMO Vai e Vem Portimão; recolha experimental não oficial; licença desconhecida)",
        attribution={
            "organization_name": "Vai e Vem — Circuito Urbano (Portimão) / TRENMO — feed experimental não oficial; licença desconhecida (CC-BY-ND-4.0 indicada no Transitland, não confirmada)",
            "attribution_url": "https://gtfs.trenmo.com",
            "attribution_email": "info.gtfs@trenmo.com",
            "attribution_phone": "+351 225 028 579",
        },
    ),
    "algarve-circuito-olhao": dict(
        id="algarve-circuito-olhao",
        name="Circuito Olhão (urbano)",
        mode="existing",
        url="https://drive.google.com/uc?export=download&id=1X5uXAYJ5ItxMhrnDZSz3v9-U3kgL6QbJ",
        feed_window="source",
        licence="desconhecida (TRENMO/AMAL; Transitland indica CC-BY-ND-4.0, não confirmado) — feed experimental não oficial",
        feed_publisher="brute maps (dados TRENMO Circuito Olhão; recolha experimental não oficial; licença desconhecida)",
        attribution={
            "organization_name": "Circuito Olhão / CUBO / TRENMO — feed experimental não oficial; licença desconhecida (CC-BY-ND-4.0 indicada no Transitland, não confirmada)",
            "attribution_url": "https://gtfs.trenmo.com",
            "attribution_email": "info.gtfs@trenmo.com",
            "attribution_phone": "+351 225 028 579",
        },
    ),
    "algarve-giro-albufeira": dict(
        id="algarve-giro-albufeira",
        name="GIRO — Albufeira (urbano)",
        mode="existing",
        url="https://drive.google.com/uc?export=download&id=1tkKV40lQlFcLiJhq8SwZQdxNVjFclRCA",
        feed_window="source",
        licence="desconhecida (TRENMO/AMAL; Transitland indica CC-BY-ND-4.0, não confirmado) — feed experimental não oficial",
        feed_publisher="brute maps (dados TRENMO GIRO Albufeira; recolha experimental não oficial; licença desconhecida)",
        attribution={
            "organization_name": "GIRO — Transportes Urbanos de Albufeira / TRENMO — feed experimental não oficial; licença desconhecida (CC-BY-ND-4.0 indicada no Transitland, não confirmada)",
            "attribution_url": "https://gtfs.trenmo.com",
            "attribution_email": "info.gtfs@trenmo.com",
            "attribution_phone": "+351 225 028 579",
        },
    ),
    "algarve-proximo-faro": dict(
        id="algarve-proximo-faro",
        name="Próximo — Faro (urbano)",
        mode="existing",
        url="https://drive.google.com/uc?export=download&id=1xNHjM7yl-SS1jCkGrvIBBlOhUkFfNBjY",
        feed_window="source",
        licence="desconhecida (TRENMO/AMAL; Transitland indica CC-BY-ND-4.0, não confirmado) — feed experimental não oficial",
        feed_publisher="brute maps (dados TRENMO Próximo Faro; recolha experimental não oficial; licença desconhecida)",
        attribution={
            "organization_name": "Próximo — Transportes Urbanos de Faro / TRENMO — feed experimental não oficial; licença desconhecida (CC-BY-ND-4.0 indicada no Transitland, não confirmada)",
            "attribution_url": "https://gtfs.trenmo.com",
            "attribution_email": "info.gtfs@trenmo.com",
            "attribution_phone": "+351 225 028 579",
        },
    ),
    "algarve-sobe-e-desce": dict(
        id="algarve-sobe-e-desce",
        name="Sobe e Desce — Tavira (urbano)",
        mode="existing",
        url="https://drive.google.com/uc?export=download&id=1C2KBOVsbm__ymWDgU1bXGbP0Gv3D2yo5",
        feed_window="source",
        licence="desconhecida (TRENMO/AMAL; Transitland indica CC-BY-ND-4.0, não confirmado) — feed experimental não oficial",
        feed_publisher="brute maps (dados TRENMO Sobe e Desce Tavira; recolha experimental não oficial; licença desconhecida)",
        attribution={
            "organization_name": "Sobe e Desce — Transportes Urbanos de Tavira / TRENMO — feed experimental não oficial; licença desconhecida (CC-BY-ND-4.0 indicada no Transitland, não confirmada)",
            "attribution_url": "https://gtfs.trenmo.com",
            "attribution_email": "info.gtfs@trenmo.com",
            "attribution_phone": "+351 225 028 579",
        },
    ),
    "cim-terras-tras-os-montes": dict(
        id="cim-terras-tras-os-montes",
        name="CIM Terras de Trás-os-Montes",
        mode="existing",
        url="https://transporte-regular.cim-ttm.pt/MobilityHub.Api/api/Gtfs",
        licence="CC-BY-SA 4.0 (CIM Terras de Trás-os-Montes)",
        attribution={
            "organization_name": "CIM Terras de Trás-os-Montes — Autoridade de Transportes",
            "attribution_url": "https://www.cim-ttm.pt/.pt/",
            "attribution_email": "",
            "attribution_phone": "",
        },
    ),
    "cim-cavado-1": dict(
        id="cim-cavado-1",
        name="CIM do Cávado (L1)",
        mode="existing",
        url=f"{MINHO}/332cc43a-5567-4521-88aa-6a0fc8d11eaa/resource/b42515d8-f6c6-44dd-bba4-1756d675340a/download/gtfs_cav_9.4.2_20251120_l1.zip",
        licence="CC-BY 4.0 (Minho Access Point)",
        attribution={
            "organization_name": "Mov Cávado — dados via Minho Access Point",
            "attribution_url": "https://minhoaccesspoint.eu",
            "attribution_email": "",
            "attribution_phone": "",
        },
    ),
    "cim-cavado-2": dict(
        id="cim-cavado-2",
        name="CIM do Cávado (L2)",
        mode="existing",
        url=f"{MINHO}/332cc43a-5567-4521-88aa-6a0fc8d11eaa/resource/655b4bec-3a0b-45ee-9805-89c0d9cacaab/download/gtfs_cav_v9.4.1_20251120_l2.zip",
        licence="CC-BY 4.0 (Minho Access Point)",
        attribution={
            "organization_name": "Transdev & Avic Cávado — dados via Minho Access Point",
            "attribution_url": "https://minhoaccesspoint.eu",
            "attribution_email": "",
            "attribution_phone": "",
        },
    ),
    "guimabus": dict(
        id="guimabus",
        name="Guimabus",
        mode="existing",
        url=f"{MINHO}/ee6d46e4-9f19-4f4a-ab93-1a3cd69df349/resource/08f1ee6c-2d3f-4fb3-a861-5d6fb347a6d4/download/gtfs_gui.zip",
        licence="CC-BY 4.0 (Minho Access Point)",
        attribution={
            "organization_name": "Guimabus — dados via Minho Access Point",
            "attribution_url": "https://minhoaccesspoint.eu",
            "attribution_email": "",
            "attribution_phone": "",
        },
    ),
    "barcelos": dict(
        id="barcelos",
        name="Barcelos (TUBA)",
        mode="existing",
        url=f"{MINHO}/1842a15c-1aec-4f65-8e29-e57c8b4cbd74/resource/6221b66c-f160-45be-810d-0fb16aa7ab6f/download/11_gtfs_bcl_v4.4.1_20251120-tuba.zip",
        licence="CC-BY 4.0 (Minho Access Point)",
        attribution={
            "organization_name": "TUBA Barcelos — dados via Minho Access Point",
            "attribution_url": "https://minhoaccesspoint.eu",
            "attribution_email": "",
            "attribution_phone": "",
        },
    ),
    "famalicao": dict(
        id="famalicao",
        name="V. N. de Famalicão (MobiAve)",
        mode="existing",
        url=f"{MINHO}/fe6015e4-86c7-437a-8d31-10759fe21a1d/resource/f4c4f4c2-0397-41dc-98d3-6afd52bae32e/download/opengtfs_famalicao.zip",
        licence="CC-BY 4.0 (Minho Access Point)",
        attribution={
            "organization_name": "MobiAve (Famalicão) — dados via Minho Access Point",
            "attribution_url": "https://minhoaccesspoint.eu",
            "attribution_email": "",
            "attribution_phone": "",
        },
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


def intval(v):
    """Normaliza inteiros escritos como float ('0.0' → '0'); vazio fica vazio."""
    s = (v or "").strip()
    if not s:
        return ""
    try:
        f = float(s)
        if f.is_integer():
            return str(int(f))
    except ValueError:
        pass
    return s


def fetch_url(url, headers, timeout=60, attempts=3, what="download"):
    """Descarrega [url] com tentativas e timeout curto (um servidor lento não prende o job)."""
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                chunks = []
                # 32 KB: um read() grande num servidor lento ficava preso até ao timeout
                while True:
                    b = r.read(32768)
                    if not b:
                        break
                    chunks.append(b)
            return b"".join(chunks)
        except Exception as e:
            last = e
            if i + 1 < attempts:
                espera = 5 * (i + 1)
                print(f"{what}: tentativa {i + 1}/{attempts} falhou ({type(e).__name__}: {e}); "
                      f"nova tentativa em {espera}s", file=sys.stderr)
                time.sleep(espera)
    raise last


def fetch_plans(org, cache: Path):
    cache.mkdir(parents=True, exist_ok=True)
    fn = cache / f"plans_{org}.json"
    raw = fetch_url(API.format(org=org), UA, timeout=30, attempts=2, what=f"plans {org}")
    fn.write_bytes(raw)
    data = json.loads(raw)
    if str(data.get("status_code", "200")) != "200" and data.get("error"):
        raise SystemExit(f"API plans {org}: {data.get('status_code')} {data.get('error')}")
    return data.get("data", [])


def find_plans(net, cache: Path):
    """Escolhe o(s) plano(s) activo(s) do(s) operador(es) no GO Hub. O id do plano muda
    quando o operador publica um plano novo; o código de agência mantém-se."""
    codes = list(net["agency_codes"])
    names = set(net.get("agency_names") or ())
    por_code, vistos = {}, {}
    plan_ids = set(net.get("plan_ids") or ())
    for org in net["orgs"]:
        for p in fetch_plans(org, cache):
            if plan_ids and p.get("_id") not in plan_ids:
                continue
            code = str(p.get("agency_code") or "")
            if code not in codes:
                continue
            if names and (p.get("agency_name") or "") not in names:
                continue
            vistos[p.get("_id")] = p
            if not (p.get("is_active") and p.get("operation_gtfs_normalized_url")):
                # plano indicado explicitamente (ex.: E7QUK da Flaviamobil, já publicado para 2027
                # mas ainda com is_active=false no GO)
                if not (plan_ids and p.get("_id") in plan_ids and p.get("operation_gtfs_normalized_url")):
                    continue
            old = por_code.get(code)
            hoje = date.today().strftime("%Y%m%d")

            def rank(item):
                pp = item[1]
                a, b = str(pp.get("active_from") or ""), str(pp.get("active_until") or "")
                return (a <= hoje <= b, a, b)

            if old is None or old[1].get("_id") != p.get("_id") and rank((org, p)) > rank(old):
                por_code[code] = (org, p)
    falta = [c for c in codes if c not in por_code]
    if falta:
        ids = ", ".join(f"{k} (active={v.get('is_active')}, {v.get('active_from')}..{v.get('active_until')})"
                        for k, v in sorted(vistos.items()))
        raise SystemExit(f"{net['id']}: sem plano activo para código(s) {falta} nas orgs {net['orgs']}; "
                         f"encontrados: {ids or 'nenhum'}")
    return [por_code[c] for c in codes]


def download_plan(plan, cache: Path):
    pid = plan["_id"]
    fn = cache / f"{pid}.zip"
    h = plan.get("hash") or ""
    hfn = cache / f"{pid}.sha256"
    if fn.is_file() and fn.stat().st_size > 1024 and hfn.is_file() and hfn.read_text().strip() == h:
        return fn
    url = plan["operation_gtfs_normalized_url"]
    data = fetch_url(url, UA, timeout=120, attempts=3, what=f"plano {pid}")
    if not data.startswith(b"PK"):
        raise SystemExit(f"{pid}: resposta não é zip ({len(data)} B)")
    fn.write_bytes(data)
    hfn.write_text(h)
    return fn


def resolver_existing(net):
    """URL, cabeçalhos e metadados da fonte (dataset dados.gov.pt: recurso zip mais recente)."""
    if net.get("url"):
        return net["url"], UA_BROWSER, None
    raw = fetch_url(net["dataset"], UA, timeout=30, attempts=2, what=f"dataset {net['id']}")
    d = json.loads(raw)
    res = [r for r in d.get("resources", []) if (r.get("url") or "").lower().endswith(".zip")]
    if not res:
        raise SystemExit(f"{net['id']}: dataset sem recursos zip: {net['dataset']}")
    r = max(res, key=lambda r: r.get("last_modified") or r.get("created_at") or r.get("created") or "")
    meta = {
        "id": r.get("id"), "title": r.get("title"), "url": r.get("url"),
        "filesize": r.get("filesize"), "checksum": r.get("checksum"),
        "last_modified": r.get("last_modified"),
    }
    return r["url"], UA, meta


def fonte_file(net) -> Path:
    return GTFS / net["id"] / "fonte.json"


def fonte_inalterada(net, meta) -> bool:
    """O recurso do dataset é o mesmo que gerou o zip já publicado (evita redescarregar)."""
    if not meta:
        return False
    try:
        antigo = json.loads(fonte_file(net).read_text(encoding="utf-8"))
    except Exception:
        return False
    return all(antigo.get(k) == meta.get(k) for k in ("url", "filesize", "checksum", "last_modified"))


def download_existing(net, cache: Path, url=None, headers=None):
    cache.mkdir(parents=True, exist_ok=True)
    if url is None:
        url, headers, _ = resolver_existing(net)
    fn = cache / f"{net['id']}.zip"
    data = fetch_url(url, headers, timeout=45, attempts=3, what=f"zip {net['id']}")
    if not data.startswith(b"PK"):
        raise SystemExit(f"{net['id']}: resposta não é zip ({len(data)} B)")
    fn.write_bytes(data)
    return fn, url


def load_rows(src: Path):
    with zipfile.ZipFile(src) as z:
        return {
            "agency": zip_rows(z, "agency.txt"),
            "routes": zip_rows(z, "routes.txt"),
            "trips": zip_rows(z, "trips.txt"),
            "stop_times": zip_rows(z, "stop_times.txt"),
            "stops": zip_rows(z, "stops.txt"),
            "calendar": zip_rows(z, "calendar.txt"),
            "calendar_dates": zip_rows(z, "calendar_dates.txt"),
            "shapes": zip_rows(z, "shapes.txt"),
            "transfers": zip_rows(z, "transfers.txt"),
            "feed_info": zip_rows(z, "feed_info.txt"),
        }


def write(dir_: Path, name, header, rows):
    with open(dir_ / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def build_network(net, cache: Path):
    conflicts = []
    units = []  # (label, prefix, rows, plan/org info)
    fonte_meta = None
    if net.get("mode") == "existing":
        url, headers, fonte_meta = resolver_existing(net)
        zip_existente = GTFS / net["id"] / f"{net['id']}.zip"
        if fonte_meta is not None and fonte_inalterada(net, fonte_meta) and zip_existente.is_file():
            print(f"{net['name']}: fonte inalterada ({fonte_meta.get('last_modified')}); mantém o zip anterior")
            return None
        src, src_url = download_existing(net, cache, url, headers)
        units.append(("", "", load_rows(src), {"url": src_url}))
        planos_info, org_info = [], ""
    else:
        plans = find_plans(net, cache)
        merge = len(plans) > 1 or net.get("merge")
        planos_info = []
        for org, plan in plans:
            code = str(plan.get("agency_code") or "")
            src = download_plan(plan, cache)
            pfx = f"{code}:" if merge else ""
            units.append((code, pfx, load_rows(src), {"org": org, "plan": plan}))
            planos_info.append({
                "organizacao": org, "plan_id": plan["_id"], "agency_code": plan.get("agency_code"),
                "agency_name": plan.get("agency_name"), "hash": plan.get("hash"),
                "active_from": plan.get("active_from"), "active_until": plan.get("active_until"),
            })
        org_info = units[0][3]["org"]

    # agency
    agencies = []
    seen_ag = set()
    for code, pfx, rows, meta in units:
        override = (net.get("agency_overrides") or {}).get(code, {})
        for a in rows["agency"]:
            aid = (a.get("agency_id") or "").strip()
            if not aid or aid in seen_ag:
                continue
            seen_ag.add(aid)
            email = (a.get("agency_email") or "").strip()
            if "@example." in email:
                email = ""
            row = {
                "agency_id": aid,
                "agency_name": (a.get("agency_name") or net["name"]).strip(),
                "agency_url": (a.get("agency_url") or "").strip(),
                "agency_timezone": (a.get("agency_timezone") or "Europe/Lisbon").strip() or "Europe/Lisbon",
                "agency_lang": (a.get("agency_lang") or "pt").strip() or "pt",
                "agency_phone": (a.get("agency_phone") or "").strip(),
                "agency_fare_url": (a.get("agency_fare_url") or "").strip(),
                "agency_email": email,
            }
            if "example." in row["agency_url"] or row["agency_phone"] == "123456789":
                row["agency_url"] = override.get("agency_url", row["agency_url"] if "example." not in row["agency_url"] else "")
                if row["agency_phone"] == "123456789":
                    row["agency_phone"] = override.get("agency_phone", "")
            row.update({k: v for k, v in override.items() if k in row})
            agencies.append(row)
    if not agencies:
        conflicts.append("agency.txt vazio na origem")

    routes, trips, stoptimes = [], [], []
    stops = {}
    calendar_raw, cal_dates_raw, transfers = [], [], []
    shape_units = []
    seen_r, seen_t = set(), set()
    used_services = set()

    for code, pfx, rows, meta in units:
        def P(v):
            v = (v or "").strip()
            return f"{pfx}{v}" if (pfx and v and not v.startswith(pfx)) else v

        for r in rows["routes"]:
            rid = P(r.get("route_id"))
            if rid in seen_r:
                conflicts.append(f"route_id duplicado {rid}")
            seen_r.add(rid)
            routes.append({
                "route_id": rid,
                "agency_id": (r.get("agency_id") or "").strip(),
                "route_short_name": (r.get("route_short_name") or "").strip(),
                "route_long_name": (r.get("route_long_name") or "").strip(),
                "route_desc": (r.get("route_desc") or "").strip(),
                "route_type": intval(r.get("route_type")) or "3",
                "route_url": (r.get("route_url") or "").strip(),
                "route_color": (r.get("route_color") or "").strip(),
                "route_text_color": (r.get("route_text_color") or "").strip(),
            })
        for t in rows["trips"]:
            tid = P(t.get("trip_id"))
            sid = P(t.get("service_id"))
            if tid in seen_t:
                conflicts.append(f"trip_id duplicado {tid}")
            seen_t.add(tid)
            used_services.add(sid)
            trips.append({
                "route_id": P(t.get("route_id")),
                "service_id": sid,
                "trip_id": tid,
                "trip_headsign": (t.get("trip_headsign") or "").strip(),
                "trip_short_name": (t.get("trip_short_name") or "").strip(),
                "direction_id": intval(t.get("direction_id")),
                "block_id": (t.get("block_id") or "").strip(),
                "shape_id": P(t.get("shape_id")),
                "wheelchair_accessible": intval(t.get("wheelchair_accessible")),
                "bikes_allowed": intval(t.get("bikes_allowed")),
            })
        for st in rows["stop_times"]:
            stoptimes.append({
                "trip_id": P(st.get("trip_id")),
                "arrival_time": (st.get("arrival_time") or "").strip(),
                "departure_time": (st.get("departure_time") or "").strip(),
                "stop_id": (st.get("stop_id") or "").strip(),
                "stop_sequence": intval(st.get("stop_sequence")),
                "stop_headsign": (st.get("stop_headsign") or "").strip(),
                "pickup_type": intval(st.get("pickup_type")),
                "drop_off_type": intval(st.get("drop_off_type")),
                "continuous_pickup": intval(st.get("continuous_pickup")),
                "continuous_drop_off": intval(st.get("continuous_drop_off")),
                "timepoint": intval(st.get("timepoint")) or "1",
            })
        for s in rows["stops"]:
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
                "location_type": intval(s.get("location_type")) or "0",
                "parent_station": (s.get("parent_station") or "").strip(),
                "platform_code": (s.get("platform_code") or "").strip(),
                "zone_id": (s.get("zone_id") or "").strip(),
                "wheelchair_boarding": intval(s.get("wheelchair_boarding")),
            }
            old = stops.get(sid)
            if old is None:
                stops[sid] = row
            elif (old["stop_lat"], old["stop_lon"], old["stop_name"]) != (row["stop_lat"], row["stop_lon"], row["stop_name"]):
                conflicts.append(f"stop_id {sid} com valores diferentes")
        for c in rows["calendar"]:
            calendar_raw.append({
                "service_id": P(c.get("service_id")),
                "monday": intval(c.get("monday")) or "0",
                "tuesday": intval(c.get("tuesday")) or "0",
                "wednesday": intval(c.get("wednesday")) or "0",
                "thursday": intval(c.get("thursday")) or "0",
                "friday": intval(c.get("friday")) or "0",
                "saturday": intval(c.get("saturday")) or "0",
                "sunday": intval(c.get("sunday")) or "0",
                "start_date": (c.get("start_date") or "").strip(),
                "end_date": (c.get("end_date") or "").strip(),
            })
        for c in rows["calendar_dates"]:
            cal_dates_raw.append({
                "service_id": P(c.get("service_id")),
                "date": (c.get("date") or "").strip(),
                "exception_type": intval(c.get("exception_type")),
            })
        shape_units.append((pfx, rows["shapes"]))
        for tr in rows["transfers"]:
            transfers.append({
                k: (P(tr.get(k)) if k in ("from_route_id", "to_route_id", "from_trip_id", "to_trip_id") else (tr.get(k) or "").strip())
                for k in ("from_stop_id", "to_stop_id", "from_route_id", "to_route_id",
                          "from_trip_id", "to_trip_id", "transfer_type", "min_transfer_time")
            })

    # parent_station que aponta para uma paragem inexistente (ex.: Guimabus GUI466):
    # limpa-se a referência para o feed continuar válido (a paragem mantém-se)
    for s in stops.values():
        ps = s["parent_station"]
        if ps and (ps not in stops or ps == s["stop_id"]):
            conflicts.append(f"stop {s['stop_id']}: parent_station inválido {ps} (limpo)")
            s["parent_station"] = ""

    # calendário: só serviços usados por viagens + datas únicas
    seen_svc = set()
    calendar = []
    cal_start, cal_end = None, None
    for c in calendar_raw:
        sid = c["service_id"]
        if sid not in used_services or sid in seen_svc:
            continue
        seen_svc.add(sid)
        if len(c["start_date"]) == 8:
            cal_start = c["start_date"] if cal_start is None else min(cal_start, c["start_date"])
        if len(c["end_date"]) == 8:
            cal_end = c["end_date"] if cal_end is None else max(cal_end, c["end_date"])
        calendar.append(c)
    uniq_cd = {}
    for c in cal_dates_raw:
        if c["service_id"] not in used_services:
            continue
        uniq_cd[(c["service_id"], c["date"])] = c
        if len(c["date"]) == 8:
            cal_start = c["date"] if cal_start is None else min(cal_start, c["date"])
            cal_end = c["date"] if cal_end is None else max(cal_end, c["date"])
    cal_dates = sorted(uniq_cd.values(), key=lambda c: (c["service_id"], c["date"]))
    calendar.sort(key=lambda c: c["service_id"])

    # shapes: ordenar por sequência; só shapes usados
    used_shapes = {t["shape_id"] for t in trips if t["shape_id"]}
    by_shape = {}
    for pfx, rows in shape_units:
        for sh in rows:
            shp_raw = (sh.get("shape_id") or "").strip()
            shp = f"{pfx}{shp_raw}" if pfx and shp_raw else shp_raw
            if shp not in used_shapes:
                continue
            try:
                seq = int(float((sh.get("shape_pt_sequence") or "").strip()))
            except ValueError:
                conflicts.append(f"shape {shp}: sequência inválida")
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
            seen_seq = set()
            pts = [(q, r) for q, r in pts if not (q in seen_seq or seen_seq.add(q))]
        shapes.extend(r for _, r in pts)

    # janela do feed
    if net.get("mode") == "existing":
        orig_fi = units[0][2]["feed_info"]
        fi0 = orig_fi[0] if orig_fi else {}
        # nos feeds da TRENMO o calendar/calendar_dates inclui histórico desde 2025, mas o
        # feed_info original declara a janela real da versão (ex.: VAMUS 2026-10-31..2027-12-31);
        # `feed_window="source"` preserva essa janela em vez de a alargar ao histórico.
        if net.get("feed_window") == "source" and fi0.get("feed_start_date") and fi0.get("feed_end_date"):
            feed_start = fi0["feed_start_date"].strip()
            feed_end = fi0["feed_end_date"].strip()
        else:
            feed_start = cal_start or date.today().strftime("%Y%m%d")
            feed_end = cal_end or date.today().strftime("%Y%m%d")
        src_version = (fi0.get("feed_version") or "").strip()
        versao = f"{net['id']}-{src_version}" if src_version else f"{net['id']}-clean"
    else:
        starts = [str(p.get("active_from")) for _, p in [(u[3]["org"], u[3]["plan"]) for u in units] if p.get("active_from")]
        ends = [str(p.get("active_until")) for _, p in [(u[3]["org"], u[3]["plan"]) for u in units] if p.get("active_until")]
        inicio = [d for d in [cal_start] + starts if d and len(d) == 8]
        fim = [d for d in [cal_end] + ends if d and len(d) == 8]
        feed_start = max(inicio) if inicio else date.today().strftime("%Y%m%d")
        feed_end = min(fim) if fim else date.today().strftime("%Y%m%d")
        versao = f"{net['id']}-tml-" + "+".join(f"{p['agency_code']}:{p['plan_id']}" for p in planos_info)

    attr = net.get("attribution") or TML_ATTR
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
              "feed_publisher_name": net.get("feed_publisher") or f"brute maps (dados oficiais {net['name']}; não oficial)",
              "feed_publisher_url": "https://github.com/bquelhas/brutemaps-data",
              "feed_lang": "pt",
              "feed_start_date": feed_start,
              "feed_end_date": feed_end,
              "feed_version": versao,
              "feed_contact_url": "https://github.com/bquelhas/brutemaps-data/issues",
          }])
    write(out, "attributions.txt", ["attribution_id", "agency_id", "organization_name", "is_producer", "is_operator", "is_authority", "attribution_url", "attribution_email", "attribution_phone"],
          [{
              "attribution_id": net["id"] + "-source",
              "agency_id": "",
              "organization_name": attr["organization_name"],
              "is_producer": "1", "is_operator": "1", "is_authority": "1",
              "attribution_url": attr["attribution_url"],
              "attribution_email": attr.get("attribution_email", ""),
              "attribution_phone": attr.get("attribution_phone", ""),
          }])

    meta = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "rede": net["name"],
        "modo": net.get("mode", "gohub"),
        "fonte": (units[0][3].get("url") if net.get("mode") == "existing" else API.format(org=org_info)),
        "organizacao": org_info,
        "planos": planos_info,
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
    zip_tmp = net_dir / f".{net['id']}.zip.tmp"
    with zipfile.ZipFile(zip_tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(p for p in out.glob("*.txt")):
            info = zipfile.ZipInfo(f.name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, f.read_bytes())
    try:
        import validar
        res = validar.validar(zip_tmp)
        if not res["ok"]:
            raise SystemExit(f"{net['id']}: validação falhou: {res['erros'][:5]}")
        os.replace(zip_tmp, zip_out)
    finally:
        if zip_tmp.exists():
            zip_tmp.unlink()
    if fonte_meta is not None:
        fonte_file(net).write_text(json.dumps(fonte_meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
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
    falhas = []
    for nid in ids:
        if nid not in NETWORKS:
            raise SystemExit(f"rede desconhecida: {nid} (opções: {', '.join(NETWORKS)})")
        try:
            build_network(NETWORKS[nid], cache)
        except SystemExit as e:
            print(f"FALHOU {nid}: {e}", file=sys.stderr)
            falhas.append(nid)
        except Exception as e:
            print(f"FALHOU {nid}: {type(e).__name__}: {e}", file=sys.stderr)
            falhas.append(nid)
    if falhas:
        print(f"Redes falhadas ({len(falhas)}/{len(ids)}): {', '.join(falhas)}; "
              f"as restantes foram atualizadas e os ficheiros anteriores ficam intactos.", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
