#!/usr/bin/env python3
"""Personal (unofficial) GTFS for the remaining Rodoviária do Alentejo lines
in Alentejo Central / interior (17 lines beyond gtfs/rodoviaria-alentejo-central).

PDFs are the ones archived at rodalentejo.pt/XlsHtml/<CODE>.pdf (29-30/12/2026).
Times are transcribed from the PDFs; missing cells are omitted, never invented.
"""
import json, os, re, sys, unicodedata
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G

OUT = os.path.join(ROOT, "out")
RAW = os.path.join(ROOT, "raw")
CACHE_PATH = os.path.join(RAW, "geocode_cache.json")
os.makedirs(OUT, exist_ok=True)

CARN = G.CARNIVAL_TUE
EAST = G.EASTER_MON
MUN_ALANDROAL = date(2027, 4, 5)
MUN_MOURAO = date(2027, 2, 2)
MUN_REGUENGOS = date(2027, 6, 13)
MUN_EVORA = date(2027, 6, 29)
MUN_VENDAS = date(2027, 9, 7)
MUN_MONTEMOR = date(2027, 3, 8)
MUN_VIANA = date(2027, 1, 13)

ALL_WD = {d for d in G.all_days() if d.weekday() < 5 and d not in G.HOLIDAYS}
SCH = G.school_days()

def U(excl=(), no_aug=False, only_aug=False, wds=None):
    s = set(ALL_WD)
    if wds is not None: s = {d for d in s if d.weekday() in wds}
    if no_aug: s = {d for d in s if d.month != 8}
    if only_aug: s = {d for d in s if d.month == 8}
    return s - set(excl)

def S(wds=None, excl=(), no_aug=False, only_aug=False):
    s = set(SCH)
    if wds is not None: s = {d for d in s if d.weekday() in wds}
    if no_aug: s = {d for d in s if d.month != 8}
    if only_aug: s = {d for d in s if d.month == 8}
    return s - set(excl)

MON, TUE, WED, THU, FRI = 0, 1, 2, 3, 4
# Common date sets
UT = U()
UP = U(excl=[CARN, EAST])
UNP = U(excl=[CARN, EAST], no_aug=True)
UNPS = U(excl=[EAST], no_aug=True)
UNOC = U(excl=[CARN])
AUG = U(excl=[CARN, EAST], only_aug=True)
UFRI = U(wds={FRI})
SC = S()
SC_EV = S(excl=[MUN_EVORA])
SC_VN = S(excl=[MUN_VENDAS])
SC_AL = S(excl=[MUN_ALANDROAL])
UP_EV = U(excl=[CARN, EAST, MUN_EVORA], no_aug=True)


def T(dates, stops, direction=0):
    return (dates, stops, direction)

ROUTES = []

# ---------------------------------------------------------------- 8052
SC_MTT = S(wds={MON, TUE, THU})
SC_W = S(wds={WED})
SC_F = S(wds={FRI})
ROUTES.append({
    "code": "8052", "long": "Linha 8052 — Évora — Viana do Alentejo (18/12/2024)",
    "trips": [
        # school, Mon/Tue/Thu
        T(SC_MTT, [("Évora","07:50"),("S. Manços","08:13"),("Monte Trigo","08:24"),("Portel","08:39")],0),
        T(SC_MTT, [("S. Bartolomeu Outeiro","07:55"),("Viana do Alentejo","08:10")],0),
        T(SC_MTT, [("Évora","13:35"),("S. Manços","13:58"),("Monte Trigo","14:09"),("Portel","14:24"),("Portel","14:30"),("Santana","14:45"),("Oriola","14:58"),("S. Bartolomeu Outeiro","15:11"),("Viana do Alentejo","15:26")],0),
        T(SC_MTT, [("Évora","17:10"),("S. Manços","17:33"),("Monte Trigo","17:44"),("Portel","17:59")],0),
        T(SC_MTT, [("Évora","17:30"),("S. Manços","17:53"),("Monte Trigo","18:04"),("Portel","18:19"),("Portel","18:20"),("Santana","18:35"),("Oriola","18:48")],0),
        T(SC_MTT, [("Évora","19:30"),("S. Manços","19:53"),("Monte Trigo","20:04"),("Portel","20:19")],0),
        T(SC_MTT, [("Monte Trigo","06:25"),("S. Manços","06:36"),("Évora","06:59")],1),
        T(SC_MTT, [("Oriola","06:30"),("Santana","06:43"),("Portel","06:58"),("Portel","07:00"),("Monte Trigo","07:15"),("S. Manços","07:26"),("Évora","07:49")],1),
        T(SC_MTT, [("Oriola","08:10"),("Portel","08:25")],1),
        T(SC_MTT, [("Portel","14:10"),("Monte Trigo","14:25"),("S. Manços","14:36"),("Évora","14:59")],1),
        T(SC_MTT, [("Portel","16:45"),("Monte Trigo","17:00"),("S. Manços","17:11"),("Évora","17:34")],1),
        T(SC_MTT, [("Viana do Alentejo","17:25"),("S. Bartolomeu Outeiro","17:40"),("Oriola","17:53"),("Portel","18:08"),("Portel","18:20"),("Monte Trigo","18:35"),("S. Manços","18:46"),("Évora","19:09")],1),
        # school, Wed
        T(SC_W, [("Évora","07:50"),("S. Manços","08:13"),("Monte Trigo","08:24"),("Portel","08:39")],0),
        T(SC_W, [("S. Bartolomeu Outeiro","07:55"),("Viana do Alentejo","08:10")],0),
        T(SC_W, [("Portel","13:00"),("Oriola","13:15"),("Viana do Alentejo","13:30")],0),
        T(SC_W, [("Évora","13:35"),("S. Manços","13:58"),("Monte Trigo","14:09"),("Portel","14:24"),("Portel","14:30"),("Santana","14:45"),("Oriola","14:58")],0),
        T(SC_W, [("Évora","17:10"),("S. Manços","17:33"),("Monte Trigo","17:44"),("Portel","17:59")],0),
        T(SC_W, [("Évora","17:30"),("S. Manços","17:53"),("Monte Trigo","18:04"),("Portel","18:19"),("Portel","18:20"),("Santana","18:35"),("Oriola","18:48")],0),
        T(SC_W, [("Évora","19:30"),("S. Manços","19:53"),("Monte Trigo","20:04"),("Portel","20:19")],0),
        T(SC_W, [("Portel","18:20"),("Monte Trigo","18:35"),("S. Manços","18:46"),("Évora","19:09")],1),
        T(SC_W, [("Monte Trigo","06:25"),("S. Manços","06:36"),("Évora","06:59")],1),
        T(SC_W, [("Oriola","06:30"),("Santana","06:43"),("Portel","06:58"),("Portel","07:00"),("Monte Trigo","07:15"),("S. Manços","07:26"),("Évora","07:49")],1),
        T(SC_W, [("Oriola","08:10"),("Portel","08:25")],1),
        T(SC_W, [("Viana do Alentejo","13:35"),("S. Bartolomeu Outeiro","13:50"),("Oriola","14:03"),("Portel","14:18")],1),
        T(SC_W, [("Portel","14:30"),("Monte Trigo","14:45"),("S. Manços","14:56"),("Évora","15:19")],1),
        T(SC_W, [("Portel","18:20"),("Monte Trigo","18:35"),("S. Manços","18:46"),("Évora","19:09")],1),
        # school, Fri
        T(SC_F, [("Évora","07:50"),("S. Manços","08:13"),("Monte Trigo","08:24"),("Portel","08:39")],0),
        T(SC_F, [("S. Bartolomeu Outeiro","07:55"),("Viana do Alentejo","08:10")],0),
        T(SC_F, [("Évora","13:35"),("S. Manços","13:58"),("Monte Trigo","14:09"),("Portel","14:24"),("Portel","14:30"),("Santana","14:45"),("Oriola","14:58")],0),
        T(SC_F, [("Portel","13:00"),("Oriola","13:15"),("Viana do Alentejo","13:30")],0),
        T(SC_F, [("Évora","17:10"),("S. Manços","17:33"),("Monte Trigo","17:44"),("Portel","17:59")],0),
        T(SC_F, [("Évora","17:30"),("S. Manços","17:53"),("Monte Trigo","18:04"),("Portel","18:19"),("Portel","18:20"),("Santana","18:35"),("Oriola","18:48")],0),
        T(SC_F, [("Évora","19:30"),("S. Manços","19:53"),("Monte Trigo","20:04"),("Portel","20:19")],0),
        T(SC_F, [("Monte Trigo","06:25"),("S. Manços","06:36"),("Évora","06:59")],1),
        T(SC_F, [("Oriola","06:30"),("Santana","06:43"),("Portel","06:58"),("Portel","07:00"),("Monte Trigo","07:15"),("S. Manços","07:26"),("Évora","07:49")],1),
        T(SC_F, [("Oriola","08:10"),("Portel","08:25")],1),
        T(SC_F, [("Portel","14:10"),("Monte Trigo","14:25"),("S. Manços","14:36"),("Évora","14:59")],1),
        T(SC_F, [("Portel","16:45"),("Monte Trigo","17:00"),("S. Manços","17:11"),("Évora","17:34")],1),
        T(SC_F, [("Viana do Alentejo","13:35"),("S. Bartolomeu Outeiro","13:50"),("Oriola","14:03"),("Portel","14:18")],1),
        T(SC_F, [("Portel","18:20"),("Monte Trigo","18:35"),("S. Manços","18:46"),("Évora","19:09")],1),
        # non-school
        T(UP, [("Évora","07:50"),("S. Manços","08:13"),("Monte Trigo","08:24"),("Portel","08:39")],0),
        T(UP, [("Évora","13:35"),("S. Manços","13:58"),("Monte Trigo","14:09"),("Portel","14:24")],0),
        T(UP, [("Évora","17:30"),("S. Manços","17:53"),("Monte Trigo","18:04"),("Portel","18:19"),("Portel","18:20"),("Santana","18:35"),("Oriola","18:48")],0),
        T(UP, [("Évora","19:30"),("S. Manços","19:53"),("Monte Trigo","20:04"),("Portel","20:19")],0),
        T(UP, [("Monte Trigo","06:25"),("S. Manços","06:36"),("Évora","06:59")],1),
        T(UP, [("Oriola","06:30"),("Santana","06:43"),("Portel","06:58"),("Portel","07:00"),("Monte Trigo","07:15"),("S. Manços","07:26"),("Évora","07:49")],1),
        T(UP, [("Portel","14:30"),("Monte Trigo","14:45"),("S. Manços","14:56"),("Évora","15:19")],1),
        T(UP, [("Portel","18:20"),("Monte Trigo","18:35"),("S. Manços","18:46"),("Évora","19:09")],1),
    ]})

