#!/usr/bin/env python3
"""Personal (unofficial) GTFS for missing current Rodoviária do Alentejo
lines in the Alentejo Central / interior.

Base PDFs are the current ones published at
http://www.rodalentejo.pt/XlsHtml/<CODE>.pdf (archived in raw/alentejo/pdf/).
Only lines not already present in the published feeds taa, averomar,
trimbal-aba, trevo-evora, rodoviaria-alentejo and rodoviaria-alentejo-restantes
are included.  Stops not present in STePP/Rodoviária do Alentejo are geocoded
with OSM/Nominatim and flagged in stop_desc.
"""
import csv, json, os, re, subprocess, sys, unicodedata
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G

OUT = os.path.join(ROOT, "out")
RAW = os.path.join(ROOT, "raw")
CACHE_PATH = os.path.join(RAW, "alentejo", "geocode_cache.json")

MUN_ESTREMOZ = date(2027, 5, 6)   # 5.ª Feira da Ascensão
MUN_ARRAIOLOS = date(2027, 5, 6)
MUN_MONTEMOR = date(2027, 3, 8)
MUN_EVORA = date(2027, 6, 29)
MUN_VENDAS = date(2027, 9, 7)
MUN_REGUENGOS = date(2027, 6, 13)  # Sunday in 2027

# ------------------------------------------------------------------ services
def dset_util():
    return G.weekdays()

def dset_school():
    return G.school_days()


def service_dates(name):
    util = dset_util()
    school = dset_school()
    if name == "UTIL":
        return util
    if name == "UTIL_PC":
        return util - {G.CARNIVAL_TUE, G.EASTER_MON}
    if name == "UTIL_PS":
        return util - {G.EASTER_MON}
    if name == "UTIL_CAR":
        return util - {G.CARNIVAL_TUE}
    if name == "UTIL_EVORA":
        return util - {G.CARNIVAL_TUE, G.EASTER_MON, MUN_EVORA}
    if name == "UTIL_PS_EVORA":
        return util - {G.EASTER_MON, MUN_EVORA}
    if name == "UTIL_NOAUG_PC":
        aug = {d for d in util if d.month == 8}
        return util - aug - {G.CARNIVAL_TUE, G.EASTER_MON}
    if name == "UTIL_NOAUG_PC_VENDAS":
        aug = {d for d in util if d.month == 8}
        return util - aug - {G.CARNIVAL_TUE, G.EASTER_MON, MUN_VENDAS}
    if name == "UTIL_PC_MONTEMOR":
        return util - {G.CARNIVAL_TUE, G.EASTER_MON, MUN_MONTEMOR}
    if name == "UTIL_PC_ESTREMOZ":
        return util - {G.CARNIVAL_TUE, G.EASTER_MON, MUN_ESTREMOZ}
    if name == "AUG_UTIL_PC":
        aug = {d for d in util if d.month == 8}
        return aug - {G.CARNIVAL_TUE, G.EASTER_MON}
    if name == "ESC":
        return school
    if name == "ESC_EVORA":
        return school - {MUN_EVORA}
    if name == "ESC_EVORA_MON_TUE":
        return {d for d in school if d.weekday() in (0, 1)} - {MUN_EVORA}
    if name == "ESC_EVORA_MON_TUE_THU":
        return {d for d in school if d.weekday() in (0, 1, 3)} - {MUN_EVORA}
    if name == "UTIL_PC_EVORA":
        return util - {G.CARNIVAL_TUE, G.EASTER_MON, MUN_EVORA}
    if name == "ESC_ESTREMOZ":
        return school - {MUN_ESTREMOZ}
    if name == "ESC_MONTEMOR":
        return school - {MUN_MONTEMOR}
    if name == "ESC_MWF":
        return {d for d in school if d.weekday() in (0, 2, 4)}
    if name == "ESC_WED":
        return {d for d in school if d.weekday() == 2}
    if name == "ESC_MON_TUE":
        return {d for d in school if d.weekday() in (0, 1)}
    if name == "ESC_MON_TUE_THU":
        return {d for d in school if d.weekday() in (0, 1, 3)}
    if name == "ESC_MON_FRI":
        return school
    raise ValueError(name)


# ------------------------------------------------------------------ data
# Each trip: (service, [(stop, time), ...], direction)
def trip(svc, stops, direction=0):
    return (svc, stops, direction)


def route(code, short, long_name, trips):
    return {"id": "RAC_" + code, "short": short, "long": long_name, "trips": trips}


