#!/usr/bin/env python3
"""Personal (unofficial) GTFS for the Pinhel municipal service "Siga o Falcão".

Timetables and stop order are transcribed from the five official weekly sheets
(2.ª a 6.ª feira) of the PDF "Horários Postaletes 2019 NOVO.cdr"
https://www.cm-pinhel.pt/wp-content/uploads/2019/09/Circuitos-Semanais.pdf
linked from https://www.cm-pinhel.pt/viver-pinhel/siga-falcao/.

The PDF has five weekday circuits, each with an outward and a return trip. Stops
marked with the "A PEDIDO" eye in the PDF are served only on request and are
NOT modelled as regular stops; they are listed in the feed README. The
Pinhel–Vila Franca das Naves train connection is also on-request only and is not
included.

Stop coordinates are OSM/Nominatim geocoding of the locality; where a locality
has several stops or no OSM node, an approximate locality coordinate is used
and documented in the README. No times are invented.
"""
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G

OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)

# stop_key -> (name, lat, lon, note)
STOPS = {
    "pinhel_centro": ("Pinhel - Centro", 40.774761, -7.065024, ""),
    # 2.ª feira
    "juizo": ("Juízo", 40.870002, -7.161152, ""),
    "madalena": ("Madalena", 40.852616, -7.140529, ""),
    "azeve": ("Azêvo", 40.850955, -7.131317, "PDF: Azevo/AZÊVO; localidade Azêvo"),
    "gabriel": ("Gabriel", 40.847659, -7.135380, ""),
    "vieiro": ("Vieiro", 40.827768, -7.173142, "coordenada OSM de pico próximo; nó da localidade não individualizado"),
    "ervedosa": ("Ervedosa", 40.846809, -7.179469, "centroide aproximado da freguesia"),
    "bogalhal": ("Bogalhal", 40.817983, -7.119907, ""),
    # 3.ª feira
    "s_eufemia_cafe": ("S. Eufémia - Café", 40.798385, -7.181175, "coordenada da localidade"),
    "s_eufemia_igreja": ("S. Eufémia - Lg. Igreja", 40.798385, -7.181175, "coordenada da localidade"),
    "s_eufemia_ponte": ("S. Eufémia - Ponte", 40.798385, -7.181175, "coordenada da localidade"),
    "sorval": ("Sorval", 40.790347, -7.191517, ""),
    "povoa_el_rei": ("Póvoa d'El Rei", 40.776309, -7.201194, ""),
    "povoa_el_rei_junta": ("Póvoa d'El Rei - Lg. Junta", 40.776309, -7.201194, "coordenada da localidade"),
    "vendinha": ("Vendinha", 40.764617, -7.190916, ""),
    "reigadinha_igreja": ("Reigadinha - Lg. Igreja", 40.763268, -7.173921, "coordenada da localidade"),
    "reigadinha_escola": ("Reigadinha - Esc. Primária", 40.763268, -7.173921, "coordenada da localidade"),
    "pala_saida": ("Pala - Saída Reigadinha", 40.764683, -7.149824, "coordenada da localidade"),
    "pala_escola": ("Pala - Esc. Primária", 40.764683, -7.149824, "coordenada da localidade"),
    "pala_fontenario": ("Pala - Lg. Fontenário", 40.764683, -7.149824, "coordenada da localidade"),
    "pala_cemiterio": ("Pala - Cemitério", 40.764683, -7.149824, "coordenada da localidade"),
    "valbom_bombas": ("Valbom - Bombas", 40.781817, -7.128034, "coordenada da localidade"),
    "valbom_infancia": ("Valbom - J. Infância", 40.781817, -7.128034, "coordenada da localidade"),
    "valbom_igreja": ("Valbom - Lg. Igreja", 40.781817, -7.128034, "coordenada da localidade"),
    "mangide": ("Mangide", 40.743958, -6.992777, ""),
    "pereiro": ("Pereiro", 40.734251, -7.013741, ""),
    "gamelas": ("Gamelas", 40.740958, -7.013173, ""),
    "vale_madeira": ("Vale de Madeira", 40.773937, -7.023247, ""),
    "quinta_bernardos": ("Quinta dos Bernardos", 40.763925, -7.041824, "coordenada OSM do cemitério de Quintã dos Bernardos"),
    # 4.ª feira
    "prados": ("Prados", 40.718904, -7.190982, "coordenada OSM do cemitério de Prados"),
    "moinhos_aveia": ("Moinhos de Aveia", 40.710300, -7.204600, "APROXIMADA — sem resultado OSM/Nominatim; ponto intermédio Prados–Alverca da Beira"),
    "alverca_largo": ("Alverca da Beira - Largo", 40.701710, -7.218346, "coordenada da localidade"),
    "alverca_beira": ("Alverca da Beira", 40.701710, -7.218346, ""),
    "bouca_cova": ("Bouça-Cova", 40.699480, -7.241513, ""),
    "cerejo": ("Cerejo", 40.730433, -7.223244, ""),
    "ervas_tenras": ("Ervas Tenras", 40.740632, -7.186555, ""),
    "alto_ervas_tenras": ("Alto das Ervas Tenras", 40.740632, -7.186555, "coordenada da localidade"),
    "souropires_cruzamento": ("Souropires - Cruzamento", 40.746305, -7.122549, "coordenada OSM do cemitério de Souropires"),
    # 5.ª feira
    "penhaforte": ("Penhaforte", 40.646329, -7.112883, ""),
    "pomares": ("Pomares", 40.643398, -7.139222, ""),
    "gouveias": ("Gouveias", 40.656974, -7.163428, ""),
    "freixedas": ("Freixedas", 40.693802, -7.162786, "centroide aproximado da freguesia"),
    "freixedas_moinho": ("Freixedas - B. Moinho do Vento", 40.693802, -7.162786, "coordenada da localidade"),
    "barregao": ("Barregão", 40.696291, -7.109482, ""),
    "lameiras_saida": ("Lameiras - Saída", 40.711069, -7.104367, "centroide aproximado da freguesia"),
    "lameiras_junta": ("Lameiras - Lg. Junta", 40.711069, -7.104367, "coordenada da localidade"),
    "lameiras_senhora": ("Lameiras - Ln. Senhora", 40.711069, -7.104367, "coordenada da localidade"),
    "lameiras_entrada": ("Lameiras - Entrada", 40.711069, -7.104367, "coordenada da localidade"),
    "malta": ("Malta", 40.741172, -7.096569, ""),
    # 6.ª feira
    "pinzio": ("Pínzio", 40.602522, -7.065286, "centroide aproximado da freguesia"),
    "miragaia": ("Miragaia", 40.611933, -7.090846, ""),
    "trocheiros": ("Trocheiros", 40.617822, -7.095139, ""),
    "abadia": ("Abadia", 40.621200, -7.091900, "APROXIMADA — sem resultado OSM/Nominatim; ponto intermédio Trocheiros–Cheiras"),
    "cheiras": ("Cheiras", 40.624670, -7.088583, ""),
    "safurdao": ("Safurdão", 40.637006, -7.068598, ""),
    "atalaia_igreja": ("Atalaia - Lg. Igreja", 40.662354, -7.030949, ""),
    "lamegal": ("Lamegal - Centro", 40.664852, -7.079690, "centroide aproximado da freguesia"),
    "carvalhal": ("Carvalhal", 40.692821, -7.018405, "localidade Carvalhal da Atalaia"),
    "manigoto_igreja": ("Manigoto - Lg. Igreja", 40.709102, -7.075365, "centroide aproximado da freguesia"),
    "manigoto_entrada": ("Manigoto - Entrada", 40.709102, -7.075365, "coordenada da localidade"),
    "vascoveiro_pavilhao": ("Vascoveiro - Pavilhão", 40.733507, -7.070401, "coordenada da localidade"),
    "vascoveiro_entrada": ("Vascoveiro - Entrada", 40.733507, -7.070401, "coordenada da localidade"),
}

