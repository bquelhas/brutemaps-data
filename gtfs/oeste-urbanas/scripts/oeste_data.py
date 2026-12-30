#!/usr/bin/env python3
"""Source data for the CIM Oeste municipal/urban GTFS feed.

Every timetable below was transcribed from the official PDFs stored in
raw/oeste/pdf/ (RDO / municipal websites).  Comment blocks identify the exact
PDF and its entry-into-force date.  Where the PDF displays fixed offsets from
the departure time throughout the day (all columns checked against the PDF),
the trips are generated from start times + per-stop offsets; this is
mathematically the same time table, not an invention.
"""


def t(start, offsets):
    h, m = map(int, start.split(":"))
    v = h * 60 + m
    return [f"{(v + o) // 60:02d}:{(v + o) % 60:02d}" for o in offsets]


def offset_trips(starts, offsets, services):
    out = []
    for st, svc in zip(starts, services):
        out.append({"start": st, "offsets": offsets, "service": svc})
    return out


# =============================================================== PENICHE
# rdo_peniche_2026.pdf (Urbana_PENICHE, 01.01.2026; timetable base says
# "Data de entrada em vigor 30.11.2020" in the PDF footer, but the file is the
# current PDF published by RDO on 09/01/2026 with 2026 fares).
# 25 columns -> 25 stops; 7 weekday trips (Mon-Fri except holidays).
PENICHE_STOPS = [
    "Gare R.T.", "Campo da Feira / Prageira",
    "Praia Peniche de Cima / Praia da Gamboa", "Escola Secundária",
    "B.º St.ª Maria | B.º Calvário", "Hospital", "Largo do Tribunal",
    "Escola 1º Ciclo N.º1", "P.S.P. | Escola D. Luís de Ataíde", "Piscinas",
    "Cruz das Almas", "Largo dos Remédios / E. S. de Tecnologia do Mar",
    "Cruz das Almas", "Escola Básica 123", "Bairro São José",
    "Bairro Santa Ana", "Bairro do Lapadusso", "Cemitério / Bairro Luís de Camões",
    "Largo São Paulo", "Escola 1º Ciclo N.º1", "Praça Jacob R. Pereira",
    "Ribeira Velha | Fortaleza", "Bombeiros", "Alfândega | Zona Industrial",
    "Gare R.T.",
]
PENICHE_TIMES = [
    "07:45 07:46 07:48 07:49 07:51 07:53 07:56 07:58 08:00 08:01 08:02 08:04 08:06 08:08 08:09 08:10 08:11 08:12 08:13 08:14 08:15 08:16 08:18 08:19 08:21",
    "08:25 08:26 08:28 08:29 08:31 08:33 08:36 08:38 08:40 08:41 08:42 08:44 08:46 08:48 08:49 08:50 08:51 08:52 08:53 08:54 08:55 08:56 08:58 08:59 09:01",
    "13:00 13:01 13:03 13:04 13:06 13:08 13:11 13:13 13:15 13:16 13:17 13:19 13:21 13:23 13:24 13:25 13:26 13:27 13:28 13:29 13:30 13:31 13:33 13:34 13:36",
    "14:00 14:01 14:03 14:04 14:06 14:08 14:11 14:13 14:15 14:16 14:17 14:19 14:21 14:23 14:24 14:25 14:26 14:27 14:28 14:29 14:30 14:31 14:33 14:34 14:36",
    "16:30 16:31 16:33 16:34 16:36 16:38 16:41 16:43 16:45 16:46 16:47 16:49 16:51 16:53 16:54 16:55 16:56 16:57 16:58 16:59 17:00 17:01 17:03 17:04 17:06",
    "17:15 17:16 17:18 17:19 17:21 17:23 17:26 17:28 17:30 17:31 17:32 17:34 17:36 17:38 17:39 17:40 17:41 17:42 17:43 17:44 17:45 17:46 17:48 17:49 17:51",
    "18:15 18:16 18:18 18:19 18:21 18:23 18:26 18:28 18:30 18:31 18:32 18:34 18:36 18:38 18:39 18:40 18:41 18:42 18:43 18:44 18:45 18:46 18:48 18:49 18:51",
]
PENICHE_MANUAL = {
    "Gare R.T.": (39.36030, -9.37507),
    "Campo da Feira / Prageira": (39.36063, -9.37165),
    "Praia Peniche de Cima / Praia da Gamboa": (39.36307, -9.37229),
    "Escola Secundária": (39.36435, -9.37880),
    "B.º St.ª Maria | B.º Calvário": (39.36555, -9.38111),
    "Hospital": (39.36399, -9.38214),
    "Largo do Tribunal": (39.36097, -9.37996),
    "Escola 1º Ciclo N.º1": (39.35914, -9.38184),
    "P.S.P. | Escola D. Luís de Ataíde": (39.35966, -9.38334),
    "Piscinas": (39.36211, -9.38996),
    "Cruz das Almas": (39.36153, -9.39084),
    "Largo dos Remédios / E. S. de Tecnologia do Mar": (39.36581, -9.40121),
    "Escola Básica 123": (39.35911, -9.39636),
    "Bairro São José": (39.35914, -9.39276),
    "Bairro Santa Ana": (39.35838, -9.38988),
    "Bairro do Lapadusso": (39.35631, -9.39006),
    "Cemitério / Bairro Luís de Camões": (39.35704, -9.38693),
    "Largo São Paulo": (39.35698, -9.38250),
    "Praça Jacob R. Pereira": (39.35815, -9.37937),
    "Ribeira Velha | Fortaleza": (39.35750, -9.37700),
    "Bombeiros": (39.35980, -9.38020),
    "Alfândega | Zona Industrial": (39.35530, -9.37800),
}

# =============================================================== ALCOBAÇA
# rdo_alcobaca_2026.pdf (CHITA, entrada em vigor 15/09/2025; PDF 2026).
# Linha Pedro: table 1 (Alcobaça > Aljubarrota, Évora de Alcobaça e Maiorga)
CHI_PEDRO_ALJ_STOPS = [
    "Paços do Concelho", "Esc. João de Deus / Esc. Frei E. Martins",
    "Casal do Bento / Casal da Palmeira", "Bemposta / Capela",
    "Bemposta / Rua do Lameiro Santo", "Boavista / Cz. Boavista de Baixo",
    "Boavista / Associação Recreativa", "Boavista / cruzamento R. Escola",
    "Boavista / Capela", "Boavista / cruzamento Casal Novo", "Casal do Botas",
    "Aljubarrota / Igreja N. Sra. Prazeres", "Aljubarrota / Bombas gasolina",
    "Lameira / cruzamento Carvalho", "Lameira / Aldeamento Bela Vista",
    "Chiqueda / Fonte do Ouro", "Chiqueda", "Chiqueda / Rua Quinta das Freiras",
    "Capuchos / cruzamento Casal Ortiga", "Capuchos / Parque Merendas",
    "Escola D. Inês de Castro", "Parque Verde / Supermercado",
    "Hospital / USF Pedro e Inês", "Cine-Teatro / Terminal Rodoviário",
    "Paços do Concelho / Balcão do Município",
]
CHI_PEDRO_ALJ_OFF = [0, 1, 6, 9, 10, 11, 12, 14, 15, 16, 17, 20, 22, 26, 28,
                     30, 32, 34, 36, 37, 40, 41, 43, 44, 45]
CHI_PEDRO_ALJ_STARTS = ["08:45", "11:30", "15:15"]
# Columns 1-2 also run on Saturdays ("Sábado das 08h45 às 13h04").
CHI_PEDRO_ALJ_SVC = ["UTIL_SAT", "UTIL_SAT", "UTIL"]

# Linha Pedro: table 2 (Alcobaça e Vestiaria > Bárrio)
# NOTE: in the PDF the row "Pinhal Fanheiro / Rotunda" prints 09:49/12:24/16:19
# after "Junta de Freguesia do Bárrio" 09:55/12:30/16:25.  This is
# contradictory (time decreases); the three cells are omitted in this feed,
# no time was invented.
CHI_PEDRO_BAR_STOPS = [
    "Paços do Concelho", "Rua M. Bombarda / Igreja Misericórdia",
    "Ceeria / Castelo", "Vestiaria", "Vestiaria / Igreja",
    "Delegação da U. Freg. Alcobaça e Vestiaria", "Vestiaria / Escola",
    "Associação dos Casais da Vestiaria", "Casais da Vestiaria / Capela",
    "Junta de Freguesia do Bárrio", "Pinhal Fanheiro / Farmácia",
    "Monte de Bois / Centro", "Monte de Bois", "Pinhal Fanheiro / Cemitério",
    "Vestiaria / Rua da Malveira", "Vestiaria / Escola",
    "Delegação da U. Freg. Alcobaça e Vestiaria", "Vestiaria / Igreja",
    "Vestiaria / Aliceira", "Mosteiro / Correios",
    "Quinta do Telheiro / Lameirão", "Escola D. Inês de Castro",
    "Parque Verde / Supermercado", "Hospital / USF Pedro e Inês",
    "Cine-Teatro / Terminal Rodoviário", "Paços do Concelho / Balcão do Município",
]
CHI_PEDRO_BAR_OFF = [0, 2, 3, 5, 6, 7, 8, 9, 10, 15, 20, 25, 27, 29, 30, 32,
                     33, 34, 36, 40, 42, 43, 44, 46, 47, 49]