# ---------------------------------------------------------------- 8102
def reg_id(a,b,c,d,e,f,g): return [("Évora",a),("Vendinha",b),("Montoito",c),("Aldeias Montoito",d),("Falcoeiras",e),("Caridade",f),("Reguengos de Monsaraz",g)]
def reg_vol(a,b,c,d,e,f,g): return [("Reguengos de Monsaraz",a),("Caridade",b),("Falcoeiras",c),("Aldeias Montoito",d),("Montoito",e),("Vendinha",f),("Évora",g)]
ROUTES.append({
    "code": "8102", "long": "Linha 8102 — Évora — Reguengos de Monsaraz (por Montoito, 17/06/2024)",
    "trips": [
        T(SC, reg_id("06:40","07:10","07:20","07:23","07:30","07:35","07:40"),0),
        T(SC, [("Évora","10:25"),("Vendinha","10:55"),("Montoito","11:05"),("Falcoeiras","11:10"),("Caridade","11:15"),("Reguengos de Monsaraz","11:20")],0),
        T(SC, reg_id("17:45","18:15","18:25","18:28","18:35","18:40","18:45"),0),
        T(SC, reg_id("19:20","19:50","20:00","20:03","20:10","20:15","20:20"),0),
        T(SC, reg_vol("06:15","06:20","06:25","06:32","06:35","06:45","07:15"),1),
        T(SC, reg_vol("11:30","11:35","11:40","11:47","11:50","12:00","12:30"),1),
        T(SC, reg_vol("18:15","18:20","18:25","18:32","18:35","18:45","19:15"),1),
        T(UP, [("Montoito","08:55"),("Aldeias Montoito","08:58"),("Falcoeiras","09:05"),("Caridade","09:10"),("Reguengos de Monsaraz","09:15")],0),
        T(UP, [("Évora","10:25"),("Vendinha","10:55"),("Montoito","11:05"),("Falcoeiras","11:10"),("Caridade","11:15"),("Reguengos de Monsaraz","11:20")],0),
        T(UP, reg_id("17:10","17:40","17:50","17:53","18:00","18:05","18:10"),0),
        T(UP, reg_id("18:15","18:45","18:55","18:58","19:05","19:10","19:15"),0),
        T(UP, reg_vol("06:15","06:20","06:25","06:32","06:35","06:45","07:15"),1),
        T(UP, reg_vol("11:30","11:35","11:40","11:47","11:50","12:00","12:30"),1),
        T(UP, reg_vol("18:15","18:20","18:25","18:28","18:30","18:40","19:10"),1),
    ]})

# ---------------------------------------------------------------- 8104
EV104 = ["Estremoz","Évoramonte","Vale Pereiro (Cruztº.)","Vale Pereiro","Azaruja","Azaruja (Cruztº.)","Garraia","Évora"]
def e104(fw,t): return list(zip(fw,t))
ROUTES.append({
    "code": "8104", "long": "Linha 8104 — Estremoz — Évora (01/09/2022)",
    "trips": [
        T(SC, e104(EV104,["07:30","07:51","08:03","08:07","08:15","08:17","08:32","08:47"]),0),
        T(SC, e104(EV104,["13:50","14:11","14:23","14:27","14:35","14:37","14:52","15:02"]),0),
        T(SC, e104(EV104,["17:45","18:06","18:18","18:22","18:30","18:32","18:47","18:57"]),0),
        T(SC, [("Évoramonte","07:50"),("Estremoz","08:11")],1),
        T(SC, e104(list(reversed(EV104)),["10:25","10:35","10:50","10:52","11:00","11:09","11:21","11:42"]),1),
        T(SC, e104(list(reversed(EV104)),["15:45","15:55","16:10","16:12","16:20","16:24","16:36","16:57"]),1),
        T(SC, e104(list(reversed(EV104)),["17:15","17:25","17:40","17:42","17:50","17:59","18:11","18:32"]),1),
        T(UNP, e104(EV104,["07:30","07:51","08:03","08:07","08:15","08:17","08:32","08:47"]),0),
        T(UNP, e104(EV104,["13:50","14:11","14:23","14:27","14:35","14:37","14:52","15:02"]),0),
        T(UNP, e104(EV104,["17:20","17:41","17:53","17:57","18:05","18:07","18:22","18:32"]),0),
        T(UNP, e104(list(reversed(EV104)),["10:25","10:35","10:50","10:52","11:00","11:04","11:16","11:37"]),1),
        T(UNP, e104(list(reversed(EV104)),["15:45","15:55","16:10","16:12","16:20","16:24","16:36","16:57"]),1),
        T(UNP, e104(list(reversed(EV104)),["17:15","17:25","17:40","17:42","17:50","17:54","18:06","18:27"]),1),
        T(AUG, e104(EV104,["07:30","07:51","08:03","08:07","08:15","08:17","08:32","08:47"]),0),
        T(AUG, e104(EV104,["17:20","17:41","17:53","17:57","18:05","18:07","18:22","18:32"]),0),
        T(AUG, e104(list(reversed(EV104)),["10:25","10:35","10:50","10:52","11:00","11:04","11:16","11:37"]),1),
        T(AUG, e104(list(reversed(EV104)),["15:45","15:55","16:10","16:12","16:20","16:24","16:36","16:57"]),1),
        T(AUG, e104(list(reversed(EV104)),["17:15","17:25","17:40","17:42","17:50","17:54","18:06","18:27"]),1),
    ]})

# ---------------------------------------------------------------- 8136
E136_IDA = ["Évora","Cruztº. E.N. 18 c/ C.M.","Monte Igreja","Monte Vale Diogo","Torre de Coelheiros"]
E136_VOL = ["Torre de Coelheiros","Monte Vale Diogo","Monte Igreja","São Manços","Cruztº. E.N. 18 c/ C.M.","Évora"]
SC_EV_W = S(wds={WED}, excl=[MUN_EVORA])
UNP_EV = U(excl=[CARN, EAST, MUN_EVORA], no_aug=True)
ROUTES.append({
    "code": "8136", "long": "Linha 8136 — Évora — Torre de Coelheiros (16/11/2022)",
    "trips": [
        T(SC_EV, list(zip(E136_IDA,["19:00","19:02","19:19","19:25","19:32"])),0),
        T(SC_EV_W, list(zip(E136_IDA,["13:40","13:42","13:59","14:05","14:12"])),0),
        T(SC_EV, list(zip(E136_VOL,["07:00","07:07","07:13","07:21","07:40","07:50"])),1),
        T(SC_EV_W, [("Torre de Coelheiros","14:15"),("Monte Vale Diogo","14:22"),("Monte Igreja","14:28"),("Cruztº. E.N. 18 c/ C.M.","14:45"),("Évora","14:47")],1),
        T(UNP_EV, list(zip(E136_IDA,["19:00","19:02","19:19","19:25","19:32"])),0),
        T(UNP_EV, list(zip(E136_VOL,["07:00","07:07","07:13","07:21","07:40","07:50"])),1),
        T(AUG, list(zip(E136_IDA,["19:00","19:02","19:19","19:25","19:32"])),0),
        T(AUG, [("Torre de Coelheiros","07:15"),("Monte Vale Diogo","07:22"),("Monte Igreja","07:28"),("Cruztº. E.N. 18 c/ C.M.","07:45"),("Évora","07:47")],1),
    ]})

# ---------------------------------------------------------------- 8145
FV = ["Foros da Afeiteira","Aldeia Frades","Carvalhais (Cruztº.)","Vendas Novas"]
ROUTES.append({
    "code": "8145", "long": "Linha 8145 — Foros da Afeiteira — Vendas Novas (10/10/2022)",
    "trips": [
        T(SC_VN, list(zip(FV,["08:05","08:08","08:11","08:15"])),0),
        T(SC_VN, list(zip(FV,["13:15","13:18","13:21","13:25"])),0),
        T(SC_VN, list(zip(FV,["13:35","13:38","13:41","13:45"])),0),
        T(SC_VN, list(zip(FV,["18:45","18:48","18:51","18:55"])),0),
        T(SC_VN, list(zip(list(reversed(FV)),["07:55","07:59","08:02","08:05"])),1),
        T(SC_VN, list(zip(list(reversed(FV)),["13:05","13:09","13:12","13:15"])),1),
        T(SC_VN, list(zip(list(reversed(FV)),["13:25","13:29","13:32","13:35"])),1),
        T(SC_VN, list(zip(list(reversed(FV)),["18:35","18:39","18:42","18:45"])),1),
    ]})

# ---------------------------------------------------------------- 8164
SR = ["São Romão","Capuchos","Vila Viçosa"]
ROUTES.append({
    "code": "8164", "long": "Linha 8164 — São Romão — Vila Viçosa (09/11/2015)",
    "trips": [
        T(SC, list(zip(SR,["07:10","07:25","07:30"])),0),
        T(S(wds={MON,TUE,THU,FRI}), list(zip(SR,["07:55","08:10","08:15"])),0),
        T(S(wds={MON,TUE,THU,FRI}), list(zip(SR,["14:20","14:35","14:40"])),0),
        T(S(wds={WED}), list(zip(SR,["14:40","14:55","15:00"])),0),
        T(SC, list(zip(list(reversed(SR)),["18:20","18:25","18:40"])),1),
        T(S(wds={MON,TUE,THU,FRI}), list(zip(list(reversed(SR)),["14:00","14:05","14:20"])),1),
        T(S(wds={WED}), list(zip(list(reversed(SR)),["14:20","14:25","14:40"])),1),
        T(UNP, list(zip(SR,["07:10","07:25","07:30"])),0),
        T(UNP, list(zip(list(reversed(SR)),["18:20","18:25","18:40"])),1),
    ]})

