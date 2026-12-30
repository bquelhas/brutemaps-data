#!/usr/bin/env python3
"""GTFS pessoal e não oficial para a ilha de São Jorge (Açores) — Rumo à Natureza.

Fonte: 5 imagens/horários oficiais em https://rumoanatureza.pt/carreiras-2/
(Carreira Norte, Carreira Rosais, Carreira Sul, Carreira Sábado Sul e Carreira
Sábado Norte), descarregadas e verificadas a 30/12/2026. A imagem ATLANTICOLINE
(Julho/Agosto de 2025) é sazonal e está fora de validade; não é modelada.
Horas transcritas tal como impressas; sem shapes; coordenadas aproximadas por
localidade (Nominatim/OSM + pontos conhecidos), indicadas em stop_desc.
"""
import csv, json, os, zipfile
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "out")
FEED_START = date(2026, 12, 30)
FEED_END = date(2027, 12, 31)
PREFIX = "SJ"

# name -> (lat, lon, note)
STOPS = {
    "Velas": (38.6798, -28.2053, "sede do concelho de Velas"),
    "Beira": (38.7010, -28.2103, "localidade da Beira (Velas)"),
    "Toledo": (38.6969, -28.1475, "localidade de Toledo (Santo Amaro, Velas)"),
    "Santo António": (38.6801, -28.0989, "localidade de Santo António (Norte Grande, Velas)"),
    "Norte Grande": (38.6695, -28.0602, "localidade de Norte Grande (Neves, Velas)"),
    "Ribeira d'Areia": (38.6609, -28.0310, "localidade de Ribeira da Areia (Velas)"),
    "Norte Pequeno": (38.6471, -28.0016, "localidade de Norte Pequeno (Calheta)"),
    "Relvinha": (38.6054, -28.0137, "zona da Relvinha, junto ao Centro de Saúde da Calheta (aproximado)"),
    "Calheta": (38.6055, -28.0188, "vila da Calheta (São Jorge)"),
    "Rosais (Igreja)": (38.7177, -28.2495, "Igreja Nossa Senhora do Rosário, Rosais (Velas)"),
    "Rosais (Ponta)": (38.7206, -28.2520, "Rosais (Ponta); aproximado na povoação de Rosais — o horário dá 5 min da Igreja e a Ponta dos Rosais/Farol fica a ~7 km"),
    "Topo": (38.5463, -27.7658, "Vila do Topo (Calheta)"),
    "Santo Antão": (38.5480, -27.8040, "localidade de Santo Antão (Calheta)"),
    "São Tomé": (38.5468, -27.8363, "localidade de São Tomé (Santo Antão, Calheta)"),
    "Ribeira de Vimes (Serra)": (38.5952, -27.9332, "zona da Serra / Fajã dos Vimes (Calheta), aproximado"),
    "Silveira": (38.6111, -27.9779, "localidade de Silveira (Calheta)"),
    "Biscoitos": (38.6153, -28.0321, "localidade dos Biscoitos (Calheta)"),
    "Manadas": (38.6338, -28.0912, "localidade de Manadas (Santa Bárbara, Velas)"),
    "Terreiras": (38.6382, -28.1100, "localidade das Terreiras/Terreiros (Velas)"),
    "Urzelina": (38.6456, -28.1265, "vila da Urzelina (São Mateus, Velas)"),
    "Queimada": (38.6692, -28.1845, "localidade da Queimada (Santo Amaro, Velas)"),
    "Santo Amaro": (38.6805, -28.1839, "localidade de Santo Amaro (Velas)"),
    "Ribeira do Nabo": (38.6594, -28.1467, "localidade da Ribeira do Nabo (Velas)"),
}
STOP_IDS = {nm: f"{PREFIX}_S{i:03d}" for i, nm in enumerate(sorted(STOPS), 1)}

