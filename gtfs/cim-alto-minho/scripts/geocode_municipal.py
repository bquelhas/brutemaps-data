#!/usr/bin/env python3
"""Geocode municipal stops via Nominatim/OSM, cached and rate-limited (1 req/s)."""
import json, os, sys, time, urllib.parse
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROUTES = os.path.join(ROOT, "data", "municipal_routes.json")
CACHE = os.path.join(ROOT, "raw", "geocode_cache.json")
OLD_COORDS = os.path.join(ROOT, "data", "stops_coords.json")
OUT = os.path.join(ROOT, "data", "stops_coords_municipal.json")

MUNI_FULL = {
    "arcos-de-valdevez": "Arcos de Valdevez",
    "moncao": "Monção",
    "paredes-de-coura": "Paredes de Coura",
    "ponte-da-barca": "Ponte da Barca",
    "ponte-de-lima": "Ponte de Lima",
    "valenca": "Valença",
    "viana-do-castelo": "Viana do Castelo",
    "vila-nova-de-cerveira": "Vila Nova de Cerveira",
    "melgaco": "Melgaço",
}
SEAT = {
    "arcos-de-valdevez": "Arcos de Valdevez",
    "moncao": "Monção",
    "paredes-de-coura": "Paredes de Coura",
    "ponte-da-barca": "Ponte da Barca",
    "ponte-de-lima": "Ponte de Lima",
    "valenca": "Valença",
    "viana-do-castelo": "Viana do Castelo",
    "vila-nova-de-cerveira": "Vila Nova de Cerveira",
    "melgaco": "Melgaço",
}
# Manual query overrides for stops whose printed label needs context
QUERY_OVERRIDES = {
    "MUNI_SHARED|Escola de Lanheses": ("Centro Escolar de Lanheses, Viana do Castelo, Portugal", "viana-do-castelo"),
    "MUNI:moncao:Monte do Santo": ("Monte do Santo, Monção, Portugal", "moncao"),
    "MUNI:ponte-da-barca:Mosteiro": ("Mosteiro de Vila Nova de Muia, Requeixo, Ponte da Barca, Portugal", "ponte-da-barca"),
    "MUNI:ponte-da-barca:Agr. Escolas Ponte da Barca": ("Escola Secundária de Ponte da Barca, Portugal", "ponte-da-barca"),
    "MUNI:valenca:Boivão - Cruzeiro": ("Boivão, Valença, Portugal", "valenca"),
    "MUNI:valenca:S. Julião - Igreja": ("São Julião, Valença, Portugal", "valenca"),
    "MUNI:valenca:Valença - CTT": ("Correios de Valença, Portugal", "valenca"),
    "MUNI:valenca:Valença - Alfandega": ("Antigo Edifício da Alfândega de Valença, Portugal", "valenca"),
    "MUNI:valenca:Valença Portas do Sol": ("Portas Do Sol, Valença, Portugal", "valenca"),
    "MUNI:valenca:Valença Centro de Saúde": ("Centro de Saúde de Valença, Portugal", "valenca"),
    "MUNI:valenca:Urgeira (Escola Superior)": ("Escola Superior de Ciências Empresariais de Valença, Portugal", "valenca"),
    "MUNI:viana-do-castelo:Escola C+S (Barroselas)": ("Escola Básica de Barroselas, Viana do Castelo, Portugal", "viana-do-castelo"),
    "MUNI:viana-do-castelo:Escola C+S (Monte da Ola)": ("Escola Básica e Secundária de Monte da Ola, Viana do Castelo, Portugal", "viana-do-castelo"),
}

# Explicit approximate coordinates where OSM has no match (documented in stop_desc)
COORD_OVERRIDES = {
    "MUNI:valenca:Valença - EB23/S": (42.0215, -8.6435, "APROXIMADO: Escola EB23/S de Valença sem resultado OSM; coordenada aproximada na vila de Valença."),
    "MUNI:valenca:Urgeira (Escola Superior)": (42.032199, -8.632845, "Escola Superior de Ciências Empresariais de Valença (Nominatim)."),
    "MUNI:viana-do-castelo:Escola C+S (Castelo do Neiva)": (41.624503, -8.800168, "APROXIMADO: escola sem resultado OSM; coordenada no centro de Castelo do Neiva."),
}
# Stops whose existing geocode matched a same-named place elsewhere in the municipality: force neighbor interpolation
FORCE_FALLBACK = {
    "MUNI:ponte-da-barca:Couto",
    "MUNI:ponte-da-barca:Cimo de Vila",
    "MUNI:ponte-da-barca:Requeixe",
    "MUNI:ponte-da-barca:Lama",
    "MUNI:ponte-da-barca:Lages",
    "MUNI:ponte-da-barca:Rua Heróis da Índia",
    "MUNI:ponte-da-barca:R. J. Moreira Barros",
    "MUNI:ponte-da-barca:Fontes de S. João",
}

