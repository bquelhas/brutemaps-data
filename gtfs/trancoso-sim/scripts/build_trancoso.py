#!/usr/bin/env python3
"""Personal (unofficial) GTFS for the Trancoso municipal service "Trancoso-SIM".

Timetables, stop order and calendars are transcribed from the 15-page scanned
PDF "Horários Trancoso-SIM 2026"
https://www.cm-trancoso.pt/wp-content/uploads/2026/06/horarios-transp-Trancoso-Sim-2026.pdf
(SHA-256 9b61c4455a62f5ca41c37ef38b8369c93b6569dd7aa11ea03cb5bd49b337a973),
linked from https://www.cm-trancoso.pt/municipio/transportes-trancoso-sim.

Seven regular circuits are included (ida + volta each):
  Sebadelhe (Mon), Guilheiro (Tue), Aldeia Nova (Tue), Póvoa do Concelho (Wed),
  Ribeira do Freixo (Thu), Vilares (Fri) and A do Cavalo (Fri, Mercado em Trancoso).
Stops marked "(a pedido)" in the PDF are not modelled as regular stops and are
listed in the README instead. The Vila Franca das Naves–Trancoso circuit is
entirely on request (marked "(a pedido)" at its origin) and is also excluded.

Stop coordinates are OSM/Overpass, Nominatim, codigo-postal.pt/CTT locality
coordinates and Transdev BSE stop coordinates; street-level urban stops not
available in OSM use approximate positions (marked "APROX" in STOPS). No times
are invented.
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

# key -> (name, lat, lon, note)
STOPS = {
    # ---------------- Trancoso urban stops
    "trancoso_camara": ("Trancoso - Câmara Municipal", 40.777944, -7.350485, "OSM Câmara Municipal de Trancoso"),
    "trancoso_praca_ddinis": ("Trancoso - Praça D. Dinis / Farmácia Paixão", 40.778291, -7.348715, "OSM Farmácia Paixão / Praça D. Dinis"),
    "trancoso_cem_cruzeiro": ("Trancoso - Cemitério - Cruzeiro", 40.778293, -7.345230, "OSM Cemitério de Trancoso (entrada/cruzeiro)"),
    "trancoso_cem_lar": ("Trancoso - Cemitério - Lar 3ª Idade", 40.778550, -7.345750, "APROX — junto ao Cemitério de Trancoso; posição exacta do Lar não em OSM"),
    "trancoso_escola_prof": ("Trancoso - Escola Profissional", 40.780680, -7.349130, "OSM Escola Profissional de Trancoso"),
    "trancoso_ji_atl": ("Trancoso - Jardim de Infância - ATL", 40.782506, -7.350189, "OSM Jardim de Infância de Trancoso"),
    "trancoso_rua_antonio_fonseca": ("Trancoso - Rua António Fonseca", 40.785634, -7.350818, "codigo-postal.pt: Rua Doutor António da Fonseca"),
    "trancoso_rua_teja": ("Trancoso - Rua da Teja", 40.785423, -7.352135, "codigo-postal.pt: Rua da Teja"),
    "trancoso_serracao": ("Trancoso - Serração", 40.781500, -7.352500, "APROX — sem resultado OSM/Nominatim; entre Rua da Teja e R. Dr. Castro Lopes"),
    "trancoso_castro_lopes": ("Trancoso - R Dr Castro Lopes", 40.777210, -7.351790, "OSM Rua Doutor Castro Lopes (posição aproximada da paragem)"),
    "trancoso_castro_lopes_2": ("Trancoso - R Dr Castro Lopes 2", 40.777000, -7.351600, "APROX — mesma rua, paragem do sentido inverso (offset ~25 m)"),
    "trancoso_centro_saude": ("Trancoso - Centro de Saúde 1", 40.775640, -7.353910, "OSM/ULS: Centro de Saúde de Trancoso, Av. Calouste Gulbenkian"),
    "trancoso_mini_preco": ("Trancoso - Mini Preço", 40.774000, -7.354000, "APROX — superfície comercial na Av. Calouste Gulbenkian / zona sul do centro; sem nó OSM"),
    "trancoso_mini_preco_1": ("Trancoso - Mini Preço 1", 40.774200, -7.353800, "APROX — paragem do sentido inverso (offset ~25 m)"),
    "trancoso_aleu": ("Trancoso - Rua Professor Aleu Saldanha", 40.769778, -7.353532, "codigo-postal.pt: Rua Professor Aleu Saldanha"),
    "trancoso_habitacao": ("Trancoso - Habitação Social", 40.770211, -7.351558, "codigo-postal.pt: Bairro Senhor dos Aflitos (habitação social municipal)"),
    "trancoso_zona_verde": ("Trancoso - Zona Verde", 40.767000, -7.352000, "APROX — sem resultado OSM/Nominatim; entre Bairro Senhor dos Aflitos e Praceta São Jorge"),
    "trancoso_sao_marcos": ("Trancoso São Marcos - Praça São Jorge", 40.762506, -7.351485, "codigo-postal.pt: Praceta São Jorge"),
    "trancoso_intermarche": ("Trancoso - Intermarché", 40.764176, -7.352109, "OSM/Nominatim Intermarché Trancoso (EN 226)"),
    "trancoso_largo_santa_maria": ("Trancoso - Largo Santa Maria", 40.779495, -7.349018, "codigo-postal.pt: Largo Santa Maria Guimarães"),
    "trancoso": ("Trancoso", 40.779848, -7.351852, "OSM Centro Coordenador de Transportes (paragem geral «Trancoso»)"),
    "trancoso_esc": ("Trancoso Esc.", 40.780900, -7.348800, "APROX/assumido próximo da Escola Profissional de Trancoso (PDF usa nome distinto «Trancoso Esc.»)"),
    # ---------------- Sebadelhe (2.ª feira)
    "sebadelhe": ("Sebadelhe da Serra", 40.871109, -7.398454, "codigo-postal.pt Sebadelhe da Serra"),
    "corcas": ("Corças", 40.850803, -7.408206, "OSM Corças"),
    "reboleiro": ("Reboleiro", 40.831282, -7.421090, "OSM Reboleiro"),
    "palhais": ("Palhais", 40.815944, -7.431588, "OSM Palhais"),
    "benvende": ("Benvende", 40.808268, -7.442661, "OSM Benvende"),
    "vila_novinha": ("Vila Novinha", 40.803791, -7.424832, "codigo-postal.pt Vila Novinha"),
    "rio_de_mel": ("Rio de Mel", 40.810209, -7.394028, "OSM Rio de Mel"),
    "sintrao": ("Sintrão", 40.791483, -7.377625, "OSM Sintrão"),
    "rio_moinhos": ("Rio de Moinhos", 40.783473, -7.394341, "OSM Rio de Moinhos"),
    "venda_cepo": ("Venda Cepo", 40.770027, -7.399394, "OSM Venda do Cepo"),
    "miguel_choco": ("Miguel Choco", 40.761794, -7.389013, "OSM Miguel Choco"),
    # ---------------- Guilheiro (3.ª feira)
    "guilheiro": ("Guilheiro", 40.898686, -7.414725, "OSM Guilheiro"),
    "torre_terrenho": ("Torre Terrenho", 40.882864, -7.356621, "OSM Torre do Terrenho"),
    "mendo_gordo": ("Mendo Gordo", 40.882568, -7.357299, "codigo-postal.pt Mendo Gordo"),
    "terrenho": ("Terrenho", 40.866720, -7.354837, "OSM Terrenho"),
    "castanheira": ("Castanheira", 40.844378, -7.364941, "OSM Castanheira"),
    "castaide": ("Castaíde", 40.809653, -7.361783, "OSM Castaíde"),
    # ---------------- Aldeia Nova (3.ª feira)
    "aldeia_nova": ("Aldeia Nova", 40.709151, -7.431484, "OSM Aldeia Nova"),
    "aldeia_velha": ("Aldeia Velha", 40.724230, -7.413206, "OSM Aldeia Velha"),
    "quinta_seixas": ("Quinta das Seixas", 40.742884, -7.390318, "OSM Quinta das Seixas"),
    "fiaes": ("Fiães", 40.732051, -7.372855, "OSM Fiães"),
    # ---------------- Póvoa do Concelho (4.ª feira)
    "povoa_concelho": ("Póvoa do Concelho", 40.761354, -7.267122, "OSM Póvoa do Concelho"),
    "vf_naves_est": ("Vila F. Naves (Est.)", 40.724808, -7.258287, "OSM Estação Ferroviária de Vila Franca das Naves"),
    "granja": ("Granja", 40.748532, -7.205367, "OSM Granja"),
    "moimentinha": ("Moimentinha", 40.744838, -7.226007, "OSM Moimentinha"),
    "vf_naves_mercado": ("Vila Franca das Naves - Mercado", 40.726900, -7.257200, "OSM/Nominatim Largo do Mercado / codigo-postal.pt"),
    "vf_naves_saude": ("Vila Franca das Naves - Centro de Saúde", 40.726000, -7.262000, "APROX — sem resultado OSM/Nominatim; centro de Vila Franca das Naves"),
    "vf_naves": ("Vila Franca das Naves", 40.727451, -7.265328, "OSM Vila Franca das Naves"),
    "feital_cruz": ("Feital (Cruz.)", 40.748510, -7.277740, "Transdev BSE/OSM: Feital (cruzamento)"),
    "garcia_joanes": ("Garcia Joanes", 40.755100, -7.296700, "APROX — sem resultado OSM/Nominatim; ponto intermédio Tamanhos–Feital"),
    "tamanhos": ("Tamanhos", 40.761592, -7.315629, "OSM Tamanhos"),
    # ---------------- Ribeira do Freixo (5.ª feira)
    "ribeira_freixo": ("Ribeira do Freixo", 40.791718, -7.290156, "OSM Ribeira do Freixo"),
    "vale_seixo": ("Vale do Seixo", 40.789842, -7.275632, "OSM Vale do Seixo"),
    "vila_garcia": ("Vila Garcia", 40.793269, -7.255997, "OSM Vila Garcia"),
    "carigas": ("Carigas", 40.800001, -7.272976, "codigo-postal.pt Carigas"),
    "cogula": ("Cogula", 40.814006, -7.259744, "OSM Cogula"),
    "cotimos": ("Cótimos", 40.827571, -7.239679, "OSM Cótimos"),
    "a_dos_ferreiros": ("A dos Ferreiros", 40.821185, -7.273883, "codigo-postal.pt A-dos-Ferreiros"),
    "valdujo": ("Valdujo", 40.835132, -7.283975, "OSM Valdujo"),
    "moitas": ("Moitas", 40.819310, -7.294787, "Transdev BSE TD_0325 (paragem Moitas)"),
    "zabro": ("Zabro", 40.811842, -7.314422, "codigo-postal.pt Zabro"),
    "vale_covo": ("Vale Covo", 40.802462, -7.313456, "OSM Valcovo"),
    "pisao": ("Pisão", 40.800441, -7.312227, "OSM Pisão"),
    "casas": ("Casas", 40.802000, -7.316000, "APROX — sem nó OSM local adequado; entre Pisão e Moinhos Cebolas (OSM «Casas» fica mais a norte)"),
    "moinhos_cebolas": ("Moinhos Cebolas", 40.804248, -7.320308, "OSM Moinho das Cebolas"),
    "souto_maior": ("Souto Maior", 40.792357, -7.321069, "OSM Souto Maior"),
    "aldeia_santo_inacio": ("Aldeia de Santo Inácio", 40.794523, -7.329828, "codigo-postal.pt Aldeia de Santo Inácio"),
    # ---------------- Vilares (6.ª feira)
    "vilares": ("Vilares", 40.718359, -7.293463, "OSM Vilares"),
    "carnicaes": ("Carnicães", 40.732939, -7.318783, "OSM Carnicães"),
    "freches": ("Freches", 40.729030, -7.346131, "OSM Freches"),
    "torres": ("Torres", 40.747733, -7.318718, "OSM Torres"),
    "frechao": ("Frechão", 40.749115, -7.342817, "OSM Frechão"),
    "courelas": ("Courelas", 40.762791, -7.345726, "OSM Courelas"),
    # ---------------- A do Cavalo (6.ª feira, Mercado)
    "a_do_cavalo": ("A do Cavalo", 40.868878, -7.312627, "codigo-postal.pt A-do-Cavalo / OSM A-do-Cavalo"),
    "moreirinhas": ("Moreirinhas", 40.855294, -7.306551, "OSM Moreirinhas"),
    "esporoes": ("Esporões", 40.842525, -7.308481, "OSM Esporões"),
    "moreira_rei": ("Moreira de Rei", 40.830456, -7.321562, "OSM Moreira de Rei"),
    "golfar": ("Golfar", 40.814688, -7.333659, "OSM Golfar"),
}

# Common urban loop appended to the Ida trips of Sebadelhe, Guilheiro, Aldeia Nova,
# Ribeira do Freixo and Vilares (PDF pages 2, 4, 6, 10, 12; all identical).
URBAN_LOOP = [
    ("trancoso_praca_ddinis", "09:46"),
    ("trancoso_cem_cruzeiro", "09:47"),
    ("trancoso_cem_lar", "09:48"),
    ("trancoso_praca_ddinis", "09:49"),
    ("trancoso_escola_prof", "09:51"),
    ("trancoso_ji_atl", "09:52"),
    ("trancoso_rua_antonio_fonseca", "09:53"),
    ("trancoso_rua_teja", "09:54"),
    ("trancoso_serracao", "09:55"),
    ("trancoso_castro_lopes", "09:56"),
    ("trancoso_centro_saude", "09:57"),
    ("trancoso_mini_preco", "10:00"),
    ("trancoso_aleu", "10:03"),
    ("trancoso_habitacao", "10:04"),
    ("trancoso_zona_verde", "10:05"),
    ("trancoso_sao_marcos", "10:06"),
    ("trancoso_intermarche", "10:37"),
    ("trancoso_zona_verde", "10:38"),
    ("trancoso_habitacao", "10:39"),
    ("trancoso_aleu", "10:40"),
    ("trancoso_mini_preco_1", "10:43"),
    ("trancoso_centro_saude", "10:45"),
    ("trancoso_castro_lopes_2", "10:46"),
    ("trancoso_escola_prof", "10:47"),
    ("trancoso_largo_santa_maria", "10:48"),
    ("trancoso_praca_ddinis", "10:49"),
    ("trancoso_camara", "10:50"),
]

# Shorter urban loop of the Póvoa do Concelho Ida trip (PDF page 8).
URBAN_LOOP_POVOA = [
    ("trancoso_praca_ddinis", "09:41"),
    ("trancoso_cem_cruzeiro", "09:42"),
    ("trancoso_cem_lar", "09:43"),
    ("trancoso_praca_ddinis", "09:44"),
    ("trancoso_escola_prof", "09:46"),
    ("trancoso_ji_atl", "09:47"),
    ("trancoso_rua_antonio_fonseca", "09:48"),
    ("trancoso_rua_teja", "09:49"),
    ("trancoso_serracao", "09:50"),
    ("trancoso_castro_lopes", "09:51"),
    ("trancoso_centro_saude", "09:52"),
    ("trancoso_mini_preco", "09:55"),
    ("trancoso_aleu", "09:58"),
    ("trancoso_habitacao", "09:59"),
    ("trancoso_zona_verde", "10:00"),
    ("trancoso_sao_marcos", "10:01"),
    ("trancoso_intermarche", "10:02"),
    ("trancoso_zona_verde", "10:03"),
    ("trancoso_habitacao", "10:04"),
    ("trancoso_aleu", "10:05"),
    ("trancoso_mini_preco_1", "10:08"),
    ("trancoso_centro_saude", "10:10"),
    ("trancoso_castro_lopes_2", "10:11"),
    ("trancoso_escola_prof", "10:12"),
    ("trancoso_largo_santa_maria", "10:13"),
    ("trancoso_praca_ddinis", "10:14"),
    ("trancoso_camara", "10:15"),
]

# The seven regular circuits. Only regular stops are listed; "(a pedido)" stops
# from the PDF are documented in README.md and excluded (and their times noted).
CIRCUITS = {
    "SEB": {
        "short": "Sebadelhe",
        "long": "Trancoso-SIM — Circuito de Sebadelhe (2.ª feira, exceto feriados)",
        "day": "MON", "holidays": False,
        "ida": [
            ("sebadelhe", "09:05"), ("corcas", "09:08"), ("reboleiro", "09:11"),
            ("palhais", "09:15"), ("benvende", "09:17"), ("vila_novinha", "09:18"),
            ("rio_de_mel", "09:22"), ("sintrao", "09:29"), ("rio_moinhos", "09:32"),
            ("venda_cepo", "09:37"), ("miguel_choco", "09:39"),
            ("trancoso_camara", "09:45"),
        ] + URBAN_LOOP,
        "volta": [
            ("trancoso_camara", "12:20"), ("miguel_choco", "12:26"),
            ("venda_cepo", "12:28"), ("rio_moinhos", "12:33"), ("sintrao", "12:36"),
            ("rio_de_mel", "12:43"), ("vila_novinha", "12:47"),
            ("palhais", "12:50"), ("reboleiro", "12:54"), ("corcas", "12:57"),
            ("sebadelhe", "13:00"),
        ],
    },
    "GUI": {
        "short": "Guilheiro",
        "long": "Trancoso-SIM — Circuito de Guilheiro (3.ª feira, exceto feriados)",
        "day": "TUE", "holidays": False,
        "ida": [
            ("guilheiro", "09:12"), ("torre_terrenho", "09:19"),
            ("mendo_gordo", "09:22"), ("terrenho", "09:26"),
            ("castanheira", "09:29"), ("castaide", "09:38"),
            ("trancoso_camara", "09:45"),
        ] + URBAN_LOOP,
        "volta": [
            ("trancoso_camara", "12:20"), ("castaide", "12:27"),
            ("castanheira", "12:30"), ("terrenho", "12:39"),
            ("mendo_gordo", "12:43"), ("torre_terrenho", "12:46"),
            ("guilheiro", "12:53"),
        ],
    },
    "ALN": {
        "short": "Aldeia Nova",
        "long": "Trancoso-SIM — Circuito de Aldeia Nova (3.ª feira, exceto feriados)",
        "day": "TUE", "holidays": False,
        "ida": [
            ("aldeia_nova", "09:19"), ("aldeia_velha", "09:25"),
            ("quinta_seixas", "09:30"), ("fiaes", "09:35"),
            ("trancoso_camara", "09:45"),
        ] + URBAN_LOOP,
        "volta": [
            ("trancoso_camara", "12:20"), ("fiaes", "12:30"),
            ("quinta_seixas", "12:35"), ("aldeia_velha", "12:40"),
            ("aldeia_nova", "12:46"),
        ],
    },
    "POV": {
        "short": "Póvoa",
        "long": "Trancoso-SIM — Circuito da Póvoa do Concelho / Vila Franca das Naves (4.ª feira, exceto feriados)",
        "day": "WED", "holidays": False,
        "ida": [
            ("povoa_concelho", "08:58"), ("vf_naves_est", "09:04"),
            ("granja", "09:12"), ("moimentinha", "09:15"),
            ("vf_naves_mercado", "09:18"), ("vf_naves_est", "09:19"),
            ("vf_naves_saude", "09:20"), ("vf_naves", "09:21"),
            ("feital_cruz", "09:24"), ("garcia_joanes", "09:26"),
            ("tamanhos", "09:31"), ("trancoso_camara", "09:40"),
        ] + URBAN_LOOP_POVOA,
        "volta": [
            ("trancoso_camara", "12:20"), ("tamanhos", "12:29"),
            ("garcia_joanes", "12:34"), ("feital_cruz", "12:39"),
            ("vf_naves", "12:41"), ("vf_naves_saude", "12:42"),
            ("vf_naves_est", "12:43"), ("vf_naves_mercado", "12:44"),
            ("moimentinha", "12:50"), ("granja", "12:53"),
            ("vf_naves_est", "13:00"), ("povoa_concelho", "13:07"),
        ],
    },
    "RIB": {
        "short": "Ribeira",
        "long": "Trancoso-SIM — Circuito de Ribeira do Freixo (5.ª feira, exceto feriados)",
        "day": "THU", "holidays": False,
        "ida": [
            ("ribeira_freixo", "08:56"), ("vale_seixo", "08:59"),
            ("vila_garcia", "09:04"), ("carigas", "09:10"),
            ("cogula", "09:13"), ("cotimos", "09:13"),
            ("a_dos_ferreiros", "09:17"), ("valdujo", "09:24"),
            ("moitas", "09:30"), ("zabro", "09:34"),
            ("vale_covo", "09:34"), ("pisao", "09:34"),
            ("casas", "09:35"), ("moinhos_cebolas", "09:37"),
            ("souto_maior", "09:39"), ("aldeia_santo_inacio", "09:41"),
            ("trancoso_camara", "09:45"),
        ] + URBAN_LOOP,
        "volta": [
            ("trancoso_camara", "12:20"), ("aldeia_santo_inacio", "12:24"),
            ("souto_maior", "12:26"), ("moinhos_cebolas", "12:28"),
            ("casas", "12:30"), ("pisao", "12:30"),
            ("vale_covo", "12:30"), ("zabro", "12:31"),
            ("moitas", "12:35"), ("valdujo", "12:41"),
            ("a_dos_ferreiros", "12:48"), ("cotimos", "12:48"),
            ("cogula", "12:52"), ("carigas", "12:55"),
            ("vila_garcia", "13:01"), ("vale_seixo", "13:06"),
            ("ribeira_freixo", "13:09"),
        ],
    },
    "VIL": {
        "short": "Vilares",
        "long": "Trancoso-SIM — Circuito de Vilares (6.ª feira, exceto feriados)",
        "day": "FRI", "holidays": False,
        "ida": [
            ("vilares", "09:03"), ("carnicaes", "09:09"),
            ("freches", "09:20"), ("torres", "09:29"),
            ("frechao", "09:34"), ("courelas", "09:40"),
            ("trancoso_camara", "09:45"),
        ] + URBAN_LOOP,
        "volta": [
            ("trancoso_camara", "12:20"), ("courelas", "12:25"),
            ("frechao", "12:30"), ("torres", "12:31"),
            ("freches", "12:40"), ("carnicaes", "12:41"),
            ("vilares", "12:46"),
        ],
    },
    "CAV": {
        "short": "A do Cavalo",
        "long": "Trancoso-SIM — Circuito de A do Cavalo (6.ª feira, Mercado em Trancoso)",
        "day": "FRI", "holidays": True,  # PDF does not say "excepto feriados"
        "ida": [
            ("a_do_cavalo", "09:01"), ("moreirinhas", "09:05"),
            ("esporoes", "09:09"), ("moreira_rei", "09:14"),
            ("golfar", "09:18"), ("trancoso_esc", "09:22"),
            ("trancoso", "09:25"),
        ],
        "volta": [
            ("trancoso", "12:20"), ("trancoso_esc", "12:22"),
            ("golfar", "12:27"), ("moreira_rei", "12:31"),
            ("esporoes", "12:36"), ("moreirinhas", "12:40"),
            ("a_do_cavalo", "12:41"),
        ],
    },
}

DAY_INDEX = {"MON": 0, "TUE": 1, "WED": 2, "THU": 3, "FRI": 4, "SAT": 5, "SUN": 6}


def slug(name):
    s = unicodedata.normalize("NFD", name).encode("ascii", "ignore").decode()
    return "T_" + re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def build():
    feed = G.Feed("TS")
    feed.agency("CMT", "Câmara Municipal de Trancoso — Trancoso-SIM (recolha pessoal não oficial)",
                "https://www.cm-trancoso.pt/municipio/transportes-trancoso-sim")

    ids = {}
    for key, (name, lat, lon, note) in STOPS.items():
        sid = slug(name)
        feed.stop(sid, name, lat, lon, desc=note)
        ids[key] = sid

    for code, spec in CIRCUITS.items():
        wd = DAY_INDEX[spec["day"]]
        if spec["holidays"]:
            dates = {d for d in G.all_days() if d.weekday() == wd}
        else:
            dates = {d for d in G.all_days() if d.weekday() == wd and d not in G.HOLIDAYS}
        feed.service(code, dates)
        rid = f"TS_{code}"
        feed.route(rid, spec["short"], spec["long"])
        feed.trip(rid, 0, code, [(ids[k], t) for k, t in spec["ida"]])
        feed.trip(rid, 1, code, [(ids[k], t) for k, t in spec["volta"]])

    out_zip = os.path.join(OUT, "trancoso-sim.zip")
    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Município de Trancoso, Trancoso-SIM (PDF oficial 2026)",
        "feed_publisher_url": "https://www.cm-trancoso.pt/municipio/transportes-trancoso-sim",
        "feed_lang": "pt",
        "feed_start_date": "20261230",
        "feed_end_date": "20271231",
        "feed_version": "2026-12-30-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://www.cm-trancoso.pt/municipio/transportes-trancoso-sim",
    }
    attr = [{"attribution_id": "TS", "agency_id": "CMT",
             "organization_name": "Município de Trancoso — Trancoso-SIM (recolha pessoal não oficial do PDF público)",
             "attribution_url": "https://www.cm-trancoso.pt/municipio/transportes-trancoso-sim",
             "is_producer": 1, "is_operator": 0, "is_authority": 1}]
    stats = feed.write(out_zip, feed_info, attr)
    print("WROTE", out_zip, stats)


if __name__ == "__main__":
    build()