ROUTES = [
    {"id": "SJ_NORTE", "short": "Norte", "long": "Velas – Calheta (Carreira Norte)",
     "desc": "Carreira Norte (segunda a sexta-feira), fonte rumoanatureza.pt/carreiras-2."},
    {"id": "SJ_ROSAIS", "short": "Rosais", "long": "Velas – Rosais (Carreira Rosais)",
     "desc": "Carreira Rosais (segunda a sexta-feira), fonte rumoanatureza.pt/carreiras-2."},
    {"id": "SJ_SUL", "short": "Sul", "long": "Topo – Calheta – Velas (Carreira Sul)",
     "desc": "Carreira Sul (segunda a sexta-feira), fonte rumoanatureza.pt/carreiras-2."},
    {"id": "SJ_SABADO_SUL", "short": "Sábado Sul", "long": "Manadas – Rosais – Velas (Sábado Sul)",
     "desc": "Carreira Sábado Sul (sábados), fonte rumoanatureza.pt/carreiras-2."},
    {"id": "SJ_SABADO_NORTE", "short": "Sábado Norte", "long": "Topo – Calheta – Velas (Sábado Norte)",
     "desc": "Carreira Sábado Norte (sábados), fonte rumoanatureza.pt/carreiras-2."},
]

TRIPS = []


def add(route, svc, direction, headsign, pairs):
    assert all(len(p) == 2 for p in pairs), pairs
    times = [p[1] for p in pairs]
    assert times == sorted(times), (route, headsign, times)
    TRIPS.append({
        "route_id": route, "service_id": svc, "direction": direction, "headsign": headsign,
        "stops": [(nm, t + ":00", t + ":00", 1) for nm, t in pairs],
    })


# ---- Carreira Norte (segunda a sexta) ----
add("SJ_NORTE", "MF", 0, "Calheta", [
    ("Velas", "07:25"), ("Beira", "07:35"), ("Toledo", "07:40"), ("Santo António", "07:45"),
    ("Norte Grande", "07:50"), ("Ribeira d'Areia", "07:55"), ("Norte Pequeno", "08:00"),
    ("Relvinha", "08:10"), ("Calheta", "08:30")])
add("SJ_NORTE", "MF", 1, "Velas", [
    ("Calheta", "08:30"), ("Relvinha", "08:35"), ("Norte Pequeno", "08:45"),
    ("Ribeira d'Areia", "08:50"), ("Norte Grande", "08:55"), ("Santo António", "09:00"),
    ("Toledo", "09:10"), ("Beira", "09:20"), ("Velas", "09:30")])
add("SJ_NORTE", "MF", 0, "Calheta", [
    ("Velas", "15:30"), ("Beira", "15:40"), ("Toledo", "15:50"), ("Santo António", "16:00"),
    ("Norte Grande", "16:05"), ("Ribeira d'Areia", "16:10"), ("Norte Pequeno", "16:15"),
    ("Relvinha", "16:20"), ("Calheta", "16:30")])
add("SJ_NORTE", "MF", 1, "Velas", [
    ("Calheta", "16:50"), ("Relvinha", "17:00"), ("Norte Pequeno", "17:25"),
    ("Ribeira d'Areia", "17:30"), ("Norte Grande", "17:35"), ("Santo António", "17:40"),
    ("Toledo", "17:45"), ("Beira", "17:50"), ("Velas", "18:10")])

# ---- Carreira Rosais (segunda a sexta) ----
add("SJ_ROSAIS", "MF", 0, "Rosais", [
    ("Velas", "09:45"), ("Rosais (Igreja)", "09:55"), ("Rosais (Ponta)", "10:00")])
add("SJ_ROSAIS", "MF", 1, "Velas", [
    ("Rosais (Ponta)", "10:00"), ("Rosais (Igreja)", "10:05"), ("Velas", "10:15")])
add("SJ_ROSAIS", "MF", 0, "Rosais", [
    ("Velas", "14:30"), ("Rosais (Igreja)", "14:40"), ("Rosais (Ponta)", "14:45")])
add("SJ_ROSAIS", "MF", 1, "Velas", [
    ("Rosais (Ponta)", "15:00"), ("Rosais (Igreja)", "15:05"), ("Velas", "15:15")])

# ---- Carreira Sul (segunda a sexta) ----
add("SJ_SUL", "MF", 0, "Velas", [
    ("Topo", "07:00"), ("Santo Antão", "07:15"), ("São Tomé", "07:25"),
    ("Ribeira de Vimes (Serra)", "07:35"), ("Silveira", "07:45"), ("Relvinha", "07:50"),
    ("Calheta", "08:00"), ("Relvinha", "08:30"), ("Biscoitos", "08:35"),
    ("Manadas", "08:55"), ("Terreiras", "09:00"), ("Urzelina", "09:05"),
    ("Queimada", "09:15"), ("Santo Amaro", "09:20"), ("Velas", "09:30")])