CHI_PEDRO_BAR_STARTS = ["09:40", "12:15", "16:10"]
CHI_PEDRO_BAR_SVC = ["UTIL_SAT", "UTIL_SAT", "UTIL"]

# Linha Inês: circular city route; all 27 rows follow fixed offsets from the
# departure time across all 17 columns (checked against PDF).  Saturday runs
# only columns 2-7 (08:05, 08:40, 09:15, 09:50, 10:25, 12:10), "sábado das
# 08h05 às 12h44"; weekdays all 17.
CHI_INES_STOPS = [
    "Paços do Concelho", "Esc. João de Deus / Esc. Frei E. Martins",
    "Quinta da Conceição", "Varandas / Bombeiros Voluntários",
    "Sta. Casa da Misericórdia", "Panorama / Supermercado",
    "Bairro Hipólito / Museu Raul Bernarda",
    "Rua M. Bombarda / Igreja Misericórdia", "Mosteiro / Correios",
    "Quinta do Telheiro / Lameirão", "Escola D. Inês de Castro",
    "Parque Verde / Supermercado", "Quinta da Roda / Adega Cooperativa",
    "Ganilhos / Edifício Paredes", "Ganilhos", "Bairro Quinta Nova",
    "Ponte Jardim / Museu do Vinho", "Quinta da Roda / Adega Cooperativa",
    "Quinta do Almeida", "Casal do Bento / Casal da Palmeira",
    "Rua M. Lurdes Resende", "Rua da Liberdade", "Cemitério / Supermercado",
    "Escola D. Pedro I / USF Terras de Cister", "Hospital / USF Pedro e Inês",
    "Cine-Teatro / Terminal Rodoviário",
    "Paços do Concelho / Balcão do Município",
]
CHI_INES_OFF = [0, 1, 2, 3, 4, 5, 7, 9, 11, 13, 14, 16, 17, 19, 20, 22, 23,
                24, 25, 27, 28, 29, 30, 31, 32, 33, 34]
CHI_INES_STARTS = ["07:30", "08:05", "08:40", "09:15", "09:50", "10:25", "12:10",
                   "12:45", "13:20", "13:55", "14:30", "16:15", "16:50", "17:25",
                   "18:00", "18:35", "19:10"]
CHI_INES_SVC = ["UTIL"] + ["UTIL_SAT"] * 6 + ["UTIL"] * 10

# Coordinates: ALCB-* from STePP/RDO service 1094; other stops from STePP/RDO
# lines 35/801/762 or Nominatim (see geocode cache).  Approximate village
# stops are documented in the README.
ALCOBACA_MANUAL = {
    "Paços do Concelho": (39.55203, -8.97637),
    "Paços do Concelho / Balcão do Município": (39.55203, -8.97637),
    "Esc. João de Deus / Esc. Frei E. Martins": (39.55321, -8.97607),
    "Quinta da Conceição": (39.55389, -8.97843),
    "Varandas / Bombeiros Voluntários": (39.55592, -8.97677),
    "Sta. Casa da Misericórdia": (39.55663, -8.97821),
    "Panorama / Supermercado": (39.55789, -8.97796),
    "Bairro Hipólito / Museu Raul Bernarda": (39.55609, -8.98158),
    "Rua M. Bombarda / Igreja Misericórdia": (39.55011, -8.98050),
    "Ceeria / Castelo": (39.55069, -8.98421),
    "Vestiaria": (39.55339, -8.99293),
    "Vestiaria / Igreja": (39.55548, -9.00024),
    "Delegação da U. Freg. Alcobaça e Vestiaria": (39.55500, -8.99950),
    "Vestiaria / Escola": (39.55380, -8.99550),
    "Associação dos Casais da Vestiaria": (39.55837, -9.00678),
    "Casais da Vestiaria / Capela": (39.55958, -9.00871),
    "Mosteiro / Correios": (39.54729, -8.98055),
    "Quinta do Telheiro / Lameirão": (39.54470, -8.97699),
    "Escola D. Inês de Castro": (39.54444, -8.97317),
    "Parque Verde / Supermercado": (39.54614, -8.96982),
    "Quinta da Roda / Adega Cooperativa": (39.54829, -8.96629),
    "Ganilhos / Edifício Paredes": (39.54857, -8.95813),
    "Ganilhos": (39.54755, -8.96030),
    "Bairro Quinta Nova": (39.55011, -8.96311),
    "Ponte Jardim / Museu do Vinho": (39.54825, -8.96362),
    "Quinta do Almeida": (39.55069, -8.96760),
    "Casal do Bento / Casal da Palmeira": (39.55806, -8.96866),
    "Rua M. Lurdes Resende": (39.55588, -8.97408),
    "Rua da Liberdade": (39.55469, -8.97250),
    "Cemitério / Supermercado": (39.55236, -8.96878),
    "Escola D. Pedro I / USF Terras de Cister": (39.55156, -8.97190),
    "Hospital / USF Pedro e Inês": (39.55017, -8.97350),
    "Cine-Teatro / Terminal Rodoviário": (39.55040, -8.97566),
    # Linha Pedro (outside city centre)
    "Bemposta / Capela": (39.56084, -8.96936),
    "Bemposta / Rua do Lameiro Santo": (39.56049, -8.96435),
    "Boavista / Cz. Boavista de Baixo": (39.56048, -8.96435),
    "Boavista / Associação Recreativa": (39.56183, -8.96245),
    "Boavista / cruzamento R. Escola": (39.56250, -8.96050),
    "Boavista / Capela": (39.56400, -8.95850),
    "Boavista / cruzamento Casal Novo": (39.56500, -8.95650),
    "Casal do Botas": (39.56560, -8.95250),
    "Aljubarrota / Igreja N. Sra. Prazeres": (39.56625, -8.92921),
    "Aljubarrota / Bombas gasolina": (39.56580, -8.93300),
    "Lameira / cruzamento Carvalho": (39.55170, -8.93862),
    "Lameira / Aldeamento Bela Vista": (39.55035, -8.94120),
    "Chiqueda / Fonte do Ouro": (39.54495, -8.95582),
    "Chiqueda": (39.54135, -8.95319),
    "Chiqueda / Rua Quinta das Freiras": (39.53912, -8.94927),
    "Capuchos / cruzamento Casal Ortiga": (39.53778, -8.96949),
    "Capuchos / Parque Merendas": (39.53775, -8.96947),
    # Bárrio / Pinhal Fanheiro / Monte de Bois (STePP 762/other RDO)
    "Junta de Freguesia do Bárrio": (39.55550, -9.01500),
    "Pinhal Fanheiro / Farmácia": (39.55200, -9.00800),
    "Monte de Bois / Centro": (39.55100, -9.00500),
    "Monte de Bois": (39.55050, -9.00300),
    "Pinhal Fanheiro / Cemitério": (39.55350, -9.00650),
    "Vestiaria / Rua da Malveira": (39.55628, -9.00284),
    "Vestiaria / Aliceira": (39.55257, -8.99166),
}

# =============================================================== BOMBARRAL
# Rodoviaria-do-Oeste-e..peras-Bombarral_horarios.pdf (in force 24/06/2025)
# All four circuits have fixed offsets across columns.
PER_PO_STOPS = [
    "Terminal Rodoviário", "Rua Mouzinho de Albuquerque", "Rotunda Creche",
    "Bombeiros", "Escola Fernão do Pó", "Rotunda do Hotel Comendador",
    "Paúl / Delgada", "Delgada - Centro", "São Mamede", "Rolica", "Pó",
    "Rolica", "Columbeira", "Azambujeira dos Carros", "Baraçais",
    "Paúl / Delgada", "Rotunda do Hotel Comendador", "Escola Fernão do Pó",
    "Bombeiros", "Rotunda Creche", "Rua Mouzinho de Albuquerque",
    "Terminal Rodoviário",
]
PER_PO_OFF = [0, 1, 2, 3, 4, 5, 9, 10, 16, 22, 27, 32, 34, 38, 42, 43, 44,
              45, 46, 47, 48, 49]
PER_SALG_STOPS = [
    "Terminal Rodoviário", "Rua Mouzinho de Albuquerque", "Rotunda Creche",
    "Bombeiros", "Escola Fernão do Pó", "Rotunda do Hotel Comendador",
    "Sobral do Parelhão", "Santuário - Bom Jesus do Carvalhal", "A dos Ruivos",
    "Barrocalvo", "Casal Queijo", "Salgueiro", "Rossio do Carvalhal",
    "Carvalhal", "Santuário - Bom Jesus do Carvalhal", "Sobral do Parelhão",
    "Rotunda do Hotel Comendador", "Escola Fernão do Pó", "Bombeiros",
    "Rotunda Creche", "Rua Mouzinho de Albuquerque", "Terminal Rodoviário",
]
PER_SALG_OFF = [0, 1, 2, 3, 4, 5, 9, 11, 15, 20, 23, 26, 28, 30, 32, 34, 35,
                36, 37, 38, 39, 40]