ROUTES = [
    # ------------------------------------------------------------- 8011
    route("8011", "RA-8011", "Linha 8011 — Juromenha — Vila Viçosa (01/03/2020; período escolar)",
          [
              trip("ESC", [
                  ("Juromenha", "07:10"), ("S. Romão (Cruztº.)", "07:14"),
                  ("Cruztº. E.N. 373 / E.M.", "07:22"), ("Mina Bugalho", "07:28"),
                  ("Rosário (Cruztº.)", "07:35"), ("Rosário", "07:38"),
                  ("Rosário (Cruztº.)", "07:41"), ("Alandroal", "07:55"),
                  ("Vila Viçosa", "08:10")], 0),
              trip("ESC", [
                  ("Juromenha", "17:30"), ("S. Romão (Cruztº.)", "17:34"),
                  ("Cruztº. E.N. 373 / E.M.", "17:42"), ("Alandroal", "17:55")], 0),
              trip("ESC", [
                  ("Vila Viçosa", "16:30"), ("Alandroal", "16:45"),
                  ("Rosário (Cruztº.)", "16:59"), ("Rosário", "17:02"),
                  ("Rosário (Cruztº.)", "17:05"), ("Mina Bugalho", "17:12"),
                  ("Cruztº. E.N. 373 / E.M.", "17:18"), ("S. Romão (Cruztº.)", "17:26"),
                  ("Juromenha", "17:30")], 1),
              trip("ESC", [
                  ("Vila Viçosa", "18:15"), ("Alandroal", "18:30"),
                  ("Rosário (Cruztº.)", "18:44"), ("Rosário", "18:47"),
                  ("Rosário (Cruztº.)", "18:50"), ("Mina Bugalho", "18:57"),
                  ("Cruztº. E.N. 373 / E.M.", "19:03"), ("S. Romão (Cruztº.)", "19:11"),
                  ("Juromenha", "19:15")], 1),
          ]),
    # ------------------------------------------------------------- 8026
    route("8026", "RA-8026", "Linha 8026 — Redondo — Santa Susana (16/09/2022; período escolar)",
          [
              trip("ESC", [("Redondo", "07:15"), ("Monte Zambujeiro", "07:18"),
                           ("Monte Figueira Cima", "07:20"), ("Stº. António Adaval", "07:22"),
                           ("Monte Gordez", "07:24"), ("Monte Margalha", "07:27"),
                           ("Santa Susana", "07:35")], 0),
              trip("ESC", [("Redondo", "18:00"), ("Monte Zambujeiro", "18:03"),
                           ("Monte Figueira Cima", "18:05"), ("Stº. António Adaval", "18:07"),
                           ("Monte Gordez", "18:09"), ("Monte Margalha", "18:12"),
                           ("Santa Susana", "18:20")], 0),
              trip("ESC", [("Santa Susana", "07:35"), ("Monte Margalha", "07:36"),
                           ("Monte Gordez", "07:39"), ("Stº. António Adaval", "07:41"),
                           ("Monte Figueira Cima", "07:43"), ("Monte Zambujeiro", "07:45"),
                           ("Redondo", "07:55")], 1),
              trip("ESC", [("Santa Susana", "18:20"), ("Monte Margalha", "18:21"),
                           ("Monte Gordez", "18:24"), ("Stº. António Adaval", "18:26"),
                           ("Monte Figueira Cima", "18:28"), ("Monte Zambujeiro", "18:30"),
                           ("Redondo", "18:40")], 1),
          ]),
    # ------------------------------------------------------------- 8086
    route("8086", "RA-8086", "Linha 8086 — Estremoz — Vila Viçosa (15/11/2021)",
          [
              trip("ESC", [
                  ("Estremoz", "14:05"), ("Arcos (2º. Cruztº.)", "14:11"), ("Arcos", "14:12"),
                  ("Arcos (2º. Cruztº.)", "14:13"), ("Glória", "14:19"), ("Tapada Cova", "14:23"),
                  ("Carvalhas", "14:33"), ("Aldeia Fidalgos", "14:38"), ("Rio Moinhos", "14:42"),
                  ("Borba", "14:51"), ("Vila Viçosa", "14:58")], 0),
              trip("ESC", [
                  ("Estremoz", "17:45"), ("Arcos (2º. Cruztº.)", "17:51"), ("Arcos", "17:52"),
                  ("Arcos (2º. Cruztº.)", "17:53"), ("Glória", "17:59"), ("Tapada Cova", "18:03"),
                  ("Carvalhas", "18:13"), ("Aldeia Fidalgos", "18:18"), ("Rio Moinhos", "18:22"),
                  ("Bencatel", "18:31"), ("Vila Viçosa", "18:38")], 0),
              trip("ESC", [
                  ("Vila Viçosa", "07:10"), ("Borba", "07:18"), ("Rio Moinhos", "07:27"),
                  ("Aldeia Fidalgos", "07:31"), ("Carvalhas", "07:36"), ("Tapada Cova", "07:46"),
                  ("Glória", "07:50"), ("Estremoz", "08:02")], 1),
              trip("ESC", [
                  ("Vila Viçosa", "08:35"), ("Borba", "08:43"), ("Rio Moinhos", "08:52"),
                  ("Aldeia Fidalgos", "08:56"), ("Carvalhas", "09:01"), ("Tapada Cova", "09:11"),
                  ("Glória", "09:15"), ("Estremoz", "09:27")], 1),
              trip("UTIL_NOAUG_PC", [
                  ("Estremoz", "17:35"), ("Arcos (2º. Cruztº.)", "17:41"), ("Glória", "17:47"),
                  ("Carvalhas", "17:49"), ("Aldeia Fidalgos", "17:54"), ("Rio Moinhos", "17:58"),
                  ("Bencatel", "18:07"), ("Vila Viçosa", "18:14")], 0),
              trip("UTIL_NOAUG_PC", [
                  ("Vila Viçosa", "07:10"), ("Borba", "07:18"), ("Rio Moinhos", "07:27"),
                  ("Aldeia Fidalgos", "07:31"), ("Carvalhas", "07:36"), ("Glória", "07:38"),
                  ("Arcos (2º. Cruztº.)", "07:44"), ("Arcos", "07:45"),
                  ("Arcos (2º. Cruztº.)", "07:46"), ("Estremoz", "07:52")], 1),
          ]),
    # ------------------------------------------------------------- 8095
    route("8095", "RA-8095", "Linha 8095 — Portel — Vera Cruz (23/04/2019; período escolar)",
          [
              trip("ESC", [("Portel", "18:20"), ("Vera Cruz", "18:35")], 0),
              trip("ESC", [("Vera Cruz", "08:35"), ("Portel", "08:50")], 1),
              trip("ESC", [("Vera Cruz", "18:35"), ("Portel", "18:50")], 1),
              trip("ESC_WED", [("Portel", "14:30"), ("Vera Cruz", "14:45")], 0),
              trip("ESC_WED", [("Vera Cruz", "14:45"), ("Portel", "15:00")], 1),
          ]),
    # ------------------------------------------------------------- 8155
    route("8155", "RA-8155", "Linha 8155 — Aldeia da Serra — Foros (01/06/2026; período escolar)",
          [
              trip("ESC", [("Aldeia da Serra", "07:45"), ("Aldeia da Serra X", "07:46"),
                           ("Redondo", "07:57")], 0),
              trip("ESC", [("Redondo", "08:00"), ("Foros", "08:03")], 0),
              trip("ESC", [("Redondo", "18:00"), ("Foros", "18:03")], 0),
              trip("ESC", [("Aldeia da Serra", "18:18"), ("Redondo", "18:30")], 0),
              trip("ESC", [("Foros", "08:03"), ("Redondo", "08:06")], 1),
              trip("ESC", [("Foros", "18:03"), ("Redondo", "18:06")], 1),
          ]),
    # ------------------------------------------------------------- 8157
    route("8157", "RA-8157", "Linha 8157 — Évora — Nossa Senhora de Machede (26/09/2024)",
          [
              trip("ESC_EVORA_MON_TUE", [("Évora", "13:40"), ("Nossa Senhora de Machede", "14:00")], 0),
              trip("ESC_EVORA", [("Évora", "18:30"), ("Nossa Senhora de Machede", "18:50")], 0),
              trip("ESC_EVORA_MON_TUE_THU", [("Évora", "17:30"), ("Nossa Senhora de Machede", "17:50")], 0),
              trip("ESC_EVORA", [("Nossa Senhora de Machede", "07:30"), ("Évora", "07:50")], 1),
              trip("ESC_EVORA", [("Nossa Senhora de Machede", "14:00"), ("Évora", "14:20")], 1),
              trip("UTIL_PC_EVORA", [("Évora", "13:00"), ("Nossa Senhora de Machede", "13:20")], 0),
              trip("UTIL_PC_EVORA", [("Évora", "18:30"), ("Nossa Senhora de Machede", "18:50")], 0),
              trip("UTIL_PC_EVORA", [("Nossa Senhora de Machede", "07:30"), ("Évora", "07:50")], 1),
              trip("UTIL_PC_EVORA", [("Nossa Senhora de Machede", "14:00"), ("Évora", "14:20")], 1),
          ]),
    # ------------------------------------------------------------- 8169
    route("8169", "RA-8169", "Linha 8169 — Estremoz — Évoramonte (01/08/2024; período não escolar)",
          [
              trip("UTIL_NOAUG_PC", [("Évoramonte", "08:10"), ("S. Bento Ameixial", "08:25"),
                                     ("Antas", "08:30"), ("Estremoz", "08:37")], 0),
              trip("AUG_UTIL_PC", [("Évoramonte", "07:45"), ("S. Bento Ameixial", "08:00"),
                                   ("Antas", "08:05"), ("Estremoz", "08:12")], 0),
          ]),
    # ------------------------------------------------------------- 8174
    route("8174", "RA-8174", "Linha 8174 — Monsaraz — Reguengos de Monsaraz (21/09/2022)",
          [
              trip("ESC", [("Monsaraz", "08:00"), ("Telheiro", "08:03"), ("Outeiro", "08:06"),
                           ("Barrada", "08:09"), ("Motrinos", "08:12"),
                           ("Motrinos (Cruztº.)", "08:14"), ("S. Pedro Corval (Cruztº.)", "08:22"),
                           ("S. Pedro Corval", "08:24"), ("S. Pedro Corval (Cruztº.)", "08:26"),
                           ("Reguengos de Monsaraz", "08:34")], 0),
              trip("ESC", [("Monsaraz", "14:45"), ("Telheiro", "14:48"), ("Outeiro", "14:51"),
                           ("Barrada", "14:54"), ("Motrinos", "14:57"),
                           ("Motrinos (Cruztº.)", "14:59"), ("S. Pedro Corval (Cruztº.)", "15:07"),
                           ("S. Pedro Corval", "15:09"), ("S. Pedro Corval (Cruztº.)", "15:11"),
                           ("Reguengos de Monsaraz", "15:19")], 0),
              trip("ESC", [("Monsaraz", "17:35"), ("Telheiro", "17:38"),
                           ("Motrinos (Cruztº.)", "17:40"),
                           ("S. Pedro Corval (Cruztº.)", "17:48"),
                           ("Reguengos de Monsaraz", "17:56")], 0),
              trip("ESC", [("Reguengos de Monsaraz", "07:40"),
                           ("S. Pedro Corval (Cruztº.)", "07:48"),
                           ("Motrinos (Cruztº.)", "07:56"), ("Telheiro", "07:58"),
                           ("Monsaraz", "08:01")], 1),
              trip("ESC", [("Reguengos de Monsaraz", "17:00"),
                           ("S. Pedro Corval (Cruztº.)", "17:08"), ("S. Pedro Corval", "17:10"),
                           ("S. Pedro Corval (Cruztº.)", "17:12"),
                           ("Motrinos (Cruztº.)", "17:20"), ("Motrinos", "17:22"),
                           ("Barrada", "17:25"), ("Outeiro", "17:28"),
                           ("Telheiro", "17:31"), ("Monsaraz", "17:34")], 1),
              trip("UTIL_PC", [("Monsaraz", "08:00"), ("Telheiro", "08:03"), ("Outeiro", "08:06"),
                               ("Barrada", "08:09"), ("Motrinos", "08:12"),
                               ("Motrinos (Cruztº.)", "08:14"),
                               ("S. Pedro Corval (Cruztº.)", "08:22"),
                               ("S. Pedro Corval", "08:24"),
                               ("S. Pedro Corval (Cruztº.)", "08:26"),
                               ("Reguengos de Monsaraz", "08:34")], 0),
              trip("UTIL_PC", [("Monsaraz", "17:35"), ("Telheiro", "17:38"),
                               ("Motrinos (Cruztº.)", "17:40"),
                               ("S. Pedro Corval (Cruztº.)", "17:48"),
                               ("Reguengos de Monsaraz", "17:58")], 0),
              trip("UTIL_PC", [("Reguengos de Monsaraz", "07:40"),
                               ("S. Pedro Corval (Cruztº.)", "07:48"),
                               ("Motrinos (Cruztº.)", "07:56"), ("Telheiro", "07:58"),
                               ("Monsaraz", "08:01")], 1),
              trip("UTIL_PC", [("Reguengos de Monsaraz", "18:05"),
                               ("S. Pedro Corval (Cruztº.)", "18:13"),
                               ("S. Pedro Corval", "18:15"),
                               ("S. Pedro Corval (Cruztº.)", "18:17"),
                               ("Motrinos (Cruztº.)", "18:25"), ("Motrinos", "18:27"),
                               ("Barrada", "18:30"), ("Outeiro", "18:33"),
                               ("Telheiro", "18:36"), ("Monsaraz", "18:39")], 1),
          ]),
    # ------------------------------------------------------------- 8190
    route("8190", "RA-8190", "Linha 8190 — Alcaçovas — Évora (01/09/2022)",
          [
              trip("ESC_EVORA", [("Évora", "10:20"), ("Bairro Casinha", "10:27"),
                                 ("Pomarinho", "10:30"), ("Valverde", "10:37")], 0),
              trip("ESC_EVORA", [("Évora", "16:30"), ("Bairro Casinha", "16:37"),
                                 ("Pomarinho", "16:40"), ("Valverde", "16:47")], 0),
              trip("ESC_EVORA", [("Évora", "18:30"), ("Bairro Casinha", "18:37"),
                                 ("Pomarinho", "18:40"), ("Valverde", "18:47"),
                                 ("S. Brás Regedouro", "19:08"), ("Alcaçovas (Est.)", "19:13"),
                                 ("Alcaçovas", "19:20")], 0),
              trip("ESC_EVORA", [("Alcaçovas", "06:50"), ("Alcaçovas (Est.)", "06:57"),
                                 ("S. Brás Regedouro", "07:02"), ("Valverde", "07:23"),
                                 ("Pomarinho", "07:30"), ("Bairro Casinha", "07:33"),
                                 ("Évora", "07:40")], 1),
              trip("ESC_EVORA", [("Valverde", "11:10"), ("Pomarinho", "11:17"),
                                 ("Bairro Casinha", "11:20"), ("Évora", "11:27")], 1),
              trip("ESC_EVORA", [("Valverde", "16:50"), ("Pomarinho", "16:57"),
                                 ("Bairro Casinha", "17:00"), ("Évora", "17:07")], 1),
              trip("UTIL_PS", [("Évora", "18:30"), ("Bairro Casinha", "18:37"),
                               ("Pomarinho", "18:40"), ("Valverde", "18:47"),
                               ("S. Brás Regedouro", "19:08"), ("Alcaçovas (Est.)", "19:13"),
                               ("Alcaçovas", "19:20")], 0),
              trip("UTIL_PS", [("Alcaçovas", "06:50"), ("Alcaçovas (Est.)", "06:57"),
                               ("S. Brás Regedouro", "07:02"), ("Valverde", "07:23"),
                               ("Pomarinho", "07:30"), ("Bairro Casinha", "07:33"),
                               ("Évora", "07:40")], 1),
          ]),
    # ------------------------------------------------------------- 8201
    route("8201", "RA-8201", "Linha 8201 — Freixo — Redondo (16/09/2022; período escolar)",
          [
              trip("ESC", [("Freixo", "07:00"), ("Monte Álamo", "07:07"),
                           ("Monte Atalho (Esc. Primária)", "07:09"),
                           ("Courelas Amendoeira", "07:12"), ("Redondo", "07:15")], 0),
              trip("ESC", [("Redondo", "18:40"), ("Courelas Amendoeira", "18:43"),
                           ("Monte Atalho (Esc. Primária)", "18:46"), ("Monte Álamo", "18:48"),
                           ("Freixo", "18:55")], 1),
          ]),
    # ------------------------------------------------------------- 8292
    route("8292", "RA-8292", "Linha 8292 — Cortiçadas do Lavre — Montemor-o-Novo (01/09/2022)",
          [
              trip("ESC_MONTEMOR", [("Cortiçadas Lavre", "06:50"),
                                    ("Cortiçadas Lavre (Cruztº.)", "06:55"), ("Lavre", "07:05"),
                                    ("Foros Vale Figueira", "07:15"), ("Quinta Preto", "07:22"),
                                    ("Montemor-o-Novo", "07:30")], 0),
              trip("ESC_MONTEMOR", [("Cortiçadas Lavre", "07:25"),
                                    ("Cortiçadas Lavre (Cruztº.)", "07:30"), ("Lavre", "07:40"),
                                    ("Foros Vale Figueira", "07:50"), ("Quinta Preto", "07:57"),
                                    ("Montemor-o-Novo", "08:05")], 0),
              trip("ESC_MONTEMOR", [("Cortiçadas Lavre", "14:20"),
                                    ("Cortiçadas Lavre (Cruztº.)", "14:25"), ("Lavre", "14:35"),
                                    ("Foros Vale Figueira", "14:45"), ("Quinta Preto", "14:52"),
                                    ("Montemor-o-Novo", "15:00")], 0),
              trip("ESC_MONTEMOR", [("Montemor-o-Novo", "07:30"), ("Quinta Preto", "07:38"),
                                    ("Foros Vale Figueira", "07:45")], 1),
              trip("ESC_MONTEMOR", [("Montemor-o-Novo", "13:45"), ("Quinta Preto", "13:55"),
                                    ("Foros Vale Figueira", "14:00"), ("Lavre", "14:05"),
                                    ("Cortiçadas Lavre (Cruztº.)", "14:15"),
                                    ("Cortiçadas Lavre", "14:20")], 1),
              trip("ESC_MONTEMOR", [("Montemor-o-Novo", "16:30"), ("Quinta Preto", "16:40"),
                                    ("Foros Vale Figueira", "16:45"), ("Lavre", "16:50"),
                                    ("Cortiçadas Lavre (Cruztº.)", "17:00"),
                                    ("Cortiçadas Lavre", "17:05")], 1),
              trip("ESC_MONTEMOR", [("Montemor-o-Novo", "18:15"), ("Quinta Preto", "18:25"),
                                    ("Foros Vale Figueira", "18:30"), ("Lavre", "18:35"),
                                    ("Cortiçadas Lavre (Cruztº.)", "18:45"),
                                    ("Cortiçadas Lavre", "18:50")], 1),
              trip("ESC_MONTEMOR", [("Montemor-o-Novo", "19:00"), ("Quinta Preto", "19:08"),
                                    ("Foros Vale Figueira", "19:15"), ("Lavre", "19:25"),
                                    ("Cortiçadas Lavre (Cruztº.)", "19:35"),
                                    ("Cortiçadas Lavre", "19:40")], 1),
              trip("UTIL_PC_MONTEMOR", [("Cortiçadas Lavre", "06:55"),
                                        ("Cortiçadas Lavre (Cruztº.)", "07:00"), ("Lavre", "07:10"),
                                        ("Foros Vale Figueira", "07:20"), ("Quinta Preto", "07:27"),
                                        ("Montemor-o-Novo", "07:35")], 0),
              trip("UTIL_PC_MONTEMOR", [("Cortiçadas Lavre", "14:00"),
                                        ("Cortiçadas Lavre (Cruztº.)", "14:05"), ("Lavre", "14:15"),
                                        ("Foros Vale Figueira", "14:20"), ("Quinta Preto", "14:25"),
                                        ("Montemor-o-Novo", "14:35")], 0),
              trip("UTIL_PC_MONTEMOR", [("Cortiçadas Lavre", "17:35"),
                                        ("Cortiçadas Lavre (Cruztº.)", "17:40"), ("Lavre", "17:50"),
                                        ("Foros Vale Figueira", "17:55"), ("Quinta Preto", "18:00"),
                                        ("Montemor-o-Novo", "18:10")], 0),
              trip("UTIL_PC_MONTEMOR", [("Montemor-o-Novo", "13:25"), ("Quinta Preto", "13:35"),
                                        ("Foros Vale Figueira", "13:40"), ("Lavre", "13:45"),
                                        ("Cortiçadas Lavre (Cruztº.)", "13:55"),
                                        ("Cortiçadas Lavre", "14:00")], 1),
              trip("UTIL_PC_MONTEMOR", [("Montemor-o-Novo", "17:00"), ("Quinta Preto", "17:10"),
                                        ("Foros Vale Figueira", "17:15"), ("Lavre", "17:20"),
                                        ("Cortiçadas Lavre (Cruztº.)", "17:30"),
                                        ("Cortiçadas Lavre", "17:35")], 1),
              trip("UTIL_PC_MONTEMOR", [("Montemor-o-Novo", "19:00"), ("Quinta Preto", "19:08"),
                                        ("Foros Vale Figueira", "19:15"), ("Lavre", "19:25"),
                                        ("Cortiçadas Lavre (Cruztº.)", "19:35"),
                                        ("Cortiçadas Lavre", "19:40")], 1),
          ]),
    # ------------------------------------------------------------- 8317
    route("8317", "RA-8317", "Linha 8317 — Perolivas — Reguengos de Monsaraz (01/09/2022)",
          [
              trip("ESC", [("Perolivas", "07:27"), ("Reguengos de Monsaraz", "07:32")], 0),
              trip("ESC", [("Perolivas", "13:45"), ("Reguengos de Monsaraz", "13:50")], 0),
              trip("ESC", [("Perolivas", "16:50"), ("Reguengos de Monsaraz", "16:55")], 0),
              trip("ESC", [("Perolivas", "18:30"), ("Reguengos de Monsaraz", "18:35")], 0),
              trip("ESC", [("Reguengos de Monsaraz", "07:20"), ("Perolivas", "07:25")], 1),
              trip("ESC", [("Reguengos de Monsaraz", "13:40"), ("Perolivas", "13:45")], 1),
              trip("ESC", [("Reguengos de Monsaraz", "16:45"), ("Perolivas", "16:50")], 1),
              trip("ESC", [("Reguengos de Monsaraz", "18:25"), ("Perolivas", "18:30")], 1),
              trip("UTIL_PC", [("Perolivas", "07:27"), ("Reguengos de Monsaraz", "07:32")], 0),
              trip("UTIL_PC", [("Perolivas", "13:55"), ("Reguengos de Monsaraz", "14:00")], 0),
              trip("UTIL_PC", [("Perolivas", "18:12"), ("Reguengos de Monsaraz", "18:17")], 0),
              trip("UTIL_PC", [("Reguengos de Monsaraz", "07:20"), ("Perolivas", "07:25")], 1),
              trip("UTIL_PC", [("Reguengos de Monsaraz", "13:50"), ("Perolivas", "13:55")], 1),
              trip("UTIL_PC", [("Reguengos de Monsaraz", "18:05"), ("Perolivas", "18:10")], 1),
          ]),
    # ------------------------------------------------------------- 8553
    route("8553", "RA-8553", "Linha 8553 — Évora — Portalegre (viagens rápidas; 01/09/2024)",
          [
              trip("UTIL_CAR", [("Évora", "18:15"), ("Évoramonte", "18:45"),
                                ("Estremoz", "19:00"), ("Monforte", "19:20"),
                                ("Portalegre", "19:45")], 0),
              trip("UTIL_CAR", [("Portalegre", "07:15"), ("Monforte", "07:40"),
                                ("Estremoz", "08:00"), ("Évoramonte", "08:15"),
                                ("Évora", "08:45")], 1),
          ]),
    # ------------------------------------------------------------- 8791
    route("8791", "RA-8791", "Linha 8791 — Vendas Novas — Vendas Novas (por Canha; 10/10/2022; escolar)",
          [
              trip("ESC_MWF", [("Vendas Novas", "13:45"), ("Piçarras (Cruztº.)", "13:58"),
                               ("Piçarras", "14:05"), ("Piçarras (Cruztº.)", "14:12"),
                               ("Pegões (Cruztº.)", "14:20"), ("Taipadas", "14:31"),
                               ("Valério", "14:32"), ("Canha (Cruztº.)", "14:44"),
                               ("Abegoaria", "15:04"), ("Vendas Novas", "15:14")], 0),
              trip("ESC", [("Vendas Novas", "18:25"), ("Piçarras (Cruztº.)", "13:58"),
                           ("Piçarras", "14:05"), ("Piçarras (Cruztº.)", "14:12"),
                           ("Pegões (Cruztº.)", "18:41"), ("Taipadas", "18:50"),
                           ("Valério", "18:51"), ("Canha (Cruztº.)", "19:03"),
                           ("Abegoaria", "19:23"), ("Vendas Novas", "19:33")], 0),
              trip("ESC", [("Vendas Novas", "06:25"), ("Abegoaria", "06:35"),
                           ("Canha (Cruztº.)", "06:55"), ("Valério", "06:58"),
                           ("Taipadas", "06:59"), ("Pegões (Cruztº.)", "07:08"),
                           ("Vendas Novas", "07:24")], 0),
          ]),
    # ------------------------------------------------------------- 8912
    route("8912", "RA-8912", "Linha 8912 — Montemor-o-Novo — Évora (por N.ª Sr.ª de Guadalupe; 17/09/2020)",
          [
              trip("UTIL_EVORA", [("Montemor-o-Novo", "07:00"), ("Alto Abaneja", "07:15"),
                                     ("Nª. Srª. Guadalupe", "07:21"), ("S. Matias", "07:26"),
                                     ("S. José", "07:36"), ("Évora", "07:41")], 0),
          ]),
    # ------------------------------------------------------------- 8925
    route("8925", "RA-8925", "Linha 8925 — Lavre — Vendas Novas (01/09/2022)",
          [
              trip("ESC", [("Lavre", "07:40"), ("Alto Mata", "07:45"),
                           ("Cortiçadas Lavre", "07:50"), ("Vendas Novas", "08:10")], 0),
              trip("ESC", [("Lavre", "19:00"), ("Vendas Novas", "19:15")], 0),
              trip("ESC", [("Vendas Novas", "07:20"), ("Lavre", "07:35")], 1),
              trip("ESC", [("Vendas Novas", "18:25"), ("Cortiçadas Lavre", "18:45"),
                           ("Alto Mata", "18:50"), ("Lavre", "19:00")], 1),
              trip("UTIL_NOAUG_PC_VENDAS", [("Lavre", "07:05"), ("Alto Mata", "07:10"),
                                            ("Cortiçadas Lavre", "07:15"),
                                            ("Vendas Novas", "07:35")], 0),
              trip("UTIL_NOAUG_PC_VENDAS", [("Lavre", "18:20"),
                                            ("Vendas Novas", "18:35")], 0),
              trip("UTIL_NOAUG_PC_VENDAS", [("Vendas Novas", "06:50"),
                                            ("Lavre", "07:05")], 1),
              trip("UTIL_NOAUG_PC_VENDAS", [("Vendas Novas", "17:45"),
                                            ("Cortiçadas Lavre", "18:05"),
                                            ("Alto Mata", "18:10"), ("Lavre", "18:20")], 1),
          ]),
    # ------------------------------------------------------------- 8930
    route("8930", "RA-8930", "Linha 8930 — Monsaraz — Reguengos de Monsaraz (por Baldio; 01/09/2022)",
          [
              trip("ESC", [("Monsaraz", "06:45"), ("Telheiro", "06:48"), ("Outeiro", "06:51"),
                           ("Barrada", "06:55"), ("Motrinos", "06:58"),
                           ("Motrinos (Cruztº.)", "07:00"), ("S. Pedro Corval", "07:05"),
                           ("S. Pedro Corval Igreja", "07:06"), ("Revilheira", "07:08"),
                           ("Baldio", "07:10"), ("Revilheira", "07:12"),
                           ("Carrapatelo", "07:15"), ("Reguengos de Monsaraz", "07:25")], 0),
              trip("ESC", [("Reguengos de Monsaraz", "13:50"), ("Carrapatelo", "14:02"),
                           ("Revilheira", "14:05"), ("Baldio", "14:10"),
                           ("Revilheira", "14:15"), ("S. Pedro Corval Igreja", "14:18"),
                           ("S. Pedro Corval", "14:20"), ("Motrinos (Cruztº.)", "14:28"),
                           ("Motrinos", "14:30"), ("Barrada", "14:33"),
                           ("Outeiro", "14:36"), ("Telheiro", "14:39"), ("Monsaraz", "14:42")], 1),
              trip("ESC", [("Reguengos de Monsaraz", "18:30"), ("Carrapatelo", "18:42"),
                           ("Revilheira", "18:45"), ("Baldio", "18:50"),
                           ("Revilheira", "18:55"), ("S. Pedro Corval Igreja", "18:58"),
                           ("S. Pedro Corval", "19:00"), ("Motrinos (Cruztº.)", "19:08"),
                           ("Motrinos", "19:10"), ("Barrada", "19:13"),
                           ("Outeiro", "19:16"), ("Telheiro", "19:19"), ("Monsaraz", "19:22")], 1),
              trip("UTIL_PC", [("Monsaraz", "06:45"), ("Telheiro", "06:48"), ("Outeiro", "06:51"),
                               ("Barrada", "06:55"), ("Motrinos", "06:58"),
                               ("Motrinos (Cruztº.)", "07:00"), ("S. Pedro Corval", "07:05"),
                               ("S. Pedro Corval Igreja", "07:06"), ("Revilheira", "07:08"),
                               ("Baldio", "07:10"), ("Revilheira", "07:12"),
                               ("Carrapatelo", "07:15"), ("Reguengos de Monsaraz", "07:25")], 0),
              trip("UTIL_PC", [("Reguengos de Monsaraz", "13:45"), ("Carrapatelo", "13:57"),
                               ("Revilheira", "14:00"), ("Baldio", "14:05"),
                               ("Revilheira", "14:10"), ("S. Pedro Corval Igreja", "14:13"),
                               ("S. Pedro Corval", "14:15"), ("Motrinos (Cruztº.)", "14:23"),
                               ("Motrinos", "14:25"), ("Barrada", "14:28"),
                               ("Outeiro", "14:31"), ("Telheiro", "14:34"), ("Monsaraz", "14:37")], 1),
          ]),
    # ------------------------------------------------------------- 8941
    route("8941", "RA-8941", "Linha 8941 — Estremoz — Veiros (01/09/2022; período escolar)",
          [
              trip("ESC_ESTREMOZ", [("Estremoz", "14:05"), ("Frandina", "14:14"),
                                    ("S. Lourenço Mamporcão", "14:19"),
                                    ("S. Bento Cortiço", "14:29"), ("Veiros", "14:44")], 0),
              trip("ESC_ESTREMOZ", [("Estremoz", "17:45"), ("Frandina", "17:54"),
                                    ("S. Lourenço Mamporcão", "17:59"),
                                    ("S. Bento Cortiço", "18:09"), ("Veiros", "18:24")], 0),
              trip("ESC_ESTREMOZ", [("Veiros", "07:00"), ("S. Bento Cortiço", "07:15"),
                                    ("S. Lourenço Mamporcão", "07:25"), ("Frandina", "07:30"),
                                    ("Estremoz", "07:39")], 1),
              trip("ESC_ESTREMOZ", [("Veiros", "14:45"), ("S. Bento Cortiço", "15:00"),
                                    ("S. Lourenço Mamporcão", "15:10"), ("Frandina", "15:15"),
                                    ("Estremoz", "15:24")], 1),
          ]),
    # ------------------------------------------------------------- 8997
    route("8997", "RA-8997", "Linha 8997 — Moinho Novo — Vendas Novas (01/09/2022; período escolar)",
          [
              trip("ESC", [("Moinho Novo", "07:15"), ("Landeira", "07:20"),
                           ("Nicolau (Cruztº.)", "07:23"), ("Nicolau", "07:25"),
                           ("Fazendas Piçarras (Cruztº.)", "07:32"), ("Piçarras", "07:35"),
                           ("Piçarras (Cruztº.)", "07:42"), ("Bombel", "07:47"),
                           ("Vendas Novas", "07:55")], 0),
              trip("ESC", [("Vendas Novas", "18:35"), ("Bombel", "18:43"),
                           ("Piçarras (Cruztº.)", "18:48"), ("Piçarras", "18:55"),
                           ("Fazendas Piçarras (Cruztº.)", "18:58"), ("Nicolau", "19:05"),
                           ("Nicolau (Cruztº.)", "19:07"), ("Landeira", "19:10"),
                           ("Moinho Novo", "19:15")], 1),
          ]),
]

