#!/usr/bin/env python3
"""Transcribed schedules from CIM Alto Minho public PDF timetables (29 Dec 2026).

All times are as printed in the PDFs, except where a PDF typo was corrected
(noted in `corrections` / `notes`).  Strings are the exact stop labels; the
builder canonicalises aliases in STOP_ALIASES.
"""

# service keys:
#   weekday_no_holiday     Mon-Fri, national holidays excluded
#   weekday_all_year       Mon-Fri, all year, national holidays excluded
#   weekday_no_august      Mon-Fri, not in August, national holidays excluded
#   weekday_school         Mon-Fri, approx. school period (Sep 1-Jun 30), holidays excluded
#   wednesday_school       Wednesdays, approx. school period, holidays excluded
#   saturday_no_holiday    Saturdays, national holidays excluded
#   daily_all_year         Every day, all year

ROUTES = []

def add(route_id, short_name, long_name, operator, pdf, version, date, notes, directions):
    ROUTES.append({
        "id": route_id, "short_name": short_name, "long_name": long_name,
        "operator": operator, "pdf": pdf, "version": version, "date": date,
        "notes": notes, "directions": directions,
    })

def d(route_id, headsign, stops, trips):
    return {"id": f"{route_id}_{len(trips)}", "headsign": headsign, "stops": stops, "trips": trips}

def t(times, service, annotation=""):
    return {"times": times, "service": service, "annotation": annotation}

# ---------------------------------------------------------------- INTER-REGIONAL
add("INTER_01", "Inter 01", "Arcos de Valdevez – Ponte da Barca – Ponte de Lima",
    "Salvador Alves Pereira & Filhos, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__arcos_barca_ponte_de_lima_v2.pdf",
    "03", "2026-09-21",
    "a) Segunda a sexta-feira, excepto feriados. PDF v3 corrige horários face ao PDF antigo (v2, 2026-03-17) também publicado. "
    "Correcção: ida 16:05, S. Martinho impresso 13:35 -> 16:35 (ordem cronológica).",
    [
        d("INTER_01", "Ponte de Lima", ["Arcos de Valdevez", "Ponte da Barca", "Bravães", "S. Martinho", "Ponte de Lima"], [
            t(["07:10","07:25","07:30","07:40","07:55"], "weekday_no_holiday", "a)"),
            t(["08:30","08:45","08:50","09:00","09:15"], "weekday_no_holiday", "a)"),
            t(["12:30","12:45","12:50","13:00","13:15"], "weekday_no_holiday", "a)"),
            t(["16:05","16:25","16:30","16:35","16:50"], "weekday_no_holiday", "a) S. Martinho 13:35 no PDF -> 16:35"),
            t(["17:50","18:05","18:10","18:20","18:35"], "weekday_no_holiday", "a)"),
        ]),
        d("INTER_01", "Arcos de Valdevez", ["Ponte de Lima", "S. Martinho", "Bravães", "Ponte da Barca", "Arcos de Valdevez"], [
            t(["07:20","07:35","07:45","07:50","08:20"], "weekday_no_holiday", "a)"),
            t(["11:00","11:15","11:25","11:30","11:45"], "weekday_no_holiday", "a)"),
            t(["13:35","13:50","14:00","14:05","14:50"], "weekday_no_holiday", "a)"),
            t(["16:20","16:35","16:45","16:50","17:05"], "weekday_no_holiday", "a)"),
            t(["17:45","18:00","18:10","18:15","18:30"], "weekday_no_holiday", "a)"),
            t(["18:35","18:50","19:00","19:05","19:20"], "weekday_no_holiday", "a)"),
        ]),
    ])