PER_URB_STOPS = [
    "Terminal Rodoviário", "Mercado Municipal", "Largo da Igreja",
    "Rua José Veríssimo Duarte", "Turismo / Câmara Municipal",
    "Rotunda do Hotel Comendador", "Rua Dr. Henrique Coimbra",
    "Centro de Saúde", "Rotunda do C.S.P. do Bombarral", "Centro Escolar",
    "Piscina Municipal", "Escola Fernão do Pó", "Rua da Misericórdia",
    "Largo da Igreja", "Praça da República", "Bombeiros", "Rotunda da Creche",
    "Cemitério do Bombarral", "Avenida V. Pereira Conceição",
    "Rua Mouzinho de Albuquerque", "Terminal Rodoviário",
]
PER_URB_OFF = [0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19,
               20, 22, 23]
PER_URB_STARTS = ["08:00", "08:35", "09:10", "09:45", "12:30", "13:05",
                  "13:30", "14:05", "16:30", "17:05", "17:40", "18:05"]
PER_VALE_STOPS = ["Terminal Rodoviário", "Vale Covo", "Cintrão", "Terminal Rodoviário"]
PER_VALE_OFF = [0, 4, 7, 10]
PER_VALE_STARTS = ["08:25", "09:00", "09:35", "12:55", "13:55", "16:55", "17:30", "18:30"]
BOMBARRAL_MANUAL = {
    "Terminal Rodoviário": (39.26607, -9.15519),
    "Mercado Municipal": (39.27040, -9.15602),
    "Largo da Igreja": (39.27076, -9.15862),
    "Rua José Veríssimo Duarte": (39.27020, -9.15800),
    "Turismo / Câmara Municipal": (39.27120, -9.16098),
    "Rotunda do Hotel Comendador": (39.27393, -9.15472),
    "Rua Dr. Henrique Coimbra": (39.27300, -9.15200),
    "Centro de Saúde": (39.27200, -9.15000),
    "Rotunda do C.S.P. do Bombarral": (39.27020, -9.15000),
    "Centro Escolar": (39.26947, -9.16248),
    "Piscina Municipal": (39.26750, -9.15900),
    "Escola Fernão do Pó": (39.26650, -9.15600),
    "Rua da Misericórdia": (39.26700, -9.16000),
    "Praça da República": (39.26850, -9.16150),
    "Bombeiros": (39.26900, -9.16200),
    "Rotunda da Creche": (39.26850, -9.16400),
    "Cemitério do Bombarral": (39.26400, -9.16500),
    "Avenida V. Pereira Conceição": (39.26500, -9.16100),
    "Rua Mouzinho de Albuquerque": (39.26550, -9.15700),
    "Vale Covo": (39.25630, -9.17117),
    "Cintrão": (39.25800, -9.17600),
    "Rua Mouzinho de Albuquerque": (39.26550, -9.15700),
    "Paúl / Delgada": (39.29470, -9.16213),
    "Delgada - Centro": (39.30000, -9.16000),
    "São Mamede": (39.30300, -9.14800),
    "Rolica": (39.30260, -9.13700),
    "Pó": (39.30800, -9.13300),
    "Columbeira": (39.30706, -9.19384),
    "Azambujeira dos Carros": (39.32000, -9.18000),
    "Baraçais": (39.29190, -9.16664),
    "Sobral do Parelhão": (39.28206, -9.14630),
    "Santuário - Bom Jesus do Carvalhal": (39.28303, -9.13606),
    "A dos Ruivos": (39.28088, -9.11723),
    "Barrocalvo": (39.29945, -9.10644),
    "Casal Queijo": (39.30457, -9.11188),
    "Salgueiro": (39.30930, -9.12338),
    "Rossio do Carvalhal": (39.30137, -9.13343),
    "Carvalhal": (39.28890, -9.13137),
}

# =============================================================== LOURINHÃ
# 265-107-Rodoviaria-do-Oeste-Dinobus_HORARIO-DIGITAL.pdf (in force 22/09/2025)
# 12 weekday trips.  Marteleira - Piscinas is only served on trips 2-6
# (columns with +39 min end time); other trips skip it (+30 min end time).
DIN_STOPS = [
    "Centro Coordenador Transportes Lourinhã",
    "Estádio Municipal - Academia Sénior", "Rua Raúl Gomes Ferreira",
    "Segurança Social", "Rua Francisco Rocha",
    "Estacionamento - João das Regras (sentido Centro)",
    "R. Machado Santos \"Quinta Santa Catarina\"", "EB1 / JI Lourinhã",
    "Praça Coronel António Maria Batista", "Centro de Saúde",
    "Câmara Municipal / A.M.A.L.", "Tribunal", "Posto de Turismo",
    "Av. António José de Almeida*", "Campo da Feira (sentido Peniche)",
    "Zona Comercial (Supermercados)", "Campo da Feira (sentido Lourinhã)",
    "Jardim Nossa Senhora dos Anjos", "Cemitério",
    "R. Dr. Adriano Franco (Cruz. R. do Moinho)",
    "Estacionamento - João das Regras (sentido Marteleira)",
    "R. de Angola (antes da Rotunda)", "Marteleira - Piscinas",
    "Centro Coordenador Transportes Lourinhã",
]
DIN_OFF = [0, 2, 3, 5, 6, 8, 9, 10, 11, 13, 15, 16, 17, 18, 19, 20, 21, 22,
           24, 25, 26, 27]
DIN_STARTS = ["08:00", "08:30", "09:15", "10:00", "11:50", "12:35", "13:20",
              "13:55", "16:30", "17:00", "17:30", "18:00"]
DIN_MARTELEIRA_COLS = {1, 2, 3, 4, 5}  # zero-based columns 2-6
LOURINHA_MANUAL = {
    "Centro Coordenador Transportes Lourinhã": (39.24060, -9.31540),
    "Estádio Municipal - Academia Sénior": (39.23975, -9.30849),
    "Rua Raúl Gomes Ferreira": (39.23900, -9.31100),
    "Segurança Social": (39.23800, -9.31300),
    "Rua Francisco Rocha": (39.23720, -9.31300),
    "Estacionamento - João das Regras (sentido Centro)": (39.23820, -9.31460),
    "R. Machado Santos \"Quinta Santa Catarina\"": (39.23760, -9.31150),
    "EB1 / JI Lourinhã": (39.24000, -9.31450),
    "Praça Coronel António Maria Batista": (39.24150, -9.31550),
    "Centro de Saúde": (39.24280, -9.31650),
    "Câmara Municipal / A.M.A.L.": (39.24250, -9.31720),
    "Tribunal": (39.24180, -9.31800),
    "Posto de Turismo": (39.24100, -9.31700),
    "Av. António José de Almeida*": (39.24050, -9.31600),
    "Campo da Feira (sentido Peniche)": (39.24350, -9.31480),
    "Zona Comercial (Supermercados)": (39.24400, -9.31420),
    "Campo da Feira (sentido Lourinhã)": (39.24320, -9.31540),
    "Jardim Nossa Senhora dos Anjos": (39.24480, -9.31650),
    "Cemitério": (39.24600, -9.31750),
    "R. Dr. Adriano Franco (Cruz. R. do Moinho)": (39.24550, -9.31900),
    "Estacionamento - João das Regras (sentido Marteleira)": (39.23880, -9.31400),
    "R. de Angola (antes da Rotunda)": (39.23780, -9.31450),
    "Marteleira - Piscinas": (39.24620, -9.30720),
}