# ---------------------------------------------------------------- 8902 Amareleja
ST902_I = ["Amareleja","Granja","Mourão","Reguengos de Monsaraz","Vendinha","Évora"]
def tr902i(**kw):
    # kw keys a,g,ma,mp,rc,rp,v,e ; missing -> None -> skipped
    stops=[("Amareleja",kw.get("a")),("Granja",kw.get("g")),("Mourão",kw.get("ma")),("Mourão",kw.get("mp")),
           ("Reguengos de Monsaraz",kw.get("rc")),("Reguengos de Monsaraz",kw.get("rp")),("Vendinha",kw.get("v")),("Évora",kw.get("e"))]
    # combine duplicate consecutive stops: keep arr/dep
    out=[]; i=0
    while i<len(stops):
        if i+1<len(stops) and stops[i][0]==stops[i+1][0]:
            nm=stops[i][0]; a=stops[i][1]; d=stops[i+1][1]
            if a or d: out.append((nm,a or d,d or a))
            i+=2
        else:
            if stops[i][1]: out.append((stops[i][0],stops[i][1]))
            i+=1
    return out
def tr902r(**kw):
    stops=[("Évora",kw.get("e")),("Vendinha",kw.get("v")),("Reguengos de Monsaraz",kw.get("rc")),("Reguengos de Monsaraz",kw.get("rp")),
           ("Mourão",kw.get("mc")),("Mourão",kw.get("mp")),("Granja",kw.get("g")),("Amareleja",kw.get("a"))]
    out=[]; i=0
    while i<len(stops):
        if i+1<len(stops) and stops[i][0]==stops[i+1][0]:
            nm=stops[i][0]; a=stops[i][1]; d=stops[i+1][1]
            if a or d: out.append((nm,a or d,d or a))
            i+=2
        else:
            if stops[i][1]: out.append((stops[i][0],stops[i][1]))
            i+=1
    return out
# 8902 trips by day groups
S_ST = S(wds={MON,TUE})
S_W = S(wds={WED})
S_TF = S(wds={THU,FRI})
S_ST_NO_M = S(wds={MON,TUE}, excl=[MUN_MOURAO])
S_W_NO_M = S(wds={WED}, excl=[MUN_MOURAO])
S_TF_NO_M = S(wds={THU,FRI}, excl=[MUN_MOURAO])
TR902 = []
# Segundas e Terças: 7 columns
TR902 += [
 T(S_ST, tr902i(a="06:30",g="06:45",ma="07:00",mp="07:00",rc="07:25",rp="07:35",v="07:48",e="08:20"),0),
 T(S_ST_NO_M, tr902i(g="07:40",ma="07:55",mp="08:15",rc="08:40"),0),
 T(S_ST, tr902i(rp="08:05",v="08:18",e="08:50"),0),
 T(S_ST, tr902i(rp="09:15",v="09:27",e="09:55"),0),
 T(S_ST, tr902i(rp="14:15",v="14:28",e="15:00"),0),
 T(S_ST, tr902i(g="15:30",ma="15:45",mp="15:45",rc="16:10",rp="16:15",v="16:28",e="17:00"),0),
 T(S_ST, tr902i(g="17:15",ma="17:30",mp="17:40",rc="18:05"),0),
 # Quartas: 8
 T(S_W, tr902i(a="06:30",g="06:45",ma="07:00"),0),
 T(S_W, tr902i(mp="07:00",rc="07:25",rp="07:35",v="07:48",e="08:20"),0),
 T(S_W_NO_M, tr902i(g="07:40",ma="07:55",mp="08:15",rc="08:40"),0),
 T(S_W, tr902i(rp="08:05",v="08:18",e="08:50"),0),
 T(S_W, tr902i(rp="09:15",v="09:27",e="09:55"),0),
 T(S_W, tr902i(rp="14:15",v="14:28",e="15:00"),0),
 T(S_W, tr902i(a="15:15",g="15:30",ma="15:45",mp="15:45",rc="16:10",rp="16:15",v="16:28",e="17:00"),0),
 T(S_W_NO_M, tr902i(g="17:15",ma="17:30",mp="17:40",rc="18:05"),0),
 # Quintas e Sextas: 8
 T(S_TF, tr902i(a="06:30",g="06:45",ma="07:00",mp="07:00",rc="07:25",rp="07:35",v="07:48",e="08:20"),0),
 T(S_TF_NO_M, tr902i(mp="07:00",rc="07:25",rp="07:35",v="07:48",e="08:20"),0),
 T(S_TF, tr902i(g="07:40",ma="07:55",mp="08:15",rc="08:40"),0),
 T(S_TF, tr902i(rp="08:05",v="08:18",e="08:50"),0),
 T(S_TF, tr902i(rp="09:15",v="09:27",e="09:55"),0),
 T(S_TF, tr902i(rp="14:15",v="14:28",e="15:00"),0),
 T(S_TF, tr902i(g="15:30",ma="15:45",mp="15:45",rc="16:10",rp="16:15",v="16:28",e="17:00"),0),
 T(S_TF, tr902i(g="17:15",ma="17:30",mp="17:40",rc="18:05"),0),
]
# Return school: Seg/Ter 5 cols
TR902 += [
 T(S_ST, tr902r(rp="07:00",mc="07:25",mp="07:25",g="07:40"),1),
 T(S_ST, tr902r(e="13:00",v="13:32",rc="13:45",rp="13:45",mc="14:10",mp="14:30",g="14:45"),1),
 T(S_ST, tr902r(e="15:35",v="16:07",rc="16:20",rp="16:35",mc="17:00",mp="17:00",g="17:15"),1),
 T(S_ST, tr902r(e="17:20",v="17:52",rc="18:05",rp="18:05",mc="18:30",mp="18:45",g="19:00",a="19:15"),1),
 T(S_ST, tr902r(e="18:40",v="19:08",rc="19:20"),1),
 # Quartas 5
 T(S_W, tr902r(rp="07:00",mc="07:25",mp="07:25",g="07:40"),1),
 T(S_W, tr902r(e="13:00",v="13:32",rc="13:45",rp="13:45",mc="14:10",mp="14:30",g="14:45",a="15:00"),1),
 T(S_W, tr902r(e="15:35",v="16:07",rc="16:20",rp="16:35",mc="17:00",mp="17:00",g="17:15"),1),
 T(S_W, tr902r(e="17:20",v="17:52",rc="18:05",rp="18:05",mc="18:30",mp="18:45",g="19:00",a="19:15"),1),
 T(S_W, tr902r(e="18:40",v="19:08",rc="19:20"),1),
 # Qui/Sex 5
 T(S_TF, tr902r(rp="07:00",mc="07:25",mp="07:25",g="07:40"),1),
 T(S_TF, tr902r(e="13:00",v="13:32",rc="13:45",rp="13:45",mc="14:10",mp="14:30",g="14:45"),1),
 T(S_TF, tr902r(e="15:35",v="16:07",rc="16:20",rp="16:35",mc="17:00",mp="17:00",g="17:15"),1),
 T(S_TF, tr902r(e="17:20",v="17:52",rc="18:05",rp="18:05",mc="18:30",mp="18:45",g="19:00",a="19:15"),1),
 T(S_TF, tr902r(e="18:40",v="19:08",rc="19:20"),1),
 # non-school
 T(UP, tr902i(a="06:10",g="06:25",ma="06:40",mp="07:05",rc="07:30",rp="07:35",v="07:48",e="08:20"),0),
 T(UP, tr902i(rp="09:15",v="09:27",e="09:55"),0),
 T(UP, tr902i(rp="14:05",v="14:18",e="14:50"),0),
 T(UP, tr902r(e="13:00",v="13:32",rc="13:45"),1),
 T(UP, tr902r(e="17:15",v="17:47",rc="18:00",rp="18:00",mc="18:25",mp="18:45",g="19:00",a="19:15"),1),
 T(UP, tr902r(e="19:05",v="19:33",rc="19:45"),1),
]
ROUTES.append({"code": "8902", "long": "Linha 8902 — Amareleja — Évora (02/10/2023)", "trips": TR902})

# ---------------------------------------------------------------- 8907
EV907_IDA = ["Évora","Bairro Casinha","Pomarinho","Valverde","Nª. Senhora Guadalupe","S. Matias","S. José Peramanca","Évora"]
def tr907i(times):
    # times for stops except final Évora (stop order); accepts dict
    return []
T907 = []
def d907(dates, out_stops, d=0):
    T907.append(T(dates, out_stops, d))
# school left half per day
# helper complete sequence given subset
def seq(names, times): return list(zip(names,times))
# Monday
for dates, morning, evening in [
    (S(wds={MON}), seq(["Nª. Senhora Guadalupe","S. Matias","S. José Peramanca","Évora"],["07:20","07:25","07:35","07:40"]), seq(["Évora","Bairro Casinha","Pomarinho","Valverde"],["18:30","18:37","18:40","18:47"])),
    (S(wds={TUE}), seq(["Nª. Senhora Guadalupe","S. Matias","S. José Peramanca","Évora"],["07:20","07:25","07:35","07:40"]), seq(["Évora","Bairro Casinha","Pomarinho","Valverde"],["18:30","18:37","18:40","18:47"])),
    (S(wds={THU}), seq(["Nª. Senhora Guadalupe","S. Matias","S. José Peramanca","Évora"],["07:20","07:25","07:35","07:40"]), seq(["Évora","Bairro Casinha","Pomarinho","Valverde"],["18:30","18:37","18:40","18:47"])),
    (S(wds={FRI}), seq(["Nª. Senhora Guadalupe","S. Matias","S. José Peramanca","Évora"],["07:20","07:25","07:35","07:40"]), seq(["Évora","Bairro Casinha","Pomarinho","Valverde"],["18:30","18:37","18:40","18:47"])),
    (S(wds={WED}), seq(["Nª. Senhora Guadalupe","S. Matias","S. José Peramanca","Évora"],["07:20","07:25","07:35","07:40"]), None),
]:
    d907(dates, morning, 0)
    if evening: d907(dates, evening, 0)
