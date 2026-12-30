#!/usr/bin/env python3
"""Build personal (unofficial) GTFS for regular municipal/urban bus networks
of CIM Oeste: CHITA (Alcobaça), e...peras (Bombarral), Dinobus (Lourinhã),
OBI (Óbidos), Circuito Urbano de Peniche, ONDA (Nazaré) and TOMA (Caldas da
Rainha).

Sources are the current PDFs published by Rodoviária do Oeste / municipalities
(archived in raw/oeste/pdf/).  Times are transcribed from those PDFs; no times
are invented.  Coordinates come from STePP 2024 (RDO operator) where available,
otherwise OSM/Nominatim (marked in stop_desc).
"""
import csv, json, os, re, subprocess, sys, unicodedata
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G

OUT = os.path.join(ROOT, "out")
RAW = os.path.join(ROOT, "raw")
PDFDIR = os.path.join(RAW, "oeste", "pdf")
if not os.path.isdir(PDFDIR):
    PDFDIR = os.path.join(ROOT, "raw", "pdf")
_flat_cache = os.path.join(RAW, "geocode_cache.json")
CACHE_PATH = _flat_cache if os.path.exists(_flat_cache) else os.path.join(RAW, "oeste", "geocode_cache.json")
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------ helpers
def add_min(t, mins):
    h, m = map(int, t.split(":"))
    v = h * 60 + m + mins
    return f"{v // 60:02d}:{v % 60:02d}"


def parse_grid(pdfname, col_centers=None, row_tol=3.5):
    """Extract HH:MM tokens from a TOMA PDF using pdftotext -bbox and return
    rows as lists of time strings/Nones aligned to column centres."""
    pdf = os.path.join(PDFDIR, pdfname)
    xml = subprocess.run(["pdftotext", "-bbox", "-f", "1", "-l", "1", pdf, "-"],
                         capture_output=True, text=True, check=True).stdout
    toks = []
    for m in re.finditer(r'<word xMin="([0-9.]+)" yMin="([0-9.]+)" xMax="([0-9.]+)" yMax="([0-9.]+)">([^<]+)</word>', xml):
        x1, y1, x2, y2 = map(float, m.groups()[:4])
        w = m.group(5)
        if re.fullmatch(r"\d{1,2}:\d{2}", w):
            toks.append(((y1 + y2) / 2, (x1 + x2) / 2, w))
    rows = []
    for y, x, w in sorted(toks):
        if not rows or abs(y - rows[-1][0]) > row_tol:
            rows.append([y, []])
        rows[-1][1].append((x, w))
    if col_centers is None:
        # derive centres from the row with the most time cells (a full trip)
        best = max(rows, key=lambda r: len(r[1]))
        xs = sorted(x for x, w in best[1])
        cl = []
        for x in xs:
            if not cl or x - cl[-1][-1] > 10:
                cl.append([x])
            else:
                cl[-1].append(x)
        col_centers = [sum(c) / len(c) for c in cl]
    out = []
    for y, items in rows:
        arr = [None] * len(col_centers)
        for x, w in items:
            j = min(range(len(col_centers)), key=lambda k: abs(col_centers[k] - x))
            if abs(col_centers[j] - x) > 13:
                continue
            arr[j] = w
        out.append((y, arr))
    return out


def hhmm_minus(a, b):
    ha, ma = map(int, a.split(":"))
    hb, mb = map(int, b.split(":"))
    return (ha * 60 + ma) - (hb * 60 + mb)


# ------------------------------------------------------------ stop resolution
_stepp = json.load(open(os.path.join(RAW, "stepp_stops_rdo_ra.json"), encoding="utf-8"))
_SHOP = list(_stepp.get("34", {}).items())
_cache = {}
if os.path.exists(CACHE_PATH):
    _cache = json.load(open(CACHE_PATH, encoding="utf-8"))
_cache_dirty = False