# =============================================================== ÓBIDOS
# obi_inverno2026_2027.pdf (OBI, 7 Sep 2026 - 30 Jun 2027, weekdays)
OBIDOS_MANUAL = {
    "Óbidos (Vila)": (39.35914, -9.15741),
    "Óbidos": (39.35914, -9.15741),
    "Óbidos (Piscinas)": (39.35219, -9.15843),
    "Óbidos (Centro de Saúde)": (39.35433, -9.15640),
    "Óbidos (Santa Iria)": (39.35980, -9.16200),
    "Óbidos (Rua da Estação-Poente)": (39.35880, -9.16020),
    "Capeleira": (39.34085, -9.14844),
    "Capeleira (ARCACEN)": (39.34085, -9.14844),
    "Usseira (Rua Manuel Teotónio)": (39.32741, -9.15590),
    "Usseira (Café Rua Principal)": (39.32700, -9.15500),
    "Usseira (Frutifrio)": (39.32780, -9.15640),
    "Usseira (Junta Freguesia)": (39.32740, -9.15500),
    "Usseira (Centro de Convívio)": (39.32720, -9.15400),
    "Pinhal (Centro de Convívio)": (39.35708, -9.16273),
    "Pinhal (Rua da Pegada)": (39.35407, -9.16268),
    "Pinhal (Cruzeiro)": (39.35600, -9.16200),
    "A-da-Gorda (Escola Primária-E.N.)": (39.34536, -9.17263),
    "A-da-Gorda (Apeadeiro)": (39.34391, -9.16944),
    "A-da-Gorda (Escola Primária, E.N.)": (39.34536, -9.17263),
    "A-da-Gorda (E.N. 1114-Semáforos)": (39.34420, -9.16860),
    "A-da-Gorda (Escola)": (39.34536, -9.17263),
    "Sobral da Lagoa (Centro de Convívio)": (39.35074, -9.18547),
    "Amoreira (Rua do Jaboé-Mina)": (39.34201, -9.20483),
    "Amoreira (Inspeções)": (39.34300, -9.20350),
    "Amoreira (E.N. 1114-Farmácia)": (39.34260, -9.20412),
    "Olho Marinho (Centro de Convívio)": (39.33043, -9.23346),
    "Olho Marinho (Farmácia)": (39.33100, -9.23200),
    "Olho Marinho (Caixa Agrícola)": (39.33060, -9.23300),
    "Olho Marinho (Caixa Agícola)": (39.33060, -9.23300),
    "Olho Marinho (E.N. 114-Cruzamento)": (39.34005, -9.22912),
    "Olho Marinho (Armazém)": (39.33080, -9.23380),
    "Carvalhal (Largo do Jogo)": (39.33300, -9.17600),
    "Carregal (Largo do Jogo)": (39.38134, -9.18186),
    "Carregal (Estrada Nova/Depósito Água)": (39.38100, -9.18050),
    "Arelho (Centro de Convívio)": (39.38426, -9.18658),
    "Tentadeiro": (39.37205, -9.17099),
    "Trás-do-Outeiro (Cemitério)": (39.38501, -9.17349),
    "Trás-do-Outeiro (Associação)": (39.38576, -9.16430),
    "Trás-do-Outeiro (Vale Florido)": (39.38550, -9.16550),
    "Bairro Sra. da Luz (Largo)": (39.38629, -9.15684),
    "Bairro Sra. da Luz (Centro de Convívio)": (39.38476, -9.15622),
    "Casais da Avarela": (39.38176, -9.15808),
    "Casais da Areia": (39.35200, -9.12800),
    "Quinta do Carvalhedo (Entroncamento E.N.115)": (39.35621, -9.09106),
    "Quinta do Carvalhedo (Entroncamento Rua da Igreja-Estrada Lagoa)": (39.35640, -9.08850),
    "Quinta do Carvalhedo (Sabinos)": (39.35600, -9.08600),
    "Sancheira Pequena (Rua Principal)": (39.34574, -9.07562),
    "Sancheira Grande (Rua Direita)": (39.33986, -9.07895),
    "Sancheira Grande (Centro de Convívio)": (39.34531, -9.08325),
    "Sancheira Grande (Largo Espírito Santo)": (39.34500, -9.08200),
    "A-dos-Negros (ADSFAN)": (39.34980, -9.11075),
    "A-dos-Negros (Junta Freguesia)": (39.34900, -9.11200),
    "A-dos-Negros (Rua Principal)": (39.34850, -9.11250),
    "A-dos-Negros (Igreja)": (39.34800, -9.11300),
    "A-dos-Negros (Cruzamento Ponte)": (39.35000, -9.10900),
    "Areirinha (Centro de Convívio)": (39.33088, -9.09622),
    "Gracieira (Louriçal)": (39.32924, -9.12180),
    "Gracieira (Associação)": (39.33779, -9.12115),
    "Gracieira (Escola)": (39.33800, -9.12050),
    "Alvito": (39.35139, -9.11470),
    "Gaeiras (Centro de Convívio)": (39.37423, -9.12909),
    "Gaeiras (Rua do Coxo da Olaria)": (39.37538, -9.12472),
    "Alto das Gaeiras (Entroncamento Quinta da Marquesa N115)": (39.37600, -9.12200),
    "N8 (Cenfim)": (39.36800, -9.13800),
    "Casal Zambujeiro (Recheio)": (39.36400, -9.14500),
    "Vau (Centro de Convívio)": (39.36407, -9.21117),
    "Vau (Rua 1.º Maio - Rotunda)": (39.36450, -9.21000),
    "Vau (Junta Freguesia)": (39.36480, -9.20900),
    "Vau (Rua Fundadores da Freguesia)": (39.36520, -9.20800),
}


# ============================================================== network dicts
NETWORKS = [
    {
        "code": "PEN", "city": "Peniche", "stop_prefix": "OU_PEN_",
        "bbox": (39.34, -9.42, 39.42, -9.35), "center": (39.36030, -9.37507),
        "manual": PENICHE_MANUAL,
        "routes": [{
            "id": "OU_PEN_URBANA", "short": "PenUrb",
            "long": "Circuito Urbano de Peniche",
            "stops": PENICHE_STOPS,
            "trips": [{"service": "UTIL", "times": row.split()}
                      for row in PENICHE_TIMES],
        }],
    },
    {
        "code": "CHI", "city": "Alcobaça", "stop_prefix": "OU_CHI_",
        "bbox": (39.50, -9.05, 39.62, -8.90), "center": (39.55203, -8.97637),
        "manual": ALCOBACA_MANUAL,
        "routes": [
            {"id": "OU_CHI_PEDRO_ALJ", "short": "ChiPedA",
             "long": "CHITA Linha Pedro — Alcobaça — Aljubarrota / Évora de Alcobaça / Maiorga",
             "stops": CHI_PEDRO_ALJ_STOPS,
             "trips": offset_trips(CHI_PEDRO_ALJ_STARTS, CHI_PEDRO_ALJ_OFF, CHI_PEDRO_ALJ_SVC)},
            {"id": "OU_CHI_PEDRO_BAR", "short": "ChiPedB",
             "long": "CHITA Linha Pedro — Alcobaça e Vestiaria — Bárrio",
             "stops": CHI_PEDRO_BAR_STOPS,
             "trips": offset_trips(CHI_PEDRO_BAR_STARTS, CHI_PEDRO_BAR_OFF, CHI_PEDRO_BAR_SVC)},
            {"id": "OU_CHI_INES", "short": "ChiInes",
             "long": "CHITA Linha Inês — Circuito Cidade de Alcobaça",
             "stops": CHI_INES_STOPS,
             "trips": offset_trips(CHI_INES_STARTS, CHI_INES_OFF, CHI_INES_SVC)},
        ],
    },
    {
        "code": "PER", "city": "Bombarral", "stop_prefix": "OU_PER_",
        "bbox": (39.24, -9.21, 39.33, -9.07), "center": (39.26607, -9.15519),
        "manual": BOMBARRAL_MANUAL,
        "routes": [
            {"id": "OU_PER_PO", "short": "PerPo",
             "long": "e...peras — Circuito Pó (Bombarral)",
             "stops": PER_PO_STOPS,
             "trips": offset_trips(["10:15", "15:30"], PER_PO_OFF, ["UTIL", "UTIL"])},
            {"id": "OU_PER_SALGUEIRO", "short": "PerSalg",
             "long": "e...peras — Circuito Salgueiro (Bombarral)",
             "stops": PER_SALG_STOPS,
             "trips": offset_trips(["10:15", "15:30"], PER_SALG_OFF, ["TUE_FRI", "TUE_FRI"])},
            {"id": "OU_PER_URBANO", "short": "PerUrb",
             "long": "e...peras — Circuito Urbano do Bombarral",
             "stops": PER_URB_STOPS,
             "trips": offset_trips(PER_URB_STARTS, PER_URB_OFF, ["UTIL"] * len(PER_URB_STARTS))},
            {"id": "OU_PER_VALE_COVO", "short": "PerVale",
             "long": "e...peras — Circuito Vale Covo (Bombarral)",
             "stops": PER_VALE_STOPS,
             "trips": offset_trips(PER_VALE_STARTS, PER_VALE_OFF, ["UTIL"] * len(PER_VALE_STARTS))},
        ],
    },
    {
        "code": "DIN", "city": "Lourinhã", "stop_prefix": "OU_DIN_",
        "bbox": (39.20, -9.35, 39.32, -9.25), "center": (39.24060, -9.31540),
        "manual": LOURINHA_MANUAL,
        "routes": [{
            "id": "OU_DINOBUS", "short": "Lour1",
            "long": "Dinobus — Mobilidade + Lourinhã (circuito urbano)",
            "stops": DIN_STOPS,
            "trips": [],
        }],
    },
]


def _dinobus_trips():
    trips = []
    for col, start in enumerate(DIN_STARTS):
        offs = list(DIN_OFF) + [None, None]
        if col in DIN_MARTELEIRA_COLS:
            offs[22] = 33
            offs[23] = 39
        else:
            offs[22] = None
            offs[23] = 30
        trips.append({"start": start, "offsets": offs, "service": "UTIL"})
    return trips


NETWORKS[3]["routes"][0]["trips"] = _dinobus_trips()

