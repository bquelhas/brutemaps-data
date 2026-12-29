#!/usr/bin/env python3
"""Build personal (unofficial) GTFS add-on for the remaining current Rodoviária do
Alentejo PDF lines: 8178 (Montemor-O-Novo–Mora, 15/07/2026), 8202 (Redondo–Reguengos
de Monsaraz, 01/06/2026), 8919 (Avis–Évora, 30/09/2026), 8937 (Arraiolos–Vale do
Pereiro por Igrejinha, 01/11/2025), 8076 (Évora–Sabugueiro, 03/11/2025), 8146
(Évora–Viana do Alentejo, 06/06/2025) and 8931 (Reguengos de Monsaraz–Vila Viçosa
por Montes Juntos, 01/05/2025).

All times are transcribed from the official PDFs (bbox extraction + visual check).
No times are invented. Two contradictory source cells are documented and omitted
in the README/validation notes.
"""
import csv, io, json, os, re, sys, unicodedata, zipfile
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_rules as GR

OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)
FEED_START = date(2026, 12, 29)
FEED_END = date(2027, 12, 31)

# National public holidays in mainland Portugal inside the modelling window.
HOLIDAYS = {
    date(2027, 1, 1), date(2027, 3, 26), date(2027, 3, 28), date(2027, 4, 25),
    date(2027, 5, 1), date(2027, 5, 27), date(2027, 6, 10), date(2027, 8, 15),
    date(2027, 10, 5), date(2027, 11, 1), date(2027, 12, 1), date(2027, 12, 8),
    date(2027, 12, 25),
}
CARNIVAL_TUE = date(2027, 2, 9)
EASTER_MON = date(2027, 3, 29)
MUN_MONTEMOR = date(2027, 3, 8)          # Montemor-o-Novo municipal holiday (8 March)
MUN_ARRAIOLOS = date(2027, 5, 6)         # Ascension Thursday (5ª Feira da Ascensão)
MUN_VIANA = date(2027, 1, 13)            # Viana do Alentejo municipal holiday (13 January)
MUN_REGUENGOS = date(2027, 6, 13)        # Reguengos de Monsaraz municipal holiday (13 June, Sunday)

# ---------------------------------------------------------------------------
# Stops: STePP Rodoviária do Alentejo (operator 112) coords where available;
# shared stops from STePP operator 1046 (ABA) only for R254 stops absent from
# line 8146; Vigia is an approximation from Nominatim "Albufeira da Vigia".
# ---------------------------------------------------------------------------
STOPS = {
    # 8178 Montemor-O-Novo — Mora
    "Montemor-O-Novo": (38.648393, -8.211791, "STePP Rodoviária do Alentejo — linha 8178 (Montemor, Largo de São Francisco)"),
    "S. Geraldo": (38.763620, -8.193449, "STePP Rodoviária do Alentejo — linha 8178 (S. Geraldo, N2)"),
    "Ciborro": (38.797224, -8.228598, "STePP Rodoviária do Alentejo — linha 8178 (Ciborro, Avenida Nacional)"),
    "Brotas": (38.871181, -8.151826, "STePP Rodoviária do Alentejo — linha 8178 (Brotas, Rua do Movimento das Forças Armadas)"),
    "Mora": (38.945570, -8.162018, "STePP Rodoviária do Alentejo — linha 8178 (Mora, Rua da Rodoviária)"),
    # 8202 Redondo — Reguengos de Monsaraz
    "Redondo": (38.645582, -7.546253, "STePP Rodoviária do Alentejo — linhas 8202/8919 (Redondo, Avenida Doutor Barahona)"),
    "Vigia": (38.564081, -7.575487, "Aproximada — paragem 'Vigia' não consta da linha 8202 STePP; coordenada OSM/Nominatim 'Albufeira da Vigia' usada como aproximação na R381"),
    "Montoito (Cruztº.)": (38.504125, -7.595027, "STePP Rodoviária do Alentejo — linha 8202 (Montoito Cruztº., R381)"),
    "Montoito": (38.507491, -7.600148, "STePP Rodoviária do Alentejo — linha 8202 (Montoito Igreja, correspondência com a paragem 'Montoito' do PDF)"),
    "Aldeias Montoito": (38.505804, -7.572639, "STePP Rodoviária do Alentejo — linha 8202 (Aldeias Montoito, Monte das Hortas)"),
    "Falcoeiras": (38.478877, -7.575416, "STePP Rodoviária do Alentejo — linha 8202 (Falcoeiras, R381)"),
    "Caridade": (38.447209, -7.565204, "STePP Rodoviária do Alentejo — linha 8202 (Caridade, Rua Velha)"),
    "Reguengos Monsaraz": (38.422953, -7.538659, "STePP Rodoviária do Alentejo — linhas 8202/8931 (Reguengos de Monsaraz)"),
    # 8919 Avis — Évora
    "Avis": (39.054164, -7.891350, "STePP Rodoviária do Alentejo — linha 8919 (Avis, Avenida da Liberdade)"),
    "Ervedal": (39.042712, -7.814410, "STePP Rodoviária do Alentejo — linha 8919 (Ervedal, N243)"),
    "Cano": (38.963408, -7.762039, "STePP Rodoviária do Alentejo — linha 8919 (Cano, Largo da Casa do Povo)"),
    "Sousel": (38.952169, -7.674677, "STePP Rodoviária do Alentejo — linha 8919 (Sousel, Avenida 25 de Abril)"),
    "Stª. Vitória Ameixial": (38.898129, -7.675972, "STePP Rodoviária do Alentejo — linha 8919 (Stª. Vitória Ameixial, Rua Principal)"),
    "Estremoz": (38.843858, -7.582472, "STePP Rodoviária do Alentejo — linha 8919 (Estremoz, Avenida 9 de Abril)"),
    "Arcos": (38.835327, -7.511461, "STePP Rodoviária do Alentejo — linha 8919 (Arcos, Praça 1 de Maio)"),
    "Borba": (38.805706, -7.453281, "STePP Rodoviária do Alentejo — linha 8919 (Borba, N255)"),
    "Vila Viçosa": (38.776745, -7.416572, "STePP Rodoviária do Alentejo — linhas 8919/8931 (Vila Viçosa, Largo D. João IV)"),
    "Bencatel": (38.744624, -7.454484, "STePP Rodoviária do Alentejo — linha 8919 (Bencatel, Rua General Humberto Delgado)"),
    "Alto Cabeças": (38.729764, -7.469168, "STePP Rodoviária do Alentejo — linha 8919 (Alto Cabeças, N254)"),
    "S. Miguel Machede": (38.644775, -7.729062, "STePP Rodoviária do Alentejo — linha 8919 (S. Miguel Machede, Rua 5 de Outubro)"),
    "Évora": (38.568300, -7.917904, "STePP Rodoviária do Alentejo — Terminal Rodoviário de Évora"),
    # 8937 Arraiolos — Vale do Pereiro
    "Escola Arraiolos": (38.725791, -7.990477, "STePP Rodoviária do Alentejo — linha 8076 (Arraiolos Escola, Rua Cinco de Outubro)"),
    "Arraiolos": (38.722669, -7.984575, "STePP Rodoviária do Alentejo — linhas 8937/8076 (Arraiolos, Rua da Fábrica)"),
    "Cerâmica": (38.740575, -7.947582, "STePP Rodoviária do Alentejo — linhas 8937/8076 (Cerâmica, N4)"),
    "Igrejinha": (38.709899, -7.897897, "STePP Rodoviária do Alentejo — linhas 8937/8076 (Igrejinha, Rua D. Nuno Álvares Pereira)"),
    "Santa Justa": (38.749318, -7.844459, "STePP Rodoviária do Alentejo — linha 8937 (Santa Justa, CM 1013)"),
    "Vale Pereiro": (38.743879, -7.818797, "STePP Rodoviária do Alentejo — linha 8937 (Vale Pereiro, Rua da Estação)"),
    # 8076 Évora — Sabugueiro
    "Graça do Divor": (38.653270, -7.982718, "STePP Rodoviária do Alentejo — linha 8076 (Graça do Divor, Rua Principal)"),
    "Ilhas (Arraiolos)": (38.713941, -7.975447, "STePP Rodoviária do Alentejo — linha 8076 (Ilhas, N370)"),
    "Santana Campo": (38.767342, -8.033717, "STePP Rodoviária do Alentejo — linha 8076 (Santana do Campo, Largo 1 de Maio)"),
    "S. Pedro Gafanhoeira": (38.739692, -8.075387, "STePP Rodoviária do Alentejo — linha 8076 (S. Pedro Gafanhoeira)"),
    "Sabugueiro": (38.765036, -8.123800, "STePP Rodoviária do Alentejo — linha 8076 (Sabugueiro, Rua 25 de Abril)"),
    # 8146 Évora — Viana do Alentejo
    "Monte Mira": (38.486518, -7.896910, "STePP ABA (serviço 1046/06) — paragem R254 (Monte Mira); coincidente com a linha 8146"),
    "Vale Anciada": (38.444352, -7.927997, "STePP ABA (serviço 1046/06) — paragem R254 (Vale Anciada); coincidente com a linha 8146"),
    "Aguiar": (38.393278, -7.966022, "STePP ABA (serviço 1046/06) — paragem Rua 25 de Abril (Aguiar); coincidente com a linha 8146"),
    "Viana Alentejo": (38.335408, -8.005183, "STePP Rodoviária do Alentejo — linhas 8052/8933 (Viana do Alentejo, Rua D. Ana Cabral)"),
    "Escola Viana": (38.337434, -8.008277, "STePP Rodoviária do Alentejo — linha 8933 (Viana do Alentejo — Escola, Estrada de São Pedro)"),
    # 8931 Reguengos de Monsaraz — Vila Viçosa
    "Casas Novas": (38.539963, -7.486602, "STePP Rodoviária do Alentejo — linha 8931 (Casas Novas, Rua da Aldeia)"),
    "Aldeia Pias": (38.546123, -7.479055, "STePP Rodoviária do Alentejo — linha 8931 (Aldeia Pias, Rua dos Quintais)"),
    "Aldeia Venda": (38.545720, -7.463718, "STePP Rodoviária do Alentejo — linha 8931 (Aldeia Venda, Rua Monte dos Moreiras)"),
    "Cabeça Carneiro": (38.533501, -7.391198, "STePP Rodoviária do Alentejo — linha 8931 (Cabeça Carneiro, Rua Principal)"),
    "Montes Juntos": (38.544659, -7.345926, "STePP Rodoviária do Alentejo — linha 8931 (Montes Juntos, Rua da Faceira)"),
    "Capelins": (38.565214, -7.356288, "STePP Rodoviária do Alentejo — linha 8931 (Capelins, Rua Inácio Moreira Correia)"),
    "Terena": (38.618416, -7.410628, "STePP Rodoviária do Alentejo — linha 8931 (Terena, Rua João Anastácio Rosa)"),
    "Alandroal": (38.702702, -7.404618, "STePP Rodoviária do Alentejo — linha 8931 (Alandroal, Rua do Rodo)"),
    "Pardais": (38.723660, -7.400100, "STePP Rodoviária do Alentejo — linha 8931 (Pardais, Rua dos Passos)"),
}