add("INTER_02", "Inter 02", "Braga – Viana do Castelo",
    "António dos Prazeres da Silva & Filho, Lda",
    "pdf/linhas-inter-regionais-e-intermunicipais__braga_viana_do_castelo.pdf",
    "01", "2025-10-20",
    "Horários realizados em dias úteis. Linha inter-regional (termina em Braga, fora da CIM Alto Minho). "
    "X no PDF = paragem não servida; há viagens parciais que começam em Carvoeiro ou terminam em Carvoeiro.",
    [
        d("INTER_02", "Viana do Castelo", ["Braga", "Prado", "Corvos", "Freixo", "Balugães", "Carvoeiro", "Barroselas", "Viana do Castelo"], [
            t(["07:35","07:40","08:10"], "weekday_no_holiday", "X até Carvoeiro: início em Carvoeiro"),
            t(["6:35","6:55","7:15","7:25","7:35","7:40","7:45","8:15"], "weekday_no_holiday", ""),
            t(["9:10","9:15","9:45"], "weekday_no_holiday", "X até Carvoeiro: início em Carvoeiro"),
            t(["11:35","11:55","12:15","12:25","12:35","12:40","12:45","13:15"], "weekday_no_holiday", ""),
            t(["14:15","14:20","14:50"], "weekday_no_holiday", "X até Carvoeiro: início em Carvoeiro"),
            t(["16:05","16:25","16:45","16:55","17:05","17:10","17:15","17:45"], "weekday_no_holiday", ""),
            t(["18:30","18:50","19:10","19:20","19:30","19:35","19:40","20:10"], "weekday_no_holiday", ""),
        ]),
        d("INTER_02", "Braga", ["Viana do Castelo", "Barroselas", "Carvoeiro", "Balugães", "Freixo", "Corvos", "Prado", "Braga"], [
            t(["7:00","7:25","7:30","7:35","7:45","7:55","8:20","8:40"], "weekday_no_holiday", ""),
            t(["8:30","8:55","9:00"], "weekday_no_holiday", "X depois de Carvoeiro: termina em Carvoeiro"),
            t(["12:05","12:30","12:35"], "weekday_no_holiday", "X depois de Carvoeiro: termina em Carvoeiro"),
            t(["13:20","13:45","13:55","14:00","14:10","14:20","14:40","15:00"], "weekday_no_holiday", ""),
            t(["16:35","17:05","17:10","17:15","17:25","17:35","17:55","18:15"], "weekday_no_holiday", ""),
            t(["17:35","18:00","18:05"], "weekday_no_holiday", "X depois de Carvoeiro: termina em Carvoeiro"),
            t(["18:35","19:05","19:10","19:15","19:25","19:35","19:55","20:15"], "weekday_no_holiday", ""),
        ]),
    ])
# fix first partial trip stop list labels (times correspond to Carvoeiro, Barroselas, Viana)
ROUTES[-1]["directions"][0]["partial_stops"] = {0: ["Carvoeiro", "Barroselas", "Viana do Castelo"], 2: ["Carvoeiro", "Barroselas", "Viana do Castelo"], 4: ["Carvoeiro", "Barroselas", "Viana do Castelo"]}
ROUTES[-1]["directions"][1]["partial_stops"] = {1: ["Viana do Castelo", "Barroselas", "Carvoeiro"], 2: ["Viana do Castelo", "Barroselas", "Carvoeiro"], 5: ["Viana do Castelo", "Barroselas", "Carvoeiro"]}

add("INTER_03", "Inter 03", "Caminha – Viana do Castelo",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__caminha_viana.pdf",
    "03", "2026-11-04",
    "a) dias úteis todo o ano; e) só durante o período escolar. "
    "Correcção: ida e) das 16:00, Âncora impresso 16:02 -> 16:12 (ordem cronológica).",
    [
        d("INTER_03", "Viana do Castelo", ["Caminha", "Moledo", "Vila Praia de Âncora", "EBS Vale do Âncora", "Âncora", "Afife", "Viana do Castelo"], [
            t(["07:40","07:45","07:50","07:55","07:57","08:05","08:20"], "weekday_all_year", "a)"),
            t(["09:00","09:05","09:10","09:12","09:20","09:35"], "weekday_all_year", "a) sem EBS Vale do Âncora"),
            t(["14:00","14:05","14:10","14:15","14:17","14:25","14:40"], "weekday_all_year", "a)"),
            t(["16:00","16:05","16:10","16:12","16:20","16:35"], "weekday_school", "e) sem EBS Vale do Âncora; Âncora 16:02 no PDF -> 16:12"),
            t(["17:30","17:35","17:40","17:45","17:47","17:55","18:10"], "weekday_all_year", "a)"),
        ]),
        d("INTER_03", "Caminha", ["Viana do Castelo", "Afife", "Âncora", "EBS Vale do Âncora", "Vila Praia de Âncora", "Moledo", "Caminha"], [
            t(["08:00","08:05","08:10","08:15","08:20"], "weekday_school", "e) início em Âncora"),
            t(["08:20","08:35","08:45","08:47","08:50","08:55","09:00"], "weekday_all_year", "a)"),
            t(["12:20","12:35","12:45","12:47","12:50","12:55"], "weekday_all_year", "a) sem EBS Vale do Âncora"),
            t(["13:00","13:50","14:00","14:05","14:07","14:10","14:15"], "weekday_school", "e)"),
            t(["14:40","14:55","15:05","15:07","15:10","15:15"], "weekday_all_year", "a) sem EBS Vale do Âncora"),
            t(["18:30","18:45","18:55","18:57","19:00","19:05"], "weekday_all_year", "a) sem EBS Vale do Âncora"),
        ]),
    ])