# Fix obvious transcription typo in 8791 col2 (intermediate Piçarras times are
# not published for the 18:25 departure? PDF prints them as blanks/merged; only
# Pegões/Taipadas/Valério/Canha/Abegoaria/Vendas Novas have times in col2).
for r in ROUTES:
    if r["id"] == "RAC_8791":
        r["trips"][1] = trip("ESC", [
            ("Vendas Novas", "18:25"), ("Pegões (Cruztº.)", "18:41"),
            ("Taipadas", "18:50"), ("Valério", "18:51"), ("Canha (Cruztº.)", "19:03"),
            ("Abegoaria", "19:23"), ("Vendas Novas", "19:33")], 0)


# ------------------------------------------------------------------ geocoder
_stepp_path = os.path.join(RAW, "stepp_stops_rdo_ra.json")
if not os.path.exists(_stepp_path):
    _stepp_path = os.path.join(ROOT, "raw", "stepp_stops_rdo_ra.json")
_stepp = json.load(open(_stepp_path, encoding="utf-8"))
_SHOP = list(_stepp.get("112", {}).items())
_cache = {}
if os.path.exists(CACHE_PATH):
    _cache = json.load(open(CACHE_PATH, encoding="utf-8"))


def normtxt(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    s = s.lower().replace("ª", "a").replace("º", "o").replace("'", " ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def nominatim(query):
    import urllib.parse, urllib.request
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


MANUAL = {
    # common hubs (STePP 2024)
    "Évora": (38.568300, -7.917904, "STePP RA — Terminal Rodoviário de Évora"),
    "Montemor-o-Novo": (38.648393, -8.211791, "STePP RA — Montemor (Largo de São Francisco)"),
    "Vendas Novas": (38.674205, -8.457586, "STePP RA — Vendas Novas (Terminal)"),
    "Reguengos de Monsaraz": (38.422953, -7.538659, "STePP RA — Reguengos de Monsaraz"),
    "Estremoz": (38.843858, -7.582472, "STePP RA — Estremoz"),
    "Vila Viçosa": (38.776745, -7.416572, "STePP RA — Vila Viçosa (Largo D. João IV)"),
    "Alandroal": (38.702702, -7.404618, "STePP RA — Alandroal"),
    "Redondo": (38.645582, -7.546253, "STePP RA — Redondo"),
    "Arraiolos": (38.722669, -7.984575, "STePP RA — Arraiolos"),
    "Mora": (38.945570, -8.162018, "STePP RA — Mora"),
    "Portalegre": (39.29562, -7.43142, "STePP RA — Portalegre"),
    "Monforte": (39.05242, -7.43877, "STePP RA — Monforte"),
    "Évoramonte": (38.76519, -7.71621, "STePP RA — Évoramonte"),
    # 8011
    "Juromenha": (38.74120, -7.23983, "STePP RA 8011 — Juromenha"),
    "S. Romão (Cruztº.)": (38.73596, -7.27099, "STePP RA 8011 — S. Romão Cruztº. (Alandroal)"),
    "Cruztº. E.N. 373 / E.M.": (38.71004, -7.33857, "STePP RA 8011 — Cruztº. EN 373 c/ EM"),
    "Mina Bugalho": (38.68168, -7.31955, "STePP RA 8011 — Minas Bugalho"),
    "Rosário (Cruztº.)": (38.64119, -7.34764, "STePP RA 8011 — Rosário Cruztº. (Alandroal)"),
    "Rosário": (38.62510, -7.34582, "STePP RA 8011 — Rosário"),
    # 8026 (STePP 8026 has equivalent stops by order)
    "Monte Zambujeiro": (38.64477, -7.55075, "STePP RA 8026 — 2.ª paragem (Redondo Adega), correspondência por ordem"),
    "Monte Figueira Cima": (38.64346, -7.55971, "STePP RA 8026 — 3.ª paragem (Redondo Vivenda Gomes), correspondência por ordem"),
    "Stº. António Adaval": (38.63251, -7.57845, "STePP RA 8026 — Monte Olival (4.ª paragem), correspondência por ordem"),
    "Monte Gordez": (38.60052, -7.62671, "STePP RA 8026 — Monte Gordez"),
    "Monte Margalha": (38.58948, -7.64546, "STePP RA 8026 — Monte Margalha"),
    "Santa Susana": (38.58108, -7.65845, "STePP RA 8026 — Santa Susana (Redondo)"),
    # 8086
    "Arcos (2º. Cruztº.)": (38.82661, -7.52240, "STePP RA 8086 — Arcos 2.º Cruztº."),
    "Arcos": (38.83533, -7.51146, "STePP RA 8086 — Arcos"),
    "Glória": (38.80901, -7.54778, "STePP RA 8086 — Glória"),
    "Tapada Cova": (38.79783, -7.56011, "STePP RA 8086 — Tapada Cova - Ponte"),
    "Carvalhas": (38.80033, -7.54737, "STePP RA 8086 — Carvalhas"),
    "Aldeia Fidalgos": (38.79932, -7.53538, "STePP RA 8086 — Aldeia Fidalgos"),
    "Rio Moinhos": (38.77115, -7.50336, "STePP RA 8086 — Rio Moinhos (Bencatel)"),
    "Borba": (38.80471, -7.45295, "STePP RA 8086 — Borba"),
    "Bencatel": (38.74462, -7.45448, "STePP RA 8086 — Bencatel"),
    # 8095
    "Portel": (38.30783, -7.70701, "STePP RA 8095 — Portel"),
    "Vera Cruz": (38.22713, -7.68198, "STePP RA 8095 — Vera Cruz"),
    # 8155
    "Aldeia da Serra": (38.71169, -7.56707, "STePP RA 8155 — Aldeia da Serra (Redondo)"),
    "Aldeia da Serra X": (38.71200, -7.56750, "Aproximada — Aldeia da Serra X (junto à paragem principal)"),
    "Foros": (38.62072, -7.53326, "STePP RA 8155 — Foros"),
    # 8157
    "Nossa Senhora de Machede": (38.57812, -7.77542, "STePP RA 8157 — N. S. de Machede"),
    # 8169
    "S. Bento Ameixial": (38.84527, -7.65068, "STePP RA 8169 — S. Bento Ameixial"),
    "Antas": (38.85068, -7.62010, "STePP RA 8169 — Antas"),
    # 8174 / 8930
    "Monsaraz": (38.44443, -7.37976, "STePP RA 8930 — Monsaraz"),
    "Telheiro": (38.45280, -7.38109, "STePP RA 8930 — Telheiro"),
    "Outeiro": (38.46904, -7.38187, "STePP RA 8930 — Outeiro"),
    "Barrada": (38.46344, -7.39961, "STePP RA 8930 — Barrada"),
    "Motrinos": (38.46272, -7.41709, "STePP RA 8930 — Motrinos"),
    "Motrinos (Cruztº.)": (38.44970, -7.42301, "STePP RA 8930 — Motrinos Cruztº."),
    "S. Pedro Corval (Cruztº.)": (38.44809, -7.48871, "STePP RA 8930 — S. Pedro Corval Cruztº."),
    "S. Pedro Corval": (38.44608, -7.48305, "STePP RA 8930 — S. Pedro Corval"),
    "S. Pedro Corval Igreja": (38.44972, -7.48142, "STePP RA 8930 — S. Pedro Corval Igreja"),
    "Revilheira": (38.46511, -7.48218, "STePP RA 8930 — Herdade Revilheira"),
    "Baldio": (38.48599, -7.47221, "STePP RA 8930 — Baldio"),
    "Carrapatelo": (38.45987, -7.49732, "STePP RA 8930 — Carrapatelo"),
    # 8190
    "Bairro Casinha": (38.56200, -7.94500, "Aproximada — Bairro Casinha (Évora), entre Évora e Pomarinho"),
    "Pomarinho": (38.52637, -7.99052, "STePP RA 8190 — Pomarinho"),
    "Valverde": (38.53296, -8.02041, "STePP RA 8190 — Valverde"),
    "S. Brás Regedouro": (38.43313, -8.06426, "STePP RA 8190 — S. Brás Regedouro"),
    "Alcaçovas (Est.)": (38.40613, -8.09777, "STePP RA 8190 — Alcaçovas Est."),
    "Alcaçovas": (38.39250, -8.15744, "STePP RA 8190 — Alcaçovas"),
    # 8201
    "Freixo": (38.67950, -7.65595, "STePP RA 8201 — Freixo"),
    "Monte Álamo": (38.66665, -7.60835, "STePP RA 8201 — Monte Álamo"),
    "Monte Atalho (Esc. Primária)": (38.66285, -7.59428, "STePP RA 8201 — Monte Atalho"),
    "Courelas Amendoeira": (38.65723, -7.57799, "STePP RA 8201 — Courelas Amendoeira"),
    # 8292
    "Cortiçadas Lavre": (38.80372, -8.40472, "STePP RA 8292 — Cortiçadas Lavre"),
    "Cortiçadas Lavre (Cruztº.)": (38.79355, -8.37488, "STePP RA 8292 — Cortiçadas Cruztº."),
    "Lavre": (38.77402, -8.37029, "STePP RA 8925 — Lavre"),
    "Foros Vale Figueira": (38.72187, -8.32055, "STePP RA 8292 — Foros Vale Figueira"),
    "Quinta Preto": (38.70121, -8.25797, "STePP RA 8292 — Quinta Preto"),
    # 8317
    "Perolivas": (38.41310, -7.56954, "STePP RA 8317 — Perolivas"),
    # 8791
    "Piçarras (Cruztº.)": (38.68061, -8.55574, "STePP RA 8791 — Piçarras Cruztº."),
    "Piçarras": (38.65314, -8.58153, "STePP RA 8791 — Piçarras (Vendas Novas)"),
    "Pegões (Cruztº.)": (38.68320, -8.60791, "STePP RA 8791 — Pegões Cruztº."),
    "Taipadas": (38.74060, -8.65791, "STePP RA 8791 — Taipadas"),
    "Valério": (38.75148, -8.65776, "STePP RA 8791 — Valério"),
    "Canha (Cruztº.)": (38.74925, -8.66491, "STePP RA 8791 — Canha Cruztº. EN 10"),
    "Abegoaria": (38.73878, -8.53925, "STePP RA 8791 — Abegoaria"),
    # 8912
    "Alto Abaneja": (38.60469, -8.05278, "STePP RA 8912 — Alto Abaneja"),
    "Nª. Srª. Guadalupe": (38.56789, -8.02609, "STePP RA 8912 — Nossa Senhora Guadalupe"),
    "S. Matias": (38.58945, -8.00435, "STePP RA 8912 — S. Matias"),
    "S. José": (38.56860, -7.97362, "STePP RA 8912 — S. José"),
    # 8925
    "Alto Mata": (38.78800, -8.38700, "Aproximada — Alto Mata (entre Lavre e Cortiçadas de Lavre)"),
    # 8941
    "Frandina": (38.87000, -7.56500, "Aproximada — Frandina (entre Estremoz e S. Lourenço)"),
    "S. Lourenço Mamporcão": (38.89324, -7.54927, "STePP RA 8941 — S. Lourenço Mamporcão"),
    "S. Bento Cortiço": (38.92528, -7.57332, "STePP RA 8941 — S. Bento Cortiço"),
    "Veiros": (38.95352, -7.50649, "STePP RA 8941 — Veiros"),
    # 8997
    "Moinho Novo": (38.59956, -8.65583, "STePP RA 8997 — Moinho Novo"),
    "Landeira": (38.59420, -8.64863, "STePP RA 8997 — Landeira"),
    "Nicolau (Cruztº.)": (38.59525, -8.63594, "STePP RA 8997 — Nicolaus Cruztº."),
    "Nicolau": (38.60275, -8.62366, "STePP RA 8997 — Nicolaus"),
    "Fazendas Piçarras (Cruztº.)": (38.64036, -8.58898, "STePP RA 8997 — Fazendas Piçarras Cruztº."),
    "Bombel": (38.68466, -8.51449, "STePP RA 8997 — Bombel"),
}


class Geo:
    def __init__(self):
        self.cands = []
        seen = set()
        for svc, stops in _SHOP:
            for s in stops:
                if not (38.25 <= s["lat"] <= 39.15 and -8.65 <= s["lon"] <= -6.85):
                    continue
                key = (s["desig"], round(s["lat"], 5), round(s["lon"], 5))
                if key in seen:
                    continue
                seen.add(key)
                self.cands.append((svc, s))
        self.approx = []
        self.manual = {normtxt(k): v for k, v in MANUAL.items()}

    def coords(self, name):
        nn = normtxt(name)
        if nn in self.manual:
            return self.manual[nn]
        if name in _cache:
            c = _cache[name]
            if c.get("approx"):
                self.approx.append(name)
            return c["lat"], c["lon"], c["desc"]
        ntok = set(nn.split())
        best, bestscore = None, 0
        for svc, s in self.cands:
            nt = set(normtxt(s["desig"] + " " + s.get("loc", "")).split())
            if not nt or not ntok:
                continue
            score = len(ntok & nt) / max(len(ntok), len(nt))
            if nn == normtxt(s["desig"]):
                score = 1.0
            if score > bestscore:
                bestscore, best = score, (svc, s)
        if best and bestscore >= 0.55:
            svc, s = best
            desc = f"STePP 2024 (Rodoviária do Alentejo, serviço {svc}) — {s['desig']}"
            _cache[name] = {"lat": s["lat"], "lon": s["lon"], "desc": desc}
            return s["lat"], s["lon"], desc
        res = nominatim(f"{name}, Alentejo, Portugal")
        if not res:
            short = re.sub(r"\s*[\(/].*$", "", name).strip()
            if short != name:
                res = nominatim(f"{short}, Alentejo, Portugal")
        if res:
            la, lo, dn = res
            desc = f"OSM/Nominatim — {dn[:120]}"
            _cache[name] = {"lat": la, "lon": lo, "desc": desc}
            print("  geocoded", name, la, lo)
            return la, lo, desc
        self.approx.append(name)
        la, lo = 38.57, -7.92
        desc = f"APROXIMADA — sem resultado OSM/Nominatim para '{name}' (coordenada provisória no Alentejo Central)"
        _cache[name] = {"lat": la, "lon": lo, "desc": desc, "approx": True}
        print("  APPROX", name)
        return la, lo, desc


def build():
    feed = G.Feed("RAC")
    feed.agency("RA", "Rodoviária do Alentejo, S.A.", "https://www.rodalentejo.pt/")
    geo = Geo()
    stop_ids = {}
    services_used = set()

    def get_stop(name):
        if name in stop_ids:
            return stop_ids[name]
        la, lo, desc = geo.coords(name)
        sid = "RAC_" + re.sub(r"[^A-Za-z0-9]+", "_", unicodedata.normalize("NFD", name)
                              .encode("ascii", "ignore").decode()).strip("_")[:55]
        k = 1
        base = sid
        while sid in feed.stops and feed.stops[sid]["stop_name"] != name:
            k += 1
            sid = f"{base}_{k}"
        feed.stop(sid, name, la, lo, desc=desc)
        stop_ids[name] = sid
        return sid

    for r in ROUTES:
        feed.route(r["id"], r["short"], r["long"])
        for svc, stops, direction in r["trips"]:
            if svc not in services_used:
                feed.service(svc, service_dates(svc))
                services_used.add(svc)
            feed.trip(r["id"], direction, svc,
                      [(get_stop(n), t) for n, t in stops])

    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(_cache, f, ensure_ascii=False, indent=1)

    out_zip = os.path.join(OUT, "rodoviaria-alentejo-central.zip")
    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Rodoviária do Alentejo (linhas atuais do Alentejo Central; PDFs oficiais)",
        "feed_publisher_url": "https://www.rodalentejo.pt/",
        "feed_lang": "pt",
        "feed_start_date": "20261229",
        "feed_end_date": "20271231",
        "feed_version": "2026-12-29-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://www.rodalentejo.pt/",
    }
    attr = [{"attribution_id": "RA", "agency_id": "RA",
             "organization_name": "Rodoviária do Alentejo, S.A. (recolha pessoal não oficial de PDFs públicos)",
             "attribution_url": "https://www.rodalentejo.pt/",
             "is_producer": 1, "is_operator": 1, "is_authority": 0}]
    stats = feed.write(out_zip, feed_info, attr)
    stats["approx_stops"] = geo.approx
    stats["routes_list"] = [r["short"] for r in ROUTES]
    with open(os.path.join(OUT, "stats_rodoviaria_alentejo_central.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print("WROTE", out_zip, stats)


if __name__ == "__main__":
    build()