# Wednesday special 14:00
d907(S(wds={WED}), seq(["Évora","Bairro Casinha","Pomarinho","Valverde","Nª. Senhora Guadalupe"],["14:00","14:07","14:10","14:17","14:22"]), 0)
d907(S(wds={WED}), seq(["Évora","Bairro Casinha","Pomarinho","Valverde"],["18:30","18:37","18:40","18:47"]), 0)
# right half school: morning Valverde->Évora, evening Évora->Nª Guadalupe
for wd in [MON,TUE,THU,FRI]:
    ds=S(wds={wd})
    d907(ds, seq(["Valverde","Pomarinho","Bairro Casinha","Évora"],["07:20","07:27","07:30","07:37"]), 1)
    d907(ds, seq(["Évora","S. José Peramanca","S. Matias","Nª. Senhora Guadalupe"],["17:40","17:45","17:55","18:00"]), 1)
    d907(ds, seq(["Évora","S. José Peramanca","S. Matias","Nª. Senhora Guadalupe"],["19:15","19:20","19:30","19:35"]), 1)
ds=S(wds={WED})
d907(ds, seq(["Valverde","Pomarinho","Bairro Casinha","Évora"],["07:20","07:27","07:30","07:37"]), 1)
d907(ds, seq(["Nª. Senhora Guadalupe","Valverde","Pomarinho","Bairro Casinha","Évora"],["14:30","14:35","14:42","14:45","14:52"]), 1)
d907(ds, seq(["Évora","S. José Peramanca","S. Matias","Nª. Senhora Guadalupe"],["17:40","17:45","17:55","18:00"]), 1)
d907(ds, seq(["Évora","S. José Peramanca","S. Matias","Nª. Senhora Guadalupe"],["19:15","19:20","19:30","19:35"]), 1)
# non-school
d907(UP_EV, seq(["Nª. Senhora Guadalupe","S. Matias","S. José Peramanca","Évora"],["07:20","07:25","07:35","07:40"]), 0)
d907(UP_EV, seq(["Évora","Bairro Casinha","Pomarinho","Valverde"],["18:30","18:37","18:40","18:47"]), 0)
d907(UP_EV, seq(["Valverde","Pomarinho","Bairro Casinha","Évora"],["07:23","07:30","07:33","07:40"]), 1)
d907(UP_EV, seq(["Évora","S. José Peramanca","S. Matias","Nª. Senhora Guadalupe"],["17:40","17:45","17:55","18:00"]), 1)
d907(UP_EV, seq(["Évora","S. José Peramanca","S. Matias","Nª. Senhora Guadalupe"],["19:15","19:20","19:30","19:35"]), 1)
ROUTES.append({"code": "8907", "long": "Linha 8907 — Évora — Évora (circulação, 10/10/2022)", "trips": T907})

# 8907 used UP_EV; define it before use

# ---------------------------------------------------------------- 8913
T913 = []
def d913(dates, names, times, direction):
    T913.append(T(dates, list(zip(names,times)), direction))
for wd, (m_aft, cabe_aft, pavia_aft, arr_aft, graca_aft, ev_aft, arr_1130) in {
    MON: ("13:30","13:50","14:06","14:30","14:40","15:00","13:40"),
    TUE: ("13:30","13:50","14:06","14:30","14:40","15:00","13:40"),
    WED: ("13:45","14:05","14:21","14:45","14:55","15:15","13:17"),
    THU: ("13:30","13:50","14:06","14:30","14:40","15:00","13:40"),
    FRI: ("13:30","13:50","14:06","14:30","14:40","15:00","13:40"),
}.items():
    ds = S(wds={wd})
    d913(ds, ["Arraiolos","Graça Divor","Évora"], ["08:15","08:25","08:45"], 0)
    d913(ds, ["Mora","Cabeção","Pavia","Arraiolos","Graça Divor","Évora"], ["08:00","08:20","08:36","09:00","09:10","09:30"], 0)
    d913(ds, ["Mora","Cabeção","Pavia","Arraiolos","Graça Divor","Évora"], [m_aft,cabe_aft,pavia_aft,arr_aft,graca_aft,ev_aft], 0)
    d913(ds, ["Évora","Graça Divor","Arraiolos"], ["07:40","08:00","08:10"], 1)
    d913(ds, ["Arraiolos","Pavia"], [arr_1130,"14:06"], 1)
    d913(ds, ["Évora","Graça Divor","Arraiolos"], ["16:15","16:35","16:45"], 1)
    d913(ds, ["Évora","Graça Divor","Arraiolos","Pavia","Cabeção","Mora"], ["17:45","18:05","18:15","18:39","18:55","19:15"], 1)
# non-school
d913(UP, ["Arraiolos","Graça Divor","Évora"], ["08:15","08:25","08:45"], 0)
d913(UP, ["Mora","Cabeção","Pavia","Arraiolos","Graça Divor","Évora"], ["08:00","08:20","08:36","09:00","09:10","09:30"], 0)
d913(UP, ["Évora","Graça Divor","Arraiolos"], ["07:40","08:00","08:10"], 1)
d913(UP, ["Évora","Graça Divor","Arraiolos","Pavia","Cabeção","Mora"], ["17:45","18:05","18:15","18:39","18:55","19:15"], 1)
ROUTES.append({"code": "8913", "long": "Linha 8913 — Évora — Mora (17/09/2020)", "trips": T913})

# ---------------------------------------------------------------- 8916
T916 = []
S_EV_MTTF = S(wds={MON,TUE,THU,FRI}, excl=[MUN_EVORA])
S_EV_W = S(wds={WED}, excl=[MUN_EVORA])
B916 = ["Évora","S. José","S. Matias","Nª. Sra. Guadalupe","Alto Abaneja","S. Sebastião Giesteira","Boa Fé","Carvalhas","Santiago Escoural"]
T916.append(T(SC_EV, list(zip(B916+["Montemor-o-Novo"],["17:40","17:45","17:55","18:00","18:01","18:08","18:15","18:20","18:30","18:45"])),0))
T916.append(T(S_EV_MTTF, list(zip(B916+["Casa Branca (Est.)"],["19:15","19:20","19:30","19:35","19:36","19:43","19:50","19:55","20:05","20:10"])),0))
T916.append(T(S_EV_W, list(zip(B916[:8],["14:00","14:05","14:15","14:20","14:21","14:28","14:35","14:40"])),0))
T916.append(T(S_EV_W, list(zip(B916[:9],["14:00","14:05","14:15","14:20","14:21","14:28","14:35","14:40","14:50"])),0))
T916.append(T(SC_EV, [("Casa Branca (Est.)","06:45"),("Santiago Escoural","06:50"),("Carvalhas","07:00"),("Boa Fé","07:05"),("S. Sebastião Giesteira","07:12"),("Alto Abaneja","07:19"),("S. Matias","07:25"),("S. José","07:35"),("Évora","07:40")],1))
T916.append(T(SC_EV, [("Montemor-o-Novo","08:15"),("Santiago Escoural","08:33"),("Carvalhas","08:43"),("Boa Fé","08:48"),("S. Sebastião Giesteira","08:55"),("Alto Abaneja","09:02"),("S. Matias","09:08"),("S. José","09:18"),("Évora","09:23")],1))
T916.append(T(S_EV_MTTF, [("Alto Abaneja","15:04"),("Nª. Sra. Guadalupe","15:10"),("S. Matias","15:15"),("S. José","15:25"),("Évora","15:30")],1))
T916.append(T(S_EV_W, [("Santiago Escoural","14:50"),("Carvalhas","15:00"),("Boa Fé","15:05"),("S. Sebastião Giesteira","15:12"),("Alto Abaneja","15:19"),("S. Matias","15:25"),("S. José","15:35"),("Évora","15:40")],1))
# non-school (except August; note only Easter Monday)
T916.append(T(UNPS, list(zip(B916[:6],["13:15","13:20","13:30","13:35","13:36","13:43"])),0))
T916.append(T(UNPS, list(zip(B916+["Montemor-o-Novo"],["17:40","17:45","17:55","18:00","18:01","18:08","18:15","18:20","18:30","18:45"])),0))
T916.append(T(UNPS, list(zip(B916+["Casa Branca (Est.)"],["19:15","19:20","19:30","19:35","19:36","19:43","19:50","19:55","20:05","20:10"])),0))
T916.append(T(UNPS, [("Casa Branca (Est.)","06:45"),("Santiago Escoural","06:50"),("Carvalhas","07:00"),("Boa Fé","07:05"),("S. Sebastião Giesteira","07:12"),("Alto Abaneja","07:19"),("S. Matias","07:25"),("S. José","07:35"),("Évora","07:40")],1))
T916.append(T(UNPS, [("Montemor-o-Novo","08:30"),("Santiago Escoural","08:48","08:50"),("Carvalhas","09:00"),("Boa Fé","09:05"),("S. Sebastião Giesteira","09:12"),("Alto Abaneja","09:19"),("S. Matias","09:25"),("S. José","09:30"),("Évora","09:35")],1))
T916.append(T(UNPS, [("S. Sebastião Giesteira","14:25"),("Alto Abaneja","14:32"),("S. Matias","14:38"),("S. José","14:48"),("Évora","14:53")],1))
# August
T916.append(T(AUG, list(zip(B916[:6],["13:15","13:20","13:30","13:35","13:36","13:43"])),0))
T916.append(T(AUG, list(zip(B916+["Montemor-o-Novo"],["18:00","18:05","18:15","18:20","18:21","18:28","18:35","18:40","18:50","19:08"])),0))
T916.append(T(AUG, list(zip(B916+["Casa Branca (Est.)"],["19:15","19:20","19:30","19:35","19:36","19:43","19:50","19:55","20:05","20:10"])),0))
T916.append(T(AUG, [("Casa Branca (Est.)","06:45"),("Santiago Escoural","06:50"),("Carvalhas","07:00"),("Boa Fé","07:05"),("S. Sebastião Giesteira","07:12"),("Alto Abaneja","07:19"),("S. Matias","07:25"),("S. José","07:35"),("Évora","07:40")],1))
T916.append(T(AUG, [("Montemor-o-Novo","08:30"),("Santiago Escoural","08:48","08:50"),("Carvalhas","09:00"),("Boa Fé","09:05"),("S. Sebastião Giesteira","09:12"),("Alto Abaneja","09:19"),("S. Matias","09:25"),("S. José","09:30"),("Évora","09:35")],1))
T916.append(T(AUG, [("S. Sebastião Giesteira","14:25"),("Alto Abaneja","14:32"),("S. Matias","14:38"),("S. José","14:48"),("Évora","14:53")],1))
ROUTES.append({"code": "8916", "long": "Linha 8916 — Évora — Montemor-o-Novo (por Santiago do Escoural, 25/03/2024)", "trips": T916})