ROUTES[-1]["directions"][0]["partial_stops"] = {1: ["Caminha", "Moledo", "Vila Praia de Âncora", "Âncora", "Afife", "Viana do Castelo"], 3: ["Caminha", "Moledo", "Vila Praia de Âncora", "Âncora", "Afife", "Viana do Castelo"]}
ROUTES[-1]["directions"][1]["partial_stops"] = {0: ["Âncora", "EBS Vale do Âncora", "Vila Praia de Âncora", "Moledo", "Caminha"], 2: ["Viana do Castelo", "Afife", "Âncora", "Vila Praia de Âncora", "Moledo", "Caminha"], 4: ["Viana do Castelo", "Afife", "Âncora", "Vila Praia de Âncora", "Moledo", "Caminha"], 5: ["Viana do Castelo", "Afife", "Âncora", "Vila Praia de Âncora", "Moledo", "Caminha"]}

add("INTER_04", "Inter 04", "CCT Melgaço – Albergaria – CCT Monção",
    "Auto Viação Melgaço, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__cct_melgaco_albergaria_cct_moncao.pdf",
    "01", "2025-10-20",
    "a) Segunda a sexta-feira, no período escolar.",
    [
        d("INTER_04", "CCT Monção", ["CCT Melgaço", "Peso", "Alvaredo", "Penso", "Albergaria", "Valadares", "Valinha", "Barbeita", "CCT Monção"], [
            t(["7:30","7:35","7:40","7:50","7:55","8:00","8:05","8:10","8:20"], "weekday_school", "a)"),
        ]),
        d("INTER_04", "CCT Melgaço", ["CCT Monção", "Barbeita", "Valinha", "Valadares", "Albergaria", "Penso", "Alvaredo", "Peso", "CCT Melgaço"], [
            t(["18:05","18:10","18:15","18:20","18:25","18:30","18:40","18:45","18:50"], "weekday_school", "a)"),
        ]),
    ])

add("INTER_05", "Inter 05", "Monção – Viana do Castelo",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__moncao_y_viana_do_castelo.pdf",
    "01", "2025-10-20",
    "a) Durante o período escolar. b) Fora do período escolar, excepto o mês de agosto. "
    "Correcção: volta a) 17:30, Lanhelas impresso 18:55 -> 18:10 (entre Seixas 18:05 e VNC 18:15).",
    [
        d("INTER_05", "Viana do Castelo", ["Monção", "Friestas", "Valença C.C.T.", "S. Pedro Torre - Cruzamento", "Vila Nova de Cerveira", "Lanhelas", "Seixas", "Caminha", "Viana do Castelo"], [
            t(["07:30","07:45","07:55","08:00","08:10","08:15","08:20","08:25","09:05"], "weekday_school", "a)"),
        ]),
        d("INTER_05", "Monção", ["Viana do Castelo", "Caminha", "Seixas", "Lanhelas", "Vila Nova de Cerveira", "S. Pedro Torre - Cruzamento", "Valença C.C.T.", "Friestas", "Monção"], [
            t(["16:20","16:50","16:55","17:00","17:05","17:15","17:20","17:30","17:45"], "weekday_no_august", "b) fora do período escolar, excepto agosto"),
            t(["17:30","18:00","18:05","18:10","18:15","18:30","18:35","18:40","19:00"], "weekday_school", "a) Lanhelas 18:55 no PDF -> 18:10"),
        ]),
    ])

add("INTER_06", "Inter 06", "Paredes de Coura – Viana do Castelo",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__parades_de_coura_y_viana_do_castelo.pdf",
    "01", "2025-10-20",
    "a) De Segunda a Sexta-feira, no período escolar. O PDF tem 'PARADES' por 'PAREDES'. "
    "A volta inclui S. Pedro da Torre (x) e Valença; a ida segue por Caminha.",
    [
        d("INTER_06", "Viana do Castelo", ["Paredes de Coura", "S. Bento da Porta Aberta", "S. Bento da Lagoa", "S. Pedro da Torre", "Vila Nova de Cerveira", "Lanhelas", "Seixas", "Caminha", "Viana do Castelo"], [
            t(["07:00","07:15","07:25","07:30","07:50","07:55","08:00","08:05","08:40"], "weekday_school", "a)"),
        ]),
        d("INTER_06", "Paredes de Coura", ["Viana do Castelo", "Caminha", "Seixas", "Lanhelas", "Vila Nova de Cerveira", "S. Pedro da Torre", "Valença", "Paredes de Coura"], [
            t(["16:20","17:00","17:05","17:10","17:15","17:25","17:45","18:40"], "weekday_school", "a) S. Pedro da Torre (x)"),
        ]),
    ])

