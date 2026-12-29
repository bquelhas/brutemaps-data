#!/usr/bin/env python3
"""Transcription of the current SMAT Portalegre PDF timetables (21/12/2026 urban
and interurban; 15/09/2026 CP shuttle), checked visually against the 400-dpi
renders and OCR of the embedded table images.

Times are stored as strings 'HH:MM'; None means a '-' (not served on that trip).
"""

# Stop coordinates: sources are noted per stop.
#  * SMAT/STePP 2024: `raw/stepp/paragens_relevant.csv` (operator 454, SMAT Portalegre)
#  * TAA/STePP: TAA public Opt.MoveMe data or STePP stops (TAA/Rodoviária do Alentejo)
#  * OSM/Nominatim: queried 2026-12-29, cached in raw/portalegre/geocode_cache.json
STOPS = {
    "Atalaia": (39.293144, -7.423353, "OSM/Nominatim Torre do Atalaião / Sítio de Atalaia (aprox. cidade, paragem não geocodificada com precisão)"),
    "Tarro": (39.298914, -7.429220, "SMAT/STePP Tarro 2"),
    "Liceu": (39.302750, -7.433743, "TAA/STePP Portalegre Liceu"),
    "Navio": (39.299648, -7.432039, "SMAT/STePP Navio"),
    "Rua 1.º de Maio": (39.292675, -7.433868, "OSM/Nominatim Rua 1º de Maio, Portalegre"),
    "Semeador": (39.289687, -7.432625, "SMAT/STePP Semeador 2 (Biblioteca Municipal)"),
    "Praça da República": (39.289561, -7.429937, "OSM/Nominatim Praça da República, Portalegre"),
    "Ribeiro do Baco": (39.284575, -7.426271, "SMAT/STePP Ribeiro do Baco"),
    "Assentos": (39.278960, -7.428133, "TAA/STePP Portalegre Assentos"),
    "Escola Secundária de São Lourenço": (39.294948, -7.426481, "OSM/Nominatim Escola Secundária São Lourenço, Rua do Marçal"),
    "Rossio": (39.295601, -7.430066, "SMAT/STePP Rossio (Posto de Turismo)"),
    "Av. de Badajoz": (39.271035, -7.421499, "OSM/Nominatim Avenida de Badajoz, Portalegre"),
    "Oficinas Municipais": (39.267210, -7.421129, "OSM/Nominatim Oficinas Municipais de Portalegre, Av. Francisco Fino"),
    "Av. das Indústrias": (39.260987, -7.440912, "OSM/Nominatim Avenida das Indústrias, Zona Industrial"),
    "Rua Engenheiro Mira Amaral": (39.263900, -7.434550, "OSM Rua Engenheiro Luis Mira Amaral (coordenada média aprox.)"),
    "Zona Industrial": (39.265357, -7.431869, "OSM/Nominatim Zona Industrial de Portalegre"),
    "Campus IPP": (39.291475, -7.433101, "OSM/Nominatim Instituto Politécnico de Portalegre"),
    "Rua Engenheiro Cipriano Caleya": (39.262532, -7.430564, "OSM/Nominatim Rua Engenheiro Cipriano Caleya, Zona Industrial"),
    "Avenida Frei Amador Arrais": (39.293520, -7.424724, "SMAT/STePP Avenida Frei Amador Arrais"),
    "Covões": (39.288734, -7.418055, "SMAT/STePP Covões"),
    "Carvoeiro": (39.295996, -7.401209, "OSM/Nominatim Azinhaga do Carvoeiro (aprox. localidade)"),
    "Reguengo": (39.297918, -7.392124, "SMAT/STePP Reguengo"),
    "Cruzamento S. Mamede": (39.308273, -7.392365, "SMAT/STePP Cruzamento S. Mamede"),
    "Salão Frio": (39.313076, -7.415354, "SMAT/STePP Salão Frio"),
    "Rabaça": (39.276499, -7.243485, "OSM lugar Rabaça, Reguengo e São Julião"),
    "Igreja": (39.310520, -7.299840, "OSM Igreja de São Julião (paragem 'Igreja', entre Rabaça e Barrocão)"),
    "Barrocão": (39.321856, -7.310541, "OSM/Nominatim Barrocão, Reguengo e São Julião"),
    "Monte Sete": (39.314817, -7.332448, "OSM/Nominatim Monte Sete, Reguengo e São Julião"),
    "Montinho": (39.318636, -7.304872, "OSM/Nominatim Montinho, Reguengo e São Julião"),
    "Pedra Basta": (39.281089, -7.405103, "TAA/Rodoviária do Alentejo Pedra Basta"),
    "Biquinha": (39.279756, -7.395013, "GEOAPI/CTT código postal 7300-401 Biquinha (centro)"),
    "Frazoa": (39.283659, -7.417003, "TAA/Rodoviária do Alentejo Frazoa"),
    "Paiva Tavares": (39.265269, -7.369083, "TAA/Rodoviária do Alentejo Paiva Tavares"),
    "Cruz das Mós": (39.276016, -7.386332, "GEOAPI/CTT código postal 7300-403 Cruz das Mós (centro)"),
    "Naves": (39.255712, -7.376744, "OSM/Nominatim Monte das Naves, Urra (aprox. localidade 'Naves')"),
    "Caia": (39.241674, -7.365883, "OSM/Nominatim Caia, Urra"),
    "São Tiago": (39.237030, -7.389250, "OSM Igreja de São Tiago de Urra"),
    "Porto da Boga": (39.243652, -7.347573, "OSM/Nominatim Porto da Boga, Alegrete"),
    "Vale de Cavalos": (39.225931, -7.304632, "OSM/Nominatim Vale de Cavalos, Alegrete"),
    "Alegrete": (39.240292, -7.322060, "TAA/Rodoviária do Alentejo Alegrete"),
    "Alegrete (Cruz.)": (39.235288, -7.326053, "TAA/Rodoviária do Alentejo Alegrete Cruzamento"),
    "Urra (Largo dos Cales)": (39.225322, -7.399711, "OSM/Nominatim Urra (centro; Largo dos Cales não encontrado isoladamente)"),
    "Carvalhinhas (R. Iria G. Pereira)": (39.287050, -7.424863, "TAA/STePP Portalegre Carvalhinhas"),
    "Estação CP": (39.198979, -7.461013, "OSM/Nominatim Estação Ferroviária de Portalegre"),
}