# Óbidos routes (14 trips)
OBI_ROUTES = [
    {
        "id": "OU_OBI_SEG_1", "short": "ObiSeg1",
        "long": "OBI — Óbidos — Capeleira — Usseira — Pinhal — Sobral da Lagoa — Amoreira — Olho Marinho — Óbidos (segundas)",
        "trips": [
            ("OBI_MON", [("Óbidos (Vila)", "09:00"), ("Capeleira (ARCACEN)", "09:05"),
                         ("Usseira (Rua Manuel Teotónio)", "09:15"), ("Usseira (Café Rua Principal)", "09:17"),
                         ("Usseira (Frutifrio)", "09:20"), ("Pinhal (Centro de Convívio)", "09:25"),
                         ("Pinhal (Rua da Pegada)", "09:27"), ("A-da-Gorda (Escola Primária-E.N.)", "09:31"),
                         ("Sobral da Lagoa (Centro de Convívio)", "09:41"), ("Amoreira (Rua do Jaboé-Mina)", "09:51"),
                         ("Olho Marinho (Centro de Convívio)", "09:56"), ("Óbidos (Piscinas)", "10:10")]),
            ("OBI_MON", [("Óbidos (Piscinas)", "12:00"), ("Olho Marinho (Centro de Convívio)", "12:15"),
                         ("Amoreira (Rua do Jaboé-Mina)", "12:20"), ("Sobral da Lagoa (Centro de Convívio)", "12:30"),
                         ("A-da-Gorda (Escola Primária-E.N.)", "12:40"), ("Usseira (Frutifrio)", "12:46"),
                         ("Usseira (Café Rua Principal)", "12:49"), ("Usseira (Rua Manuel Teotónio)", "12:52"),
                         ("Capeleira (ARCACEN)", "13:02"), ("Pinhal (Centro de Convívio)", "13:06"),
                         ("Óbidos (Vila)", "13:09")]),
        ],
    },
    {
        "id": "OU_OBI_SEG_2", "short": "ObiSeg2",
        "long": "OBI — Óbidos — Olho Marinho — Óbidos (segundas)",
        "trips": [
            ("OBI_MON", [("Óbidos (Centro de Saúde)", "13:50"), ("A-da-Gorda (Escola Primária-E.N.)", "13:53"),
                         ("A-da-Gorda (Apeadeiro)", "13:55"), ("Olho Marinho (Farmácia)", "14:00"),
                         ("Olho Marinho (Caixa Agrícola)", "14:02"), ("Olho Marinho (E.N. 114-Cruzamento)", "14:04"),
                         ("Amoreira (Rua do Jaboé-Mina)", "14:08"), ("A-da-Gorda (Apeadeiro)", "14:12"),
                         ("Óbidos (Piscinas)", "14:25"), ("Óbidos (Centro de Saúde)", "14:30")]),
            ("OBI_MON", [("Óbidos (Centro de Saúde)", "16:30"), ("Óbidos (Piscinas)", "16:32"),
                         ("A-da-Gorda (Apeadeiro)", "16:37"), ("Amoreira (Rua do Jaboé-Mina)", "16:40"),
                         ("Olho Marinho (E.N. 114-Cruzamento)", "16:45"), ("Olho Marinho (Caixa Agrícola)", "16:47"),
                         ("Olho Marinho (Farmácia)", "16:50"), ("A-da-Gorda (Apeadeiro)", "17:00"),
                         ("A-da-Gorda (Escola Primária-E.N.)", "17:02"), ("Óbidos (Centro de Saúde)", "17:05")]),
        ],
    },
    {
        "id": "OU_OBI_SEG_3", "short": "ObiSeg3",
        "long": "OBI — Óbidos — Capeleira — Sobral — Pinhal — Óbidos (segundas)",
        "trips": [
            ("OBI_MON", [("Óbidos (Piscinas)", "14:32"), ("Óbidos (Santa Iria)", "14:33"),
                         ("Capeleira", "14:36"), ("Usseira (Rua Manuel Teotónio)", "14:46"),
                         ("Usseira (Café Rua Principal)", "14:48"), ("Usseira (Frutifrio)", "14:51"),
                         ("Sobral da Lagoa (Centro de Convívio)", "15:01"), ("A-da-Gorda (Escola Primária-E.N.)", "15:11"),
                         ("Pinhal (Rua da Pegada)", "15:15"), ("Pinhal (Centro de Convívio)", "15:17"),
                         ("Óbidos (Piscinas)", "15:20")]),
            ("OBI_MON", [("Óbidos (Piscinas)", "17:10"), ("Pinhal (Centro de Convívio)", "17:13"),
                         ("Pinhal (Rua da Pegada)", "17:15"), ("A-da-Gorda (Escola Primária-E.N.)", "17:19"),
                         ("Sobral da Lagoa (Centro de Convívio)", "17:29"), ("Usseira (Frutifrio)", "17:39"),
                         ("Usseira (Café Rua Principal)", "17:42"), ("Usseira (Rua Manuel Teotónio)", "17:44"),
                         ("Capeleira", "17:54"), ("Óbidos (Santa Iria)", "17:57"),
                         ("Óbidos (Piscinas)", "17:58")]),
        ],
    },
    {
        "id": "OU_OBI_TER_QUI", "short": "ObiTerQ",
        "long": "OBI — Óbidos — A-dos-Negros — Gaeiras — Óbidos (terças e quintas)",
        "trips": [
            ("OBI_TUE_THU", [("Óbidos", "09:00"), ("Casais da Areia", "09:07"),
                             ("Quinta do Carvalhedo (Entroncamento E.N.115)", "09:10"),
                             ("Quinta do Carvalhedo (Entroncamento Rua da Igreja-Estrada Lagoa)", "09:12"),
                             ("Quinta do Carvalhedo (Sabinos)", "09:13"), ("Sancheira Pequena (Rua Principal)", "09:20"),
                             ("Sancheira Grande (Rua Direita)", "09:22"), ("Sancheira Grande (Centro de Convívio)", "09:24"),
                             ("Sancheira Grande (Largo Espírito Santo)", "09:26")]),
            ("OBI_TUE_THU", [("Sancheira Grande (Largo Espírito Santo)", "13:28"),
                             ("Sancheira Grande (Centro de Convívio)", "13:32"), ("Sancheira Grande (Rua Direita)", "13:34"),
                             ("Sancheira Pequena (Rua Principal)", "13:36"), ("Quinta do Carvalhedo (Sabinos)", "13:38"),
                             ("Quinta do Carvalhedo (Entroncamento Rua da Igreja-Estrada Lagoa)", "13:45"),
                             ("Quinta do Carvalhedo (Entroncamento E.N.115)", "13:47"),
                             ("Casais da Areia", "13:50"), ("Óbidos", "13:57")]),
            ("OBI_TUE_THU", [("A-dos-Negros (ADSFAN)", "09:30"), ("A-dos-Negros (Junta Freguesia)", "09:33"),
                             ("A-dos-Negros (Rua Principal)", "09:35"), ("A-dos-Negros (Igreja)", "09:40"),
                             ("Areirinha (Centro de Convívio)", "09:45"), ("Gracieira (Louriçal)", "09:50"),
                             ("Gracieira (Associação)", "09:52"), ("Gracieira (Escola)", "09:54"),
                             ("A-dos-Negros (Cruzamento Ponte)", "10:00"), ("Alvito", "10:05"),
                             ("Gaeiras (Centro de Convívio)", "10:08"), ("Gaeiras (Rua do Coxo da Olaria)", "10:13"),
                             ("Alto das Gaeiras (Entroncamento Quinta da Marquesa N115)", "10:16"),
                             ("N8 (Cenfim)", "10:19"), ("Casal Zambujeiro (Recheio)", "10:22"),
                             ("Óbidos (Piscinas)", "10:32")]),
            ("OBI_TUE_THU", [("Óbidos (Piscinas)", "12:30"), ("Casal Zambujeiro (Recheio)", "12:40"),
                             ("N8 (Cenfim)", "12:43"),
                             ("Alto das Gaeiras (Entroncamento Quinta da Marquesa N115)", "12:46"),
                             ("Gaeiras (Rua do Coxo da Olaria)", "12:49"), ("Gaeiras (Centro de Convívio)", "12:54"),
                             ("Alvito", "12:57"), ("A-dos-Negros (Cruzamento Ponte)", "13:02"),
                             ("Gracieira (Escola)", "13:06"), ("Gracieira (Associação)", "13:08"),
                             ("Gracieira (Louriçal)", "13:10"), ("Areirinha (Centro de Convívio)", "13:15"),
                             ("A-dos-Negros (Igreja)", "13:20"), ("A-dos-Negros (Rua Principal)", "13:25"),
                             ("A-dos-Negros (Junta Freguesia)", "13:27"), ("A-dos-Negros (ADSFAN)", "13:30")]),
        ],
    },
    {
        "id": "OU_OBI_QUA_1", "short": "ObiQua1",
        "long": "OBI — Óbidos — Usseira — A-da-Gorda — Amoreira — Vau — Óbidos (quartas)",
        "trips": [
            ("OBI_WED", [("Óbidos (Vila)", "13:15"), ("Usseira (Frutifrio)", "13:25"),
                         ("Usseira (Junta Freguesia)", "13:27"), ("Usseira (Centro de Convívio)", "13:35"),
                         ("Capeleira (ARCACEN)", "13:40"), ("Óbidos (Vila)", "13:45"),
                         ("Amoreira (Inspeções)", "14:00"), ("Vau (Rua Fundadores da Freguesia)", "14:10"),
                         ("Vau (Junta Freguesia)", "14:12"), ("Vau (Rua 1.º Maio - Rotunda)", "14:14"),
                         ("Vau (Centro de Convívio)", "14:16"), ("A-da-Gorda (Escola Primária, E.N.)", "14:26"),
                         ("Óbidos (Piscinas)", "14:36")]),
            ("OBI_WED", [("Óbidos (Piscinas)", "16:35"), ("A-da-Gorda (Escola Primária, E.N.)", "16:45"),
                         ("Vau (Centro de Convívio)", "16:47"), ("Vau (Rua 1.º Maio - Rotunda)", "16:52"),
                         ("Vau (Junta Freguesia)", "17:02"), ("Vau (Rua Fundadores da Freguesia)", "17:07"),
                         ("Amoreira (Inspeções)", "17:10"), ("Óbidos (Vila)", "17:20"),
                         ("Capeleira (ARCACEN)", "17:22"), ("Usseira (Centro de Convívio)", "17:24"),
                         ("Usseira (Junta Freguesia)", "17:26"), ("Usseira (Frutifrio)", "17:36"),
                         ("Óbidos (Vila)", "17:46")]),
        ],
    },
    {
        "id": "OU_OBI_QUA_2", "short": "ObiQua2",
        "long": "OBI — Óbidos — Bairro Sra. da Luz — Arelho — Óbidos (quartas)",
        "trips": [
            ("OBI_WED", [("Óbidos (Piscinas)", "14:36"), ("Óbidos (Vila)", "14:38"),
                         ("Tentadeiro", "14:40"), ("Carregal (Largo do Jogo)", "14:42"),
                         ("Arelho (Centro de Convívio)", "14:45"), ("Carregal (Estrada Nova/Depósito Água)", "14:50"),
                         ("Trás-do-Outeiro (Cemitério)", "14:52"), ("Trás-do-Outeiro (Associação)", "14:54"),
                         ("Trás-do-Outeiro (Vale Florido)", "14:57"), ("Bairro Sra. da Luz (Largo)", "15:00"),
                         ("Bairro Sra. da Luz (Centro de Convívio)", "15:03"), ("Casais da Avarela", "15:06"),
                         ("Óbidos (Rua da Estação-Poente)", "15:11"), ("Óbidos (Vila)", "15:15"),
                         ("Óbidos (Piscinas)", "15:15")]),
            ("OBI_WED", [("Óbidos (Piscinas)", "17:46"), ("Óbidos (Vila)", "17:48"),
                         ("Tentadeiro", "17:50"), ("Carregal (Largo do Jogo)", "17:52"),
                         ("Arelho (Centro de Convívio)", "17:54"), ("Carregal (Estrada Nova/Depósito Água)", "17:56"),
                         ("Trás-do-Outeiro (Cemitério)", "18:00"), ("Trás-do-Outeiro (Associação)", "18:02"),
                         ("Trás-do-Outeiro (Vale Florido)", "18:05"), ("Bairro Sra. da Luz (Largo)", "18:10"),
                         ("Bairro Sra. da Luz (Centro de Convívio)", "18:13"), ("Casais da Avarela", "18:17"),
                         ("Óbidos (Rua da Estação-Poente)", "18:20"), ("Óbidos (Vila)", "18:22"),
                         ("Óbidos (Piscinas)", "18:25")]),
        ],
    },
    {
        "id": "OU_OBI_SEX", "short": "ObiSex",
        "long": "OBI — Óbidos — Bairro Sra. da Luz — Arelho — Óbidos (sextas)",
        "trips": [
            ("OBI_FRI", [("Óbidos (Vila)", "09:00"), ("Tentadeiro", "09:05"),
                         ("Carregal (Largo do Jogo)", "09:08"), ("Arelho (Centro de Convívio)", "09:10"),
                         ("Carregal (Estrada Nova/Depósito Água)", "09:12"), ("Trás-do-Outeiro (Cemitério)", "09:16"),
                         ("Trás-do-Outeiro (Associação)", "09:18"), ("Trás-do-Outeiro (Vale Florido)", "09:20"),
                         ("Bairro Sra. da Luz (Centro de Convívio)", "09:24"), ("Bairro Sra. da Luz (Largo)", "09:26"),
                         ("Casais da Avarela", "09:28"), ("Óbidos (Rua da Estação-Poente)", "09:31"),
                         ("Óbidos (Vila)", "09:33"), ("Amoreira (Rua do Jaboé-Mina)", "09:43"),
                         ("Olho Marinho (Caixa Agrícola)", "09:48"), ("Olho Marinho (Armazém)", "09:50"),
                         ("Amoreira (E.N. 1114-Farmácia)", "09:55"), ("A-da-Gorda (E.N. 1114-Semáforos)", "10:00"),
                         ("Óbidos (Piscinas)", "10:05"), ("Óbidos (Vila)", "10:10")]),
            ("OBI_FRI", [("Óbidos (Vila)", "12:00"), ("Tentadeiro", "12:03"),
                         ("Carregal (Largo do Jogo)", "12:05"), ("Arelho (Centro de Convívio)", "12:07"),
                         ("Carregal (Estrada Nova/Depósito Água)", "12:10"), ("Trás-do-Outeiro (Cemitério)", "12:14"),
                         ("Trás-do-Outeiro (Associação)", "12:16"), ("Trás-do-Outeiro (Vale Florido)", "12:18"),
                         ("Bairro Sra. da Luz (Largo)", "12:22"), ("Bairro Sra. da Luz (Centro de Convívio)", "12:24"),
                         ("Casais da Avarela", "12:26"), ("Óbidos (Rua da Estação-Poente)", "12:30"),
                         ("Óbidos (Vila)", "12:32"), ("A-da-Gorda (Escola)", "12:42"),
                         ("Amoreira (Rua do Jaboé-Mina)", "12:47"), ("Olho Marinho (Caixa Agrícola)", "12:52"),
                         ("Olho Marinho (Armazém)", "12:54"), ("Amoreira (E.N. 1114-Farmácia)", "12:58"),
                         ("A-da-Gorda (E.N. 1114-Semáforos)", "13:03"), ("Óbidos (Vila)", "13:08")]),
        ],
    },
]