add("INTER_07", "Inter 07", "Paredes de Coura – Monção / Melgaço",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__paredes_de_coura_y_moncao.pdf",
    "01", "2025-10-20",
    "a) De Segunda a Sexta-feira, exceto o mês de agosto. "
    "O PDF diz no subtítulo 'PARADES DE COURA - MELGAÇO', mas o título é 'PAREDES DE COURA - MONÇÃO'; a volta parte de Melgaço.",
    [
        d("INTER_07", "Melgaço", ["Paredes de Coura", "Ferreira", "Linhares", "S. Bento", "Fontoura - S. Miguel", "Vilar", "S. Bento da Lagoa", "S. Pedro da Torre", "Valença", "Ganfei", "Verdoejo", "Friestas", "Monção", "Bela", "Valinha", "Albergaria", "Melgaço"], [
            t(["07:15","07:26","07:29","07:31","07:35","07:41","07:42","07:46","07:51","08:02","08:06","08:09","08:25","08:35","08:45","08:50","09:00"], "weekday_no_august", "a)"),
        ]),
        d("INTER_07", "Paredes de Coura", ["Melgaço", "Albergaria", "Valinha", "Bela", "Monção", "Friestas", "Verdoejo", "Ganfei", "Valença", "S. Pedro da Torre", "S. Bento da Lagoa", "Vilar", "Fontoura - S. Miguel", "S. Bento", "Linhares", "Ferreira", "Paredes de Coura"], [
            t(["17:20","17:30","17:34","17:43","17:52","18:04","18:09","18:14","18:20","18:27","18:29","18:31","18:37","18:40","18:43","18:47","19:00"], "weekday_no_august", "a)"),
        ]),
    ])

add("INTER_08", "Inter 08", "Valença – Paredes de Coura (S. Pedro da Torre)",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__valenca_y_paredes_de_coura.pdf",
    "01", "2025-10-20",
    "a) De Segunda a Sexta-feira, no período escolar. Este serviço está duplicado em dois PDFs com o mesmo horário: "
    "valenca_y_paredes_de_coura.pdf e paredes_de_coura_y_s._pedro_torre_valenca.pdf (usado como fonte; arquivados ambos). "
    "(x) junto a S. Pedro da Torre é marca do PDF.",
    [
        d("INTER_08", "Paredes de Coura", ["Valença", "S. Pedro da Torre", "S. Bento da Lagoa", "S. Bento da Porta Aberta", "Paredes de Coura"], [
            t(["07:20","07:30","07:35","07:50","08:05"], "weekday_school", "a)"),
            t(["13:00","13:10","13:15","13:25","13:40"], "weekday_school", "a)"),
        ]),
        d("INTER_08", "Valença", ["Paredes de Coura", "S. Bento da Porta Aberta", "S. Bento da Lagoa", "S. Pedro da Torre", "Valença"], [
            t(["12:30","12:45","12:50","12:55","13:00"], "weekday_school", "a)"),
            t(["17:15","17:30","17:40","17:45","17:50"], "weekday_school", "a)"),
        ]),
    ])

add("INTER_09", "Inter 09", "Paredes de Coura – Valença – Monção (desdobramento)",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__paredes_de_coura_y_valenca_y_moncao.pdf",
    "01", "2025-10-20",
    "a) P.E. (Ensino Regular e Profissional) = período escolar. O desdobramento começa/termina em S. Pedro da Torre.",
    [
        d("INTER_09", "C.C.T. Monção", ["S. Pedro da Torre", "Gandra", "Arão", "Valença Terminal", "Valença CP", "Ganfei", "Verdoejo", "Friestas", "Terminal Esc. Sec. Monção", "C.C.T. Monção"], [
            t(["07:35","07:37","07:40","07:45","07:47","07:50","07:55","08:00","08:10","08:15"], "weekday_school", "a) P.E."),
        ]),
        d("INTER_09", "S. Pedro da Torre", ["C.C.T. Monção", "Terminal Esc. Sec. Monção", "Friestas", "Verdoejo", "Ganfei", "Valença CP", "Valença Terminal", "Arão", "Gandra", "S. Pedro da Torre"], [
            t(["17:10","17:15","17:25","17:30","17:35","17:38","17:40","17:42","17:45","17:50"], "weekday_school", "a) P.E."),
        ]),
    ])

