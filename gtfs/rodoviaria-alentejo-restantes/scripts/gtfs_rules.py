#!/usr/bin/env python3
"""Parsing of Opt.MoveMe day-type + exception notes into service calendars.

The public Opt.MoveMe API exposes weekday day-types plus footnote-style exception
strings attached to trips (e.g. "A) Escolar", "B) Apenas Quarta-Feira").  This
module turns those notes into deterministic date sets over a modelling window.
All approximations are flagged in `notes` and documented in the README.
"""
from datetime import date, timedelta

WD = {"segunda": 0, "terca": 1, "quarta": 2, "quinta": 3, "sexta": 4, "sabado": 5, "domingo": 6}
WD_BY_NUM = {"2": 0, "3": 1, "4": 2, "5": 3, "6": 4}
START = date(2026, 12, 29)
END = date(2027, 12, 31)

# National public holidays in mainland Portugal inside the modelling window.
HOLIDAYS = {
    date(2027, 1, 1), date(2027, 3, 26), date(2027, 3, 28), date(2027, 4, 25),
    date(2027, 5, 1), date(2027, 5, 27), date(2027, 6, 10), date(2027, 8, 15),
    date(2027, 10, 5), date(2027, 11, 1), date(2027, 12, 1), date(2027, 12, 8),
    date(2027, 12, 25),
}
CARNIVAL_TUE = date(2027, 2, 9)
EASTER_MON = date(2027, 3, 29)
GOOD_FRI = date(2027, 3, 26)
# Municipal holidays mentioned by some TAA footnotes (Portalegre: 23 May, from
# the operator's timetable note; Elvas is left as a documented uncertainty).
MUN_HOL = {"portalegre": (5, 23)}


def school_days():
    """Approximate mainland Portugal school days (Mon-Fri) in the window.
    2026/27 official periods (Despacho 8368/2024 etc.): 4 Jan-19 Mar 2027 and
    5 Apr-30 Jun 2027, with Carnival break 8-10 Feb and Easter break 20 Mar-4 Apr.
    2027/28 is not yet observed in full, so Sep-Dec 2027 is an explicit modelling
    approximation (13 Sep-17 Dec 2027)."""
    out = set()
    periods = [(date(2027, 1, 4), date(2027, 3, 19)), (date(2027, 4, 5), date(2027, 6, 30)),
               (date(2027, 9, 13), date(2027, 12, 17))]
    breaks = {(date(2027, 2, 8) + timedelta(days=i)) for i in range(3)}
    d = START
    while d <= END:
        in_period = any(a <= d <= b for a, b in periods)
        if in_period and d.weekday() < 5 and d not in HOLIDAYS and d not in breaks:
            out.add(d)
        d += timedelta(days=1)
    return out


SCHOOL_DAYS = school_days()


def norm(s):
    import unicodedata
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()
    s = s.replace("ª", "a").replace("º", "o").replace(".", " ")
    return " ".join(s.split())


def strip_code(s):
    import re
    return re.sub(r"^[a-z]\)\s*", "", norm(s)).strip()


_RANGE_TOKENS = {
    "seg": 0, "segunda": 0, "2a": 0, "terca": 1, "3a": 1, "quarta": 2, "4a": 2,
    "quinta": 3, "5a": 3, "sex": 4, "sexta": 4, "6a": 4, "sabado": 5, "domingo": 6,
}