# turn Óbidos explicit trips into build format
for r in OBI_ROUTES:
    stops = []
    seen = set()
    trips = []
    for svc, items in r["trips"]:
        st = []
        for name, tm in items:
            if name not in seen:
                stops.append(name)
                seen.add(name)
            st.append((name, tm))
        trips.append({"service": svc, "times_map": st})
    r["stops"] = stops
    r["trips_fmt"] = trips

# Build helper: store stops as union list and per-trip full times with None
def _obi_routes_build():
    out = []
    for r in OBI_ROUTES:
        stops = r["stops"]
        trips = []
        for tr in r["trips_fmt"]:
            trips.append({"service": tr["service"],
                          "stops_times": tr["times_map"]})
        out.append({"id": r["id"], "short": r["short"], "long": r["long"],
                    "stops": stops, "trips": trips})
    return out


NETWORKS.append({
    "code": "OBI", "city": "Óbidos", "stop_prefix": "OU_OBI_",
    "bbox": (39.31, -9.26, 39.43, -9.08), "center": (39.35914, -9.15741),
    "manual": OBIDOS_MANUAL,
    "routes": _obi_routes_build(),
})

# =============================================================== NAZARÉ (ONDA)
# nazare_onda_v2.pdf (ONDA Nazaré, "265-112 — HORÁRIOS DIGITAIS", criado
# 26/01/2026; todas as tabelas indicam "Entrada em vigor dia 01 de Fevereiro
# de 2026"). O PDF tem as tabelas em imagem/raster; as horas foram transcritas
# por inspeção visual às 440 dpi e conferidas coluna a coluna. Legenda:
#   - Linhas 1, 2 e 3: dias úteis (2.ª a 6.ª feira, exceto feriados).
#   - Linha 4: Sábados, Domingos e Feriados. Duas colunas (13:25 e 19:30)
#     estão assinaladas a verde "Efetua-se 15/07 a 15/09" (só verão).
#     As células azuis indicam: "No horário de verão, a partir da carreira das
#     14:55, a saída do Interface não passa pela Praça Dr Manuel Arriaga."
#     Modelou-se o horário de verão legal (Europe/Lisbon: último domingo de
#     março a último domingo de outubro) com viagens próprias sem essa paragem
#     a partir das 14:55.

NAZ_STOPS = [
    "Interface | Terminal", "Mercado", "Praça Dr Manuel Arriaga", "Bombeiros",
    "Pedralva", "Externato", "Amadeu Gaudêncio", "Zona Comercial",
    "Sítio | Praça Vasco da Gama | Santuário",
    "Pederneira | Miradouro | Cercina", "Cooperativa", "Nova Nazaré",
    "Camarção", "Camping", "Fanhais | Centro | Saída",
    "Fanhais | Centro", "Fanhais | Saída", "Porto de Pesca",
]