add("INTER_10", "Inter 10", "Ponte de Lima – Arcos de Valdevez por Refóios",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__ponte_de_lima_y_arcos_de_valdevez_por_refoios.pdf",
    "02", "2026-03-17",
    "a) Segunda a sexta-feira, no período escolar.",
    [
        d("INTER_10", "Arcos de Valdevez", ["Ponte de Lima", "Refóios", "S. Paio", "Távora", "Arcos de Valdevez"], [
            t(["07:10","07:25","07:35","07:40","07:55"], "weekday_school", "a)"),
            t(["08:00","08:15","08:20","08:25","08:45"], "weekday_school", "a)"),
            t(["11:00","11:15","11:20","11:25","11:45"], "weekday_school", "a)"),
            t(["17:00","17:15","17:20","17:25","17:45"], "weekday_school", "a)"),
        ]),
        d("INTER_10", "Ponte de Lima", ["Arcos de Valdevez", "Távora", "S. Paio", "Refóios", "Ponte de Lima"], [
            t(["07:10","07:25","07:30","07:40","07:55"], "weekday_school", "a)"),
            t(["08:05","08:25","08:30","08:35","08:50"], "weekday_school", "a)"),
            t(["12:05","12:25","12:30","12:35","12:50"], "weekday_school", "a)"),
            t(["17:30","17:50","17:55","18:00","18:15"], "weekday_school", "a)"),
        ]),
    ])

add("INTER_11", "Inter 11", "Ponte de Lima – Paredes de Coura",
    "Auto Viação do Minho, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__ponte_de_lima_y_paredes_de_coura.pdf",
    "01", "2025-10-20",
    "a) De segunda a sexta-feira, excepto feriados. b) De 1 Set a 30 Jun, de segunda a sexta-feira, excepto feriados. "
    "X = viagem parcial (início/fim em Bárrio). Correcção: ida b) 14:15, Bárrio impresso 14:04 -> 14:40 (ordem cronológica/padrão).",
    [
        d("INTER_11", "Ponte de Lima", ["Paredes de Coura", "Pereiro", "Bárrio", "Arcozelo", "Ponte de Lima"], [
            t(["06:50","07:00","07:15","07:20","07:30"], "weekday_no_holiday", "a)"),
            t(["07:10","07:20","07:35","07:40","07:50"], "weekday_school", "b) 1 Set-30 Jun"),
            t(["08:20","08:30","08:45","08:50","09:00"], "weekday_no_holiday", "a)"),
            t(["10:20","10:25","10:35"], "weekday_school", "b) X em Paredes/Pereiro: início em Bárrio"),
            t(["12:30","12:40","12:55","13:00","13:10"], "weekday_no_holiday", "a)"),
            t(["14:15","14:25","14:40","14:45","14:55"], "weekday_school", "b) Bárrio 14:04 no PDF -> 14:40"),
        ]),
        d("INTER_11", "Paredes de Coura", ["Ponte de Lima", "Arcozelo", "Bárrio", "Pereiro", "Paredes de Coura"], [
            t(["07:30","07:40","07:45","08:00","08:10"], "weekday_no_holiday", "a)"),
            t(["08:00","08:10","08:15"], "weekday_school", "b) X em Pereiro/Paredes: termina em Bárrio"),
            t(["11:00","11:10","11:15","11:30","11:40"], "weekday_no_holiday", "a)"),
            t(["13:30","13:40","13:45","14:00","14:10"], "weekday_school", "b)"),
            t(["16:45","16:55","17:00","17:15","17:25"], "weekday_school", "b)"),
            t(["18:35","18:45","18:50","19:05","19:15"], "weekday_no_holiday", "a)"),
        ]),
    ])
ROUTES[-1]["directions"][0]["partial_stops"] = {3: ["Bárrio", "Arcozelo", "Ponte de Lima"]}
ROUTES[-1]["directions"][1]["partial_stops"] = {1: ["Ponte de Lima", "Arcozelo", "Bárrio"]}