MUNI_BBOX = {
    "arcos-de-valdevez": (41.74, 42.00, -8.58, -8.24),
    "moncao": (41.96, 42.16, -8.58, -8.29),
    "paredes-de-coura": (41.83, 42.00, -8.67, -8.45),
    "ponte-da-barca": (41.69, 41.96, -8.49, -8.09),
    "ponte-de-lima": (41.63, 41.92, -8.71, -8.45),
    "valenca": (41.94, 42.10, -8.71, -8.49),
    "viana-do-castelo": (41.57, 41.92, -8.92, -8.59),
    "vila-nova-de-cerveira": (41.86, 42.00, -8.81, -8.63),
    "melgaco": (41.94, 42.17, -8.33, -8.09),
}

ALLOW_CROSS = {
    "MUNI:moncao:Gondomil": "Gondomil fica no concelho de Valença (rota Monção-Friestas-Gondomil).",
    "MUNI:valenca:Gondomil": "Gondomil (Valença).",
    "MUNI:viana-do-castelo:Forjães": "Forjães (Esposende), concelho vizinho; rota municipal de Viana chega lá.",
    "MUNI:viana-do-castelo:Fragoso": "Fragoso (Barcelos), concelho vizinho; rota municipal de Viana chega lá.",
    "MUNI:ponte-de-lima:Rio Mau": "Sem 'Rio Mau' em Ponte de Lima no OSM; usado Rio Mau (Vila Verde), coordenada aproximada.",
}

def norm(s):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn').lower()

def clean_variants(label, muni_full):
    variants = []
    label = label.replace(" – ", " - ")
    variants.append(f"{label}, {muni_full}, Portugal")
    # remove parenthetical details
    import re
    no_paren = re.sub(r"\s*\([^)]*\)", "", label).strip()
    if no_paren != label and no_paren:
        variants.append(f"{no_paren}, {muni_full}, Portugal")
    # street abbreviation
    if label.startswith("R. "):
        variants.append(f"Rua {label[3:]}, {muni_full}, Portugal")
    if label.startswith("Avenida "):
        variants.append(f"{label}, {muni_full}, Portugal")
    # split "X - Y" -> try "Y, X, muni" or "X, muni"
    if " - " in label:
        a, b = [x.strip() for x in label.split(" - ", 1)]
        variants.append(f"{b}, {muni_full}, Portugal")
        variants.append(f"{a}, {muni_full}, Portugal")
    # "Ribeira (chouso)" etc covered by no_paren
    # variants without municipality (many small places belong to neighbouring concelhos)
    extra = []
    for v in variants:
        base = v.replace(f", {muni_full}, Portugal", "")
        extra.append(f"{base}, Portugal")
    variants.extend(extra)
    # dedupe preserving order
    out = []
    for v in variants:
        if v not in out:
            out.append(v)
    return out

def nominatim(query, bounded=True):
    params = {
        "q": query, "format": "jsonv2", "limit": 3, "countrycodes": "pt",
        "addressdetails": 1, "viewbox": "-9.0,42.2,-8.0,41.5", "bounded": 1,
    }
    r = requests.get("https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(params),
                     headers={"User-Agent": "cim-alto-minho-personal-gtfs/1.0 (personal research)"}, timeout=30)
    r.raise_for_status()
    return r.json()