def _weekdays_in_phrase(t):
    """Extract weekday indices from a short Portuguese phrase."""
    out = set()
    import re
    # explicit ranges: seg - sexta / segunda a sexta / segunda a quarta / 2a a 6a
    for m in re.finditer(r"\b(segunda|seg|terca|quarta|quinta|sexta|sex|2a|3a|4a|5a|6a)\s*(?:-|a)\s*(domingo|sabado|segunda|seg|terca|quarta|quinta|sexta|sex|2a|3a|4a|5a|6a)\b", t):
        a, b = _RANGE_TOKENS.get(m.group(1)), _RANGE_TOKENS.get(m.group(2))
        if a is not None and b is not None and a <= b:
            out |= set(range(a, b + 1))
    for m in re.finditer(r"\b(segunda|terca|quarta|quinta|sexta|sabados?|domingos?|2a|3a|4a|5a|6a)\b", t):
        tok = m.group(1)
        stem = tok.rstrip("s")
        if stem in WD:
            out.add(WD[stem])
        elif stem in ("2a", "3a", "4a", "5a", "6a"):
            out.add(WD_BY_NUM[stem[0]])
    return out


def parse_daytype(name):
    t = norm(name)
    if "dias uteis" in t:
        return {0, 1, 2, 3, 4}
    if "todos os dias" in t:
        return set(range(7))
    # union of day names separated by |
    parts = [p.strip() for p in t.split("|")]
    out = set()
    for p in parts:
        out |= _weekdays_in_phrase(p)
    if not out:
        # e.g. "Segunda a Quarta"
        out = _weekdays_in_phrase(t)
    return out or set(range(7))