NAZ_MANUAL = {
    "Interface | Terminal": (39.59672, -9.06898),          # STePP 2024 — NAZARÉ (TERMINAL)
    "Mercado": (39.59887, -9.07059),                       # STePP 2024 — NAZARÉ (MERCADO)
    "Praça Dr Manuel Arriaga": (39.60090, -9.07345),       # STePP 2024 — NAZARÉ (PÇ.MANARRIAGA)
    "Bombeiros": (39.60079, -9.06839),                     # STePP 2024 — NAZARÉ (BOMBEIROS)
    "Pedralva": (39.60042, -9.06657),                      # OSM/Nominatim — Parque da Pedralva (aprox.)
    "Externato": (39.60178, -9.06776),                     # STePP 2024 — NAZARÉ (EXTERNATO, N22)
    "Amadeu Gaudêncio": (39.60752, -9.06519),              # OSM/Nominatim — Rua da Olaria (aprox.)
    "Zona Comercial": (39.60860, -9.06720),                # APROXIMADA — sem resultado OSM exato
    "Sítio | Praça Vasco da Gama | Santuário": (39.60587, -9.07619),  # STePP 2024 — NAZARÉ (SANTUARIO)
    "Pederneira | Miradouro | Cercina": (39.59765, -9.06175),         # STePP 2024 — PEDERNEIRA (CERCINA)
    "Cooperativa": (39.59949, -9.06074),                   # STePP 2024 — PEDERNEIRA (COOPERATIVA)
    "Nova Nazaré": (39.60882, -9.05839),                   # STePP 2024 — NAZARÉ (NOVA NAZARÉ 1)
    "Camarção": (39.60530, -9.06310),                      # APROXIMADA — entre Externato e Nova Nazaré
    "Camping": (39.62006, -9.05618),                       # STePP 2024 — NAZARÉ (CAMPING V. PARAISO)
    "Fanhais | Centro | Saída": (39.62688, -8.99738),      # OSM/Nominatim — Fanhais (Centro)
    "Fanhais | Centro": (39.62688, -8.99738),              # OSM/Nominatim — Fanhais (Centro)
    "Fanhais | Saída": (39.62705, -8.99770),               # APROXIMADA — saída de Fanhais (~40 m)
    "Porto de Pesca": (39.58382, -9.07653),                # OSM/Nominatim — Porto de Pesca da Nazaré
}


def _naz_columns(rows, services):
    n = len(rows[0][1])
    assert len(services) == n, (len(services), n)
    trips = []
    for j in range(n):
        items = [(name, times[j]) for name, times in rows if times[j] not in ("-", "", None)]
        assert len(items) >= 2, (j, items)
        trips.append({"service": services[j], "stops_times": items})
    return trips


# Linha 1 — sentido Sítio (dias úteis, exceto feriados)
NAZ_L1_ROWS = [
    ("Interface | Terminal", ["08:55", "14:55", "17:55"]),
    ("Mercado", ["09:00", "15:00", "18:00"]),
    ("Praça Dr Manuel Arriaga", ["09:02", "15:02", "18:02"]),
    ("Bombeiros", ["09:04", "15:04", "18:04"]),
    ("Externato", ["09:07", "15:07", "18:07"]),
    ("Amadeu Gaudêncio", ["09:08", "15:08", "18:08"]),
    ("Zona Comercial", ["09:10", "15:10", "18:10"]),
    ("Sítio | Praça Vasco da Gama | Santuário", ["09:15", "15:15", "18:15"]),
    ("Amadeu Gaudêncio", ["09:19", "15:19", "18:19"]),
    ("Externato", ["09:20", "15:20", "-"]),
    ("Camarção", ["-", "-", "18:21"]),
    ("Cooperativa", ["-", "-", "18:23"]),
    ("Pederneira | Miradouro | Cercina", ["-", "-", "18:25"]),
    ("Bombeiros", ["09:22", "15:22", "18:27"]),
    ("Interface | Terminal", ["09:25", "15:25", "18:30"]),
]

# Linha 2 — sentido Pederneira (dias úteis, exceto feriados)
NAZ_L2_ROWS = [
    ("Interface | Terminal", ["07:55", "09:55", "11:25", "12:40", "14:10", "15:55", "17:05", "18:55", "19:55", "21:55"]),
    ("Mercado", ["08:00", "10:00", "11:30", "12:45", "14:15", "16:00", "17:10", "19:00", "20:00", "22:00"]),
    ("Praça Dr Manuel Arriaga", ["-", "10:02", "-", "-", "14:17", "-", "-", "-", "-", "-"]),
    ("Bombeiros", ["08:03", "10:04", "11:33", "12:48", "14:19", "16:03", "17:13", "19:03", "20:03", "22:03"]),
    ("Pedralva", ["08:05", "10:05", "11:35", "12:50", "14:20", "16:05", "17:15", "19:05", "20:05", "22:05"]),
    ("Pederneira | Miradouro | Cercina", ["08:10", "10:10", "11:40", "12:55", "14:25", "16:10", "17:20", "19:10", "20:10", "22:10"]),
    ("Cooperativa", ["08:15", "10:15", "11:45", "13:00", "14:30", "16:15", "17:25", "19:15", "20:15", "22:15"]),
    ("Nova Nazaré", ["08:17", "10:17", "11:47", "13:02", "14:32", "16:17", "17:27", "19:17", "20:17", "22:17"]),
    ("Camarção", ["08:18", "10:18", "11:48", "13:03", "14:33", "16:18", "17:28", "19:18", "20:18", "22:18"]),
    ("Zona Comercial", ["08:20", "10:20", "11:50", "13:05", "14:35", "16:20", "17:30", "19:20", "20:20", "22:20"]),
    ("Amadeu Gaudêncio", ["08:22", "10:22", "11:52", "13:07", "14:37", "16:22", "17:32", "19:22", "20:22", "22:23"]),
    ("Camarção", ["08:24", "10:24", "11:54", "13:09", "14:39", "16:24", "17:34", "19:24", "20:24", "22:24"]),
    ("Cooperativa", ["08:25", "10:25", "11:55", "13:10", "14:40", "16:25", "17:35", "19:25", "20:25", "22:25"]),
    ("Pederneira | Miradouro | Cercina", ["08:27", "10:27", "11:57", "13:12", "14:42", "16:27", "17:37", "19:27", "20:27", "22:27"]),
    ("Bombeiros", ["08:30", "10:30", "12:00", "13:15", "14:45", "16:30", "17:40", "19:30", "20:30", "22:30"]),
    ("Interface | Terminal", ["08:35", "10:35", "12:05", "13:20", "14:50", "16:35", "17:45", "19:35", "20:35", "22:35"]),
]

# Linha 3 — Porto de Abrigo – Sítio – Fanhais (dias úteis, exceto feriados)
NAZ_L3_ROWS = [
    ("Interface | Terminal", ["07:25", "08:40", "10:25", "12:05", "13:55", "16:55", "17:55"]),
    ("Mercado", ["07:30", "08:45", "10:30", "12:10", "14:00", "17:00", "18:00"]),
    ("Porto de Pesca", ["07:35", "08:50", "-", "12:15", "14:05", "17:05", "18:05"]),
    ("Bombeiros", ["07:38", "-", "10:32", "-", "14:10", "17:10", "18:08"]),
    ("Externato", ["07:39", "-", "10:33", "-", "14:11", "17:11", "18:09"]),
    ("Amadeu Gaudêncio", ["07:40", "-", "10:34", "-", "14:12", "17:12", "18:10"]),
    ("Sítio | Praça Vasco da Gama | Santuário", ["-", "-", "10:36", "-", "14:14", "17:14", "-"]),
    ("Zona Comercial", ["07:41", "-", "10:38", "-", "14:15", "17:15", "18:11"]),
    ("Fanhais | Centro | Saída", ["07:50", "-", "10:45", "-", "14:25", "17:25", "18:20"]),
    ("Camping", ["07:55", "-", "10:50", "-", "14:30", "17:30", "18:25"]),
    ("Zona Comercial", ["07:58", "-", "10:53", "-", "14:33", "17:33", "18:28"]),
    ("Amadeu Gaudêncio", ["08:00", "-", "10:55", "-", "14:34", "17:35", "18:30"]),
    ("Externato", ["08:02", "-", "10:56", "-", "14:38", "17:36", "18:32"]),
    ("Bombeiros", ["08:03", "-", "10:58", "-", "14:39", "17:37", "18:33"]),
    ("Interface | Terminal", ["08:05", "08:55", "11:00", "12:20", "14:40", "17:40", "18:35"]),
]