add("SJ_SUL", "MF", 1, "Topo", [
    ("Velas", "15:30"), ("Santo Amaro", "15:40"), ("Queimada", "15:45"),
    ("Urzelina", "16:00"), ("Terreiras", "16:10"), ("Manadas", "16:15"),
    ("Biscoitos", "16:25"), ("Relvinha", "16:30"), ("Calheta", "17:00"),
    ("Relvinha", "17:05"), ("Silveira", "17:15"), ("Ribeira de Vimes (Serra)", "17:30"),
    ("São Tomé", "17:45"), ("Santo Antão", "17:55"), ("Topo", "18:00")])

# ---- Carreira Sábado Sul (sábado) ----
add("SJ_SABADO_SUL", "SAT", 0, "Velas", [
    ("Manadas", "08:00"), ("Terreiras", "08:05"), ("Urzelina", "08:10"),
    ("Ribeira do Nabo", "08:15"), ("Queimada", "08:20"), ("Santo Amaro", "08:25"),
    ("Rosais (Igreja)", "08:40"), ("Rosais (Ponta)", "08:45"), ("Rosais (Igreja)", "08:50"),
    ("Velas", "09:00")])
add("SJ_SABADO_SUL", "SAT", 1, "Manadas", [
    ("Velas", "13:15"), ("Rosais (Igreja)", "13:25"), ("Rosais (Ponta)", "13:30"),
    ("Rosais (Igreja)", "13:35"), ("Santo Amaro", "13:50"), ("Queimada", "13:55"),
    ("Ribeira do Nabo", "14:00"), ("Urzelina", "14:05"), ("Terreiras", "14:10"),
    ("Manadas", "14:15")])

# ---- Carreira Sábado Norte (sábado) ----
add("SJ_SABADO_NORTE", "SAT", 0, "Velas", [
    ("Topo", "07:15"), ("Santo Antão", "07:30"), ("São Tomé", "07:40"),
    ("Ribeira de Vimes (Serra)", "07:50"), ("Silveira", "08:00"), ("Relvinha", "08:05"),
    ("Biscoitos", "08:15"), ("Calheta", "08:35"), ("Relvinha", "08:40"),
    ("Norte Pequeno", "08:50"), ("Ribeira d'Areia", "08:55"), ("Norte Grande", "09:00"),
    ("Santo António", "09:05"), ("Toledo", "09:10"), ("Beira", "09:15"), ("Velas", "09:20")])
add("SJ_SABADO_NORTE", "SAT", 1, "Topo", [
    ("Velas", "13:15"), ("Beira", "13:20"), ("Toledo", "13:25"), ("Santo António", "13:30"),
    ("Norte Grande", "13:35"), ("Ribeira d'Areia", "13:40"), ("Norte Pequeno", "13:45"),
    ("Relvinha", "13:50"), ("Calheta", "13:55"), ("Biscoitos", "14:05"),
    ("Relvinha", "14:15"), ("Silveira", "14:20"), ("Ribeira de Vimes (Serra)", "14:35"),
    ("São Tomé", "14:45"), ("Santo Antão", "14:55"), ("Topo", "15:10")])


