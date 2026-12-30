#!/usr/bin/env python3
"""Fetch public STUB Bragança urban line data from the official bus.cm-braganca.pt platform.

Personal, unofficial research capture. Saves raw HTML/JSON so the GTFS can be rebuilt offline.
"""
import datetime, json, os, re, time
import requests, urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
os.makedirs(RAW, exist_ok=True)
BASE = "https://bus.cm-braganca.pt"
REF_DATE = "2027-01-12"  # regular weekday inside platform planned window
S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 personal-transit-data-research/1.0"})
S.verify = False  # certificate of bus.cm-braganca.pt was expired on 2026-12-30

ROUTES = {1: {"code": "U1", "line": 12, "name": "Linha Verde"},
          2: {"code": "U2", "line": 11, "name": "Linha Amarela"},
          3: {"code": "U3", "line": 11, "name": "Linha Vermelha"}}

def get(path, **kwargs):
    for attempt in range(3):
        try:
            r = S.get(BASE + path, timeout=40, **kwargs)
            if r.status_code == 200:
                return r
            print("HTTP", r.status_code, path)
        except Exception as e:
            print("ERR", path, e)
        time.sleep(1.5)
    raise RuntimeError(path)

def post(path, data):
    for attempt in range(3):
        try:
            r = S.post(BASE + path, data=data, timeout=40)
            if r.status_code == 200:
                return r
            print("HTTP", r.status_code, path)
        except Exception as e:
            print("ERR", path, e)
        time.sleep(1.5)
    raise RuntimeError(path)

def parse_routes_html(html):
    soup = BeautifulSoup(html, "html.parser")
    out = {}
    for rid in ROUTES:
        panel = soup.find(id=f"accordionPanel-arrivalTimesP{rid}")
        if not panel:
            raise RuntimeError(f"route panel {rid} missing")
        item = panel.find_parent(class_="accordion__list__item")
        title = item.find(class_="arrivalTimes__list__item__link").get_text(" ", strip=True)
        # first line badge style
        badge = item.find(class_="arrivalTimes__list__item__link").find(class_="line__item__text")
        style = badge.get("style", "") if badge else ""
        m = re.search(r"background:\s*(#[0-9A-Fa-f]{6})", style)
        color = m.group(1)[1:].upper() if m else ""
        stops = []
        for a in panel.select("a.listTrackingItem"):
            if int(a.get("data-route")) != rid:
                continue
            stops.append({"stop_id": int(a.get("data-stop")),
                          "name": " ".join(a.get_text(" ", strip=True).split())})
        # remove trailing duplicate? keep all occurrences (circular route starts/ends at same stop)
        out[rid] = {"route_id": rid, "line": ROUTES[rid]["line"], "code": ROUTES[rid]["code"],
                    "name": ROUTES[rid]["name"], "platform_title": title,
                    "color": color, "stops": stops}
    return out

def parse_schedule_html(html, route, line):
    soup = BeautifulSoup(html, "html.parser")
    panel = soup.find(id=f"tabPanelSchedules{route}")
    if not panel:
        return {"status": "missing"}
    txt = panel.get_text(" ", strip=True)
    accordions = {}
    for li in panel.select("li.accordion__list__item"):
        a = li.find("a")
        acc_id = a.get("aria-controls") if a else ""
        m = re.match(rf"accordion{route}_{line}_(\d+)$", acc_id or "")
        if not m:
            continue
        idx = int(m.group(1))
        times = []
        for col in li.select(".hoursTable__col"):
            for tr in col.select("tbody tr"):
                h = tr.select_one(".hoursTd__text")
                mins = [m.get_text(strip=True) for m in tr.select(".minutesTd__text")]
                if h:
                    hh = int(h.get_text(strip=True))
                    for mm in mins:
                        times.append(f"{hh:02d}:{int(mm):02d}")
        journey_el = li.select_one(".arrivalTimes__journey__text")
        journey = " ".join(journey_el.get_text(" ", strip=True).split()) if journey_el else ""
        accordions[str(idx)] = {"times": times, "journey": journey}
    if any(a["times"] for a in accordions.values()):
        return {"status": "service", "accordions": accordions}
    if "Sem serviço" in txt:
        return {"status": "no_service"}
    if "Não planeado" in txt:
        return {"status": "unplanned"}
    return {"status": "unplanned"}