# ---------------------------------------------------------------- 8917
T917 = []
S917_156 = [("Alandroal","06:55"),("Pardais (Cruztº.)","06:59"),("Pardais","07:00"),("Pardais (Cruztº.)","07:01"),("Vila Viçosa","07:10"),("Bencatel","07:15"),("Redondo","07:40"),("S. Miguel Machede","07:55"),("Seixinho","08:00"),("Degebe","08:08"),("Évora","08:18")]
S917_124 = [("Redondo","07:00"),("Venda","07:08"),("Freixo (Cruztº.)","07:12"),("Freixo","07:17"),("Freixo (Cruztº.)","07:22"),("S. Miguel Machede","07:27"),("Seixinho","07:32"),("Degebe","07:40"),("Évora","07:50")]
S917_329 = [("Évora","14:00"),("Degebe","14:10"),("Seixinho","14:18"),("S. Miguel Machede","14:23"),("Freixo (Cruztº.)","14:28"),("Redondo","14:40"),("Alto Cabeças","14:54"),("Bencatel","15:02"),("Vila Viçosa","15:09")]
S917_367 = [("Évora","17:00"),("Degebe","17:10"),("Seixinho","17:18"),("Redondo","17:35"),("Alto Cabeças","17:50"),("Bencatel","17:58"),("Vila Viçosa","18:05","18:20"),("Pardais (Cruztº.)","18:29"),("Pardais","18:30"),("Pardais (Cruztº.)","18:31"),("Alandroal","18:35")]
S917_367_NS = [("Évora","17:00"),("Degebe","17:10"),("Seixinho","17:18"),("Freixo (Cruztº.)","17:23"),("Venda","17:27"),("Redondo","17:35"),("Alto Cabeças","17:50"),("Bencatel","17:58"),("Vila Viçosa","18:05","18:20"),("Pardais (Cruztº.)","18:29"),("Pardais","18:30"),("Pardais (Cruztº.)","18:31"),("Alandroal","18:35")]
S917_404 = [("Évora","17:00"),("Degebe","17:10"),("Seixinho","17:18"),("S. Miguel Machede","17:23"),("Freixo (Cruztº.)","17:28"),("Freixo","17:33"),("Freixo (Cruztº.)","17:38"),("Venda","17:42"),("Redondo","17:50"),("Alandroal","18:10")]
S917_443 = [("Évora","19:15"),("Degebe","19:25"),("Seixinho","19:33"),("S. Miguel Machede","19:38"),("Freixo (Cruztº.)","19:43"),("Freixo","19:48"),("Freixo (Cruztº.)","19:53"),("Venda","19:57"),("Redondo","20:05")]
for tr, dr in [(S917_124,0),(S917_156,0),(S917_329,0),(S917_367,0),(S917_404,0),(S917_443,0)]:
    T917.append(T(SC, tr, dr))
# non-school
T917.append(T(UP, S917_124, 0))
T917.append(T(UP, S917_156, 0))
T917.append(T(UP, [("Évora","13:00"),("Degebe","13:10"),("Seixinho","13:18"),("S. Miguel Machede","13:23"),("Freixo (Cruztº.)","13:28"),("Redondo","13:40"),("Alto Cabeças","13:54"),("Bencatel","14:02"),("Vila Viçosa","14:09","14:20"),("Pardais (Cruztº.)","14:29"),("Pardais","14:30"),("Pardais (Cruztº.)","14:31"),("Alandroal","14:35")], 0))
T917.append(T(UP, S917_443, 0))
T917.append(T(UNP, S917_367_NS, 0))
T917.append(T(UNP, S917_404, 0))
T917.append(T(AUG, [("Évora","17:00"),("Degebe","17:10"),("Seixinho","17:18"),("S. Miguel Machede","17:23"),("Freixo (Cruztº.)","17:28"),("Freixo","17:33"),("Freixo (Cruztº.)","17:38"),("Redondo","17:50"),("Alto Cabeças","18:04"),("Bencatel","18:12"),("Vila Viçosa","18:20"),("Pardais (Cruztº.)","18:29"),("Pardais","18:30"),("Pardais (Cruztº.)","18:31"),("Alandroal","18:35")], 0))
ROUTES.append({"code": "8917", "long": "Linha 8917 — Alandroal — Évora (17/06/2024)", "trips": T917})

# ---------------------------------------------------------------- 8918
T918 = []
T918.append(T(SC, [("Évora","17:20"),("Vendinha","17:52"),("Reguengos de Monsaraz","18:05","18:10"),("Aldeia de Pias","18:29"),("Aldeia da Venda","18:33"),("Cabeça de Carneiro","18:47"),("Montes Juntos","18:55")],0))
T918.append(T(SC, [("Montes Juntos","06:40"),("Cabeça de Carneiro","06:48"),("Aldeia da Venda","07:02"),("Aldeia de Pias","07:06"),("Reguengos de Monsaraz","07:25","07:35"),("Vendinha","07:48"),("Évora","08:20")],1))
T918.append(T(UP, [("Évora","17:15"),("Vendinha","17:47"),("Reguengos de Monsaraz","18:00","18:05"),("Aldeia de Pias","18:24"),("Aldeia da Venda","18:28"),("Cabeça de Carneiro","18:42"),("Montes Juntos","18:50")],0))
T918.append(T(UP, [("Montes Juntos","06:40"),("Cabeça de Carneiro","06:48"),("Aldeia da Venda","07:02"),("Aldeia de Pias","07:06"),("Reguengos de Monsaraz","07:25","07:35"),("Vendinha","07:48"),("Évora","08:20")],1))
ROUTES.append({"code": "8918", "long": "Linha 8918 — Évora — Montes Juntos (por Reguengos de Monsaraz, 02/10/2023)", "trips": T918})

# ---------------------------------------------------------------- 8933
T933 = []
def Sday(d, excl=[]): return S(wds={d}, excl=excl)
# school Montemor -> Viana
for d, cols in {
 MON: [
   (Sday(MON,[MUN_VIANA]), [("Alcaçovas","07:35"),("Viana do Alentejo","07:55")]),
   (Sday(MON,[MUN_VIANA]), [("Alcaçovas","14:30"),("Viana do Alentejo","14:50")]),
   (Sday(MON,[MUN_MONTEMOR]), [("Montemor-o-Novo","14:05"),("Escoural","14:23")]),
   (Sday(MON,[MUN_MONTEMOR]), [("Montemor-o-Novo","16:30"),("Escoural","16:48")]),
   (Sday(MON,[MUN_MONTEMOR]), [("Montemor-o-Novo","19:00"),("Escoural","19:18"),("Casa Branca (Est.)","19:25"),("Alcaçovas","19:42")]),
 ],
 TUE: [
   (Sday(TUE,[MUN_VIANA]), [("Alcaçovas","07:35"),("Viana do Alentejo","07:55")]),
   (Sday(TUE,[MUN_VIANA]), [("Alcaçovas","14:30"),("Viana do Alentejo","14:50")]),
   (Sday(TUE,[MUN_MONTEMOR]), [("Montemor-o-Novo","14:05"),("Escoural","14:23")]),
   (Sday(TUE,[MUN_MONTEMOR]), [("Montemor-o-Novo","16:30"),("Escoural","16:48")]),
   (Sday(TUE,[MUN_MONTEMOR]), [("Montemor-o-Novo","19:00"),("Escoural","19:18"),("Casa Branca (Est.)","19:25"),("Alcaçovas","19:42")]),
 ],
 WED: [
   (Sday(WED,[MUN_VIANA]), [("Alcaçovas","07:35"),("Viana do Alentejo","07:55")]),
   (Sday(WED,[MUN_MONTEMOR]), [("Montemor-o-Novo","13:45"),("Escoural","14:03"),("Casa Branca (Est.)","14:10")]),
   (Sday(WED,[MUN_VIANA]), [("Alcaçovas","14:30"),("Viana do Alentejo","14:50")]),
   (Sday(WED,[MUN_MONTEMOR]), [("Montemor-o-Novo","19:00"),("Escoural","19:18"),("Casa Branca (Est.)","19:25"),("Alcaçovas","19:42")]),
 ],
 THU: [
   (Sday(THU,[MUN_VIANA]), [("Alcaçovas","07:35"),("Viana do Alentejo","07:55")]),
   (Sday(THU,[MUN_VIANA]), [("Alcaçovas","14:30"),("Viana do Alentejo","14:50")]),
   (Sday(THU,[MUN_MONTEMOR]), [("Montemor-o-Novo","14:05"),("Escoural","14:23")]),
   (Sday(THU,[MUN_MONTEMOR]), [("Montemor-o-Novo","16:30"),("Escoural","16:48")]),
   (Sday(THU,[MUN_MONTEMOR]), [("Montemor-o-Novo","19:00"),("Escoural","19:18"),("Casa Branca (Est.)","19:25"),("Alcaçovas","19:42")]),
 ],
 FRI: [
   (Sday(FRI,[MUN_VIANA]), [("Alcaçovas","07:35"),("Viana do Alentejo","07:55")]),
   (Sday(FRI,[MUN_VIANA]), [("Alcaçovas","14:30"),("Viana do Alentejo","14:50")]),
   (Sday(FRI,[MUN_MONTEMOR]), [("Montemor-o-Novo","14:05"),("Escoural","14:23")]),
 ],
}.items():
    for ds, st in cols: T933.append(T(ds, st, 0))
