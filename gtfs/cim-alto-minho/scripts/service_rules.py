#!/usr/bin/env python3
"""Calendar rule definitions shared by the municipal transcription and GTFS builder."""
import datetime as dt

START = dt.date(2026, 12, 29)
END = dt.date(2027, 12, 31)

# Portuguese national holidays in [START, END] (Easter 2027 = 28 March)
HOLIDAYS = {
    dt.date(2027, 1, 1),   # Ano Novo
    dt.date(2027, 3, 26),  # Sexta-feira Santa
    dt.date(2027, 3, 28),  # Domingo de Páscoa
    dt.date(2027, 4, 25),  # Dia da Liberdade
    dt.date(2027, 5, 1),   # Dia do Trabalhador
    dt.date(2027, 6, 10),  # Dia de Portugal
    dt.date(2027, 8, 15),  # Assunção de Nossa Senhora
    dt.date(2027, 10, 5),  # Implantação da República
    dt.date(2027, 11, 1),  # Todos os Santos
    dt.date(2027, 12, 1),  # Restauração da Independência
    dt.date(2027, 12, 8),  # Imaculada Conceição
    dt.date(2027, 12, 25), # Natal
}
CARNIVAL_DEC = {dt.date(2027, 2, 9), dt.date(2027, 12, 24), dt.date(2027, 12, 31)}

ALL_MONTHS = set(range(1, 13))
SCHOOL_MONTHS = {9, 10, 11, 12, 1, 2, 3, 4, 5, 6}
OUT_SCHOOL_MONTHS = {7, 8}

# weekday numbers: Mon=0 .. Sun=6
RULES = {
    "WD_SCHOOL": {"days": {0, 1, 2, 3, 4}, "months": SCHOOL_MONTHS, "excl_holidays": True},
    "WD_ALL_NOHOL": {"days": {0, 1, 2, 3, 4}, "months": ALL_MONTHS, "excl_holidays": True},
    "WD_NO_AUG": {"days": {0, 1, 2, 3, 4}, "months": ALL_MONTHS - {8}, "excl_holidays": True},
    "WD_NO_JULAUG": {"days": {0, 1, 2, 3, 4}, "months": ALL_MONTHS - {7, 8}, "excl_holidays": True},
    "WD_OUT": {"days": {0, 1, 2, 3, 4}, "months": OUT_SCHOOL_MONTHS, "excl_holidays": True},
    "WD_CARNIVAL": {"days": {0, 1, 2, 3, 4}, "months": ALL_MONTHS, "excl_holidays": True,
                    "excl_dates": CARNIVAL_DEC},
    "MWF_SCHOOL": {"days": {0, 2, 4}, "months": SCHOOL_MONTHS, "excl_holidays": True},
    "MWF_OUT": {"days": {0, 2, 4}, "months": OUT_SCHOOL_MONTHS, "excl_holidays": True},
    "MWF_ALL": {"days": {0, 2, 4}, "months": ALL_MONTHS, "excl_holidays": True},
    "MTTF_SCHOOL": {"days": {0, 1, 3, 4}, "months": SCHOOL_MONTHS, "excl_holidays": True},  # Mon,Tue,Thu,Fri (sem 4ª)
    "MTT_SCHOOL": {"days": {0, 1, 3}, "months": SCHOOL_MONTHS, "excl_holidays": True},      # Mon,Tue,Thu
    "MON_WED_ALL": {"days": {0, 2}, "months": ALL_MONTHS, "excl_holidays": True},
    "MON_FRI_OUT": {"days": {0, 4}, "months": OUT_SCHOOL_MONTHS, "excl_holidays": True},
    "MON_WED_OUT": {"days": {0, 2}, "months": OUT_SCHOOL_MONTHS, "excl_holidays": True},
    "WED_SCHOOL": {"days": {2}, "months": SCHOOL_MONTHS, "excl_holidays": True},
    "WED_OUT": {"days": {2}, "months": OUT_SCHOOL_MONTHS, "excl_holidays": True},
    "WED_ALL": {"days": {2}, "months": ALL_MONTHS, "excl_holidays": True},
    "SAT_ALL_NOHOL": {"days": {5}, "months": ALL_MONTHS, "excl_holidays": True},
    "DAILY_ALL": {"days": {0, 1, 2, 3, 4, 5, 6}, "months": ALL_MONTHS, "excl_holidays": False},
}

def daterange(a=START, b=END):
    d = a
    while d <= b:
        yield d
        d += dt.timedelta(days=1)

def rule_active_dates(rule_key):
    r = RULES[rule_key]
    out = set()
    for d in daterange():
        if d.weekday() not in r["days"]:
            continue
        if d.month not in r["months"]:
            continue
        if r.get("excl_holidays") and d in HOLIDAYS:
            continue
        if "excl_dates" in r and d in r["excl_dates"]:
            continue
        out.add(d)
    return out

def combined_active_dates(rule_keys):
    out = set()
    for k in rule_keys:
        out |= rule_active_dates(k)
    return out

def service_key_from_markers(rule_keys):
    return "+".join(sorted(set(rule_keys)))

def parse_service_key(key):
    """Municipal service keys are '+' joined rule names. Old inter service names are translated in build_gtfs."""
    return key.split("+")