# Each trip is a column of the official sheet. The eye/A PEDIDO stops are omitted.
TRIPS = {
    "MON": {
        "short": "2ª",
        "long": "Siga o Falcão — 2ª feira (Juízo–Pinhel)",
        "out": [("juizo", "8:00"), ("madalena", "8:05"), ("azeve", "8:09"), ("gabriel", "8:10"),
                ("vieiro", "8:15"), ("ervedosa", "8:20"), ("bogalhal", "8:30"), ("pinhel_centro", "8:45")],
        "ret": [("pinhel_centro", "12:30"), ("bogalhal", "12:45"), ("ervedosa", "12:50"),
                ("vieiro", "12:55"), ("gabriel", "13:00"), ("azeve", "13:01"), ("madalena", "13:05"),
                ("juizo", "13:10")],
    },
    "TUE": {
        "short": "3ª",
        "long": "Siga o Falcão — 3ª feira (Santa Eufémia–Pinhel)",
        "out": [("s_eufemia_cafe", "8:00"), ("s_eufemia_igreja", "8:01"), ("s_eufemia_ponte", "8:02"),
                ("sorval", "8:05"), ("povoa_el_rei", "8:10"), ("povoa_el_rei_junta", "8:11"),
                ("vendinha", "8:13"), ("reigadinha_igreja", "8:17"), ("reigadinha_escola", "8:25"),
                ("pala_saida", "8:26"), ("pala_escola", "8:27"), ("pala_fontenario", "8:28"),
                ("pala_cemiterio", "8:29"), ("valbom_bombas", "8:35"), ("valbom_infancia", "8:36"),
                ("valbom_igreja", "8:37"), ("pinhel_centro", "8:45"), ("mangide", "8:55"),
                ("pereiro", "9:00"), ("gamelas", "9:05"), ("vale_madeira", "9:15"),
                ("quinta_bernardos", "9:18"), ("pinhel_centro", "9:35")],
        "ret": [("pinhel_centro", "12:30"), ("quinta_bernardos", "12:42"), ("vale_madeira", "12:45"),
                ("mangide", "12:48"), ("gamelas", "12:50"), ("pereiro", "12:53"),
                ("pinhel_centro", "13:00"), ("valbom_igreja", "13:11"), ("valbom_infancia", "13:12"),
                ("valbom_bombas", "13:13"), ("pala_cemiterio", "13:15"), ("pala_fontenario", "13:17"),
                ("pala_escola", "13:18"), ("pala_saida", "13:19"), ("reigadinha_escola", "13:21"),
                ("reigadinha_igreja", "13:23"), ("vendinha", "13:25"), ("povoa_el_rei_junta", "13:27"),
                ("povoa_el_rei", "13:30"), ("sorval", "13:32"), ("s_eufemia_ponte", "13:34"),
                ("s_eufemia_igreja", "13:37"), ("s_eufemia_cafe", "13:40")],
    },
    "WED": {
        "short": "4ª",
        "long": "Siga o Falcão — 4ª feira (Prados–Pinhel)",
        "out": [("prados", "8:00"), ("moinhos_aveia", "8:10"), ("alverca_largo", "8:15"),
                ("alverca_beira", "8:18"), ("bouca_cova", "8:22"), ("cerejo", "8:30"),
                ("ervas_tenras", "8:35"), ("alto_ervas_tenras", "8:37"),
                ("souropires_cruzamento", "8:45"), ("pinhel_centro", "9:00")],
        "ret": [("pinhel_centro", "12:30"), ("souropires_cruzamento", "12:39"),
                ("alto_ervas_tenras", "12:43"), ("ervas_tenras", "12:45"), ("prados", "12:50"),
                ("moinhos_aveia", "13:00"), ("alverca_largo", "13:03"), ("alverca_beira", "13:05"),
                ("bouca_cova", "13:10"), ("cerejo", "13:15")],
    },
    "THU": {
        "short": "5ª",
        "long": "Siga o Falcão — 5ª feira (Penhaforte–Pinhel)",
        "out": [("penhaforte", "8:00"), ("pomares", "8:05"), ("gouveias", "8:09"),
                ("freixedas", "8:16"), ("freixedas_moinho", "8:20"), ("barregao", "8:32"),
                ("lameiras_saida", "8:35"), ("lameiras_junta", "8:38"), ("lameiras_senhora", "8:39"),
                ("lameiras_entrada", "8:40"), ("malta", "8:45"), ("pinhel_centro", "8:50")],
        "ret": [("pinhel_centro", "12:30"), ("malta", "12:35"), ("lameiras_entrada", "12:40"),
                ("lameiras_senhora", "12:41"), ("lameiras_junta", "12:42"), ("lameiras_saida", "12:45"),
                ("barregao", "12:48"), ("freixedas_moinho", "12:58"), ("freixedas", "13:00"),
                ("gouveias", "13:05"), ("pomares", "13:09"), ("penhaforte", "13:14")],
    },
    "FRI": {
        "short": "6ª",
        "long": "Siga o Falcão — 6ª feira (Pínzio–Pinhel)",
        "out": [("pinzio", "8:00"), ("miragaia", "8:03"), ("trocheiros", "8:06"), ("abadia", "8:08"),
                ("cheiras", "8:10"), ("safurdao", "8:13"), ("atalaia_igreja", "8:20"),
                ("lamegal", "8:27"), ("carvalhal", "8:38"), ("manigoto_igreja", "8:42"),
                ("manigoto_entrada", "8:46"), ("vascoveiro_pavilhao", "8:48"),
                ("vascoveiro_entrada", "8:55"), ("pinhel_centro", "9:00")],
        "ret": [("pinhel_centro", "12:30"), ("vascoveiro_entrada", "12:35"),
                ("vascoveiro_pavilhao", "12:36"), ("manigoto_entrada", "12:38"),
                ("manigoto_igreja", "12:39"), ("carvalhal", "12:42"), ("lamegal", "12:46"),
                ("atalaia_igreja", "12:51"), ("safurdao", "13:00"), ("cheiras", "13:01"),
                ("abadia", "13:02"), ("trocheiros", "13:04"), ("miragaia", "13:06"),
                ("pinzio", "13:10")],
    },
}