def sid(name):
    s = unicodedata.normalize("NFD", name)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.replace("ª", "a").replace("º", "o")
    return "RA_" + re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def write_csv(rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def wd(dates, *weekdays):
    return {d for d in dates if d.weekday() in weekdays}


def main():
    # ------------------------------------------------------------------ dates
    weekdays = set()
    d = FEED_START
    while d <= FEED_END:
        if d.weekday() < 5 and d not in HOLIDAYS:
            weekdays.add(d)
        d += timedelta(days=1)
    school = set(GR.SCHOOL_DAYS)
    non_school = weekdays - school
    # Non-school services with the footnote "não se efectua na 2ª Feira de Páscoa
    # e 3ª Feira de Carnaval" / "2ª Feira de Páscoa e 3ª Feira de Carnaval".
    ns_pascoa = non_school - {CARNIVAL_TUE, EASTER_MON}
    august = {d for d in weekdays if d.month == 8}
    aug_wd = wd(august, 0, 1, 2, 3, 4)

    # --------------------------------------------------------------- services
    services_by_dates = {}
    service_dates = {}

    def svc(label, dates):
        dates = {d for d in dates if FEED_START <= d <= FEED_END}
        if not dates:
            raise ValueError("empty service: " + label)
        key = frozenset(dates)
        if key in services_by_dates:
            return services_by_dates[key]
        base = "RA_" + re.sub(r"[^A-Za-z0-9]+", "_", unicodedata.normalize("NFD", label)
                              .encode("ascii", "ignore").decode()).strip("_").upper()
        sid_ = base
        n = 2
        while sid_ in service_dates:
            sid_ = f"{base}_{n}"
            n += 1
        services_by_dates[key] = sid_
        service_dates[sid_] = dates
        return sid_

    route_rows = []
    trip_rows = []
    st_rows = []
    used_stops = set()
    trip_counter = {}

    def add_route(rid, short, long_name):
        route_rows.append({"route_id": rid, "agency_id": "RA", "route_short_name": short,
                           "route_long_name": long_name, "route_type": 3})

    def add_trip(rid, direction, service_id, stops):
        # stops: list of (name, time) or (name, arrival, departure)
        norm = []
        for s in stops:
            if len(s) == 2:
                name, t = s
                norm.append((name, t, t))
            else:
                norm.append(tuple(s))
        if len(norm) < 2:
            raise ValueError(f"trip with <2 stops on {rid}")
        # sanity: non-decreasing times after source transcription
        prev = None
        for name, arr, dep in norm:
            if arr > dep:
                raise ValueError(f"arrival>departure {rid} {name} {arr} {dep}")
            if prev is not None and arr < prev:
                raise ValueError(f"decreasing time {rid} {name}: {arr} < {prev}")
            prev = dep
        key = (rid, direction)
        trip_counter[key] = trip_counter.get(key, 0) + 1
        tid = f"{rid}_{'G' if direction == 0 else 'R'}_{trip_counter[key]:03d}"
        dest = norm[-1][0]
        trip_rows.append({"route_id": rid, "service_id": service_id, "trip_id": tid,
                          "trip_headsign": dest, "direction_id": direction})
        for seq, (name, arr, dep) in enumerate(norm):
            if name not in STOPS:
                raise KeyError(name)
            used_stops.add(name)
            st_rows.append({
                "trip_id": tid, "arrival_time": arr + ":00", "departure_time": dep + ":00",
                "stop_id": sid(name), "stop_sequence": seq,
            })

    # ================================================================ E178 / 8178
    add_route("RA_8178", "8178", "Linha 8178 — Montemor-O-Novo — Mora (15/07/2026)")
    # On the Montemor municipal holiday (8 March, Monday) all school trips are
    # excluded (the PDF footnote b appears under the school table; non-school
    # columns explicitly marked b are also excluded, although 8 March is a
    # school day so the non-school period does not run then anyway).
    sch_178 = school - {MUN_MONTEMOR}
    ns_178 = ns_pascoa - {MUN_MONTEMOR}
    s178_wd = svc("E178_ESC_SEG_SEX", sch_178)
    s178_wed = svc("E178_ESC_QUA", wd(sch_178, 2))
    s178_montuequisexta = svc("E178_ESC_2_3_5_6", wd(sch_178, 0, 1, 3, 4))
    s178_ns_wd = svc("E178_NAO_SEG_SEX", ns_178)
    s178_ns_mon = svc("E178_NAO_SEGUNDA", wd(ns_178, 0))

    # School, Montemor-O-Novo -> Mora
    add_trip("RA_8178", 0, s178_wd, [("Brotas", "07:40"), ("Mora", "07:55")])
    add_trip("RA_8178", 0, s178_wd, [("Montemor-O-Novo", "13:45"), ("S. Geraldo", "14:03"),
                                     ("Ciborro", "14:13"), ("Brotas", "14:25"), ("Mora", "14:40")])
    add_trip("RA_8178", 0, s178_wd, [("Montemor-O-Novo", "19:00"), ("S. Geraldo", "19:18"),
                                     ("Ciborro", "19:28"), ("Brotas", "19:40"), ("Mora", "19:55")])
    add_trip("RA_8178", 0, s178_wed, [("Brotas", "13:30"), ("Mora", "13:45")])
    # School, Mora -> Montemor-O-Novo
    add_trip("RA_8178", 1, s178_wd, [("Mora", "07:00"), ("Brotas", "07:15"), ("Ciborro", "07:27"),
                                     ("S. Geraldo", "07:37"), ("Montemor-O-Novo", "07:55")])
    add_trip("RA_8178", 1, s178_wd, [("Mora", "07:25"), ("Brotas", "07:40")])
    add_trip("RA_8178", 1, s178_wed, [("Mora", "13:15"), ("Brotas", "13:30")])
    add_trip("RA_8178", 1, s178_montuequisexta, [("Mora", "18:00"), ("Brotas", "18:15"),
                                                 ("Ciborro", "18:27"), ("S. Geraldo", "18:37"),
                                                 ("Montemor-O-Novo", "18:55")])
    add_trip("RA_8178", 1, s178_wed, [("Mora", "14:40"), ("Brotas", "14:55"), ("Ciborro", "15:07"),
                                      ("S. Geraldo", "15:17"), ("Montemor-O-Novo", "15:35")])
    # Non-school, Montemor-O-Novo -> Mora
    add_trip("RA_8178", 0, s178_ns_mon, [("Brotas", "15:15"), ("Mora", "15:30")])
    add_trip("RA_8178", 0, s178_ns_wd, [("Montemor-O-Novo", "13:20"), ("S. Geraldo", "13:38"),
                                        ("Ciborro", "13:48"), ("Brotas", "14:00")])
    add_trip("RA_8178", 0, s178_ns_wd, [("Montemor-O-Novo", "19:00"), ("S. Geraldo", "19:18"),
                                        ("Ciborro", "19:28"), ("Brotas", "19:40"), ("Mora", "19:55")])
    # Non-school, Mora -> Montemor-O-Novo
    add_trip("RA_8178", 1, s178_ns_wd, [("Mora", "07:15"), ("Brotas", "07:30"),
                                        ("Ciborro", "07:42"), ("S. Geraldo", "07:52"),
                                        ("Montemor-O-Novo", "08:10")])
    # Source cell Brotas 14:00 is contradictory with Ciborro 13:48 / S. Geraldo
    # 13:58; to avoid inventing a time, Brotas is omitted on this run.
    add_trip("RA_8178", 1, s178_ns_wd, [("Ciborro", "13:48"), ("S. Geraldo", "13:58"),
                                        ("Montemor-O-Novo", "14:16")])
    add_trip("RA_8178", 1, s178_ns_mon, [("Mora", "13:00"), ("Brotas", "13:15")])

    # ================================================================ E202 / 8202
    add_route("RA_8202", "8202", "Linha 8202 — Redondo — Reguengos de Monsaraz (01/06/2026)")
    sch_202 = school - {MUN_REGUENGOS}
    s202_sch = svc("E202_ESC_SEG_SEX", sch_202)
    s202_ns = svc("E202_NAO_TER_QUI", wd(non_school, 1, 3) - {MUN_REGUENGOS})

    seq_out_202 = ["Redondo", "Vigia", "Montoito (Cruztº.)", "Montoito", "Montoito (Cruztº.)",
                   "Aldeias Montoito", "Montoito (Cruztº.)", "Falcoeiras", "Caridade", "Reguengos Monsaraz"]
    # outbound columns 08:10 / 18:30 / 13:50
    out_202 = [
        ["08:10", "08:20", "08:30", "08:31", "08:32", "08:34", "08:36", "08:41", "08:46", "08:50"],
        ["18:30", "18:40", "18:50", "18:51", "18:52", "18:54", "18:56", "19:01", "19:06", "19:10"],
        ["13:50", "14:00", "14:10", "14:11", "14:12", "14:14", "14:16", "14:21", "14:26", "14:30"],
    ]
    for times in out_202:
        add_trip("RA_8202", 0, s202_sch, list(zip(seq_out_202, times)))
    seq_ret_202 = ["Reguengos Monsaraz", "Caridade", "Falcoeiras", "Montoito (Cruztº.)", "Aldeias Montoito",
                   "Montoito (Cruztº.)", "Montoito", "Montoito (Cruztº.)", "Vigia", "Redondo"]
    ret_202 = [
        ["06:55", "06:59", "07:04", "07:09", "07:11", "07:13", "07:14", "07:15", "07:25", "07:35"],
        ["13:15", "13:19", "13:24", "13:29", "13:31", "13:33", "13:34", "13:35", "13:45", "13:55"],
        ["17:00", "17:04", "17:09", "17:14", "17:16", "17:18", "17:19", "17:20", "17:30", "17:40"],
    ]
    for times in ret_202:
        add_trip("RA_8202", 1, s202_sch, list(zip(seq_ret_202, times)))
    # Non-school Tue/Thu
    add_trip("RA_8202", 0, s202_ns, [
        ("Redondo", "13:00"), ("Vigia", "13:10"), ("Montoito (Cruztº.)", "13:20"), ("Montoito", "13:21"),
        ("Montoito (Cruztº.)", "13:22"), ("Aldeias Montoito", "13:24"), ("Montoito (Cruztº.)", "13:26")])
    add_trip("RA_8202", 1, s202_ns, [
        ("Montoito (Cruztº.)", "09:00"), ("Aldeias Montoito", "09:02"), ("Montoito (Cruztº.)", "09:04"),
        ("Montoito", "09:05"), ("Montoito (Cruztº.)", "09:06"), ("Vigia", "09:16"), ("Redondo", "09:26")])

    # ================================================================ E919 / 8919
    add_route("RA_8919", "8919", "Linha 8919 — Avis — Évora (30/09/2026)")
    s919_sch = svc("E919_ESC_SEG_SEX", school)
    s919_wed = svc("E919_ESC_QUA", wd(school, 2))
    ns_919 = ns_pascoa - august
    s919_ns = svc("E919_NAO_EXC_AGOSTO", ns_919)
    s919_aug = svc("E919_AGOSTO", aug_wd)

    # School Avis -> Évora (06:45) with published waits at Estremoz and Vila Viçosa
    add_trip("RA_8919", 0, s919_sch, [
        ("Avis", "06:45"), ("Ervedal", "06:54"), ("Cano", "07:05"), ("Sousel", "07:15"),
        ("Stª. Vitória Ameixial", "07:27"), ("Estremoz", "07:40", "07:50"), ("Arcos", "08:00"),
        ("Borba", "08:10"), ("Vila Viçosa", "08:25", "08:45"), ("Bencatel", "08:52"),
        ("Alto Cabeças", "09:00"), ("Redondo", "09:14"), ("S. Miguel Machede", "09:31"), ("Évora", "09:54")])
    # School return Vila Viçosa -> Avis (17:10)
    add_trip("RA_8919", 1, s919_sch, [
        ("Vila Viçosa", "17:10"), ("Borba", "17:18"), ("Arcos", "17:28"),
        ("Estremoz", "17:38", "17:45"), ("Stª. Vitória Ameixial", "17:58"), ("Sousel", "18:10"),
        ("Cano", "18:20"), ("Ervedal", "18:31"), ("Avis", "18:40")])
    # Wednesday partial return Vila Viçosa -> Borba
    add_trip("RA_8919", 1, s919_wed, [("Vila Viçosa", "13:30"), ("Borba", "13:38")])
    # Non-school (except August)
    add_trip("RA_8919", 0, s919_ns, [
        ("Avis", "06:45"), ("Ervedal", "06:54"), ("Cano", "07:05"), ("Sousel", "07:15"),
        ("Stª. Vitória Ameixial", "07:27"), ("Estremoz", "07:40", "07:40"), ("Arcos", "07:50"),
        ("Borba", "08:00"), ("Vila Viçosa", "08:08", "08:45"), ("Bencatel", "08:52"),
        ("Alto Cabeças", "09:00"), ("Redondo", "09:14"), ("S. Miguel Machede", "09:31"), ("Évora", "09:54")])
    add_trip("RA_8919", 0, s919_ns, [
        ("Estremoz", "13:50"), ("Arcos", "14:00"), ("Borba", "14:10"), ("Vila Viçosa", "14:18")])
    add_trip("RA_8919", 1, s919_ns, [
        ("Redondo", "07:55"), ("Alto Cabeças", "08:09"), ("Bencatel", "08:17"),
        ("Vila Viçosa", "08:24", "08:35"), ("Borba", "08:43"), ("Estremoz", "08:58")])
    add_trip("RA_8919", 1, s919_ns, [
        ("Vila Viçosa", "17:10"), ("Borba", "17:18"), ("Arcos", "17:28"),
        ("Estremoz", "17:38", "17:45"), ("Stª. Vitória Ameixial", "17:58"), ("Sousel", "18:10"),
        ("Cano", "18:20"), ("Ervedal", "18:31"), ("Avis", "18:40")])
    # August
    add_trip("RA_8919", 0, s919_aug, [
        ("Cano", "07:10"), ("Sousel", "07:20"), ("Stª. Vitória Ameixial", "07:32"),
        ("Estremoz", "07:45", "07:45"), ("Arcos", "07:55"), ("Borba", "08:05"),
        ("Vila Viçosa", "08:13", "08:45"), ("Bencatel", "08:52"), ("Alto Cabeças", "09:00"),
        ("Redondo", "09:14"), ("S. Miguel Machede", "09:31"), ("Évora", "09:54")])
    add_trip("RA_8919", 0, s919_aug, [
        ("Estremoz", "13:50"), ("Arcos", "14:00"), ("Borba", "14:10"), ("Vila Viçosa", "14:18")])
    add_trip("RA_8919", 1, s919_aug, [
        ("Vila Viçosa", "17:10"), ("Borba", "17:18"), ("Arcos", "17:28"),
        ("Estremoz", "17:38", "17:45"), ("Stª. Vitória Ameixial", "17:58"), ("Sousel", "18:10"),
        ("Cano", "18:20")])

    # ================================================================ E937 / 8937
    add_route("RA_8937", "8937", "Linha 8937 — Arraiolos — Vale do Pereiro (por Igrejinha) (01/11/2025)")
    sch_937 = school - {MUN_ARRAIOLOS}
    s937_mtf = svc("E937_ESC_2_3_5_6", wd(sch_937, 0, 1, 3, 4))
    s937_wed = svc("E937_ESC_QUA", wd(sch_937, 2))
    add_trip("RA_8937", 0, s937_mtf, [
        ("Escola Arraiolos", "13:30"), ("Arraiolos", "13:35"), ("Cerâmica", "13:41"), ("Igrejinha", "13:50")])
    add_trip("RA_8937", 0, s937_mtf, [
        ("Arraiolos", "18:00"), ("Cerâmica", "18:06"), ("Igrejinha", "18:15"),
        ("Santa Justa", "18:26"), ("Vale Pereiro", "18:30")])
    add_trip("RA_8937", 0, s937_wed, [
        ("Escola Arraiolos", "13:30"), ("Arraiolos", "13:30"), ("Cerâmica", "13:36"),
        ("Igrejinha", "13:45"), ("Santa Justa", "13:56"), ("Vale Pereiro", "14:00")])
    add_trip("RA_8937", 0, s937_wed, [
        ("Arraiolos", "18:00"), ("Cerâmica", "18:06"), ("Igrejinha", "18:15"),
        ("Santa Justa", "18:26"), ("Vale Pereiro", "18:30")])
    add_trip("RA_8937", 1, s937_mtf, [
        ("Igrejinha", "13:50"), ("Cerâmica", "13:59"), ("Arraiolos", "14:05")])

    # ================================================================ E076 / 8076
    add_route("RA_8076", "8076", "Linha 8076 — Évora — Sabugueiro (03/11/2025)")
    sch_076 = school - {MUN_ARRAIOLOS}
    ns_076 = ns_pascoa
    s076_sch = svc("E076_ESC_SEG_SEX", sch_076)
    s076_ns = svc("E076_NAO_SEG_SEX", ns_076)
    s076_ns_noaug = svc("E076_NAO_EXC_AGOSTO", ns_076 - august)
    # School Évora -> Sabugueiro
    add_trip("RA_8076", 0, s076_sch, [("Arraiolos", "08:10"), ("Sabugueiro", "08:30")])
    add_trip("RA_8076", 0, s076_sch, [
        ("Évora", "12:45"), ("Graça do Divor", "13:05"), ("Ilhas (Arraiolos)", "13:15"),
        ("Arraiolos", "13:17"), ("Santana Campo", "13:33"), ("S. Pedro Gafanhoeira", "13:39"),
        ("Sabugueiro", "13:45")])
    add_trip("RA_8076", 0, s076_sch, [
        ("Arraiolos", "17:00"), ("Santana Campo", "17:16"), ("S. Pedro Gafanhoeira", "17:22"),
        ("Sabugueiro", "17:28")])
    # 19:04 at Ilhas is contradictory with Arraiolos 19:02; Ilhas omitted on this run.
    add_trip("RA_8076", 0, s076_sch, [
        ("Évora", "18:30"), ("Graça do Divor", "18:50"), ("Arraiolos", "19:02"),
        ("Santana Campo", "19:23"), ("S. Pedro Gafanhoeira", "19:29"), ("Sabugueiro", "19:35")])
    # School Sabugueiro -> Évora
    add_trip("RA_8076", 1, s076_sch, [
        ("Sabugueiro", "06:35"), ("S. Pedro Gafanhoeira", "06:41"), ("Santana Campo", "06:47"),
        ("Arraiolos", "07:03"), ("Ilhas (Arraiolos)", "07:05"), ("Graça do Divor", "07:15"), ("Évora", "07:35")])
    add_trip("RA_8076", 1, s076_sch, [
        ("Sabugueiro", "08:30"), ("S. Pedro Gafanhoeira", "08:36"), ("Santana Campo", "08:42"),
        ("Arraiolos", "08:58")])
    add_trip("RA_8076", 1, s076_sch, [
        ("Sabugueiro", "13:50"), ("S. Pedro Gafanhoeira", "13:56"), ("Santana Campo", "14:02"),
        ("Arraiolos", "14:18"), ("Ilhas (Arraiolos)", "14:20"), ("Graça do Divor", "14:30"), ("Évora", "14:50")])
    add_trip("RA_8076", 1, s076_sch, [
        ("Arraiolos", "17:00"), ("Ilhas (Arraiolos)", "17:02"), ("Graça do Divor", "17:12")])
    add_trip("RA_8076", 1, s076_sch, [("Arraiolos", "17:55"), ("Ilhas (Arraiolos)", "17:57")])
    add_trip("RA_8076", 1, s076_sch, [
        ("Sabugueiro", "17:30"), ("S. Pedro Gafanhoeira", "17:36"), ("Santana Campo", "17:42"),
        ("Arraiolos", "17:58", "18:30"), ("Ilhas (Arraiolos)", "18:32"), ("Graça do Divor", "18:42"),
        ("Évora", "19:02")])
    # Non-school Évora -> Sabugueiro (b: via Ilhas de Arraiolos, no Ilhas timing cell)
    add_trip("RA_8076", 0, s076_ns, [
        ("Évora", "12:45"), ("Graça do Divor", "13:05"), ("Arraiolos", "13:17"),
        ("Santana Campo", "13:33"), ("S. Pedro Gafanhoeira", "13:39"), ("Sabugueiro", "13:45")])
    add_trip("RA_8076", 0, s076_ns, [
        ("Évora", "18:30"), ("Graça do Divor", "18:50"), ("Arraiolos", "19:02"),
        ("Santana Campo", "19:23"), ("S. Pedro Gafanhoeira", "19:29"), ("Sabugueiro", "19:35")])
    # Non-school Sabugueiro -> Évora
    add_trip("RA_8076", 1, s076_ns, [
        ("Sabugueiro", "06:35"), ("S. Pedro Gafanhoeira", "06:41"), ("Santana Campo", "06:47"),
        ("Arraiolos", "07:03"), ("Graça do Divor", "07:15"), ("Évora", "07:35")])
    add_trip("RA_8076", 1, s076_ns_noaug, [
        ("Arraiolos", "17:00"), ("Graça do Divor", "17:12")])
    add_trip("RA_8076", 1, s076_ns, [
        ("Sabugueiro", "13:50"), ("S. Pedro Gafanhoeira", "13:56"), ("Santana Campo", "14:02"),
        ("Arraiolos", "14:18"), ("Graça do Divor", "14:30"), ("Évora", "14:50")])

    # ================================================================ E146A / 8146
    add_route("RA_8146", "8146", "Linha 8146 — Évora — Viana do Alentejo (06/06/2025)")
    sch_146 = school
    sch_146_b = school - {MUN_VIANA}
    s146_sch = svc("E146_ESC_SEG_SEX", sch_146)
    s146_sch_b = svc("E146_ESC_EXC_FER_VIANA", sch_146_b)
    ns_146 = ns_pascoa
    s146_ns_wd = {w: svc(f"E146_NAO_{n}", wd(ns_146, w)) for w, n in enumerate(["SEG", "TER", "QUA", "QUI", "SEX"])}
    s146_ns_noaug = {w: svc(f"E146_NAO_{n}_EXC_AGO", wd(ns_146, w) - august)
                     for w, n in enumerate(["SEG", "TER", "QUA", "QUI", "SEX"])}

    # School outbound Évora -> Viana (6 columns/day)
    add_trip("RA_8146", 0, s146_sch, [
        ("Évora", "07:15"), ("Monte Mira", "07:25"), ("Vale Anciada", "07:33"),
        ("Aguiar", "07:41"), ("Viana Alentejo", "07:50")])
    add_trip("RA_8146", 0, s146_sch_b, [("Aguiar", "08:10"), ("Viana Alentejo", "08:19")])
    add_trip("RA_8146", 0, s146_sch_b, [
        ("Évora", "13:05"), ("Monte Mira", "13:15"), ("Vale Anciada", "13:23"),
        ("Aguiar", "13:31"), ("Viana Alentejo", "13:35")])
    add_trip("RA_8146", 0, s146_sch_b, [("Aguiar", "13:45"), ("Viana Alentejo", "13:54")])
    add_trip("RA_8146", 0, s146_sch_b, [("Aguiar", "17:35"), ("Viana Alentejo", "17:44")])
    add_trip("RA_8146", 0, s146_sch, [
        ("Évora", "19:20"), ("Monte Mira", "19:30"), ("Vale Anciada", "19:38"),
        ("Aguiar", "19:46"), ("Viana Alentejo", "19:55")])
    # School return Viana -> Évora (5 columns/day)
    add_trip("RA_8146", 1, s146_sch_b, [("Viana Alentejo", "07:55"), ("Aguiar", "08:04")])
    add_trip("RA_8146", 1, s146_sch, [
        ("Escola Viana", "08:10"), ("Viana Alentejo", "08:15"), ("Aguiar", "08:24"),
        ("Vale Anciada", "08:32"), ("Monte Mira", "08:40"), ("Évora", "08:50")])
    add_trip("RA_8146", 1, s146_sch_b, [
        ("Escola Viana", "12:25"), ("Viana Alentejo", "12:25"), ("Aguiar", "12:34"),
        ("Vale Anciada", "12:42"), ("Monte Mira", "12:50"), ("Évora", "12:55")])
    add_trip("RA_8146", 1, s146_sch_b, [("Viana Alentejo", "13:35"), ("Aguiar", "13:44")])
    add_trip("RA_8146", 1, s146_sch_b, [("Viana Alentejo", "17:25"), ("Aguiar", "17:34")])
    # Non-school outbound (Mon/Wed/Fri 3 cols; Tue/Thu 6 cols)
    for w in range(5):
        add_trip("RA_8146", 0, s146_ns_wd[w], [
            ("Évora", "07:30"), ("Monte Mira", "07:40"), ("Vale Anciada", "07:48"),
            ("Aguiar", "07:56"), ("Viana Alentejo", "08:05")])
        add_trip("RA_8146", 0, s146_ns_noaug[w], [
            ("Évora", "13:05"), ("Monte Mira", "13:15"), ("Vale Anciada", "13:23"),
            ("Aguiar", "13:31"), ("Viana Alentejo", "13:35")])
        add_trip("RA_8146", 0, s146_ns_wd[w], [
            ("Évora", "19:15"), ("Monte Mira", "19:25"), ("Vale Anciada", "19:33"),
            ("Aguiar", "19:41"), ("Viana Alentejo", "19:50")])
        if w in (1, 3):
            add_trip("RA_8146", 0, s146_ns_wd[w], [("Aguiar", "09:30"), ("Viana Alentejo", "09:39")])
            add_trip("RA_8146", 0, s146_ns_wd[w], [("Aguiar", "13:15"), ("Viana Alentejo", "13:24")])
            add_trip("RA_8146", 0, s146_ns_wd[w], [("Aguiar", "18:10"), ("Viana Alentejo", "18:19")])
    # Non-school return Viana -> Évora
    # Mon/Wed/Fri: 08:05 (Escola Viana), 13:45 (Escola Viana), 19:50 (Viana).
    # Tue/Thu: 08:15 (Viana, sem Escola), 09:15, 13:00, 13:45 (Escola Viana), 18:00, 19:50.
    for w in range(5):
        if w in (1, 3):
            add_trip("RA_8146", 1, s146_ns_wd[w], [
                ("Viana Alentejo", "08:15"), ("Aguiar", "08:24"), ("Vale Anciada", "08:32"),
                ("Monte Mira", "08:40"), ("Évora", "08:50")])
            add_trip("RA_8146", 1, s146_ns_wd[w], [("Viana Alentejo", "09:15"), ("Aguiar", "09:24")])
            add_trip("RA_8146", 1, s146_ns_wd[w], [("Viana Alentejo", "13:00"), ("Aguiar", "13:09")])
            add_trip("RA_8146", 1, s146_ns_noaug[w], [
                ("Escola Viana", "13:45"), ("Viana Alentejo", "13:45"), ("Aguiar", "13:54"),
                ("Vale Anciada", "14:02"), ("Monte Mira", "14:10"), ("Évora", "14:15")])
            add_trip("RA_8146", 1, s146_ns_wd[w], [("Viana Alentejo", "18:00"), ("Aguiar", "18:09")])
            add_trip("RA_8146", 1, s146_ns_wd[w], [
                ("Viana Alentejo", "19:50"), ("Aguiar", "19:59"), ("Vale Anciada", "20:07"),
                ("Monte Mira", "20:15"), ("Évora", "20:25")])
        else:
            add_trip("RA_8146", 1, s146_ns_wd[w], [
                ("Escola Viana", "08:05"), ("Viana Alentejo", "08:15"), ("Aguiar", "08:24"),
                ("Vale Anciada", "08:32"), ("Monte Mira", "08:40"), ("Évora", "08:50")])
            add_trip("RA_8146", 1, s146_ns_noaug[w], [
                ("Escola Viana", "13:45"), ("Viana Alentejo", "13:45"), ("Aguiar", "13:54"),
                ("Vale Anciada", "14:02"), ("Monte Mira", "14:10"), ("Évora", "14:15")])
            add_trip("RA_8146", 1, s146_ns_wd[w], [
                ("Viana Alentejo", "19:50"), ("Aguiar", "19:59"), ("Vale Anciada", "20:07"),
                ("Monte Mira", "20:15"), ("Évora", "20:25")])

    # ================================================================ E931 / 8931
    add_route("RA_8931", "8931", "Linha 8931 — Reguengos de Monsaraz — Vila Viçosa (por Montes Juntos) (01/05/2025)")
    sch_931 = school - {MUN_REGUENGOS}
    ns_931 = ns_pascoa
    s931_mt = svc("E931_ESC_2_3", wd(sch_931, 0, 1))
    s931_mt_b = svc("E931_ESC_2_3_EXC_REGUENGOS", wd(sch_931, 0, 1) - {MUN_REGUENGOS})
    s931_qua = svc("E931_ESC_QUA", wd(sch_931, 2))
    s931_qua_b = svc("E931_ESC_QUA_EXC_REGUENGOS", wd(sch_931, 2) - {MUN_REGUENGOS})
    s931_qs = svc("E931_ESC_5_6", wd(sch_931, 3, 4))
    s931_qs_b = svc("E931_ESC_5_6_EXC_REGUENGOS", wd(sch_931, 3, 4) - {MUN_REGUENGOS})
    s931_ns = svc("E931_NAO_SEG_SEX", ns_931)
    s931_ns_noaug = svc("E931_NAO_EXC_AGOSTO", ns_931 - august)

    # School outbound Reguengos -> Vila Viçosa
    full_0645 = [("Reguengos Monsaraz", "06:45"), ("Casas Novas", "07:00"), ("Aldeia Venda", "07:08"),
                 ("Cabeça Carneiro", "07:22"), ("Montes Juntos", "07:30"), ("Capelins", "07:37"),
                 ("Terena", "07:49"), ("Alandroal", "08:04", "08:05"), ("Pardais", "08:10"),
                 ("Vila Viçosa", "08:20")]
    # Mon/Tue (col3 b 13:45 separate service exclusion; other columns don't need)
    add_trip("RA_8931", 0, s931_mt, full_0645)
    add_trip("RA_8931", 0, s931_mt, [("Terena", "06:40"), ("Alandroal", "06:55")])
    add_trip("RA_8931", 0, s931_mt, [
        ("Reguengos Monsaraz", "07:10"), ("Casas Novas", "07:25"), ("Aldeia Pias", "07:30"),
        ("Aldeia Venda", "07:34"), ("Terena", "07:50")])
    add_trip("RA_8931", 0, s931_mt_b, [
        ("Reguengos Monsaraz", "13:45"), ("Casas Novas", "14:00"), ("Aldeia Pias", "14:05"),
        ("Aldeia Venda", "14:09")])
    add_trip("RA_8931", 0, s931_mt, [
        ("Alandroal", "17:35"), ("Pardais", "17:40"), ("Vila Viçosa", "17:50")])
    add_trip("RA_8931", 0, s931_mt, [("Aldeia Venda", "17:45"), ("Terena", "18:00")])
    # Wed (7 columns)
    add_trip("RA_8931", 0, s931_qua, full_0645)
    add_trip("RA_8931", 0, s931_qua, [("Terena", "06:40"), ("Alandroal", "06:55")])
    add_trip("RA_8931", 0, s931_qua, [
        ("Reguengos Monsaraz", "07:10"), ("Casas Novas", "07:25"), ("Aldeia Pias", "07:30"),
        ("Aldeia Venda", "07:34"), ("Terena", "07:50"), ("Alandroal", "08:05", "08:05"),
        ("Pardais", "08:10"), ("Vila Viçosa", "08:20")])
    add_trip("RA_8931", 0, s931_qua_b, [
        ("Reguengos Monsaraz", "13:45"), ("Casas Novas", "14:00"), ("Aldeia Pias", "14:04"),
        ("Aldeia Venda", "14:08"), ("Cabeça Carneiro", "14:22"), ("Montes Juntos", "14:30")])
    add_trip("RA_8931", 0, s931_qua, [
        ("Montes Juntos", "14:50"), ("Capelins", "14:57"), ("Terena", "15:10"), ("Alandroal", "15:25")])
    add_trip("RA_8931", 0, s931_qua, [
        ("Alandroal", "17:35"), ("Pardais", "17:40"), ("Vila Viçosa", "17:50")])
    add_trip("RA_8931", 0, s931_qua, [("Aldeia Venda", "17:45"), ("Terena", "18:00")])
    # Thu/Fri (6 columns)
    add_trip("RA_8931", 0, s931_qs, full_0645)
    add_trip("RA_8931", 0, s931_qs, [("Terena", "06:40"), ("Alandroal", "06:55")])
    add_trip("RA_8931", 0, s931_qs, [
        ("Reguengos Monsaraz", "07:10"), ("Casas Novas", "07:25"), ("Aldeia Pias", "07:30"),
        ("Aldeia Venda", "07:34"), ("Terena", "07:50"), ("Alandroal", "08:05", "08:05"),
        ("Pardais", "08:10"), ("Vila Viçosa", "08:20")])
    add_trip("RA_8931", 0, s931_qs_b, [
        ("Reguengos Monsaraz", "13:45"), ("Casas Novas", "14:00"), ("Aldeia Pias", "14:05"),
        ("Aldeia Venda", "14:09")])
    add_trip("RA_8931", 0, s931_qs, [
        ("Alandroal", "17:35"), ("Pardais", "17:40"), ("Vila Viçosa", "17:50")])
    add_trip("RA_8931", 0, s931_qs, [("Aldeia Venda", "17:45"), ("Terena", "18:00")])

    # School return Vila Viçosa -> Reguengos
    trip_terena_0750 = [("Terena", "07:50"), ("Aldeia Venda", "08:10"), ("Aldeia Pias", "08:14"),
                        ("Casas Novas", "08:18"), ("Reguengos Monsaraz", "08:33")]
    trip_avenda_1410 = [("Aldeia Venda", "14:10"), ("Aldeia Pias", "14:14"),
                        ("Casas Novas", "14:18"), ("Reguengos Monsaraz", "14:34")]
    trip_vv_1400_al = [("Vila Viçosa", "14:00"), ("Pardais", "14:10"), ("Alandroal", "14:15")]
    trip_vv_1630_avenda = [("Vila Viçosa", "16:30"), ("Pardais", "16:40"), ("Alandroal", "16:45"),
                           ("Terena", "17:00"), ("Capelins", "17:12"), ("Montes Juntos", "17:19"),
                           ("Cabeça Carneiro", "17:27"), ("Aldeia Venda", "17:41")]
    trip_vv_1720_al = [("Vila Viçosa", "17:20"), ("Pardais", "17:30"), ("Alandroal", "17:35")]
    trip_vv_1815_full = [("Vila Viçosa", "18:15"), ("Pardais", "18:25"), ("Alandroal", "18:30"),
                         ("Terena", "18:45"), ("Capelins", "18:57"), ("Montes Juntos", "19:04"),
                         ("Cabeça Carneiro", "19:12"), ("Aldeia Venda", "19:26"), ("Aldeia Pias", "19:30"),
                         ("Casas Novas", "19:34"), ("Reguengos Monsaraz", "19:49")]
    # Mon/Tue
    add_trip("RA_8931", 1, s931_mt_b, trip_terena_0750)
    add_trip("RA_8931", 1, s931_mt_b, trip_avenda_1410)
    add_trip("RA_8931", 1, s931_mt, trip_vv_1400_al)
    add_trip("RA_8931", 1, s931_mt, trip_vv_1630_avenda)
    add_trip("RA_8931", 1, s931_mt, trip_vv_1720_al)
    add_trip("RA_8931", 1, s931_mt, trip_vv_1815_full)
    # Wed
    add_trip("RA_8931", 1, s931_qua_b, trip_terena_0750)
    add_trip("RA_8931", 1, s931_qua, [
        ("Vila Viçosa", "14:00"), ("Pardais", "14:10"), ("Alandroal", "14:15"), ("Terena", "14:30"),
        ("Capelins", "14:42"), ("Montes Juntos", "14:50"), ("Cabeça Carneiro", "14:58"),
        ("Aldeia Venda", "15:12"), ("Aldeia Pias", "15:16"), ("Casas Novas", "15:20"),
        ("Reguengos Monsaraz", "15:35")])
    add_trip("RA_8931", 1, s931_qua, trip_vv_1630_avenda)
    add_trip("RA_8931", 1, s931_qua, trip_vv_1720_al)
    add_trip("RA_8931", 1, s931_qua, trip_vv_1815_full)
    # Thu/Fri
    add_trip("RA_8931", 1, s931_qs_b, trip_terena_0750)
    add_trip("RA_8931", 1, s931_qs_b, trip_avenda_1410)
    add_trip("RA_8931", 1, s931_qs, trip_vv_1400_al)
    add_trip("RA_8931", 1, s931_qs, trip_vv_1630_avenda)
    add_trip("RA_8931", 1, s931_qs, trip_vv_1720_al)
    add_trip("RA_8931", 1, s931_qs, trip_vv_1815_full)
    # Non-school
    add_trip("RA_8931", 0, s931_ns, [
        ("Reguengos Monsaraz", "07:00"), ("Casas Novas", "07:15"), ("Aldeia Pias", "07:19"),
        ("Aldeia Venda", "07:23"), ("Cabeça Carneiro", "07:37"), ("Montes Juntos", "07:45"),
        ("Capelins", "07:52"), ("Terena", "08:04", "08:05"), ("Alandroal", "08:20"),
        ("Pardais", "08:25"), ("Vila Viçosa", "08:35")])
    add_trip("RA_8931", 1, s931_ns, [
        ("Vila Viçosa", "18:15"), ("Pardais", "18:25"), ("Alandroal", "18:30"),
        ("Terena", "18:45", "18:45"), ("Capelins", "18:57"), ("Montes Juntos", "19:04"),
        ("Cabeça Carneiro", "19:12"), ("Aldeia Venda", "19:26"), ("Aldeia Pias", "19:30"),
        ("Casas Novas", "19:34"), ("Reguengos Monsaraz", "19:49")])
    add_trip("RA_8931", 1, s931_ns_noaug, [
        ("Vila Viçosa", "17:20"), ("Pardais", "17:30"), ("Alandroal", "17:35")])

    # --------------------------------------------------------------- calendars
    day_fields = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    cal_rows, cd_rows = [], []
    for sid_, dates in sorted(service_dates.items()):
        mask = {d.weekday() for d in dates}
        start, end = min(dates), max(dates)
        cal_rows.append({
            "service_id": sid_, **{w: int(i in mask) for i, w in enumerate(day_fields)},
            "start_date": start.strftime("%Y%m%d"), "end_date": end.strftime("%Y%m%d")})
        d = start
        while d <= end:
            if d.weekday() in mask and d not in dates:
                cd_rows.append({"service_id": sid_, "date": d.strftime("%Y%m%d"), "exception_type": "2"})
            d += timedelta(days=1)

    stop_rows = []
    for name in sorted(used_stops):
        lat, lon, src = STOPS[name]
        stop_rows.append({"stop_id": sid(name), "stop_name": name, "stop_lat": f"{lat:.6f}",
                          "stop_lon": f"{lon:.6f}", "stop_code": "", "stop_desc": src})

    url = "https://www.rodalentejo.pt/html/servicos.asp"
    agency = [{"agency_id": "RA", "agency_name": "Rodoviária do Alentejo, S.A.",
               "agency_url": "https://www.rodalentejo.pt/", "agency_timezone": "Europe/Lisbon", "agency_lang": "pt"}]
    attributions = [{"attribution_id": "RA_SRC", "agency_id": "RA",
                     "organization_name": "Rodoviária do Alentejo, S.A.", "attribution_url": url,
                     "is_producer": 1, "is_operator": 1, "is_authority": 0}]
    feed_info = [{
        "feed_publisher_name": "Recolha pessoal não oficial — Rodoviária do Alentejo (linhas 8178, 8202, 8919, 8937, 8076, 8146 e 8931; PDFs oficiais)",
        "feed_publisher_url": url, "feed_lang": "pt",
        "feed_start_date": FEED_START.strftime("%Y%m%d"), "feed_end_date": FEED_END.strftime("%Y%m%d"),
        "feed_version": "2026-12-29-recolha-pessoal-nao-oficial",
        "feed_contact_url": url,
    }]
    files = {
        "agency.txt": write_csv(agency, ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang"]),
        "stops.txt": write_csv(stop_rows, ["stop_id", "stop_name", "stop_lat", "stop_lon", "stop_code", "stop_desc"]),
        "routes.txt": write_csv(route_rows, ["route_id", "agency_id", "route_short_name", "route_long_name", "route_type"]),
        "trips.txt": write_csv(trip_rows, ["route_id", "service_id", "trip_id", "trip_headsign", "direction_id"]),
        "stop_times.txt": write_csv(st_rows, ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"]),
        "calendar.txt": write_csv(cal_rows, ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"]),
        "calendar_dates.txt": write_csv(cd_rows, ["service_id", "date", "exception_type"]),
        "attributions.txt": write_csv(attributions, ["attribution_id", "agency_id", "organization_name", "attribution_url", "is_producer", "is_operator", "is_authority"]),
        "feed_info.txt": write_csv(feed_info, ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version", "feed_contact_url"]),
    }
    zp = os.path.join(OUT, "rodoviaria-alentejo-restantes.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, content in files.items():
            z.writestr(fn, content)
    per_route = {}
    for r in trip_rows:
        per_route[r["route_id"]] = per_route.get(r["route_id"], 0) + 1
    stats = {"routes": len(route_rows), "trips": len(trip_rows), "stops": len(stop_rows),
             "stop_times": len(st_rows), "services": len(cal_rows),
             "calendar_dates_removals": len(cd_rows),
             "trips_by_route": per_route,
             "service_dates": {k: len(v) for k, v in sorted(service_dates.items())}}
    print("wrote", zp, {k: stats[k] for k in ["routes", "trips", "stops", "stop_times", "services", "calendar_dates_removals"]})
    print("trips_by_route", per_route)
    json.dump(stats, open(os.path.join(OUT, "stats_rodoviaria_alentejo_restantes.json"), "w"),
              ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