add("INTER_12", "Inter 12", "Ponte de Lima – Viana do Castelo (por Darque)",
    "Transcunha - Transportes Rodoviários de Viana, Lda",
    "pdf/linhas-inter-regionais-e-intermunicipais__ponte_de_lima_y_viana_do_castelo_por_darque.pdf",
    "03", "2025-03-30",
    "a) Anual (todas as viagens marcadas A/a no PDF). Sem indicação de dias no PDF; assumido serviço diário todo o ano. "
    "Correcção: viagem 13:40, S. M. Geraz do Lima impresso 14:00 (igual a Dedo) -> 14:05 (ordem cronológica).",
    [
        d("INTER_12", "Viana do Castelo", ["Ponte de Lima", "Correlhã", "S. M Geraz do Lima", "Dedo", "Darque", "Viana do Castelo"], [
            t(["6:45","6:55","7:05","7:10","7:20","7:35"], "daily_all_year", "a)"),
            t(["7:20","7:30","7:40","7:45","7:55","8:10"], "daily_all_year", "a)"),
            t(["8:00","8:05","8:10","8:15","8:25","8:50"], "daily_all_year", "a)"),
            t(["10:00","10:10","10:20","10:25","10:35","10:50"], "daily_all_year", "a)"),
            t(["11:20","11:30","11:40","11:45","11:55","12:10"], "daily_all_year", "a)"),
            t(["12:30","12:40","12:50","12:55","13:05","13:20"], "daily_all_year", "a)"),
            t(["13:35","13:45","13:55","14:00","14:10","14:25"], "daily_all_year", "a)"),
            t(["15:00","15:10","15:20","15:25","15:30","15:40"], "daily_all_year", "a)"),
            t(["17:15","17:25","17:35","17:40","17:50","18:05"], "daily_all_year", "a)"),
            t(["18:00","18:10","18:20","18:25","18:35","18:50"], "daily_all_year", "a)"),
            t(["18:35","18:45","18:55","19:00","19:10","19:25"], "daily_all_year", "a)"),
        ]),
        d("INTER_12", "Ponte de Lima", ["Viana do Castelo", "Darque", "Dedo", "S. M Geraz do Lima", "Correlhã", "Ponte de Lima"], [
            t(["7:00","7:10","7:15","7:20","7:40","7:55"], "daily_all_year", "a)"),
            t(["8:20","8:35","8:40","8:50","9:00","9:10"], "daily_all_year", "a)"),
            t(["9:15","9:30","9:35","9:45","9:55","10:05"], "daily_all_year", "a)"),
            t(["10:30","10:45","10:50","11:00","11:10","11:20"], "daily_all_year", "a)"),
            t(["12:15","12:25","12:35","12:40","12:45","12:55"], "daily_all_year", "a)"),
            t(["13:40","13:55","14:00","14:05","14:10","14:20"], "daily_all_year", "a) S. M. Geraz do Lima 14:00 no PDF -> 14:05 (igual a Dedo; ordem cronológica)"),
            t(["15:30","15:45","15:50","16:00","16:10","16:20"], "daily_all_year", "a)"),
            t(["16:50","17:05","17:10","17:20","17:30","17:40"], "daily_all_year", "a)"),
            t(["18:35","18:45","18:55","19:00","19:05","19:15"], "daily_all_year", "a)"),
            t(["19:15","19:30","19:35","19:45","19:55","20:05"], "daily_all_year", "a)"),
        ]),
    ])