def _parse_exception_core(text):
    """Return a rule dict for one footnote label."""
    raw = text
    t = strip_code(text)
    rule = {
        "school": None, "months_allow": None, "months_exclude": set(),
        "wd_allow": None, "wd_exclude": set(), "include_holidays": False,
        "monday_if_holiday": False, "exclude_holidays": False,
        "only_dates": None, "exclude_dates": set(), "special": set(),
        "max_date": None, "min_date": None, "notes": [],
    }
    # Complex TAA holiday abbreviation footnote
    if "2f pas" in t and "3f car" in t:
        dates = {d for d in [EASTER_MON, CARNIVAL_TUE, GOOD_FRI]}
        for d in iterate_days():
            if d.weekday() == 6:  # Sunday
                dates.add(d)
            if d in HOLIDAYS and d.weekday() == 0:  # Monday that is a holiday
                dates.add(d)
            if d.weekday() == 3 and (d + timedelta(days=1)) in HOLIDAYS:
                dates.add(d)  # Thursday eve of a Friday holiday
        rule["special"] = dates
        rule["notes"].append("complex holiday abbreviations approximated")
        return rule

    # School / non-school
    if "nao escolar" in t or "nao escolar" in t:
        rule["school"] = False
    elif "escolar" in t or "escollar" in t:
        rule["school"] = True
    if "escolar ate 30 junho" in t or "escolar ate 30 de junho" in t:
        rule["max_date"] = date(2027, 6, 30)

    # Municipal holiday exclusions
    for mun, (m, d) in MUN_HOL.items():
        if f"feriado municipal {mun}" in t or f"feriado munic {mun}" in t or f"feriado municip {mun}" in t:
            rule["exclude_dates"].add(date(2027, m, d))
            rule["notes"].append(f"excluded municipal holiday {mun}")

    # Months
    if "julho e agosto" in t:
        if "exceto julho e agosto" in t or "excepto julho e agosto" in t:
            rule["months_exclude"] |= {7, 8}
        else:
            rule["months_allow"] = {7, 8}
            if "julho e agosto" in t and ("sabados, domingos e feriados" in t or "sabado" in t and "domingo" in t):
                rule["wd_allow"] = (rule["wd_allow"] or {5, 6}) | {5, 6}
                rule["include_holidays"] = True
            if "seg - sexta" in t:
                rule["wd_allow"] = {0, 1, 2, 3, 4}
            if "exceto feriados" in t:
                rule["exclude_holidays"] = True
    if "exceto agosto" in t or "excepto agosto" in t:
        rule["months_exclude"].add(8)
    if "exceto julho" in t or "excepto julho" in t:
        rule["months_exclude"].add(7)
    if t == "agosto" or t.endswith(" agosto") and not ("julho e agosto" in t) and not ("exceto agosto" in t or "excepto agosto" in t):
        # standalone "Agosto" (e.g. "C) Agosto", "E) Agosto")
        if "exceto" not in t and "excepto" not in t and "julho" not in t:
            rule["months_allow"] = {8}
    if "verao" in t:
        rule["months_allow"] = {7, 8}
        rule["notes"].append("Verão approximated as July-August")

    # Specific dates / periodic sets
    if "carnaval" in t:
        if "exceto" in t or "excepto" in t:
            rule["exclude_dates"].add(CARNIVAL_TUE)
        elif "3a feira de carnaval" in t:
            rule["only_dates"] = {CARNIVAL_TUE}
    if "feira s teotonio" in t or "feira s. teotonio" in t:
        rule["only_dates"] = {date(2027, 9, 18)}
    if "primeira 2a feira do mes" in t or "primeira 2afeira do mes" in t:
        rule["special"] = first_weekday_of_month(0)
    if "quartas 3as feiras do mes" in t:
        rule["notes"].append("ambiguous 'Nas quartas 3ªs. feiras do mês' left unrestricted")
    if "agosto" in t and "exceto" not in t and "excepto" not in t and "julho" not in t and rule["months_allow"] is None:
        rule["months_allow"] = {8}
    if "todo o ano" in t and "exceto julho e agosto" in t:
        rule["months_exclude"] |= {7, 8}

    # Remove date/month phrases so weekday extraction does not mistake them
    t2 = t
    for phrase in ["3a feira de carnaval", "2f pas, 3f car, 6s ,dom, 2f se f 5 se vesp f",
                   "primeira 2a feira do mes", "primeira 2afeira do mes",
                   "quartas 3as feiras do mes", "feira s teotonio (18 setembro)",
                   "feriado municipal portalegre", "feriado munic portalegre",
                   "feriado municipal elvas", "feriado munic elvas",
                   "feriado municipal", "feriado munic", "feriados",
                   "exceto julho e agosto", "excepto julho e agosto",
                   "exceto agosto", "excepto agosto", "exceto julho", "excepto julho"]:
        t2 = t2.replace(phrase, " ")
    if "aos sabados" in t:
        t2 = t2.replace("aos sabados", " ")

    # Special weekday phrases
    if "domingos e feriados" in t:
        rule["wd_allow"] = {6}
        rule["include_holidays"] = True
    if "domingos ou 2as feiras se feriado" in t or "domingos ou 2a feiras se feriado" in t:
        rule["wd_allow"] = {6}
        rule["monday_if_holiday"] = True
    if "sabados, domingos e feriados" in t or "sabados, domingos e feriados" in t:
        rule["wd_allow"] = {5, 6}
        rule["include_holidays"] = True
    if "normal, sabados, domingos e feriados" in t:
        rule["wd_allow"] = set(range(7))
        rule["include_holidays"] = True
    if "verao" in t:
        rule["wd_allow"] = {1, 3, 5}
    if t in ("diariamente", "todos os dias") or "diariamente" in t:
        rule["wd_allow"] = set(range(7))
    if "aos sabados" in t or t == "sabados" or t.endswith(" sabados"):
        rule["wd_allow"] = {5}
    if "exceto sabado e domingo" in t or "exceto sabados e domingos" in t:
        rule["wd_exclude"] |= {5, 6}
    if "exceto feriados" in t:
        rule["exclude_holidays"] = True

    import re
    # "apenas ..." weekday lists
    m = re.search(r"\bapenas\b(.*)$", t2)
    if m:
        w = _weekdays_in_phrase(m.group(1))
        if w:
            rule["wd_allow"] = w
    # "exceto ..." weekday lists (not date phrases already removed)
    for m in re.finditer(r"\bexceto\b(.*)$", t2):
        w = _weekdays_in_phrase(m.group(1))
        if w:
            rule["wd_exclude"] |= w
    # simple bare weekday mentions without apenas/exceto, e.g. "Sábados"
    if "apenas" not in t and "exceto" not in t and "verao" not in t and not any(k in t for k in [
            "domingos e feriados", "domingos ou", "sabados, domingos", "diariamente", "todos os dias",
            "julho", "agosto", "escolar", "carnaval", "feira", "primeira", "normal"]):
        w = _weekdays_in_phrase(t2)
        if w:
            rule["wd_allow"] = w
    if "normal" in t and "apenas" not in t and "exceto" not in t and rule["wd_allow"] is None:
        # "Normal" means base day-type unchanged
        pass
    return rule