WEEKDAY_SERVICE = "SMAT_UTIL"
WEEKEND_SERVICE = "SMAT_FDS"


def trips(stop_names, rows, direction=None):
    out = []
    for row in rows:
        assert len(row) == len(stop_names), (len(row), len(stop_names), row)
        out.append({"stops": list(zip(stop_names, row))})
    return out


ROUTES = [
    # ---------------- Urbanas (21/12/2026) ----------------
    {
        "route_id": "SMAT_C13", "short": "13", "long": "Carreira 13 (urbana)",
        "patterns": [
            {"name": "C13 dias úteis", "service": WEEKDAY_SERVICE,
             # Nota: a coluna "Esc. Sec. S. Lourenço" vem sempre com "-" nos
             # quatro horários publicados; foi omitida por não haver qualquer
             # passagem horária publicada (não se inventa horário).
             "stops": ["Atalaia", "Tarro", "Liceu", "Navio", "Rua 1.º de Maio", "Semeador",
                       "Praça da República", "Ribeiro do Baco", "Assentos", "Semeador", "Rossio",
                       "Liceu", "Navio", "Tarro", "Atalaia"],
             "rows": [
                 ["06:30","06:33",None,"06:36","06:37","06:40","06:41","06:43","06:45","06:48","06:52",None,"06:53","06:55","06:58"],
                 ["07:00","07:03",None,"07:06","07:07","07:10","07:11","07:13","07:15","07:18","07:22",None,"07:23","07:25","07:28"],
                 [None,None,None,None,None,None,None,"08:30","08:32","08:35","08:37","08:39","08:40","08:43","08:45"],
                 ["20:40","20:42",None,"20:44","20:46","20:47","20:48","20:50","20:52","20:55","20:57",None,"21:00","21:02","21:05"],
             ]},
            {"name": "C13 fim de semana/feriados", "service": WEEKEND_SERVICE,
             "stops": ["Atalaia", "Tarro", "Navio", "Rua 1.º de Maio", "Semeador", "Praça da República",
                       "Ribeiro do Baco", "Assentos", "Oficinas Municipais", "Semeador", "Rossio",
                       "Navio", "Tarro", "Atalaia"],
             "rows": [
                 ["07:15","07:20","07:21","07:23","07:25","07:26","07:30","07:31","07:35","07:40","07:42","07:44","07:45","07:48"],
                 ["08:30","08:35","08:36","08:38","08:40","08:41","08:45","08:46",None,"08:50","08:54","08:56","08:57","09:00"],
                 ["09:30","09:35","09:36","09:40","09:42","09:43","09:47","09:50",None,"09:53","09:55","09:58","10:00","10:03"],
             ]},
        ],
    },
    {
        "route_id": "SMAT_C2A", "short": "2A", "long": "Carreira 2A (urbana)",
        "patterns": [
            {"name": "2A Atalaia -> Campus IPP (úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Atalaia", "Tarro", "Navio", "Rua 1.º de Maio", "Semeador", "Praça da República",
                       "Ribeiro do Baco", "Assentos", "Av. de Badajoz", "Oficinas Municipais",
                       "Av. das Indústrias", "Rua Engenheiro Mira Amaral", "Zona Industrial", "Campus IPP"],
             "rows": [
                 ["05:15","05:16","05:17","05:19","05:21","05:22","05:23","05:24","05:26","05:27","05:28","05:29","05:30",None],
                 ["07:15","07:17","07:18","07:20","07:22","07:23","07:25","07:26","07:29","07:32","07:34","07:36","07:37","07:39"],
                 ["10:00","10:02","10:03","10:05","10:07","10:08","10:10","10:11","10:14","10:17","10:19","10:21","10:22","10:24"],
                 ["13:00","13:02","13:03","13:05","13:07","13:08","13:10","13:11","13:14","13:17","13:19","13:21","13:22","13:24"],
                 ["13:15","13:17","13:18","13:20","13:22","13:23","13:25","13:26","13:30","13:33","13:35","13:37","13:38","13:40"],
                 ["21:15","21:17","21:18","21:20","21:22","21:23","21:25","21:26","21:30","21:33","21:35","21:37","21:38",None],
             ]},
            {"name": "2A Campus IPP -> Atalaia (úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Campus IPP", "Zona Industrial", "Rua Engenheiro Mira Amaral", "Av. das Indústrias",
                       "Oficinas Municipais", "Av. de Badajoz", "Assentos", "Ribeiro do Baco",
                       "Praça da República", "Semeador", "Rossio", "Liceu", "Navio", "Tarro", "Atalaia"],
             "rows": [
                 [None,None,"06:15","06:16","06:17","06:19","06:21","06:22","06:23","06:25","06:27",None,"06:28","06:29","06:30"],
                 ["12:35","12:37","12:39","12:41","12:42","12:44","12:46","12:47","12:48","12:50","12:52","12:53","12:54","12:55","12:57"],
                 [None,"14:15","14:19","14:21","14:22","14:24","14:26","14:27","14:28","14:30","14:32",None,"14:34","14:35","14:37"],
                 ["17:15","17:17","17:19","17:21","17:22","17:24","17:26","17:27","17:28","17:30","17:32","17:33","17:34","17:35","17:37"],
                 ["17:35","17:37","17:39","17:41","17:42","17:44","17:46","17:47","17:48","17:50","17:52","17:53","17:54","17:55","17:57"],
                 ["18:15","18:17","18:19","18:21","18:22","18:24","18:26","18:27","18:28","18:30","18:32",None,"18:34","18:35","18:37"],
                 ["20:15","20:17","20:19","20:21","20:22","20:24","20:26","20:27","20:28","20:30","20:32",None,"20:34","20:35","20:37"],
                 ["22:15","22:17","22:19","22:21","22:22","22:24","22:26","22:27","22:28","22:30","22:32",None,"22:34","22:35","22:37"],
             ]},
        ],
    },
    {
        "route_id": "SMAT_C2", "short": "2", "long": "Carreira 2 (urbana)",
        "patterns": [
            {"name": "C2 Atalaia -> Campus IPP (úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Atalaia", "Tarro", "Liceu", "Navio", "Rua 1.º de Maio", "Semeador", "Praça da República",
                       "Ribeiro do Baco", "Assentos", "Av. de Badajoz", "Rua Engenheiro Cipriano Caleya",
                       "Oficinas Municipais", "Zona Industrial", "Campus IPP"],
             "rows": [
                 ["07:30","07:32",None,"07:36","07:38","07:40","07:41","07:43","07:44","07:46",None,"07:47","07:48","07:49"],
                 ["08:00","08:02","08:05","08:06","08:08","08:10","08:11","08:13","08:14","08:18",None,"08:21","08:22","08:23"],
                 ["08:30",None,"08:35","08:36","08:37",None,None,"08:40","08:41","08:45",None,"08:48","08:49","08:50"],
                 ["09:15","09:17","09:20","09:21","09:23","09:25","09:26","09:28","09:29","09:33",None,"09:36","09:37","09:38"],
                 ["10:30","10:32",None,"10:33","10:34","10:36","10:37","10:39","10:41","10:45",None,"10:48","10:49","10:50"],
                 ["11:00","11:02",None,"11:03","11:04","11:06","11:07","11:09","11:11","11:15",None,"11:18","11:19","11:20"],
                 ["11:30","11:32",None,"11:33","11:34","11:36","11:37","11:39","11:41","11:45",None,"11:48","11:49","11:50"],
                 ["12:00","12:02","12:04","12:05","12:06","12:07","12:08","12:10","12:11","12:15",None,"12:18","12:19","12:20"],
                 ["12:35","12:38","12:40","12:41","12:42","12:43","12:44","12:46","12:47","12:51",None,"12:54","12:55","12:56"],
                 ["13:30","13:33","13:35","13:36","13:37","13:38","13:39","13:41","13:42","13:46",None,"13:48","13:49","13:50"],
                 ["14:00","14:03","14:05","14:06","14:07","14:08","14:09","14:11","14:12","14:16","14:17","14:18","14:19","14:20"],
                 ["14:30","14:33","14:35","14:36","14:37","14:38","14:39","14:41","14:42","14:46",None,"14:48","14:49","14:50"],
                 ["15:00","15:03",None,"15:06","15:07","15:08","15:09","15:11","15:12","15:16",None,"15:18","15:19","15:20"],
                 ["15:30","15:33",None,"15:34","15:36","15:37","15:39","15:41","15:42","15:46",None,"15:49","15:50","15:51"],
                 ["16:00","16:03","16:05","16:06","16:08","16:09","16:11","16:13","16:14","16:18",None,"16:21","16:22","16:23"],
                 ["16:30","16:33",None,"16:36","16:38","16:39","16:41","16:43","16:44","16:44",None,"16:47","16:49","16:50"],
                 ["17:00","17:03","17:05","17:06","17:08","17:09","17:11","17:13","17:14","17:18",None,"17:21","17:22","17:23"],
                 ["17:30","17:33","17:35","17:36","17:38","17:39","17:41","17:43","17:44","17:48",None,"17:51","17:52","17:53"],
                 ["18:15","18:18","18:20","18:21","18:23","18:24","18:26","18:29","18:30","18:34",None,"18:37","18:38","18:39"],
                 ["19:05","19:08",None,"19:09","19:11","19:12","19:14","19:16","19:17","19:21",None,"19:24","19:25","19:26"],
                 ["22:45","22:48",None,"22:49","22:51","22:52","22:54","22:56","22:57","23:00",None,"23:02",None,None],
             ]},
            {"name": "C2 Campus IPP -> Atalaia (úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Campus IPP", "Zona Industrial", "Oficinas Municipais", "Av. de Badajoz", "Assentos",
                       "Ribeiro do Baco", "Praça da República", "Semeador", "Rossio", "Liceu", "Navio", "Tarro", "Atalaia"],
             "rows": [
                 [None,None,"07:59","08:00","08:06","08:11","08:12","08:14","08:16","08:17","08:19","08:21",None],
                 ["09:15","09:18","09:19","09:20","09:23","09:25","09:26","09:27","09:29","09:31","09:32","09:33","09:35"],
                 ["10:00","10:03","10:04","10:05","10:08","10:10","10:11","10:12","10:14",None,"10:16","10:17","10:19"],
                 ["10:30","10:33","10:34","10:35","10:38","10:40","10:41","10:42","10:44",None,"10:46","10:47","10:49"],
                 ["11:00","11:03","11:04","11:05","11:08","11:10","11:11","11:12","11:14",None,"11:16","11:17","11:19"],
                 ["11:30","11:33","11:34","11:35","11:38","11:40","11:41","11:42","11:44",None,"11:46","11:47","11:49"],
                 ["12:03","12:06","12:09","12:10","12:13","12:15","12:16","12:17","12:19",None,"12:22","12:23","12:25"],
                 ["13:03","13:06","13:07","13:08","13:13","13:15","13:16","13:17","13:19","13:21","13:22","13:23","13:25"],
                 ["13:30","13:33","13:34","13:35","13:38","13:40","13:41","13:42","13:44","13:46","13:47","13:48","13:50"],
                 ["14:05","14:08","14:09","14:10","14:13","14:15","14:16","14:17","14:19","14:21","14:22","14:23","14:25"],
                 ["15:03","15:05","15:07","15:08","15:13","15:15","15:16","15:17","15:19",None,"15:21","15:22","15:24"],
                 ["15:30","15:32","15:34","15:35","15:40","15:42","15:43","15:44","15:46",None,"15:48","15:49","15:51"],
                 ["16:05","16:07","16:09","16:10","16:15","16:17","16:18","16:19","16:21",None,"16:23","16:24","16:26"],
                 ["16:30","16:32","16:34","16:35","16:40","16:42","16:43","16:44","16:46",None,"16:50","16:51","16:53"],
                 ["17:00","17:02","17:04","17:05","17:10","17:12","17:13","17:14","17:16",None,"17:20","17:21","17:23"],
             ]},
            {"name": "C2 Atalaia -> Campus IPP (fim de semana/feriados)", "service": WEEKEND_SERVICE,
             "stops": ["Atalaia", "Tarro", "Navio", "Rua 1.º de Maio", "Semeador", "Praça da República",
                       "Ribeiro do Baco", "Assentos", "Av. de Badajoz", "Oficinas Municipais",
                       "Zona Industrial", "Campus IPP"],
             "rows": [
                 ["09:00","09:02","09:03","09:04","09:06","09:07","09:08","09:09","09:12","09:14","09:15","09:16"],
                 ["10:15","10:17","10:18","10:19","10:21","10:22","10:23","10:24","10:27","10:29","10:30","10:31"],
                 ["12:30","12:32","12:33","12:34","12:36","12:37","12:38","12:39","12:42","12:44","12:45","12:46"],
                 ["13:15","13:17","13:18","13:19","13:21","13:22","13:23","13:24","13:27","13:29","13:30","13:31"],
                 ["14:00","14:02","14:03","14:04","14:06","14:07","14:08","14:09","14:12","14:14","14:15","14:16"],
                 ["14:55","14:57","14:58","14:59","15:01","15:02","15:03","15:04","15:07","15:09","15:10","15:11"],
                 ["17:30","17:32","17:33","17:34","17:35","17:36","17:37","17:38","17:41","17:43","17:44","17:45"],
             ]},
            {"name": "C2 Campus IPP -> Atalaia (fim de semana/feriados)", "service": WEEKEND_SERVICE,
             "stops": ["Campus IPP", "Zona Industrial", "Oficinas Municipais", "Av. de Badajoz", "Assentos",
                       "Ribeiro do Baco", "Praça da República", "Semeador", "Rossio", "Navio", "Tarro", "Atalaia"],
             "rows": [
                 ["11:25","11:26","11:27","11:29","11:30","11:31","11:33","11:34","11:35","11:36","11:37","11:39"],
                 ["13:00","13:01","13:02","13:04","13:05","13:06","13:08","13:09","13:10","13:11","13:12","13:14"],
                 ["13:30","13:31","13:32","13:34","13:35","13:36","13:38","13:39","13:40","13:41","13:42","13:44"],
                 ["14:35","14:36","14:37","14:39","14:40","14:41","14:43","14:44","14:45","14:46","14:47","14:49"],
                 ["15:55","15:56","15:57","15:59","16:00","16:01","16:03","16:04","16:05","16:06","16:07","16:09"],
                 ["18:00","18:01","18:02","18:04","18:05","18:06","18:08","18:09","18:10","18:11","18:12","18:14"],
             ]},
        ],
    },
    {
        "route_id": "SMAT_C12", "short": "12", "long": "Carreira 12 (urbana; fins de semana/feriados)",
        "patterns": [
            {"name": "C12 Tarro -> Campus IPP (fim de semana/feriados)", "service": WEEKEND_SERVICE,
             "stops": ["Tarro", "Navio", "Rua 1.º de Maio", "Semeador", "Assentos", "Av. de Badajoz",
                       "Oficinas Municipais", "Zona Industrial", "Campus IPP"],
             "rows": [
                 ["19:05","19:06","19:08","19:10","19:11","19:13","19:15","19:16","19:17"],
             ]},
            {"name": "C12 Campus IPP -> Tarro (fim de semana/feriados)", "service": WEEKEND_SERVICE,
             "stops": ["Campus IPP", "Zona Industrial", "Oficinas Municipais", "Av. de Badajoz", "Assentos",
                       "Semeador", "Rossio", "Navio", "Tarro"],
             "rows": [
                 ["20:10","20:11","20:12","20:13","20:15","20:17","20:19","20:21","20:22"],
             ]},
        ],
    },
    # ---------------- Interurbanas (21/12/2026, Dias Úteis) ----------------
    {
        "route_id": "SMAT_I014", "short": "PTGI014", "long": "Linha PTGI014 (Navio — circular)",
        "patterns": [
            {"name": "PTGI014 (úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Navio", "Tarro", "Avenida Frei Amador Arrais", "Ribeiro do Baco", "Covões",
                       "Carvoeiro", "Reguengo", "Cruzamento S. Mamede", "Salão Frio", "Navio"],
             "rows": [
                 ["14:00","14:01","14:02","14:05","14:07","14:10","14:15","14:18","14:20","14:25"],
                 ["18:10","18:11","18:12","18:15","18:17","18:20","18:25","18:28","18:30","18:35"],
             ]},
        ],
    },
    {
        "route_id": "SMAT_I015", "short": "PTGI015", "long": "Linha PTGI015 (Rabaça/Alegrete — Portalegre)",
        "patterns": [
            {"name": "PTGI015 Rabaça -> Rib. do Baco (úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Rabaça", "Igreja", "Barrocão", "Monte Sete", "Cruzamento S. Mamede",
                       "Salão Frio", "Atalaia", "Tarro", "Navio", "Ribeiro do Baco"],
             "rows": [
                 ["07:15","07:20","07:25","07:35","07:45","07:55","08:00","08:02","08:06","08:12"],
             ]},
            {"name": "PTGI015 Navio -> Monte Sete (úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Navio", "Tarro", "Avenida Frei Amador Arrais", "Ribeiro do Baco", "Assentos",
                       "Urra (Largo dos Cales)", "São Tiago", "Caia", "Porto da Boga", "Alegrete (Cruz.)",
                       "Vale de Cavalos", "Alegrete (Cruz.)", "Alegrete", "Rabaça", "Igreja", "Barrocão", "Monte Sete"],
             "rows": [
                 ["15:00","15:03","15:05","15:07","15:10","15:20","15:25","15:30","15:35","15:40","15:45","15:48","15:50","16:00","16:05","16:10","16:20"],
             ]},
            {"name": "PTGI015 Navio -> Rabaça (úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Navio", "Tarro", "Avenida Frei Amador Arrais", "Praça da República", "Ribeiro do Baco",
                       "Covões", "Carvoeiro", "Reguengo", "Cruzamento S. Mamede", "Monte Sete",
                       "Montinho", "Igreja", "Rabaça"],
             "rows": [
                 ["17:45","17:46","17:47","17:49","17:50","17:52","17:53","17:58","18:02","18:05","18:10","18:15","18:20"],
             ]},
        ],
    },
    {
        "route_id": "SMAT_I016", "short": "PTGI016", "long": "Linha PTGI016 (Alegrete — Portalegre)",
        "patterns": [
            {"name": "PTGI016 Alegrete -> Navio (úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Vale de Cavalos", "Alegrete (Cruz.)", "Alegrete", "Alegrete (Cruz.)", "Porto da Boga",
                       "Paiva Tavares", "Cruz das Mós", "Naves", "Caia", "São Tiago", "Urra (Largo dos Cales)",
                       "Assentos", "Ribeiro do Baco", "Praça da República", "Rua 1.º de Maio", "Tarro", "Navio"],
             "rows": [
                 ["07:30","07:33","07:35","07:36","07:39","07:40","07:43","07:45","07:47","07:50","07:53","07:58","08:00","08:01","08:02","08:04","08:05"],
                 ["14:30","14:33","14:35","14:36","14:39","14:40","14:43","14:45","14:47","14:50","14:53","14:58","15:00","15:01","15:02","15:04","15:05"],
             ]},
            {"name": "PTGI016 Tarro -> Alegrete (úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Tarro", "Liceu", "Navio", "Rua 1.º de Maio", "Praça da República", "Ribeiro do Baco",
                       "Assentos", "Urra (Largo dos Cales)", "São Tiago", "Caia", "Cruz das Mós", "Paiva Tavares",
                       "Porto da Boga", "Alegrete (Cruz.)", "Vale de Cavalos", "Alegrete (Cruz.)", "Alegrete"],
             "rows": [
                 ["14:00","14:02","14:03","14:05","14:07","14:09","14:10","14:17","14:19","14:21","14:23","14:25","14:27","14:29","14:31","14:34","14:35"],
                 ["17:00","17:02","17:03","17:05","17:07","17:09","17:10","17:17","17:19","17:21","17:23","17:25","17:27","17:29","17:31","17:34","17:35"],
                 ["18:00","18:02","18:03","18:05","18:07","18:09","18:10","18:17","18:19","18:21","18:23","18:25","18:27","18:29","18:31","18:34","18:35"],
             ]},
        ],
    },
    {
        "route_id": "SMAT_I017", "short": "PTGI017", "long": "Linha PTGI017 (Alegrete — Portalegre)",
        "patterns": [
            {"name": "PTGI017 (úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Alegrete", "Alegrete (Cruz.)", "Vale de Cavalos", "Alegrete (Cruz.)", "Porto da Boga",
                       "Paiva Tavares", "Cruz das Mós", "Biquinha", "Pedra Basta", "Frazoa", "Praça da República",
                       "Tarro", "Navio", "Liceu", "Rua 1.º de Maio", "Av. de Badajoz", "Assentos", "Ribeiro do Baco"],
             "rows": [
                 ["07:00","07:02","07:05","07:07","07:09","07:11","07:13","07:15","07:16","07:18","07:21","07:23","07:25","07:26","07:28","07:30","07:35","07:37"],
             ]},
        ],
    },
    {
        "route_id": "SMAT_I018", "short": "PTGI018", "long": "Linha PTGI018 (Pedra Basta — Portalegre)",
        "patterns": [
            {"name": "PTGI018 (úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Pedra Basta", "Cruz das Mós", "Reguengo", "Carvoeiro", "Covões",
                       "Carvalhinhas (R. Iria G. Pereira)", "Praça da República", "Atalaia", "Tarro", "Navio"],
             "rows": [
                 ["07:55","07:58","08:03","08:05","08:07","08:08","08:10","08:12","08:15","08:17"],
             ]},
        ],
    },
    # ---------------- Ligação à Estação CP (15/09/2026) ----------------
    {
        "route_id": "SMAT_CP", "short": "CP", "long": "Transporte para a Estação CP (Linha do Leste)",
        "patterns": [
            {"name": "Estação CP (dias úteis)", "service": WEEKDAY_SERVICE,
             "stops": ["Tarro", "Navio", "Assentos", "Estação CP", "Assentos", "Navio", "Tarro"],
             "rows_with_dwell": [
                 # (Tarro, Navio, Assentos, CP arrival, CP departure, Assentos, Navio, Tarro)
                 ["10:25","10:26","10:28","10:40","11:10","11:20","11:22","11:23"],
                 ["13:20","13:21","13:23","13:35","14:25","14:35","14:37","14:38"],
                 ["15:00","15:01","15:03","15:15","15:45","15:55","15:57","15:58"],
                 ["19:02","19:03","19:05","19:30","19:55","20:05","20:07","20:08"],
             ]},
            {"name": "Estação CP (fins de semana e feriados)", "service": WEEKEND_SERVICE,
             "stops": ["Tarro", "Navio", "Assentos", "Estação CP", "Assentos", "Navio", "Tarro"],
             "rows_with_dwell": [
                 ["10:17","10:18","10:24","10:40","11:15","11:30","11:36","11:37"],
                 ["13:17","13:18","13:24","13:40","14:25","14:40","14:46","14:47"],
                 ["14:57","14:58","15:04","15:20","15:45","16:00","16:06","16:07"],
                 ["19:05","19:06","19:11","19:27","20:00","20:15","20:21","20:22"],
             ]},
        ],
    },
]