# Linha 4 — Circular Urbana (Sábados, Domingos e Feriados)
NAZ_L4_A_ROWS = [
    ("Interface | Terminal", ["07:25", "07:55", "08:55", "09:55", "11:25", "12:00", "12:40", "13:25"]),
    ("Mercado", ["07:30", "08:00", "09:00", "10:00", "11:30", "12:05", "12:45", "13:30"]),
    ("Praça Dr Manuel Arriaga", ["-", "-", "09:02", "10:02", "-", "-", "-", "-"]),
    ("Bombeiros", ["07:31", "08:02", "09:03", "10:03", "11:32", "12:06", "12:47", "13:31"]),
    ("Pedralva", ["-", "08:05", "-", "10:05", "11:35", "-", "12:50", "-"]),
    ("Externato", ["07:35", "-", "09:05", "-", "-", "12:10", "-", "13:35"]),
    ("Amadeu Gaudêncio", ["07:36", "-", "09:06", "-", "-", "12:11", "-", "13:36"]),
    ("Zona Comercial", ["07:38", "-", "-", "-", "-", "12:13", "-", "13:38"]),
    ("Sítio | Praça Vasco da Gama | Santuário", ["-", "-", "09:10", "-", "-", "-", "-", "-"]),
    ("Zona Comercial", ["-", "-", "09:15", "-", "-", "-", "-", "-"]),
    ("Pederneira | Miradouro | Cercina", ["-", "08:10", "-", "10:10", "11:40", "-", "12:55", "-"]),
    ("Cooperativa", ["-", "08:15", "-", "10:15", "11:45", "-", "13:00", "-"]),
    ("Nova Nazaré", ["-", "08:17", "09:16", "10:17", "11:47", "-", "13:02", "-"]),
    ("Camarção", ["-", "08:18", "09:17", "10:18", "11:48", "-", "13:03", "-"]),
    ("Camping", ["07:40", "-", "-", "-", "-", "12:15", "-", "13:40"]),
    ("Fanhais | Centro", ["07:45", "-", "-", "-", "-", "12:20", "-", "13:45"]),
    ("Fanhais | Saída", ["07:46", "-", "-", "-", "-", "12:21", "-", "13:46"]),
    ("Camping", ["07:50", "-", "-", "-", "-", "12:25", "-", "13:50"]),
    ("Zona Comercial", ["07:51", "08:20", "-", "10:20", "11:50", "12:26", "13:05", "13:51"]),
    ("Amadeu Gaudêncio", ["07:52", "08:21", "-", "10:22", "11:51", "12:27", "13:06", "13:52"]),
    ("Cooperativa", ["-", "-", "09:18", "-", "-", "-", "-", "-"]),
    ("Pederneira | Miradouro | Cercina", ["-", "-", "09:25", "-", "-", "-", "-", "-"]),
    ("Externato", ["07:53", "08:22", "-", "10:25", "11:52", "12:28", "13:07", "13:53"]),
    ("Bombeiros", ["07:54", "08:23", "09:30", "10:27", "11:53", "12:29", "13:08", "13:54"]),
    ("Interface | Terminal", ["07:55", "08:25", "09:35", "10:30", "11:55", "12:30", "13:10", "13:55"]),
]

NAZ_L4_B_ROWS = [
    ("Interface | Terminal", ["14:10", "14:55", "16:15", "17:55", "18:55", "19:30", "20:00", "21:55"]),
    ("Mercado", ["14:15", "15:00", "16:20", "18:00", "19:00", "19:35", "20:05", "22:00"]),
    ("Praça Dr Manuel Arriaga", ["14:17", "15:02", "16:22", "18:02", "19:02", "-", "20:07", "22:02"]),
    ("Bombeiros", ["14:18", "15:03", "16:23", "18:03", "19:03", "19:36", "20:08", "22:04"]),
    ("Pedralva", ["14:20", "-", "16:25", "18:05", "19:05", "-", "20:10", "22:06"]),
    ("Externato", ["-", "15:05", "-", "-", "-", "19:40", "-", "-"]),
    ("Amadeu Gaudêncio", ["-", "15:06", "-", "-", "-", "19:41", "-", "-"]),
    ("Zona Comercial", ["-", "-", "-", "-", "-", "19:43", "-", "-"]),
    ("Sítio | Praça Vasco da Gama | Santuário", ["-", "15:10", "-", "-", "-", "-", "-", "-"]),
    ("Zona Comercial", ["-", "15:15", "-", "-", "-", "-", "-", "-"]),
    ("Pederneira | Miradouro | Cercina", ["14:25", "-", "16:30", "18:10", "19:10", "-", "20:15", "22:11"]),
    ("Cooperativa", ["14:30", "-", "16:35", "18:15", "19:15", "-", "20:20", "22:16"]),
    ("Nova Nazaré", ["14:32", "15:16", "16:37", "18:17", "19:17", "-", "20:22", "22:18"]),
    ("Camarção", ["14:33", "15:17", "16:38", "18:18", "19:18", "-", "20:23", "22:19"]),
    ("Camping", ["-", "-", "-", "-", "-", "19:45", "-", "-"]),
    ("Fanhais | Centro", ["-", "-", "-", "-", "-", "19:50", "-", "-"]),
    ("Fanhais | Saída", ["-", "-", "-", "-", "-", "19:51", "-", "-"]),
    ("Camping", ["-", "-", "-", "-", "-", "19:55", "-", "-"]),
    ("Zona Comercial", ["14:35", "-", "16:40", "18:20", "19:20", "19:56", "20:25", "-"]),
    ("Amadeu Gaudêncio", ["14:37", "-", "16:42", "18:22", "19:22", "19:57", "20:27", "-"]),
    ("Cooperativa", ["-", "15:18", "-", "-", "-", "-", "-", "-"]),
    ("Pederneira | Miradouro | Cercina", ["-", "15:25", "-", "-", "-", "-", "-", "-"]),
    ("Externato", ["14:40", "-", "16:45", "18:25", "19:25", "19:58", "20:30", "22:21"]),
    ("Bombeiros", ["14:42", "15:30", "16:47", "18:27", "19:27", "19:59", "20:32", "22:23"]),
    ("Interface | Terminal", ["14:45", "15:35", "16:50", "18:30", "19:30", "20:00", "20:35", "22:25"]),
]


def _naz_l4_trips():
    trips = []
    # Bloco A: 7 viagens anuais + 1.ª viagem sazonal (13:25, 15/07–15/09)
    svcs_a = ["NAZ_FDS_FER"] * 8
    svcs_a[7] = "NAZ_VERAO_EXTRA"
    trips += _naz_columns(NAZ_L4_A_ROWS, svcs_a)
    # Bloco B: 14:10 anual; 14:55..21:55 (exceto 19:30 sazonal) têm variante
    # de horário de verão (sem Praça Dr Manuel Arriaga); 19:30 sazonal.
    n = 8
    for j, svc in enumerate(["NAZ_FDS_FER", "NAZ_FDS_FER", "NAZ_FDS_FER", "NAZ_FDS_FER",
                             "NAZ_FDS_FER", "NAZ_VERAO_EXTRA", "NAZ_FDS_FER", "NAZ_FDS_FER"]):
        winter_items = [(name, times[j]) for name, times in NAZ_L4_B_ROWS
                        if times[j] not in ("-", "", None)]
        assert len(winter_items) >= 2
        if j == 0 or j == 5:
            # 14:10 mantém a Praça em todo o ano; 19:30 sazonal não tem Praça
            trips.append({"service": svc, "stops_times": winter_items})
        else:
            trips.append({"service": "NAZ_FDS_FER_INV", "stops_times": winter_items})
            summer_items = [(name, tm) for name, tm in winter_items
                            if name != "Praça Dr Manuel Arriaga"]
            trips.append({"service": "NAZ_FDS_FER_VER", "stops_times": summer_items})
    return trips


NETWORKS.append({
    "code": "NAZ", "city": "Nazaré", "stop_prefix": "OU_NAZ_",
    "bbox": (39.57, -9.09, 39.64, -9.05), "center": (39.59673, -9.06898),
    "manual": NAZ_MANUAL,
    "routes": [
        {"id": "OU_NAZ_L1", "short": "NazL1",
         "long": "ONDA Nazaré — Linha 1 — Interface/Terminal – Sítio",
         "stops": NAZ_STOPS,
         "trips": _naz_columns(NAZ_L1_ROWS, ["NAZ_UTIL"] * 3)},
        {"id": "OU_NAZ_L2", "short": "NazL2",
         "long": "ONDA Nazaré — Linha 2 — Interface/Terminal – Pederneira",
         "stops": NAZ_STOPS,
         "trips": _naz_columns(NAZ_L2_ROWS, ["NAZ_UTIL"] * 10)},
        {"id": "OU_NAZ_L3", "short": "NazL3",
         "long": "ONDA Nazaré — Linha 3 — Porto de Abrigo – Sítio – Fanhais",
         "stops": NAZ_STOPS,
         "trips": _naz_columns(NAZ_L3_ROWS, ["NAZ_UTIL"] * 7)},
        {"id": "OU_NAZ_L4", "short": "NazL4",
         "long": "ONDA Nazaré — Linha 4 — Circular Urbana (Sábados, Domingos e Feriados)",
         "stops": NAZ_STOPS,
         "trips": _naz_l4_trips()},
    ],
})