# school Viana -> Montemor
for d in [MON,TUE,THU,FRI]:
    ds_b = Sday(d,[MUN_MONTEMOR]); ds_c = Sday(d,[MUN_VIANA])
    T933.append(T(ds_b, [("Alcaçovas","07:25"),("Casa Branca (Est.)","07:37"),("Escoural","07:45"),("Montemor-o-Novo","08:05")], 1))
    T933.append(T(ds_c, [("Viana do Alentejo","13:55"),("Alcaçovas","14:15"),("Montemor-o-Novo","14:45")], 1))
    T933.append(T(ds_b, [("Escoural","14:25"),("Montemor-o-Novo","14:45")], 1))
    T933.append(T(ds_c, [("Viana do Alentejo","17:45"),("Alcaçovas","18:05")], 1))
# Wednesday: Alcaçovas 07:25->Montemor; Casa Branca 14:10->Montemor; Viana 13:55->Alcaçovas; Viana 17:45->Alcaçovas
T933.append(T(Sday(WED,[MUN_MONTEMOR]), [("Alcaçovas","07:25"),("Casa Branca (Est.)","07:37"),("Escoural","07:45"),("Montemor-o-Novo","08:05")], 1))
T933.append(T(Sday(WED,[MUN_MONTEMOR]), [("Casa Branca (Est.)","14:10"),("Escoural","14:17"),("Montemor-o-Novo","14:35")], 1))
T933.append(T(Sday(WED,[MUN_VIANA]), [("Viana do Alentejo","13:55"),("Alcaçovas","14:15")], 1))
T933.append(T(Sday(WED,[MUN_VIANA]), [("Viana do Alentejo","17:45"),("Alcaçovas","18:05")], 1))
# For WED we duplicated 13:55/14:25 trips? Actually table had cols: 299 (Alcaçovas 07:25->Montemor), 316 (Casa Branca 14:10->Montemor), 333 (Viana 13:55->Alcaçovas), 350 (Viana 17:45->Alcaçovas). Only one morning 07:25 trip and no Escoural 14:25->Montemor? Wait table row Escoural x350 -; row x316 14:17. Remove generic WED Escoural 14:25 and generic 13:55->Montemor? Let's leave generic? We'll fix after validation/count? Better remove for WED. We'll filter later maybe.
# non-school Montemor -> Viana
for d, cols in {
 MON: [ (Sday(MON,[MUN_MONTEMOR]), [("Montemor-o-Novo","18:45"),("Escoural","19:03"),("Casa Branca (Est.)","19:10"),("Alcaçovas","19:27")]),
        (Sday(MON,[MUN_VIANA]), [("Alcaçovas","09:00"),("Viana do Alentejo","09:15")]) ],
 TUE: [ (Sday(TUE,[MUN_VIANA]), [("Alcaçovas","12:30"),("Viana do Alentejo","12:45")]),
        (Sday(TUE,[MUN_MONTEMOR]), [("Montemor-o-Novo","18:45"),("Escoural","19:03"),("Casa Branca (Est.)","19:10"),("Alcaçovas","19:27")]) ],
 WED: [ (Sday(WED,[MUN_MONTEMOR]), [("Montemor-o-Novo","18:45"),("Escoural","19:03"),("Casa Branca (Est.)","19:10"),("Alcaçovas","19:27")]),
        (Sday(WED,[MUN_VIANA]), [("Alcaçovas","09:00"),("Viana do Alentejo","09:15")]) ],
 THU: [ (Sday(THU,[MUN_VIANA]), [("Alcaçovas","12:30"),("Viana do Alentejo","12:45")]),
        (Sday(THU,[MUN_MONTEMOR]), [("Montemor-o-Novo","18:45"),("Escoural","19:03"),("Casa Branca (Est.)","19:10"),("Alcaçovas","19:27")]) ],
 FRI: [ (Sday(FRI,[MUN_MONTEMOR]), [("Montemor-o-Novo","18:45"),("Escoural","19:03"),("Casa Branca (Est.)","19:10"),("Alcaçovas","19:27")]) ],
}.items():
    for ds, st in cols:
        # non-school note also excludes Páscoa/Carnaval
        T933.append(T(ds - {CARN, EAST}, st, 0))
# non-school Viana -> Montemor
for d, cols in {
 MON: [ ([("Alcaçovas","07:30"),("Casa Branca (Est.)","07:47"),("Escoural","07:54"),("Montemor-o-Novo","08:12")], [MUN_MONTEMOR]),
        ([("Alcaçovas","07:30"),("Casa Branca (Est.)","07:47"),("Escoural","07:54"),("Montemor-o-Novo","08:12")], [MUN_MONTEMOR]) ],
 TUE: [ ([("Viana do Alentejo","12:15"),("Alcaçovas","12:30")], [MUN_VIANA]),
        ([("Viana do Alentejo","18:20"),("Alcaçovas","18:35")], [MUN_VIANA]) ],
 WED: [ ([("Alcaçovas","07:30"),("Casa Branca (Est.)","07:47"),("Escoural","07:54"),("Montemor-o-Novo","08:12")], [MUN_MONTEMOR]),
        ([("Alcaçovas","07:30"),("Casa Branca (Est.)","07:47"),("Escoural","07:54"),("Montemor-o-Novo","08:12")], [MUN_MONTEMOR]) ],
 THU: [ ([("Viana do Alentejo","12:15"),("Alcaçovas","12:30")], [MUN_VIANA]),
        ([("Viana do Alentejo","18:20"),("Alcaçovas","18:35")], [MUN_VIANA]) ],
 FRI: [ ([("Alcaçovas","07:30"),("Casa Branca (Est.)","07:47"),("Escoural","07:54"),("Montemor-o-Novo","08:12")], [MUN_MONTEMOR]) ],
}.items():
    for st, ex in cols:
        T933.append(T(Sday(d, ex) - {CARN, EAST}, st, 1))
ROUTES.append({"code": "8933", "long": "Linha 8933 — Montemor-o-Novo — Viana do Alentejo (01/09/2024)", "trips": T933})

# ---------------------------------------------------------------- 8950
T950 = []
def add950(ds, names, times, dr): T950.append(T(ds, list(zip(names,times)), dr))
M950_NAMES = ["Mora","Cabeção","Pavia","Malarranha","Alcórrego","Avis","Benavila","Valongo (Cruztª)","Monte Branco","Monte Goiã (Cruztª)","Valongo"]
# school Mora -> Valongo
for d in [MON,TUE,THU,FRI]:
    ds = S(wds={d})
    add950(ds, ["Mora","Cabeção","Pavia"], ["13:30","13:50","14:06"], 0)
    add950(ds, ["Mora","Cabeção"], ["17:10","17:28"], 0)
    add950(ds, M950_NAMES, ["18:00","18:20","18:36","18:54","19:12","19:17","19:30","19:32","19:34","19:38","19:42"], 0)
ds = S(wds={WED})
add950(ds, ["Mora","Cabeção","Pavia","Malarranha"], ["14:00","14:20","14:36","14:50"], 0)
add950(ds, M950_NAMES, ["18:00","18:20","18:36","18:54","19:12","19:17","19:30","19:32","19:34","19:38","19:42"], 0)
# Thursday special 13:30 -> Avis
add950(S(wds={THU}), ["Mora","Cabeção","Pavia","Malarranha","Avis"], ["13:30","13:50","14:06","14:20","14:40"], 0)
# school Valongo -> Mora
for d in [MON,TUE,THU,FRI]:
    ds=S(wds={d})
    add950(ds, ["Valongo","Monte Goiã (Cruztª)","Monte Branco","Valongo (Cruztª)","Benavila","Avis","Alcórrego","Malarranha","Pavia","Cabeção","Mora"], ["06:40","06:44","06:48","06:50","06:52","07:02","07:10","07:28","07:42","07:59","08:19"], 1)
    add950(ds, ["Pavia","Cabeção","Mora"], ["14:06","14:22","14:42"], 1)
    add950(ds, ["Cabeção","Mora"], ["17:30","17:48"], 1)
ds=S(wds={WED})
add950(ds, ["Valongo","Monte Goiã (Cruztª)","Monte Branco","Valongo (Cruztª)","Benavila","Avis","Alcórrego","Malarranha","Pavia","Cabeção","Mora"], ["06:40","06:44","06:48","06:50","06:52","07:02","07:10","07:28","07:42","07:59","08:19"], 1)
add950(ds, ["Cabeção","Mora"], ["15:10","15:28"], 1)
add950(ds, ["Pavia","Cabeção","Mora"], ["14:06","14:22","14:42"], 1)
add950(ds, ["Cabeção","Mora"], ["17:30","17:48"], 1)
add950(S(wds={THU}), ["Pavia","Cabeção","Mora"], ["09:22","09:38","09:45"], 1)
# non-school Mora -> Valongo
for d in [MON,TUE,WED,THU,FRI]:
    ds = U(wds={d}, excl=[CARN,EAST])
    add950(ds, ["Mora","Cabeção"], ["13:30","13:48"], 0)
    add950(ds, M950_NAMES, ["17:10","17:30","17:46","18:00","18:18","18:23","18:40","18:42","18:44","18:48","18:52"], 0)