add("INTER_13", "Inter 13", "Ponte de Lima – Viana do Castelo (por Lanheses)",
    "Auto Viação do Minho, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__ponte_de_lima_y_viana_do_castelo_por_lanheses.pdf",
    "01", "2025-10-20",
    "a) Segunda a sexta-feira, excepto feriados. b) Sábados, excepto feriados. "
    "Nota do PDF: não se realiza na 3.ª feira de Carnaval, 24 e 31 de dezembro (aplicada a ambos os serviços).",
    [
        d("INTER_13", "Ponte de Lima", ["Viana do Castelo", "Cardielos", "Lanheses", "Ponte de Lima"], [
            *[t([s, e, l, p], "weekday_no_holiday", "a)") for s,e,l,p in [
                ["07:00","07:15","07:25","07:40"],["07:30","07:45","07:55","08:10"],
                ["08:00","08:15","08:25","08:40"],["09:00","09:15","09:25","09:40"],
                ["10:00","10:15","10:25","10:40"],["11:00","11:15","11:25","11:40"],
                ["12:00","12:15","12:25","12:40"],["12:30","12:45","12:55","13:10"],
                ["13:30","13:45","13:55","14:10"],["14:00","14:15","14:25","14:40"],
                ["15:00","15:15","15:25","15:40"],["16:00","16:15","16:25","16:40"],
                ["17:00","17:15","17:25","17:40"],["17:30","17:45","17:55","18:10"],
                ["18:30","18:45","18:55","19:10"],["19:30","19:45","19:55","20:10"]]],
            *[t([s, e, l, p], "saturday_no_holiday", "b)") for s,e,l,p in [
                ["07:30","07:40","07:50","08:00"],["11:00","11:15","11:25","11:40"],
                ["16:00","16:15","16:25","16:40"],["18:30","18:45","18:55","19:10"]]],
        ]),
        d("INTER_13", "Viana do Castelo", ["Ponte de Lima", "Lanheses", "Cardielos", "Viana do Castelo"], [
            *[t([s, l, c, v], "weekday_no_holiday", "a)") for s,l,c,v in [
                ["07:00","07:15","07:25","07:40"],["07:30","07:45","07:55","08:10"],
                ["08:00","08:15","08:25","08:50"],["09:00","09:15","09:25","09:40"],
                ["10:00","10:15","10:25","10:40"],["11:00","11:15","11:25","11:40"],
                ["12:00","12:15","12:25","12:40"],["12:30","12:45","12:55","13:10"],
                ["13:30","13:45","13:55","14:10"],["14:00","14:15","14:25","14:40"],
                ["15:00","15:15","15:25","15:40"],["16:00","16:15","16:25","16:40"],
                ["17:00","17:15","17:25","17:40"],["17:30","17:45","17:55","18:10"],
                ["18:30","18:45","18:55","19:10"],["19:30","19:45","19:55","20:10"]]],
            *[t([s, l, c, v], "saturday_no_holiday", "b)") for s,l,c,v in [
                ["08:00","08:10","08:20","08:30"],["13:30","13:45","13:55","14:10"],
                ["17:00","17:15","17:25","17:40"],["19:30","19:45","19:55","20:10"]]],
        ]),
    ])

add("INTER_14", "Inter 14", "Sopo – Vila Nova de Cerveira – Valença",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__sopo_vila_nova_cerveira_valenca.pdf",
    "01", "2025-10-20",
    "a) De Segunda a Sexta-feira, no período escolar. b) Só à quarta-feira durante o período escolar. "
    "A viagem b) começa em Vila Nova de Cerveira (X em Valença); a a) começa em Valença.",
    [
        d("INTER_14", "Valença", ["Covas", "Sopo - Cima", "Loivo", "Vila Nova de Cerveira", "Valença"], [
            t(["07:40","07:55","08:05","08:15","09:25"], "weekday_school", "a)"),
        ]),
        d("INTER_14", "Covas", ["Valença", "Vila Nova de Cerveira", "Loivo", "Sopo - Cima", "Covas"], [
            t(["15:30","15:35","15:40","15:45"], "wednesday_school", "b) início em Vila Nova de Cerveira (X em Valença)"),
            t(["16:20","17:15","17:25","17:35","17:45"], "weekday_school", "a)"),
        ]),
    ])
ROUTES[-1]["directions"][1]["partial_stops"] = {0: ["Vila Nova de Cerveira", "Loivo", "Sopo - Cima", "Covas"]}

add("INTER_15", "Inter 15", "Vila Nova de Cerveira (Lanhelas) – Caminha",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__vila_nova_de_cerveira_lanhelas_caminha.pdf",
    "01", "2025-10-20",
    "a) De Segunda a Sexta-feira, no período escolar. O PDF usa 'Vilarelho' como terminal (Caminha).",
    [
        d("INTER_15", "Caminha (Vilarelho)", ["Vila Nova de Cerveira", "Gondarém", "Lanhelas", "Seixas", "Vilarelho"], [
            t(["07:50","07:55","08:10","08:15","08:25"], "weekday_school", "a)"),
        ]),
        d("INTER_15", "Vila Nova de Cerveira", ["Vilarelho", "Seixas", "Lanhelas", "Gondarém", "Vila Nova de Cerveira"], [
            t(["14:00","14:05","14:10","14:15","14:25"], "weekday_school", "a)"),
            t(["17:30","17:35","17:40","17:45","17:50"], "weekday_school", "a)"),
        ]),
    ])

add("INTER_16", "Inter 16", "Vila Nova de Cerveira – Monção",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-inter-regionais-e-intermunicipais__vila_nova_de_cerveira_moncao.pdf",
    "01", "2025-10-20",
    "a) De Segunda a Sexta-feira, no período escolar.",
    [
        d("INTER_16", "C.C.T. Monção", ["Vila Nova de Cerveira", "Reboreda", "Campos", "Vila Mea", "S. Pedro da Torre", "Agrup. Esc. Muralhas do Minho", "Centro Saúde Monção", "Terminal Esc. Sec. Monção", "C.C.T. Monção"], [
            t(["07:30","07:35","07:40","07:42","07:45","07:55","08:15","08:20","08:25"], "weekday_school", "a)"),
        ]),
        d("INTER_16", "Vila Nova de Cerveira", ["C.C.T. Monção", "Terminal Esc. Sec. Monção", "Centro Saúde Monção", "Agrup. Esc. Muralhas do Minho", "S. Pedro da Torre", "Vila Mea", "Campos", "Reboreda", "Vila Nova de Cerveira"], [
            t(["17:10","17:15","17:20","17:35","17:50","17:55","18:00","18:05","18:15"], "weekday_school", "a)"),
        ]),
    ])