def main():
    data = json.load(open(ROUTES, encoding="utf-8"))
    old = json.load(open(OLD_COORDS, encoding="utf-8"))
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    stop_keys = set()
    for r in data["routes"]:
        muni = r["municipality"]
        for d in r["directions"]:
            for t in d["trips"]:
                for s in t.get("partial_stops", []):
                    if s.startswith("MUNI") and s not in old:
                        stop_keys.add(s)
    out = {}
    log = []
    for key in sorted(stop_keys):
        if key in out:
            continue
        if key in COORD_OVERRIDES:
            lat, lon, note = COORD_OVERRIDES[key]
            muni = key.split(':')[1] if key.startswith('MUNI:') else 'valenca'
            label = key.split(':', 2)[2] if key.startswith('MUNI:') else key.split('|', 1)[1]
            out[key] = {"lat": lat, "lon": lon, "source": "manual/approx", "note": note,
                        "municipality": muni, "label": label}
            log.append(("MANUAL", key, lat, lon, note))
            continue
        if key in FORCE_FALLBACK:
            _, muni, label = key.split(":", 2)
            seat_name = SEAT[muni]
            c = old[seat_name]
            out[key] = {"lat": c["lat"], "lon": c["lon"], "source": "fallback:seat",
                        "note": f"APROXIMADO: geocodificação de homónimo noutro local rejeitada; coordenada interpolada entre paragens vizinhas.",
                        "municipality": muni, "label": label}
            log.append(("FALLBACK", key, c["lat"], c["lon"], "forced"))
            continue
        if key in QUERY_OVERRIDES:
            query, muni = QUERY_OVERRIDES[key]
            muni_full = MUNI_FULL[muni]
            queries = [query]
        elif key.startswith("MUNI_SHARED|"):
            muni = "viana-do-castelo"
            muni_full = MUNI_FULL[muni]
            label = key.split("|", 1)[1]
            queries = clean_variants(label, muni_full)
        else:
            _, muni, label = key.split(":", 2)
            muni_full = MUNI_FULL[muni]
            queries = clean_variants(label, muni_full)
        found = None
        used_q = None
        for q in queries:
            if q in cache:
                res = cache[q]
            else:
                time.sleep(1.1)
                try:
                    res = nominatim(q)
                except Exception as e:
                    print("ERR", key, q, e)
                    res = []
                cache[q] = res
                json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            if res:
                for cand in res[:3]:
                    disp = cand.get("display_name", "")
                    try:
                        latc, lonc = float(cand["lat"]), float(cand["lon"])
                    except Exception:
                        continue
                    b = MUNI_BBOX[muni]
                    in_box = b[0] <= latc <= b[1] and b[2] <= lonc <= b[3]
                    name_ok = norm(MUNI_FULL[muni]) in norm(disp)
                    if in_box and (name_ok or key in ALLOW_CROSS):
                        found = cand
                        used_q = q
                        break
                if found:
                    break
        if found:
            lat, lon = float(found["lat"]), float(found["lon"])
            out[key] = {
                "lat": lat, "lon": lon, "source": "nominatim:" + used_q,
                "display_name": found.get("display_name", ""), "type": found.get("type", ""),
                "municipality": muni, "label": label if not key.startswith("MUNI_SHARED|") else key.split("|",1)[1],
            }
            # flag if result doesn't look like same municipality
            opts = norm(MUNI_FULL[muni])
            score = 1 if opts in norm(found.get("display_name", "")) else 0
            if key in ALLOW_CROSS and not score:
                out[key]["note"] = "APROXIMADO/CONCELHO VIZINHO: " + ALLOW_CROSS[key]
            out[key]["match_muni_name"] = bool(score)
            log.append(("FOUND" if score else "FOUND_OTHER", key, round(lat,4), round(lon,4), found.get("display_name","")[:110]))
        else:
            # fallback to seat coordinate
            seat_name = SEAT[muni]
            c = old.get(seat_name)
            if not c:
                raise RuntimeError("no seat coords for " + seat_name)
            out[key] = {
                "lat": c["lat"], "lon": c["lon"], "source": "fallback:seat",
                "note": f"APROXIMADO: sem resultado Nominatim para '{label}'; usada coordenada da sede do concelho ({seat_name}).",
                "municipality": muni, "label": label if not key.startswith("MUNI_SHARED|") else key.split("|",1)[1],
            }
            log.append(("FALLBACK", key, c["lat"], c["lon"], ""))
    # Improve fallback points by interpolating between already geocoded neighbouring stops on the same trip
    def get_xy(st):
        if st in old:
            return old[st]["lat"], old[st]["lon"]
        if st in out:
            return out[st]["lat"], out[st]["lon"]
        return None
    proposals = {}
    for r in data["routes"]:
        for d in r["directions"]:
            for t in d["trips"]:
                stops = t.get("partial_stops") or d["stops"]
                n = len(stops)
                for i, st in enumerate(stops):
                    if st not in out or out[st].get("source") != "fallback:seat":
                        continue
                    # nearest non-fallback to left/right
                    L = R = None
                    for j in range(i-1, -1, -1):
                        xy = get_xy(stops[j])
                        if xy and not (stops[j] in out and out[stops[j]].get("source") == "fallback:seat"):
                            L = (j, xy); break
                    for j in range(i+1, n):
                        xy = get_xy(stops[j])
                        if xy and not (stops[j] in out and out[stops[j]].get("source") == "fallback:seat"):
                            R = (j, xy); break
                    if L and R:
                        if R[0] == L[0]:
                            lat, lon = L[1]
                        else:
                            f = (i - L[0]) / (R[0] - L[0])
                            lat = L[1][0] + f * (R[1][0] - L[1][0])
                            lon = L[1][1] + f * (R[1][1] - L[1][1])
                        src = "neighbor-interp"
                        neigh = f"{stops[L[0]]} / {stops[R[0]]}"
                    elif L or R:
                        j, (lat, lon) = L if L else R
                        src = "neighbor"
                        neigh = stops[j]
                    else:
                        continue
                    proposals.setdefault(st, []).append((lat, lon, src, neigh))
    for st, rows in proposals.items():
        lat = sum(x[0] for x in rows) / len(rows)
        lon = sum(x[1] for x in rows) / len(rows)
        out[st]["lat"] = lat; out[st]["lon"] = lon
        out[st]["source"] = "approx:neighbor"
        out[st]["note"] = "APROXIMADO: sem resultado Nominatim; coordenada aproximada a partir de paragens vizinhas (" + rows[0][3] + ")."
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("geocoded", len(out), "new stops ->", OUT)
    for row in log:
        if row[0] != "FOUND":
            print(*row)
    # summary found_other maybe many; print first 60
    others = [r for r in log if r[0] == "FOUND_OTHER"]
    print("FOUND_OTHER count", len(others))
    for r in others[:80]:
        print(*r)

if __name__ == "__main__":
    main()