add950(U(wds={THU},excl=[CARN,EAST]), ["Mora","Cabeção","Pavia","Malarranha","Avis"], ["13:45","13:52","14:08","14:25","14:45"], 0)
add950(U(wds={THU},excl=[CARN,EAST]), ["Avis","Benavila"], ["16:35","16:45"], 0)
# non-school Valongo -> Mora
for d in [MON,TUE,WED,QUI if False else THU,FRI]:
    ds = U(wds={d}, excl=[CARN,EAST])
    add950(ds, ["Valongo","Monte Goiã (Cruztª)","Monte Branco","Valongo (Cruztª)","Benavila","Avis","Alcórrego","Malarranha","Pavia","Cabeção","Mora"], ["07:10","07:14","07:18","07:20","07:22","07:32","07:40","07:58","08:12","08:28","08:48"], 1)
    add950(ds, ["Cabeção","Mora"], ["14:40","14:58"], 1)
add950(U(wds={THU},excl=[CARN,EAST]), ["Avis","Malarranha","Pavia","Cabeção","Mora"], ["08:45","09:05","09:22","09:38","09:45"], 1)
ROUTES.append({"code": "8950", "long": "Linha 8950 — Mora — Valongo (17/09/2020)", "trips": T950})

# ---------------------------------------------------------------- 8951
T951 = []
A951 = ["Avis","Benavila (Cruztº.)","Benavila","Valongo (Cruztº.)","Monte Branco","Monte Goiã (Cruztº.)","Valongo"]
SC_WF = S(wds={WED,FRI})
SC_MTTH = S(wds={MON,TUE,THU})
T951.append(T(SC, list(zip(A951[:3],["08:25","08:28","08:35"])), 0))
T951.append(T(SC, list(zip(A951,["18:00","18:03","18:10","18:12","18:14","18:18","18:22"])), 0))
T951.append(T(SC_WF, list(zip(A951,["14:45","14:48","14:55","14:57","14:59","15:03","15:07"])), 0))
T951.append(T(SC_MTTH, list(zip(A951[:3],["16:35","16:38","16:45"])), 0))
T951.append(T(SC, list(zip(list(reversed(A951)),["07:40","07:44","07:48","07:50","07:52","07:59","08:02"])), 1))
T951.append(T(SC, [("Benavila","08:35"),("Benavila (Cruztº.)","08:42"),("Avis","08:45")], 1))
T951.append(T(SC_WF, list(zip(list(reversed(A951)),["15:10","15:14","15:18","15:20","15:22","15:29","15:32"])), 1))
T951.append(T(SC_MTTH, [("Benavila","17:00"),("Benavila (Cruztº.)","17:07"),("Avis","17:10")], 1))
ROUTES.append({"code": "8951", "long": "Linha 8951 — Avis — Valongo (por Benavila, 25/09/2020)", "trips": T951})

# ---------------------------------------------------------------- 8958
T958 = []
SC_AL958 = S(excl=[MUN_ALANDROAL])
F958 = ["Aldeia de Pias","Aldeia de Pias (Cruztº.)","Aldeia da Venda (2º. Cruztº.)","Lages (Cruztº.)","Aldeia Marmelos","Hortinhas (Cruztº.)","Orvalhos (Cruztº.)","Hortinhas","Terena","Alandroal","Vila Viçosa"]
T958.append(T(SC_AL958, list(zip(F958,["07:10","07:11","07:15","07:19","07:25","07:30","07:37","07:44","07:50","08:05","08:20"])), 0))
T958.append(T(SC_AL958, [("Orvalhos (Cruztº.)","14:41"),("Hortinhas","14:46"),("Terena","14:52"),("Alandroal","15:07")], 0))
T958.append(T(SC_AL958, [("Aldeia de Pias","17:30"),("Terena","17:45")], 0))
# return all weekdays
R958 = ["Vila Viçosa","Alandroal","Terena","Hortinhas","Orvalhos (Cruztº.)","Hortinhas (Cruztº.)","Aldeia Marmelos","Lages (Cruztº.)","Aldeia da Venda (2º. Cruztº.)","Aldeia de Pias (Cruztº.)","Aldeia de Pias"]
T958.append(T(SC_AL958, [("Vila Viçosa","14:00"),("Alandroal","14:15"),("Terena","14:30"),("Hortinhas","14:36"),("Orvalhos (Cruztº.)","14:41")], 1))
T958.append(T(SC_AL958, list(zip(R958,["16:30","16:45","17:00","17:06","17:11","17:15","17:20","17:25","17:27","17:28","17:30"])), 1))
T958.append(T(SC_AL958, list(zip(R958,["18:15","18:30","18:45","18:51","18:56","19:00","19:05","19:10","19:12","19:13","19:15"])), 1))
ROUTES.append({"code": "8958", "long": "Linha 8958 — Aldeia de Pias — Vila Viçosa (14/09/2021)", "trips": T958})

# ---------------------------------------------------------------- 8976
T976 = []
P976_I = [("Elvas","07:10"),("Vila Boim","07:20"),("Borba","07:35"),("Bencatel","07:45"),("Redondo","08:05"),("Évora","08:45")]
P976_2 = [("Elvas","13:45"),("Varche","13:52"),("Vila Boim","14:01"),("Terrugem","14:11"),("Terrugem (Cemitério)","14:14"),("Borba","14:31"),("Vila Viçosa","14:39","14:40"),("Bencatel","14:47"),("Alto Cabeças","14:55"),("Redondo","15:09"),("Venda","15:17"),("Freixo (Cruztº.)","15:21"),("S. Miguel Machede","15:26"),("Seixinho","15:31"),("Degebe","15:39"),("Évora","15:49")]
P976_3 = [("Vila Viçosa","17:15"),("Bencatel","17:22"),("Alto Cabeças","17:30"),("Redondo","17:44")]
P976_4 = [("Vila Viçosa","18:20"),("Bencatel","18:27"),("Alto Cabeças","18:35"),("Redondo","18:49"),("Venda","18:57"),("Freixo (Cruztº.)","19:01"),("S. Miguel Machede","19:06"),("Seixinho","19:11"),("Degebe","19:19"),("Évora","19:29")]
P976_5 = [("Elvas","16:00"),("Borba","16:35"),("Vila Viçosa","16:40"),("Bencatel","16:45"),("Redondo","17:00"),("Évora","17:30")]
for p in [P976_I, P976_2, P976_3, P976_4]: T976.append(T(SC, p, 0))
T976.append(T(S(wds={FRI}), P976_5, 0))
# return school
T976.append(T(SC, [("Redondo","07:50"),("Alto Cabeças","08:04"),("Bencatel","08:12"),("Vila Viçosa","08:19"),("Borba","09:08"),("Terrugem (Cemitério)","09:20"),("Terrugem","09:23"),("Vila Boim","09:33"),("Varche","09:42"),("Elvas","09:49")], 1))
T976.append(T(SC, [("Évora","08:15"),("Degebe","08:25"),("Seixinho","08:33"),("S. Miguel Machede","08:38"),("Freixo (Cruztº.)","08:43"),("Venda","08:47"),("Redondo","08:55"),("Alto Cabeças","09:09"),("Bencatel","09:17"),("Vila Viçosa","09:24")], 1))
T976.append(T(SC, [("Évora","18:15"),("Redondo","18:45"),("Bencatel","19:05"),("Borba","19:15"),("Vila Boim","19:30"),("Elvas","19:40")], 1))
T976.append(T(S(wds={FRI}), [("Évora","09:00"),("Redondo","09:30"),("Bencatel","09:45"),("Vila Viçosa","09:50"),("Borba","09:55"),("Elvas","10:30")], 1))
# non-school
T976.append(T(U(excl=[CARN]), P976_I, 0))
T976.append(T(UP, P976_2, 0))
T976.append(T(UP, P976_4, 0))
T976.append(T(UFRI, P976_5, 0))
T976.append(T(UP, [("Évora","08:15"),("Degebe","08:25"),("Seixinho","08:33"),("S. Miguel Machede","08:38"),("Freixo (Cruztº.)","08:43"),("Venda","08:47"),("Redondo","08:55"),("Alto Cabeças","09:09"),("Bencatel","09:17"),("Vila Viçosa","09:24"),("Borba","09:30"),("Terrugem","09:54"),("Vila Boim","10:04"),("Varche","10:13"),("Elvas","10:20")], 1))
T976.append(T(UNOC, [("Évora","18:15"),("Redondo","18:45"),("Bencatel","19:05"),("Borba","19:15"),("Vila Boim","19:30"),("Elvas","19:40")], 1))
T976.append(T(UFRI, [("Évora","09:00"),("Redondo","09:30"),("Bencatel","09:45"),("Vila Viçosa","09:50"),("Borba","09:55"),("Elvas","10:30")], 1))
ROUTES.append({"code": "8976", "long": "Linha 8976 — Elvas — Évora (17/10/2022)", "trips": T976})

# ---------------------------------------------------------------- geocoder
_stepp_path = os.path.join(RAW, "stepp_stops_rdo_ra.json")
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