# ---------------------------------------------------------------- CAMINHA (municipal)
add("CAMINHA_01", "Caminha 01", "Argela – Venade – Caminha",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-municipais-caminha__argela_caminha.pdf",
    "02", "2026-11-04",
    "a) De Segunda a Sexta-feira, no período escolar. O PDF usa Vilarelho como terminal (Caminha) e repete Venade na ida.",
    [
        d("CAMINHA_01", "Caminha (Vilarelho)", ["Venade", "Argela", "Venade", "Azevedo", "Vilarelho"], [
            t(["07:40","07:45","07:50","08:15","08:25"], "weekday_school", "a)"),
        ]),
        d("CAMINHA_01", "Argela", ["Vilarelho", "Azevedo", "Venade", "Argela"], [
            t(["14:00","14:05","14:10","14:25"], "weekday_school", "a)"),
            t(["17:30","17:35","17:40","17:55"], "weekday_school", "a)"),
        ]),
    ])

add("CAMINHA_02", "Caminha 02", "Riba de Âncora – Âncora",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-municipais-caminha__riba_de_ancora_ancora.pdf",
    "01", "2026-03-30",
    "a) Segunda a sexta-feira, no período escolar.",
    [
        d("CAMINHA_02", "Âncora", ["Riba de Âncora", "Âncora"], [
            t(["07:15","08:10"], "weekday_school", "a)"),
            t(["14:30","15:25"], "weekday_school", "a)"),
        ]),
        d("CAMINHA_02", "Riba de Âncora", ["Âncora", "Riba de Âncora"], [
            t(["13:30","14:25"], "weekday_school", "a)"),
            t(["17:25","18:35"], "weekday_school", "a)"),
        ]),
    ])

add("CAMINHA_03", "Caminha 03", "Vilar de Mouros – Caminha",
    "Empresa de Transportes Courense, Lda.",
    "pdf/linhas-municipais-caminha__vilar_de_mouros_caminha.pdf",
    "01", "2025-10-20",
    "a) De Segunda a Sexta-feira, no período escolar. O PDF tem um marcador 'b)' solto no cabeçalho de uma das viagens de volta, sem legenda; assumidas ambas como a) por serem período escolar.",
    [
        d("CAMINHA_03", "Caminha (Vilarelho)", ["Vilar de Mouros", "Sr.ª da Lapa", "Cruzeiro", "Coura Seixas", "Vilarelho"], [
            t(["08:00","08:10","08:15","08:20","08:25"], "weekday_school", "a)"),
        ]),
        d("CAMINHA_03", "Vilar de Mouros", ["Vilarelho", "Coura Seixas", "Cruzeiro", "Sr.ª da Lapa", "Vilar de Mouros"], [
            t(["14:00","14:05","14:10","14:15","14:25"], "weekday_school", "a)"),
            t(["17:30","17:35","17:40","17:45","17:55"], "weekday_school", "a) b) solto no PDF"),
        ]),
    ])

STOP_ALIASES = {
    "Ponte deLima": "Ponte de Lima",
    "Parades de Coura": "Paredes de Coura",
    "S.Pedro da Torre (x)": "S. Pedro da Torre",
    "S.Pedro Torre": "S. Pedro da Torre",
    "S.Pedro da Torre": "S. Pedro da Torre",
    "S.Bento da Lagoa": "S. Bento da Lagoa",
    "S. Bento Lagoa": "S. Bento da Lagoa",
    "S.Bento Da PortaAberta": "S. Bento da Porta Aberta",
    "S.Bento da Porta Aberta": "S. Bento da Porta Aberta",
    "Vila Nova Cerveira": "Vila Nova de Cerveira",
    "Terminal Vila Nova de Cerveira": "Vila Nova de Cerveira",
    "C.C.T Monção": "C.C.T. Monção",
    "CCT Monção": "C.C.T. Monção",
    "Terminal Esc. Sec.Monção": "Terminal Esc. Sec. Monção",
}