def main():
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    # routes list page 2 (contains U1/U2/U3)
    r = get("/routes/pagedroutelistpartialview?page=2")
    open(os.path.join(RAW, "routes_page2.html"), "w", encoding="utf-8").write(r.text)
    routes = parse_routes_html(r.text)
    json.dump(routes, open(os.path.join(RAW, "routes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    # unique stop coordinates from official stopdraw endpoint
    unique_stops = sorted({s["stop_id"] for ri in routes.values() for s in ri["stops"]})
    stops = {}
    for sid in unique_stops:
        rr = post("/map/stopdraw", {"iIdStop": sid})
        j = rr.json()
        stops[str(sid)] = {"stop_id": sid, "name": j.get("sName"), "short_name": j.get("sShortName"),
                           "code": j.get("sCode"), "lat": j.get("dLat"), "lon": j.get("dLong"),
                           "address": j.get("sAddress")}
        time.sleep(0.03)
    json.dump(stops, open(os.path.join(RAW, "stops.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    # official route polylines
    shapes = {}
    for rid, info in routes.items():
        rr = post("/map/linedraw", {"iIdRoute": rid, "iIdLine": info["line"]})
        j = rr.json()
        shapes[str(rid)] = {"color": j.get("HtmlRouteColor"), "points": j.get("listPoints")}
        time.sleep(0.05)
    json.dump(shapes, open(os.path.join(RAW, "shapes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    # schedules per route and stop occurrence for the reference weekday
    schedules = {}
    for rid, info in routes.items():
        line = info["line"]
        res = {}
        for idx, st in enumerate(info["stops"]):
            sid = st["stop_id"]
            rr = get("/routes/stopsschedulespartialview",
                     params={"iIdStop": sid, "sDate": REF_DATE, "iIdActiveRoute": rid})
            parsed = parse_schedule_html(rr.text, rid, info["line"])
            if parsed.get("status") == "service":
                acc = parsed["accordions"].get(str(idx))
                if not acc:
                    raise RuntimeError(f"missing accordion idx={idx} stop={sid} route={rid}: {list(parsed['accordions'])}")
                res[str(idx)] = {"stop_id": sid, "name": st["name"], "times": acc["times"], "journey": acc["journey"]}
            else:
                res[str(idx)] = {"stop_id": sid, "name": st["name"], "status": parsed.get("status")}
            time.sleep(0.04)
        schedules[str(rid)] = res
    json.dump(schedules, open(os.path.join(RAW, "schedules.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    # small calendar probes (platform status per date) for documentation/validation
    probe_dates = ["2026-12-27", "2026-12-28", "2026-12-29", "2027-01-01", "2027-01-12",
                   "2027-01-16", "2027-03-26", "2027-06-10", "2027-08-31", "2027-09-01"]
    probes = {}
    for ds in probe_dates:
        rr = get("/routes/stopsschedulespartialview",
                 params={"iIdStop": 1, "sDate": ds, "iIdActiveRoute": 1})
        p = parse_schedule_html(rr.text, 1, 12)
        probes[ds] = p.get("status")
        time.sleep(0.04)

    # official municipal STUB page (context) + legal terms
    for url, fn in [
        ("https://www.cm-braganca.pt/servicos-e-informacoes/logistica-e-mobilidade/mobilidade/stub-servico-de-transportes-urbanos-de-braganca", "stub_page.html"),
        ("https://www.cm-braganca.pt/servicos/logistica-e-mobilidade/mobilidade/stub-servico-de-transportes-urbanos-de-braganca", "stub_page_alt.html"),
        (BASE + "/legal/termsandconditions", "platform_terms.html"),
    ]:
        try:
            rr = S.get(url, timeout=40)
            open(os.path.join(RAW, fn), "w", encoding="utf-8").write(rr.text)
        except Exception as e:
            print("WARN page", url, e)

    meta = {
        "collected_utc": stamp,
        "reference_weekday": REF_DATE,
        "sources": {
            "routes": BASE + "/routes",
            "routes_partial_page2": BASE + "/routes/pagedroutelistpartialview?page=2",
            "stop_coordinates": BASE + "/map/stopdraw",
            "shapes": BASE + "/map/linedraw",
            "schedules": BASE + "/routes/stopsschedulespartialview",
            "stub_page": "https://www.cm-braganca.pt/servicos-e-informacoes/logistica-e-mobilidade/mobilidade/stub-servico-de-transportes-urbanos-de-braganca",
            "pdf_map_2021": BASE + "/PDF/Horarios_Linhas_Urbanas_Rurais.pdf",
        },
        "notes": [
            "Certificado TLS de bus.cm-braganca.pt expirado em 2026-12-30; recolha feita com verificação TLS desativada.",
            "A plataforma e a página da Câmara Municipal não identificam licença aberta explícita para os dados.",
            "Só as linhas urbanas U1, U2 e U3 são convertidas; as linhas rurais R1-R14 e a linha LI ficam fora deste feed.",
        ],
        "platform_calendar_probes": probes,
    }
    json.dump(meta, open(os.path.join(RAW, "metadata.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("routes", {k: len(v["stops"]) for k, v in routes.items()}, "stops", len(stops),
          "shape points", {k: len(v["points"]) for k, v in shapes.items()})
    print("probes", probes)

if __name__ == "__main__":
    main()