MANUAL = {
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
    "Évoramonte": (38.76519, -7.71621, "STePP RA — Évoramonte"),
    "Amareleja": (38.20991, -7.22565, "STePP RA 8902 — Amareleja"),
    "Granja": (38.30312, -7.25619, "STePP RA 8902 — Granja"),
    "Mourão": (38.38165, -7.34281, "STePP RA 8902 — Mourão"),
    "Vendinha": (38.45552, -7.64219, "STePP RA — Vendinha"),
    "Viana do Alentejo": (38.33536, -8.00521, "STePP RA 8933 — Viana do Alentejo"),
    "Casa Branca (Est.)": (38.49889, -8.15809, "STePP RA 8933 — Casa Branca Est."),
    "Escoural": (38.54171, -8.16817, "STePP RA 8933 — Santiago do Escoural"),
    "Santiago Escoural": (38.54171, -8.16817, "STePP RA 8933 — Santiago do Escoural"),
    "Alcaçovas": (38.39250, -8.15744, "STePP RA 8933 — Alcaçovas"),
    "Montemor-o-Novo": (38.64839, -8.21179, "STePP RA — Montemor (Largo de São Francisco)"),
    "Cabeção": (38.95275, -8.07418, "STePP RA 8950 — Cabeção"),
    "Pavia": (38.89419, -8.01757, "STePP RA 8950 — Pavia"),
    "Malarranha": (38.93604, -7.93541, "STePP RA 8950 — Malarranha"),
    "Alcórrego": (39.01775, -7.91083, "STePP RA 8950 — Alcórrego"),
    "Avis": (39.05416, -7.89135, "STePP RA 8950 — Avis"),
    "Benavila": (39.11104, -7.87049, "STePP RA 8950 — Benavila"),
    "Valongo": (39.17157, -7.87139, "STePP RA 8950 — Valongo"),
    "Valongo (Cruztª)": (39.12413, -7.86027, "STePP RA 8950 — Valongo Cruztº."),
    "Valongo (Cruztº.)": (39.12413, -7.86027, "STePP RA 8950 — Valongo Cruztº."),
    "Monte Branco": (39.13488, -7.86856, "STePP RA 8950 — Monte Branco"),
    "Monte Goiã (Cruztª)": (39.17015, -7.87234, "STePP RA 8950 — Monte Goiã Cruztº."),
    "Monte Goiã (Cruztº.)": (39.17015, -7.87234, "STePP RA 8950 — Monte Goiã Cruztº."),
    "Benavila (Cruztº.)": (39.06381, -7.89694, "STePP RA 8951 — Benavila Cruztº."),
    "Foros da Afeiteira": (38.65214, -8.50397, "STePP RA 8145 — Foros Afeiteira"),
    "Aldeia Frades": (38.66969, -8.47202, "STePP RA 8145 — Aldeia Frades"),
    "Carvalhais (Cruztº.)": (38.66267, -8.48715, "STePP RA 8145 — Carvalhas Cruztº."),
    "São Romão": (38.77827, -7.31686, "STePP RA 8164 — S. Romão"),
    "Capuchos": (38.78283, -7.40956, "STePP RA 8164 — Capuchos"),
    "S. Manços": (38.49546, -7.75522, "STePP RA 8052 — S. Manços Cruztº."),
    "Monte Trigo": (38.396435, -7.714120, "STePP RA 8052 — Monte Trigo"),
    "Portel": (38.30783, -7.70701, "STePP RA 8095 — Portel"),
    "Santana": (38.268491, -7.799464, "STePP RA 8052 — Santana"),
    "Oriola": (38.318341, -7.865492, "STePP RA 8052 — Oriola"),
    "S. Bartolomeu Outeiro": (38.357038, -7.907975, "STePP RA 8052 — S. Bartolomeu Outeiro"),
    "Vale Pereiro (Cruztº.)": (38.740011, -7.815222, "STePP RA 8104 — Vale Pereiro CP/Cruztº."),
    "Cruztº. E.N. 18 c/ C.M.": (38.559196, -7.891138, "STePP RA 8136 — Entrº EN 254-18"),
    "Torre de Coelheiros": (38.411734, -7.834502, "STePP RA 8136 — Torre de Coelheiros"),
    "São Manços": (38.458934, -7.751687, "STePP RA 8136 — S. Manços"),
    "Bairro Casinha": (38.562000, -7.945000, "Aproximada — Bairro Casinha (Évora), entre Évora e Pomarinho"),
    "Nª. Sra. Guadalupe": (38.567888, -8.026090, "STePP RA 8907/8916 — Nossa Senhora Guadalupe"),
    "Aldeia de Pias": (38.546123, -7.479055, "STePP RA 8918/8958 — Aldeia de Pias"),
    "Aldeia da Venda": (38.545720, -7.463718, "STePP RA 8918/8958 — Aldeia da Venda"),
}

class Geo:
    def __init__(self):
        self.cands = []
        self.by_svc = {}
        for code, stops in _stepp.get("112", {}).items():
            self.by_svc[code] = stops
        seen = set()
        for svc, stops in _SHOP:
            for s in stops:
                if not (38.0 <= s["lat"] <= 39.5 and -8.9 <= s["lon"] <= -6.8):
                    continue
                key = (s["desig"], round(s["lat"],5), round(s["lon"],5))
                if key in seen: continue
                seen.add(key)
                self.cands.append((svc, s))
        self.approx = []
        self.manual = {normtxt(k): v for k, v in MANUAL.items()}

    def nominatim(self, query):
        import urllib.parse, urllib.request
        url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": query, "format":"json", "limit":1, "countrycodes":"pt"})
        req = urllib.request.Request(url, headers={"User-Agent":"brutemaps-data-personal-research/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                d = json.loads(r.read().decode())
            if d: return float(d[0]["lat"]), float(d[0]["lon"]), d[0].get("display_name","")
        except Exception as e:
            print("  nominatim error", query, e)
        return None

    def coords(self, name, code=None):
        nn = normtxt(name)
        if nn in self.manual: return self.manual[nn]
        if name in _cache:
            c = _cache[name]
            if c.get("approx"): self.approx.append(name)
            return c["lat"], c["lon"], c["desc"]
        ntok = set(nn.split())
        local = []
        if code and code in self.by_svc:
            for s in self.by_svc[code]:
                local.append((code, s))
        pools = [local, self.cands] if local else [self.cands]
        for threshold in (0.5, 0.34, 0.2):
            withmin = local if local else []
            for th in (threshold,):
                best, bestscore = None, 0
                for pool in ([local] if local else []) + [self.cands]:
                    if not pool: continue
                    for svc, s in pool:
                        nt = set(normtxt(s["desig"] + " " + s.get("loc","")).split())
                        if not nt or not ntok: continue
                        score = len(ntok & nt) / max(len(ntok), len(nt))
                        if nn == normtxt(s["desig"]): score = 1.0
                        if score > bestscore: bestscore, best = score, (svc, s)
                    if best and bestscore >= th: break
                if best and bestscore >= th:
                    svc, s = best
                    desc = f"STePP 2024 (Rodoviária do Alentejo, serviço {svc}) — {s['desig']}"
                    _cache[name] = {"lat": s["lat"], "lon": s["lon"], "desc": desc}
                    return s["lat"], s["lon"], desc
        res = self.nominatim(f"{name}, Alentejo, Portugal")
        if not res:
            short = re.sub(r"\s*[\(/].*$", "", name).strip()
            if short != name: res = self.nominatim(f"{short}, Alentejo, Portugal")
        if res:
            la, lo, dn = res
            desc = f"OSM/Nominatim — {dn[:120]}"
            _cache[name] = {"lat": la, "lon": lo, "desc": desc}
            print("  geocoded", name, la, lo)
            return la, lo, desc
        self.approx.append(name)
        la, lo = 38.57, -7.92
        desc = f"APROXIMADA — sem resultado OSM/Nominatim para '{name}'"
        _cache[name] = {"lat": la, "lon": lo, "desc": desc, "approx": True}
        print("  APPROX", name)
        return la, lo, desc

def build():
    feed = G.Feed("RACR")
    feed.agency("RA", "Rodoviária do Alentejo, S.A.", "https://www.rodalentejo.pt/")
    geo = Geo()
    stop_ids = {}
    svc_ids = {}
    svc_counter = [0]

    def get_svc(dates):
        key = frozenset(dates)
        if key not in svc_ids:
            svc_counter[0] += 1
            sid = f"S{svc_counter[0]:02d}"
            svc_ids[key] = sid
            feed.service(sid, set(dates))
        return svc_ids[key]

    def get_stop(name, code=None):
        if name in stop_ids: return stop_ids[name]
        la, lo, desc = geo.coords(name, code)
        sid = "RACR_" + re.sub(r"[^A-Za-z0-9]+", "_", unicodedata.normalize("NFD", name).encode("ascii","ignore").decode()).strip("_")[:55]
        base = sid; k = 1
        while sid in feed.stops and feed.stops[sid]["stop_name"] != name:
            k += 1; sid = f"{base}_{k}"
        feed.stop(sid, name, la, lo, desc=desc)
        stop_ids[name] = sid
        return sid

    def normalize(stops):
        out=[]; i=0
        while i < len(stops):
            if i+1 < len(stops) and stops[i][0] == stops[i+1][0] and len(stops[i])==2 and len(stops[i+1])==2:
                out.append((stops[i][0], stops[i][1], stops[i+1][1])); i+=2
            else:
                out.append(stops[i]); i+=1
        return out

    for r in ROUTES:
        rid = "RACR_" + r["code"]
        feed.route(rid, "RA-" + r["code"], r["long"])
        for dates, stops, direction in r["trips"]:
            dates = {d for d in dates if G.FEED_START <= d <= G.FEED_END}
            if len(stops) < 2: continue
            svc = get_svc(dates)
            feed.trip(rid, direction, svc,
                      [(get_stop(x[0], r["code"]),) + (x[1:] if len(x)>1 else ()) for x in normalize(stops)])
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(_cache, f, ensure_ascii=False, indent=1)
    out_zip = os.path.join(OUT, "rodoviaria-alentejo-central-restantes.zip")
    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Rodoviária do Alentejo (linhas restantes do Alentejo Central; PDFs oficiais)",
        "feed_publisher_url": "https://www.rodalentejo.pt/",
        "feed_lang": "pt",
        "feed_start_date": "20261229",
        "feed_end_date": "20271231",
        "feed_version": "2026-12-29-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://www.rodalentejo.pt/",
    }
    attr = [{"attribution_id":"RA","agency_id":"RA",
             "organization_name":"Rodoviária do Alentejo, S.A. (recolha pessoal não oficial de PDFs públicos)",
             "attribution_url":"https://www.rodalentejo.pt/","is_producer":1,"is_operator":1,"is_authority":0}]
    stats = feed.write(out_zip, feed_info, attr)
    stats["approx_stops"] = geo.approx
    stats["routes_list"] = ["RA-"+r["code"] for r in ROUTES]
    stats["service_count"] = len(svc_ids)
    with open(os.path.join(OUT, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print("WROTE", out_zip, stats)

if __name__ == "__main__":
    build()