def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    for fn in os.listdir(OUT):
        if fn.endswith(".txt"):
            os.remove(os.path.join(OUT, fn))

    # sanity: every stop used exists in STOPS
    used = {nm for t in TRIPS for nm, *_ in t["stops"]}
    assert used == set(STOPS), (used ^ set(STOPS))

    write_csv("agency.txt",
              ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang",
               "agency_phone", "agency_fare_url", "agency_email"],
              [["RUMO_NATUREZA", "Rumo à Natureza", "https://rumoanatureza.pt/", "Atlantic/Azores",
                "pt", "+351 295 414 260", "", "info@rumoanatureza.pt"]])

    write_csv("stops.txt",
              ["stop_id", "stop_name", "stop_desc", "stop_lat", "stop_lon", "zone_id",
               "location_type", "parent_station", "stop_timezone", "wheelchair_boarding"],
              [[STOP_IDS[nm], nm,
                f"Paragem {nm}; coordenadas aproximadas ({note}); sem coordenada oficial publicada.",
                f"{lat:.7f}", f"{lon:.7f}", "", "0", "", "Atlantic/Azores", "0"]
               for nm, (lat, lon, note) in sorted(STOPS.items(), key=lambda kv: STOP_IDS[kv[0]])])

    write_csv("routes.txt",
              ["route_id", "agency_id", "route_short_name", "route_long_name", "route_desc",
               "route_type", "route_url", "route_color", "route_text_color", "route_sort_order"],
              [[r["id"], "RUMO_NATUREZA", r["short"], r["long"], r["desc"], "3",
                "https://rumoanatureza.pt/carreiras-2/", "D71920", "FFFFFF", str(i)]
               for i, r in enumerate(ROUTES, 1)])

    trips_sorted = sorted(TRIPS, key=lambda t: (
        [r["id"] for r in ROUTES].index(t["route_id"]), t["direction"], t["service_id"],
        t["stops"][0][1], t["stops"][-1][2]))
    trip_rows, st_rows = [], []
    for i, t in enumerate(trips_sorted, 1):
        tid = f"{PREFIX}_{t['route_id']}_{i:03d}"
        trip_rows.append([t["route_id"], t["service_id"], tid, t["headsign"], str(t["direction"]), "", ""])
        for seq, (nm, arr, dep, tp) in enumerate(t["stops"], 1):
            st_rows.append([tid, arr, dep, STOP_IDS[nm], str(seq), "", "0", "0", str(tp)])

    write_csv("trips.txt",
              ["route_id", "service_id", "trip_id", "trip_headsign", "direction_id", "block_id", "shape_id"],
              trip_rows)
    write_csv("stop_times.txt",
              ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence",
               "stop_headsign", "pickup_type", "drop_off_type", "timepoint"], st_rows)
    write_csv("calendar.txt",
              ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday",
               "saturday", "sunday", "start_date", "end_date"],
              [["MF", "1", "1", "1", "1", "1", "0", "0",
                FEED_START.strftime("%Y%m%d"), FEED_END.strftime("%Y%m%d")],
               ["SAT", "0", "0", "0", "0", "0", "1", "0",
                FEED_START.strftime("%Y%m%d"), FEED_END.strftime("%Y%m%d")]])

    write_csv("feed_info.txt",
              ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date",
               "feed_end_date", "feed_version", "feed_contact_email", "feed_contact_url"],
              [["GTFS pessoal não oficial — Rumo à Natureza (São Jorge, Açores), compilado das imagens oficiais de horários",
                "https://rumoanatureza.pt/carreiras-2/", "pt",
                FEED_START.strftime("%Y%m%d"), FEED_END.strftime("%Y%m%d"),
                "sao-jorge-2026-12-30-personal-1", "info@rumoanatureza.pt",
                "https://rumoanatureza.pt/carreiras-2/"]])
    write_csv("attributions.txt",
              ["attribution_id", "agency_id", "route_id", "trip_id", "organization_name",
               "is_producer", "is_operator", "is_authority", "attribution_url",
               "attribution_email", "attribution_phone"],
              [["SJ-DATA", "RUMO_NATUREZA", "", "",
                "Rumo à Natureza (horários oficiais em rumoanatureza.pt/carreiras-2); feed GTFS pessoal não oficial; coordenadas aproximadas",
                "1", "1", "0", "https://rumoanatureza.pt/carreiras-2/",
                "info@rumoanatureza.pt", "+351 295 414 260"]])

    zip_path = os.path.join(ROOT, "sao-jorge.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(f for f in os.listdir(OUT) if f.endswith(".txt")):
            info = zipfile.ZipInfo(fn, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, open(os.path.join(OUT, fn), "rb").read())

    stats = {
        "rede": "Rumo à Natureza — São Jorge (Açores)",
        "rotas": len(ROUTES), "viagens": len(trip_rows), "paragens": len(STOPS),
        "stop_times": len(st_rows), "shapes": 0,
        "servicos": ["MF (seg–sex)", "SAT (sábado)"],
        "inicio": FEED_START.isoformat(), "fim": FEED_END.isoformat(),
        "fonte": "https://rumoanatureza.pt/carreiras-2/ (imagens de abril/2025, verificadas em 30/12/2026)",
        "nota": "ATLANTICOLINE (Julho–Agosto 2025) é sazonal/expirada e não foi modelada.",
    }
    json.dump(stats, open(os.path.join(ROOT, "relatorio.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps(stats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