def normtxt(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    s = s.lower().replace("ª", "a").replace("º", "o").replace("'", " ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def stepp_stops_in_bbox(bbox):
    lat1, lon1, lat2, lon2 = bbox
    out = []
    seen = set()
    for svc, stops in _SHOP:
        for s in stops:
            if lat1 <= s["lat"] <= lat2 and lon1 <= s["lon"] <= lon2:
                key = (s["desig"], round(s["lat"], 5), round(s["lon"], 5))
                if key in seen:
                    continue
                seen.add(key)
                out.append((svc, s))
    return out


def nominatim(query):
    import urllib.parse, urllib.request, time
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({
        "q": query, "format": "json", "limit": 1, "countrycodes": "pt"})
    req = urllib.request.Request(url, headers={"User-Agent": "brutemaps-data-personal-research/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.loads(r.read().decode())
        if d:
            return float(d[0]["lat"]), float(d[0]["lon"]), d[0].get("display_name", "")
    except Exception as e:
        print("  nominatim error", query, e)
    return None


class Geo:
    def __init__(self, network, city, bbox):
        self.network = network
        self.city = city
        self.bbox = bbox
        self.cands = stepp_stops_in_bbox(bbox)
        self.manual = {}
        self.approx = []

    def manual_set(self, mapping):
        for k, v in mapping.items():
            self.manual[normtxt(k)] = v

    def coords(self, name, query_override=None):
        nn = normtxt(name)
        if nn in self.manual:
            la, lo = self.manual[nn]
            return la, lo, "Curadoria STePP 2024/OSM — coordenada aproximada quando não há paragem exata na fonte"
        key = f"{self.network}|{name}"
        if key in _cache:
            c = _cache[key]
            if c.get("approx"):
                self.approx.append(name)
            return c["lat"], c["lon"], c["desc"]
        n = normtxt(name)
        ntok = set(n.split())
        best = None
        bestscore = 0
        for svc, s in self.cands:
            nt = set(normtxt(s["desig"] + " " + s.get("loc", "")).split())
            if not nt or not ntok:
                continue
            inter = len(ntok & nt)
            score = inter / max(len(ntok), len(nt))
            if n == normtxt(s["desig"]):
                score = 1.0
            if score > bestscore:
                bestscore = score
                best = (svc, s)
        if best and bestscore >= 0.6:
            svc, s = best
            desc = f"STePP 2024 (RDO, serviço {svc}) — {s['desig']}"
            _cache[key] = {"lat": s["lat"], "lon": s["lon"], "desc": desc}
            return s["lat"], s["lon"], desc
        # Nominatim fallback
        q = query_override or f"{name}, {self.city}, Portugal"
        res = nominatim(q)
        if not res:
            short = re.sub(r"\s*[\(/].*$", "", name).strip()
            if short and short != name:
                res = nominatim(f"{short}, {self.city}, Portugal")
        if res:
            la, lo, dn = res
            desc = f"OSM/Nominatim — {dn[:120]}"
            _cache[key] = {"lat": la, "lon": lo, "desc": desc}
            print(f"  [{self.network}] geocoded {name} -> {la:.5f},{lo:.5f}")
            return la, lo, desc
        # last resort: city centre, flagged approximate
        la, lo = self.manual.get("__center__", (None, None))
        if la is None:
            raise RuntimeError(f"cannot geocode {self.network}: {name}")
        self.approx.append(name)
        desc = f"APROXIMADA — sem resultado OSM/Nominatim; centro de {self.city} usado como aproximação para '{name}'"
        _cache[key] = {"lat": la, "lon": lo, "desc": desc, "approx": True}
        print(f"  [{self.network}] APPROX {name} -> city centre")
        return la, lo, desc


# =============================================================== data sets
from oeste_data import NETWORKS


# =============================================================== TOMA (Caldas)
TOMA_LARANJA_STOPS = [
    "Rodoviária", "Cinco Bicas", "Hospital", "Católica", "Enc. do Sol",
    "Chafariz", "Montepio", "H. G. Guerra", "Rainha", "Barro Azul",
    "Biblioteca", "Cencal", "Quinta dos Pinheiros 1", "U. Saúde Sto. Onofre",
    "Morenas", "Quinta dos Pinheiros 2", "Hortas Urbanas", "Rugby", "Piscinas",
    "Car-Badminton", "Arneiros", "F. Luminosa", "C. de Saúde", "Estação CP",
    "Câmara",
]
TOMA_AZUL_PN_STOPS = [
    "Qtª Pinheiro Manso", "Mártires de Timor", "Águas Santas", "Fábrica Sabão",
    "Hortas Urbanas", "Rugby", "Piscinas", "Car Badminton", "Arneiros",
    "R. Proença", "Expoeste", "Badajoz", "Cid. Nova", "C. Escolar Santo Onofre",
    "C. de Saúde", "Cutileira", "Hortas", "Qtª Camarões / Hotel",
    "Qtª Camarões / Avelar Couto", "EB2,3 D. João II", "Montepio", "H. G. Guerra",
    "Rainha", "Praça da Fruta", "Hospital", "Católica", "Colina do Sol",
    "Sª Rita", "Residências Montepio", "G. Coutinho", "Mercado",
]
TOMA_AZUL_NP_STOPS = [
    "Mercado", "Belver", "Hospital", "Cinco Bicas", "Chafariz", "Montepio",
    "Câmara", "PSP", "Qtª Camarões / Avelar Couto", "Qtª Camarões / Hotel",
    "Hortas", "Cutileira", "C. de Saúde", "C. Escolar Santo Onofre",
    "Cidade Nova", "Badajoz", "Expoeste", "R. Proença", "D. João II",
    "Car Badminton", "Colégio / Rugby", "Hortas Urbanas", "Fábrica Sabão",
    "Águas Santas", "Mártires de Timor", "Qtª Pinheiro Manso",
]
TOMA_VERDE_STOPS = [
    "Rainha", "Parque", "C. D'Artes", "Avenal Escola", "Avenal",
    "Centro Paroquial", "ESAD", "S. João de Deus", "EBI",
    "Morenas / Jardim Infância", "Bairro Rainha D. Leonor", "Morenas", "ETEO",
    "Ponte", "B.ª da Ponte", "F. Luminosa", "C. de Saúde", "Estação CP",
    "Câmara", "Rodoviária", "Cinco Bicas", "Hospital", "Chafariz", "Montepio",
    "H. G. Guerra",
]
TOMA_REFORCO_STOPS = [
    "Cidade Nova", "F. Luminosa", "Manuel Mafra", "Centro da Juventude",
    "ETEO", "EBI Sto. Onofre",
]
TOMA_MANUAL = {
    "Rodoviária": (39.40450, -9.13450),
    "Cinco Bicas": (39.40500, -9.13350),
    "Hospital": (39.40350, -9.13200),
    "Católica": (39.40650, -9.13250),
    "Enc. do Sol": (39.40600, -9.13100),
    "Chafariz": (39.40700, -9.13000),
    "Montepio": (39.40850, -9.13000),
    "H. G. Guerra": (39.40900, -9.12900),
    "Rainha": (39.40800, -9.13150),
    "Barro Azul": (39.40600, -9.13300),
    "Biblioteca": (39.40750, -9.13300),
    "Cencal": (39.40550, -9.13400),
    "Quinta dos Pinheiros 1": (39.41300, -9.13700),
    "U. Saúde Sto. Onofre": (39.41100, -9.13600),
    "Morenas": (39.41500, -9.13000),
    "Quinta dos Pinheiros 2": (39.42000, -9.13800),
    "Hortas Urbanas": (39.41850, -9.12500),
    "Rugby": (39.41700, -9.12400),
    "Piscinas": (39.41800, -9.12600),
    "Car-Badminton": (39.41600, -9.12550),
    "Arneiros": (39.41450, -9.12700),
    "F. Luminosa": (39.40950, -9.12700),
    "C. de Saúde": (39.41000, -9.12800),
    "Estação CP": (39.40900, -9.13450),
    "Câmara": (39.40700, -9.13400),
    "Qtª Pinheiro Manso": (39.42100, -9.13900),
    "Mártires de Timor": (39.42000, -9.13400),
    "Águas Santas": (39.41900, -9.13200),
    "Fábrica Sabão": (39.41500, -9.13100),
    "R. Proença": (39.41200, -9.12900),
    "Expoeste": (39.40900, -9.13500),
    "Badajoz": (39.40850, -9.13350),
    "Cid. Nova": (39.40600, -9.13050),
    "C. Escolar Santo Onofre": (39.41300, -9.12850),
    "Cutileira": (39.40800, -9.12700),
    "Hortas": (39.40900, -9.12500),
    "Qtª Camarões / Hotel": (39.40900, -9.13800),
    "Qtª Camarões / Avelar Couto": (39.40950, -9.13950),
    "EB2,3 D. João II": (39.40800, -9.14100),
    "Praça da Fruta": (39.40500, -9.13100),
    "Colina do Sol": (39.40300, -9.13000),
    "Sª Rita": (39.40400, -9.12900),
    "Residências Montepio": (39.40200, -9.12800),
    "G. Coutinho": (39.40100, -9.12700),
    "Mercado": (39.40400, -9.13500),
    "Belver": (39.40400, -9.13600),
    "PSP": (39.40550, -9.13250),
    "Colégio / Rugby": (39.41400, -9.12200),
    "Parque": (39.40800, -9.13500),
    "C. D'Artes": (39.40750, -9.13650),
    "Avenal Escola": (39.40650, -9.13800),
    "Avenal": (39.40600, -9.13900),
    "Centro Paroquial": (39.40550, -9.14000),
    "ESAD": (39.40500, -9.14100),
    "S. João de Deus": (39.40700, -9.13900),
    "EBI": (39.41200, -9.13800),
    "Morenas / Jardim Infância": (39.41400, -9.13300),
    "Bairro Rainha D. Leonor": (39.41350, -9.13450),
    "ETEO": (39.41000, -9.13600),
    "Ponte": (39.40650, -9.14200),
    "B.ª da Ponte": (39.40600, -9.14300),
    "Manuel Mafra": (39.40600, -9.13250),
    "Centro da Juventude": (39.40550, -9.13300),
    "EBI Sto. Onofre": (39.41200, -9.13900),
}


def _toma_route(pdf, stops, sat_rows=None):
    rows = parse_grid(pdf)
    if len(rows[0][1]) != len(stops):
        raise ValueError(f"{pdf}: {len(rows[0][1])} columns != {len(stops)} stops")
    return rows


def build_toma_networks():
    routes = []
    # Laranja: all 25 stops, 19 weekday trips; rows 2-10 (8:10..13:30) also Sat
    rows = parse_grid("toma_Horario_da_Linha_Laranja.pdf")
    assert len(rows) == 19 and all(len(a) == 25 and all(a) for y, a in rows)
    trips = []
    for i, (y, arr) in enumerate(rows):
        trips.append({"service": "UTIL_SAT" if 1 <= i <= 9 else "UTIL",
                      "times": arr, "direction": 0})
    routes.append({"id": "OU_TOM_LARANJA", "short": "TomLar",
                   "long": "TOMA — Linha Laranja (Caldas da Rainha)",
                   "stops": TOMA_LARANJA_STOPS, "trips": trips})

    # Verde: 25 stops, 20 weekday trips; rows 2-10 also Sat
    rows = parse_grid("toma_Horario_da_Linha_Verde.pdf")
    assert len(rows) == 20 and all(len(a) == 25 and all(a) for y, a in rows)
    trips = []
    for i, (y, arr) in enumerate(rows):
        trips.append({"service": "UTIL_SAT" if 1 <= i <= 9 else "UTIL",
                      "times": arr, "direction": 0})
    routes.append({"id": "OU_TOM_VERDE", "short": "TomVer",
                   "long": "TOMA — Linha Verde (Caldas da Rainha)",
                   "stops": TOMA_VERDE_STOPS, "trips": trips})

    # Azul Poente>Nascente: 31 cols; separate Saturday block after a y gap
    rows = parse_grid("toma_Horario_da_Linha_Azul_Sentido_Poente_Nascente.pdf")
    assert all(len(a) == 31 for y, a in rows)
    # split into weekday and Saturday blocks by y gap > 15
    blocks = []
    for y, arr in rows:
        if not blocks or y - blocks[-1][-1][0] > 15:
            blocks.append([(y, arr)])
        else:
            blocks[-1].append((y, arr))
    wd = [a for y, a in blocks[0]]
    sat = [a for y, a in blocks[1]] if len(blocks) > 1 else []
    satkeys = {tuple(a) for a in sat}
    trips = []
    for a in wd:
        svc = "UTIL_SAT" if tuple(a) in satkeys else "UTIL"
        trips.append({"service": svc, "times": a, "direction": 0})
    for a in sat:
        if tuple(a) not in {tuple(x["times"]) for x in trips}:
            trips.append({"service": "SAT", "times": a, "direction": 0})
    routes.append({"id": "OU_TOM_AZUL_PN", "short": "TomAzPN",
                   "long": "TOMA — Linha Azul — sentido Poente → Nascente (Mercado)",
                   "stops": TOMA_AZUL_PN_STOPS, "trips": trips})

    # Azul Nascente>Poente: 27 cols
    rows = parse_grid("toma_Horario_da_Linha_Azul_Sentido_Nascente_Poente.pdf")
    assert all(len(a) == 26 for y, a in rows)
    blocks = []
    for y, arr in rows:
        if not blocks or y - blocks[-1][-1][0] > 15:
            blocks.append([(y, arr)])
        else:
            blocks[-1].append((y, arr))
    wd = [a for y, a in blocks[0]]
    sat = [a for y, a in blocks[1]] if len(blocks) > 1 else []
    satkeys = {tuple(a) for a in sat}
    trips = []
    for a in wd:
        svc = "UTIL_SAT" if tuple(a) in satkeys else "UTIL"
        trips.append({"service": svc, "times": a, "direction": 1})
    for a in sat:
        if tuple(a) not in {tuple(x["times"]) for x in trips}:
            trips.append({"service": "SAT", "times": a, "direction": 1})
    routes.append({"id": "OU_TOM_AZUL_NP", "short": "TomAzNP",
                   "long": "TOMA — Linha Azul — sentido Nascente → Poente (Rugby/Colégio)",
                   "stops": TOMA_AZUL_NP_STOPS, "trips": trips})

    # Reforço escolar da Linha Verde (1 trip, school days only)
    routes.append({"id": "OU_TOM_REFORCO", "short": "TomRef",
                   "long": "TOMA — Reforço escolar da Linha Verde (Cidade Nova / EBI Sto. Onofre)",
                   "stops": TOMA_REFORCO_STOPS,
                   "trips": [{"service": "SCHOOL", "direction": 0,
                              "times": ["07:48", "07:50", "07:51", "07:52", "07:53", "07:55"]}]})
    return [{
        "code": "TOM", "city": "Caldas da Rainha", "stop_prefix": "OU_TOM_",
        "bbox": (39.33, -9.16, 39.46, -9.02), "center": (39.40450, -9.13450),
        "manual": TOMA_MANUAL, "routes": routes,
    }]


from oeste_urbanos_restantes import build_restantes_networks


def all_networks():
    return (NETWORKS + build_toma_networks()
            + build_restantes_networks(PDFDIR))


def build():
    feed = G.Feed("OU")
    feed.agency("RDO", "RDO — Rodoviária do Oeste, Lda. (redes urbanas municipais CHITA, e...peras, Dinobus, OBI, Peniche, ONDA Nazaré e TOMA)",
                "https://rodoviariadooeste.pt/")
    feed.agency("BO", "Barraqueiro Oeste, Lda. — TUT (Transportes Urbanos de Torres Vedras)",
                "https://barraqueiro-oeste.pt/")
    feed.agency("BV", "Boa Viagem, Lda. — TUC (Carregado) e linha 65 (Sobral de Monte Agraço)",
                "https://boa-viagem.pt/")
    feed.agency("ARR", "Município de Arruda dos Vinhos — TUA-C.A.S.A.",
                "https://www.cm-arruda.pt/")
    service_sets = {}

    def service(sid):
        if sid in service_sets:
            return sid
        if sid == "UTIL":
            ds = G.weekdays()
        elif sid == "SAT":
            ds = G.saturdays()
        elif sid == "UTIL_SAT":
            ds = G.weekdays() | G.saturdays()
        elif sid == "UTIL_FDS_FER":
            ds = G.weekdays() | G.saturdays() | G.sundays_and_holidays()
        elif sid == "FDS_FER":
            ds = G.saturdays() | G.sundays_and_holidays()
        elif sid == "MON":
            ds = {d for d in G.weekdays() if d.weekday() == 0}
        elif sid == "TUE_THU":
            ds = {d for d in G.weekdays() if d.weekday() in (1, 3)}
        elif sid == "TUE_FRI":
            ds = {d for d in G.weekdays() if d.weekday() in (1, 2, 3, 4)}
        elif sid == "WED":
            ds = {d for d in G.weekdays() if d.weekday() == 2}
        elif sid == "FRI":
            ds = {d for d in G.weekdays() if d.weekday() == 4}
        elif sid == "OBI_MON":
            ds = {d for d in G.weekdays(date(2026, 12, 29), date(2027, 6, 30)) if d.weekday() == 0}
        elif sid == "OBI_TUE_THU":
            ds = {d for d in G.weekdays(date(2026, 12, 29), date(2027, 6, 30)) if d.weekday() in (1, 3)}
        elif sid == "OBI_WED":
            ds = {d for d in G.weekdays(date(2026, 12, 29), date(2027, 6, 30)) if d.weekday() == 2}
        elif sid == "OBI_FRI":
            ds = {d for d in G.weekdays(date(2026, 12, 29), date(2027, 6, 30)) if d.weekday() == 4}
        elif sid == "SCHOOL":
            ds = G.school_days()
        elif sid == "NAZ_UTIL":
            ds = G.weekdays()
        elif sid in ("NAZ_FDS_FER", "NAZ_FDS_FER_INV", "NAZ_FDS_FER_VER", "NAZ_VERAO_EXTRA"):
            fds = {d for d in G.all_days()
                   if d.weekday() in (5, 6) or d in G.HOLIDAYS}
            # Horário de verão legal em Portugal continental (Europe/Lisbon):
            # último domingo de março a último domingo de outubro de 2027.
            dst_start, dst_end = date(2027, 3, 28), date(2027, 10, 31)
            if sid == "NAZ_FDS_FER":
                ds = fds
            elif sid == "NAZ_FDS_FER_INV":
                ds = {d for d in fds if not (dst_start <= d <= dst_end)}
            elif sid == "NAZ_FDS_FER_VER":
                ds = {d for d in fds if dst_start <= d <= dst_end}
            else:
                ds = {d for d in fds if date(2027, 7, 15) <= d <= date(2027, 9, 15)}
        elif sid in ("TUT_UTIL", "TUC_UTIL", "SOB_AU"):
            ds = G.weekdays()
        elif sid in ("TUT_FDS_FER",):
            ds = {d for d in G.all_days()
                  if d.weekday() in (5, 6) or d in G.HOLIDAYS}
        elif sid == "TUC_SAT":
            ds = G.saturdays()
        elif sid == "TUC_SUN_FER":
            ds = G.sundays_and_holidays()
        elif sid == "SOB_EU":
            ds = G.school_days()
        elif sid == "ARR_MON_WED":
            ds = {d for d in G.weekdays() if d.weekday() in (0, 2)}
        elif sid == "ARR_TUE_FRI":
            ds = {d for d in G.weekdays() if d.weekday() in (1, 4)}
        elif sid == "ARR_THU":
            ds = {d for d in G.weekdays() if d.weekday() == 3}
        else:
            raise ValueError(sid)
        service_sets[sid] = ds
        feed.service(sid, ds)
        return sid

    counts = {}
    for net in all_networks():
        code = net["code"]
        city = net["city"]
        bbox = net["bbox"]
        geo = Geo(code, city, bbox)
        geo.manual["__center__"] = net["center"]
        geo.manual_set(net.get("manual", {}))
        stop_ids = {}
        prefix = net["stop_prefix"]

        def get_stop(name):
            if name in stop_ids:
                return stop_ids[name]
            la, lo, desc = geo.coords(name, net.get("geocode_queries", {}).get(name))
            sid = prefix + re.sub(r"[^A-Za-z0-9]+", "_", unicodedata.normalize("NFD", name)
                                  .encode("ascii", "ignore").decode()).strip("_")[:60]
            k = 1
            base = sid
            while sid in feed.stops and feed.stops[sid]["stop_name"] != name:
                k += 1
                sid = f"{base}_{k}"
            feed.stop(sid, name, la, lo, desc=desc)
            stop_ids[name] = sid
            return sid

        for r in net["routes"]:
            rid = r["id"]
            feed.route(rid, r["short"], r["long"],
                       agency_id=r.get("agency_id") or net.get("agency_id"))
            for tr in r["trips"]:
                svc = service(tr["service"])
                stops = []
                if "stops_times" in tr:
                    for name, t in tr["stops_times"]:
                        if t is None:
                            continue
                        stops.append((get_stop(name), t))
                elif "times" in tr:
                    if len(tr["times"]) != len(r["stops"]):
                        raise ValueError(f"{rid}: times/stops length mismatch")
                    for name, t in zip(r["stops"], tr["times"]):
                        if t is None:
                            continue
                        stops.append((get_stop(name), t))
                else:
                    # offsets + start
                    start = tr["start"]
                    for name, off in zip(r["stops"], tr["offsets"]):
                        if off is None:
                            continue
                        stops.append((get_stop(name), add_min(start, off)))
                feed.trip(rid, tr.get("direction", 0), svc, stops, tr.get("headsign"))
        counts[code] = {"stops": len(stop_ids), "routes": len(net["routes"]),
                        "trips": sum(len(r["trips"]) for r in net["routes"]),
                        "approx_stops": geo.approx}
        print(code, counts[code])

    global _cache_dirty
    # persist cache
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(_cache, f, ensure_ascii=False, indent=1)

    out_zip = os.path.join(OUT, "oeste-urbanas.zip")
    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Redes urbanas do Oeste (PDFs oficiais RDO e Câmaras Municipais)",
        "feed_publisher_url": "https://rodoviariadooeste.pt/",
        "feed_lang": "pt",
        "feed_start_date": "20261229",
        "feed_end_date": "20271231",
        "feed_version": "2026-12-30-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://rodoviariadooeste.pt/",
    }
    attribution = [
        {"attribution_id": "RDO", "agency_id": "RDO",
         "organization_name": "Rodoviária do Oeste, Lda. (RDO); horários municipais publicados por RDO e Câmaras Municipais de Alcobaça, Bombarral, Lourinhã, Óbidos, Peniche, Caldas da Rainha (TOMA) e Nazaré (ONDA)",
         "attribution_url": "https://rodoviariadooeste.pt/",
         "is_producer": 1, "is_operator": 1, "is_authority": 0},
        {"attribution_id": "BO", "agency_id": "BO",
         "organization_name": "Barraqueiro Oeste, Lda. — TUT (Transportes Urbanos de Torres Vedras); horários publicados em barraqueiro-oeste.pt (recolha pessoal não oficial)",
         "attribution_url": "https://barraqueiro-oeste.pt/",
         "is_producer": 1, "is_operator": 1, "is_authority": 0},
        {"attribution_id": "BV", "agency_id": "BV",
         "organization_name": "Boa Viagem, Lda. — TUC (Transporte Urbano do Carregado) e carreira 65 (Sobral de Monte Agraço); horários publicados em boa-viagem.pt (recolha pessoal não oficial)",
         "attribution_url": "https://boa-viagem.pt/",
         "is_producer": 1, "is_operator": 1, "is_authority": 0},
        {"attribution_id": "ARR", "agency_id": "ARR",
         "organization_name": "Município de Arruda dos Vinhos — TUA-C.A.S.A. (Transportes Urbanos de Arruda); horário publicado em cm-arruda.pt (recolha pessoal não oficial)",
         "attribution_url": "https://www.cm-arruda.pt/",
         "is_producer": 1, "is_operator": 1, "is_authority": 1},
    ]
    stats = feed.write(out_zip, feed_info, attribution)
    stats.update({"networks": counts})
    with open(os.path.join(ROOT, "out", "stats_oeste_urbanas.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print("WROTE", out_zip, stats)


if __name__ == "__main__":
    build()