def iterate_days():
    d = START
    while d <= END:
        yield d
        d += timedelta(days=1)


def first_weekday_of_month(wd):
    out = set()
    d = date(START.year, START.month, 1)
    while d <= END:
        cur = d
        while cur.weekday() != wd:
            cur += timedelta(days=1)
        if START <= cur <= END:
            out.add(cur)
        d = date(d.year + (d.month == 12), (d.month % 12) + 1, 1)
    return out


def active_dates(daytype_name, exception_texts):
    """Return the sorted set of dates active for a trip."""
    mask = set(parse_daytype(daytype_name))
    rules = [parse_exception(e) for e in exception_texts]
    notes = []
    special = None
    school = None
    months_allow = None
    months_exclude = set()
    only_dates = None
    exclude_dates = set()
    max_date = min_date = None
    include_holidays = False
    monday_if_holiday = False
    exclude_holidays = False
    for r in rules:
        notes += r["notes"]
        if r["school"] is not None:
            school = r["school"] if school is None else (school and r["school"])
        if r["months_allow"] is not None:
            months_allow = set(r["months_allow"]) if months_allow is None else (months_allow & r["months_allow"])
        months_exclude |= r["months_exclude"]
        if r["wd_allow"] is not None:
            mask = set(r["wd_allow"]) if mask is None else (mask & r["wd_allow"])
            # "Diariamente"/"todos os dias"/"Normal, Sábados..." explicitly expands
            if rule_expands(r):
                mask = set(r["wd_allow"])
        mask -= r["wd_exclude"]
        include_holidays |= r["include_holidays"]
        monday_if_holiday |= r["monday_if_holiday"]
        exclude_holidays |= r["exclude_holidays"]
        if r["only_dates"] is not None:
            only_dates = set(r["only_dates"]) if only_dates is None else (only_dates & r["only_dates"])
        exclude_dates |= r["exclude_dates"]
        if r["special"]:
            special = set(r["special"]) if special is None else (special & r["special"])
        if r["max_date"] is not None:
            max_date = r["max_date"] if max_date is None else min(max_date, r["max_date"])
        if r["min_date"] is not None:
            min_date = r["min_date"] if min_date is None else max(min_date, r["min_date"])
    out = set()
    for d in iterate_days():
        if d in exclude_dates:
            continue
        if only_dates is not None and d not in only_dates:
            continue
        if special is not None and d not in special:
            continue
        if max_date and d > max_date:
            continue
        if min_date and d < min_date:
            continue
        if months_allow is not None and d.month not in months_allow:
            continue
        if d.month in months_exclude:
            continue
        if school is True and d not in SCHOOL_DAYS:
            continue
        if school is False and d in SCHOOL_DAYS:
            continue
        ok = d.weekday() in mask
        if include_holidays and d in HOLIDAYS:
            ok = True
        if monday_if_holiday and d.weekday() == 0 and d in HOLIDAYS:
            ok = True
        if exclude_holidays and d in HOLIDAYS:
            ok = False
        if ok:
            out.add(d)
    return sorted(out), notes


def rule_expands(r):
    return r.get("_expands", False)


def parse_exception(text):
    """Wrapper keeping expansion info for labels that mean 'all days'."""
    r = _parse_exception_core(text)
    t = strip_code(text)
    if t in ("diariamente", "todos os dias") or "diariamente" in t or "normal, sabados, domingos e feriados" in t:
        r["_expands"] = True
    return r
