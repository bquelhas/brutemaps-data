#!/usr/bin/env python3
"""Download raw Beja sources (CM Beja page/PDFs, urbanasbeja.pt assets, Ubirider BFF)."""
import json
import os
import re
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BK = {"User-Agent": "Mozilla/5.0"}
BFF = "https://external-website-bff.api.ubirider.com/network/getInfo"
BFF_HEADERS = {
    "Content-Type": "application/json",
    "Origin": "https://www.urbanasbeja.pt",
    "Referer": "https://www.urbanasbeja.pt/",
    "User-Agent": "Mozilla/5.0",
}


def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or BK)
    return urllib.request.urlopen(req, timeout=60).read()


def bff(endpoint, params):
    body = json.dumps({"operatorID": "BEJA", "endpoint": endpoint, "params": params}).encode()
    req = urllib.request.Request(BFF, data=body, headers=BFF_HEADERS)
    return json.load(urllib.request.urlopen(req, timeout=60))


def main():
    raw = os.path.join(ROOT, "raw", "beja")
    pdf_dir = os.path.join(raw, "pdf")
    os.makedirs(pdf_dir, exist_ok=True)

    cm_url = "https://cm-beja.pt/pt/menu/521/transportes-urbanos-e-transportes-a-pedido--taxis-coletivos.aspx"
    cm = get(cm_url).decode("utf-8", "replace")
    open(os.path.join(raw, "cm_page.html"), "w", encoding="utf-8").write(cm)
    for link in sorted(set(re.findall(r'href="([^"]+\.pdf)"', cm))):
        if link.startswith("/upload_files/"):
            name = os.path.basename(link).replace("%20", "_")
            data = get("https://cm-beja.pt" + link)
            open(os.path.join(pdf_dir, name), "wb").write(data)
            print("pdf", name, len(data))

    site = get("https://www.urbanasbeja.pt/").decode("utf-8", "replace")
    open(os.path.join(raw, "index.html"), "w", encoding="utf-8").write(site)
    for p in sorted(set(re.findall(r'src="(/assets/[^"]+\.js)"', site))):
        data = get("https://www.urbanasbeja.pt" + p)
        out = os.path.join(raw, "site_index.js" if "/index-" in p else os.path.basename(p))
        open(out, "wb").write(data)
        print("js", out, len(data))

    net = bff("network/getNetwork", {"agencyID": 140})
    json.dump(net, open(os.path.join(raw, "network.json"), "w"), ensure_ascii=False)
    routes = {1: ("5A", 2), 2: ("5B", 2), 3: ("4", 5), 4: ("3", 3), 5: ("2", 2), 6: ("1", 2)}
    for rid, (_, pid) in routes.items():
        det = bff("network/getRouteDetails", {"agencyID": 140, "routeID": rid})
        json.dump(det, open(os.path.join(raw, f"route_{rid}.json"), "w"), ensure_ascii=False)
        sch = bff(
            "network/getRouteSchedules",
            {"agencyID": 140, "routeID": rid, "patternID": pid, "date": "2026-12-29"},
        )
        json.dump(sch, open(os.path.join(raw, f"sched_route{rid}.json"), "w"), ensure_ascii=False)
        print("bff route", rid, len(det), len(sch.get("schedules", {})))


if __name__ == "__main__":
    main()