DAY_INDEX = {"MON": 0, "TUE": 1, "WED": 2, "THU": 3, "FRI": 4}


def slug(name):
    s = unicodedata.normalize("NFD", name).encode("ascii", "ignore").decode()
    return "P_" + re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def build():
    feed = G.Feed("PIN")
    feed.agency("CMP", "Câmara Municipal de Pinhel — Siga o Falcão (recolha pessoal não oficial)",
                "https://www.cm-pinhel.pt/viver-pinhel/siga-falcao/")

    ids = {}
    for key, (name, lat, lon, note) in STOPS.items():
        sid = slug(name)
        feed.stop(sid, name, lat, lon, desc=note)
        ids[key] = sid

    for code, spec in TRIPS.items():
        wd = DAY_INDEX[code]
        dates = {d for d in G.all_days() if d.weekday() == wd and d not in G.HOLIDAYS}
        feed.service(code, dates)
        rid = f"PIN_{code}"
        feed.route(rid, spec["short"], spec["long"])
        for direction, key in ((0, "out"), (1, "ret")):
            feed.trip(rid, direction, code, [(ids[k], t) for k, t in spec[key]])

    out_zip = os.path.join(OUT, "pinhel-siga-o-falcao.zip")
    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Município de Pinhel, Siga o Falcão (PDF oficial)",
        "feed_publisher_url": "https://www.cm-pinhel.pt/viver-pinhel/siga-falcao/",
        "feed_lang": "pt",
        "feed_start_date": "20261230",
        "feed_end_date": "20271231",
        "feed_version": "2026-12-30-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://www.cm-pinhel.pt/viver-pinhel/siga-falcao/",
    }
    attr = [{"attribution_id": "PIN", "agency_id": "CMP",
             "organization_name": "Município de Pinhel — Siga o Falcão (recolha pessoal não oficial do PDF público)",
             "attribution_url": "https://www.cm-pinhel.pt/viver-pinhel/siga-falcao/",
             "is_producer": 1, "is_operator": 0, "is_authority": 1}]
    stats = feed.write(out_zip, feed_info, attr)
    print("WROTE", out_zip, stats)


if __name__ == "__main__":
    build()
