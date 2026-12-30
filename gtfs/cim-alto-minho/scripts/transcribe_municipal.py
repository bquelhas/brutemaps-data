#!/usr/bin/env python3
"""Turn parsed municipal PDF tables into GTFS route data (JSON) with documented corrections."""
import json, os, re, sys, unicodedata
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import service_rules as SR

PARSED = os.path.join(ROOT, "raw", "parsed_municipal.json")
CLASS = os.path.join(ROOT, "raw", "classification.json")
COORDS = os.path.join(ROOT, "data", "stops_coords.json")
OUT = os.path.join(ROOT, "data", "municipal_routes.json")

PREFIX = {
    "arcos-de-valdevez": "ARV",
    "moncao": "MON",
    "paredes-de-coura": "PDC",
    "ponte-da-barca": "PDB",
    "ponte-de-lima": "PDL",
    "valenca": "VAL",
    "viana-do-castelo": "VCT",
    "vila-nova-de-cerveira": "VNC",
}
SHORT = {
    "arcos-de-valdevez": "Arcos",
    "moncao": "Monção",
    "paredes-de-coura": "P. Coura",
    "ponte-da-barca": "P. Barca",
    "ponte-de-lima": "P. Lima",
    "valenca": "Valença",
    "viana-do-castelo": "Viana",
    "vila-nova-de-cerveira": "VNC",
}
MUNI_FULL = {
    "arcos-de-valdevez": "Arcos de Valdevez",
    "moncao": "Monção",
    "paredes-de-coura": "Paredes de Coura",
    "ponte-da-barca": "Ponte da Barca",
    "ponte-de-lima": "Ponte de Lima",
    "valenca": "Valença",
    "viana-do-castelo": "Viana do Castelo",
    "vila-nova-de-cerveira": "Vila Nova de Cerveira",
}

# PDFs that only give a route label + one departure time (no intermediate stops/arrival) -> resolved later from AVIC official pages
AVIC_ARCOS_PDFS = {
    "linhas-municipais-arcos-de-valdevez__arcos_de_valdevez_y_giela_sabadim.pdf": "ARV_12",
    "linhas-municipais-arcos-de-valdevez__arcos_de_valdevez_y_prozelo_sabadim.pdf": "ARV_13",
}
SKIP_PDFS = {}

# Time corrections for evident PDF typos (block, row, column) -> time
TIME_FIXES = {
    "linhas-municipais-arcos-de-valdevez__sistelo_y_arcos_de_valdevez.pdf": {
        (1, 1, 0): "12:35",  # Couto 13:35 -> 12:35 (return trip departs Arcos 12:30)
    },
    "linhas-municipais-arcos-de-valdevez__soajo_y_arcos_de_valdevez.pdf": {
        (1, 2, 0): "13:55", (1, 3, 0): "14:15", (1, 4, 0): "14:25",
    },
    "linhas-municipais-ponte-da-barca__lavradas_y_ponte_da_barca.pdf": {
        (0, 1, 1): "12:30", (0, 2, 1): "12:35", (0, 3, 1): "12:40", (0, 4, 1): "12:45",
        (0, 5, 1): "12:50", (0, 6, 1): "12:52", (0, 7, 1): "12:57", (0, 8, 1): "12:59",
        # return trip a) 13:45: printed hours were +1h in most rows (Bruzende 14:05 already right)
        (1, 2, 1): "13:49", (1, 3, 1): "13:51", (1, 4, 1): "13:53", (1, 5, 1): "13:58",
        (1, 6, 1): "14:00", (1, 7, 1): "14:05", (1, 8, 1): "14:10", (1, 9, 1): "14:15",
        (1, 10, 1): "14:20", (1, 11, 1): "14:25",
    },
    "linhas-municipais-ponte-da-barca__vila_nova_de_muia_y_ponte_da_barca.pdf": {
        (0, 5, 2): "12:55", (0, 7, 2): "13:00", (0, 10, 2): "13:05",
        (1, 4, 1): "13:50", (1, 5, 1): "13:55", (1, 6, 1): "14:00", (1, 7, 1): "14:03",
        (1, 8, 1): "14:05", (1, 9, 1): "14:10", (1, 10, 1): "14:15",
    },
    "linhas-municipais-ponte-de-lima__estoraos_ponte_de_lima.pdf": {
        (1, 5, 0): "14:00",
    },
    "linhas-municipais-ponte-de-lima__fontao_y_lanheses.pdf": {
        (1, 1, 0): "13:39", (1, 2, 0): "13:43", (1, 3, 0): "13:50", (1, 4, 0): "13:55",
    },
    "linhas-municipais-ponte-de-lima__freixo_por_rebordoes_y_ponte_de_lima.pdf": {
        (1, 1, 1): "08:20", (1, 1, 4): "13:45",
    },
    "linhas-municipais-valenca__cerdal_passos_valenca.pdf": {
        (0, 4, 1): "13:05",
    },
    "linhas-municipais-valenca__fontoura_valenca.pdf": {
        (0, 1, 2): "12:35", (0, 7, 2): "13:05",
    },
    "linhas-municipais-valenca__s._bento_da_lagoa_valenca.pdf": {
        (0, 2, 1): "12:50",
    },
    "linhas-municipais-viana-do-castelo__outeiro_y_viana_do_castelo.pdf": {
        (1, 6, 0): "12:45",
    },
    "linhas-municipais-viana-do-castelo__escola_de_monte_da_ola.pdf": {
        (1, 0, 0): "08:00",
    },
}

CORRECTION_NOTES = {
    "linhas-municipais-arcos-de-valdevez__sistelo_y_arcos_de_valdevez.pdf": "Correcção: Couto 13:35 -> 12:35 na volta.",
    "linhas-municipais-arcos-de-valdevez__soajo_y_arcos_de_valdevez.pdf": "Correcções na volta 13:30: Portela do Mezio 12:55->13:55, Soajo 13:15->14:15, Paradela 13:25->14:25.",
    "linhas-municipais-ponte-da-barca__lavradas_y_ponte_da_barca.pdf":
        "Correcções: ida a) 12:25 (horas dos minutos 12:30..12:59 estavam impressas com horas erradas); volta a) 13:45 (várias horas impressas +1h; Bruzende 14:05).",
    "linhas-municipais-ponte-da-barca__vila_nova_de_muia_y_ponte_da_barca.pdf":
        "Correcções: ida b) Lages 15:55->12:55, R. Francisco 14:00->13:00, Fontes 14:35->13:05; volta a) 13:45 (horas impressas +1h a partir de Agr. Escolas).",
    "linhas-municipais-ponte-de-lima__estoraos_ponte_de_lima.pdf":
        "Correcção: Lourinhal 13:50 -> 14:00 na volta. A paragem 'Escola Arcozelo b)' só é servida em período escolar; a condição da paragem não foi modelada em separado.",
    "linhas-municipais-ponte-de-lima__fontao_y_lanheses.pdf":
        "Correcção: volta 13:35 (Torgal..Fontão 14:39..14:55 -> 13:39..13:55).",
    "linhas-municipais-ponte-de-lima__freixo_por_rebordoes_y_ponte_de_lima.pdf":
        "Correcções: volta b) 07:50->08:20 (impresso 07:20); volta b) 13:15->13:45 (impresso 14:45).",
    "linhas-municipais-valenca__cerdal_passos_valenca.pdf": "Correcção: Cristelo Covo 17:05 -> 13:05.",
    "linhas-municipais-valenca__fontoura_valenca.pdf": "Correcções: S. Julião Alminhas 13:35->12:35; S. Pedro da Torre 12:05->13:05.",
    "linhas-municipais-valenca__s._bento_da_lagoa_valenca.pdf": "Correcção: Cerdal - Mira 00:00 -> 12:50.",
    "linhas-municipais-viana-do-castelo__outeiro_y_viana_do_castelo.pdf": "Correcção: Valadares 14:45 -> 12:45.",
    "linhas-municipais-viana-do-castelo__escola_de_monte_da_ola.pdf": "Correcção: Alvarães Cruzeiro 08:10 -> 08:00.",
}

# Stop label normalisation (applied before aliasing to existing stops)
LABEL_FIXES = {
    "ponte-de-lima": {
        "Escola Arcozelo b)": "Escola Arcozelo",
        "S. Julião Freixo (Escola)": "S. Julião de Freixo (Escola)",
        "Facha(Trás-o-rio)": "Facha (Trás-o-rio)",
        "Facha(Caseiros)": "Facha (Caseiros)",
        "Facha(Casal)": "Facha (Casal)",
        "Seara(Marieta)": "Seara (Marieta)",
        "Correlhã(Escola)": "Correlhã (Escola)",
        "Ribeira (chouso)": "Ribeira (Chouso)",
    },
    "ponte-da-barca": {
        "Grouvelas": "Grovelas",
        "Agrup. Escola": "Agr. Escolas Ponte da Barca",
        "Agrup. Escola - P. Barca": "Agr. Escolas Ponte da Barca",
        "Agrup. Escola - P.Barca": "Agr. Escolas Ponte da Barca",
        "R. Francisco Sá Carneiro - P. Barca": "R. Francisco Sá Carneiro",
        "R. Francisco Sá Carneiro - P.Barca": "R. Francisco Sá Carneiro",
        "R. J. Moreira Barros - P.Barca": "R. J. Moreira Barros",
    },
    "valenca": {
        "Cersal - Bogim": "Cerdal - Bogim",
        "Crsitelo Covo": "Cristelo Covo",
        "Valença Terminar Rodoviário": "Valença Terminal Rodoviário",
        "Arão - Cento de Emprego": "Arão - Centro de Emprego",
        "S.Pedro - Ponte Romana": "S. Pedro - Ponte Romana",
        "S.Pedro Rotunda N13": "S. Pedro Rotunda N13",
        "S.Pedro - Igreja": "S. Pedro - Igreja",
        "S.Pedro - Rua Chamozinhos": "S. Pedro - Rua Chamozinhos",
        "S.Pedro - Carpinteiras": "S. Pedro - Carpinteiras",
        "Valença EB2/3": "Valença - EB23/S",
        "Valença EB23/S": "Valença - EB23/S",
    },
    "viana-do-castelo": {
        "C. do Neiva (Pedra Alta)": "C. Neiva (Pedra Alta)",
        "C.Neiva (Cruzamento)": "C. Neiva (Cruzamento)",
        "Sta. Marta (Escola)": "Santa Marta (Escola)",
        "Escola Lanheses": "Escola de Lanheses",
        "Portela de Suzã": "Portela de Susã",
    },
}
# route-specific stop label fixes (e.g. the three different "Escola C+S" schools in Viana)
PDF_LABEL_FIXES = {
    "linhas-municipais-viana-do-castelo__escola_de_barroselas.pdf": {"Escola C+S": "Escola C+S (Barroselas)"},
    "linhas-municipais-viana-do-castelo__escola_de_castelo_do_neiva.pdf": {"Escola C+S": "Escola C+S (Castelo do Neiva)"},
    "linhas-municipais-viana-do-castelo__escola_de_monte_da_ola.pdf": {"Escola C+S": "Escola C+S (Monte da Ola)"},
}

# Labels that map to stops already present in data/stops_coords.json
MUNI_TO_EXISTING = {
    "arcos-de-valdevez": {"Arcos de Valdevez": "Arcos de Valdevez"},
    "moncao": {
        "Monção": "Monção",
        "Monção C.C.T.": "C.C.T. Monção",
        "CCT Monção": "C.C.T. Monção",
        "Esc. Sec. Monção": "Terminal Esc. Sec. Monção",
        "Friestas": "Friestas",
        "Ganfei": "Ganfei",
        "Albergaria": "Albergaria",
        "Barbeita": "Barbeita",
        "Valinha": "Valinha",
        "Gondomil": "MUNI:valenca:Gondomil",
    },
    "paredes-de-coura": {"Paredes de Coura": "Paredes de Coura"},
    "ponte-da-barca": {
        "Ponte da Barca": "Ponte da Barca",
        "Bravães": "Bravães",
    },
    "ponte-de-lima": {
        "Ponte de Lima": "Ponte de Lima",
        "Escola de Lanheses": "MUNI_SHARED|Escola de Lanheses",
        "Refóios": "Refóios",
        "Refóios do Lima": "Refóios",
    },
    "valenca": {
        "Valença": "Valença",
        "Valença CCT": "Valença C.C.T.",
        "Valença Terminal Rodoviário": "Valença Terminal",
        "S. Pedro da Torre": "S. Pedro da Torre",
        "Ganfei": "Ganfei",
        "Friestas": "Friestas",
        "Arão": "Arão",
    },
    "viana-do-castelo": {
        "Viana do Castelo": "Viana do Castelo",
        "Afife": "Afife",
        "Barroselas": "Barroselas",
        "Cardielos": "Cardielos",
        "Escola de Lanheses": "MUNI_SHARED|Escola de Lanheses",
    },
    "vila-nova-de-cerveira": {
        "Vila Nova de Cerveira": "Vila Nova de Cerveira",
        "Reboreda": "Reboreda",
    },
}

FOOTNOTE_OVERRIDES = {
    "linhas-municipais-ponte-de-lima__estoraos_ponte_de_lima.pdf": {"a": "WD_CARNIVAL"},
    "linhas-municipais-viana-do-castelo__castelo_do_neiva_y_viana_do_castelo.pdf": {"a": "WD_ALL_NOHOL"},
}
EXTRA_NOTES = {
    "linhas-municipais-viana-do-castelo__castelo_do_neiva_y_viana_do_castelo.pdf":
        "O PDF não tem legenda para 'a)'; assumido serviço em dias úteis (Seg-Sex) excepto feriados.",
    "linhas-municipais-ponte-de-lima__felgueiras_y_refoios_yarcozelo_ebs_y_ponte_de_lima.pdf":
        "O PDF não indica versão, data nem operador; campo operador preenchido como 'Operador não indicado no PDF'.",
    "linhas-municipais-valenca__gondelim_valenca.pdf":
        "A legenda c) diz 'Quarta-feira de 15 em 15 dias, fora do período escolar'; as semanas pares/ímpares não são indicadas, pelo que c) foi modelado como todas as quartas-feiras fora do período escolar (aproximação).",
    "linhas-municipais-ponte-de-lima__vilar_do_monte_y_ponte_de_lima.pdf":
        "Nota do PDF: não se realiza na 3.ª feira de Carnaval, 24 e 31 de Dezembro (aplicada como exclusões de calendário).",
    "linhas-municipais-viana-do-castelo__forjaes_y_viana_do_castelo.pdf":
        "Nota do PDF: não se realiza na 3.ª feira de Carnaval, 24 e 31 de Dezembro.",
}

def strip_accents(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')

def normalize_space(s):
    return re.sub(r'\s+', ' ', s).strip()

def extract_footnotes(txt):
    defs = {}
    for line in txt.splitlines():
        s = normalize_space(line)
        for m in re.finditer(r'(?<![A-Za-z])([a-z])\)\s+(.+)$', s):
            k = m.group(1); v = m.group(2).strip()
            v = re.split(r'\s*(?:Versão:|Data:|Operador:)', v)[0].strip()
            if re.match(r'^[a-z]\)', v) or len(v) < 4:
                continue
            if not re.search(r'Segunda|Sábado|Sabado|Quarta|Dias úteis|per[ií]|feriado|Fora do|Todas|feira|anual|Só à|férias|ferias|Carnaval', v, re.I):
                continue
            if k not in defs or len(v) > len(defs[k]):
                defs[k] = v
    return defs

def footnote_to_rule(text):
    t = strip_accents(normalize_space(text)).lower()
    t = t.replace('perido', 'periodo')
    # Order matters: specific/hybrid rules first
    if 'carnaval' in t or '24 e 31' in t:
        return 'WD_CARNIVAL'
    if '15 em 15' in t:
        return 'WED_OUT'
    if 'fora do periodo' in t:
        if 'segunda, quarta e sexta' in t:
            return 'MWF_OUT'
        if 'segunda e quarta' in t or 'segundas e quartas' in t:
            return 'MON_WED_OUT'
        if 'segunda a sexta' in t:
            return 'WD_OUT'
        if 'quarta' in t:
            return 'WED_OUT'
    if ('ferias' in t) and ('quarta' in t):
        return 'WED_OUT'
    if ('ferias' in t) and ('segunda a sexta' in t):
        return 'WD_OUT'
    if 'excepto julho e agosto' in t or 'exceto julho e agosto' in t:
        return 'WD_NO_JULAUG'
    if 'mes de agosto' in t:
        return 'WD_NO_AUG'
    if 'todas as quartas' in t:
        return 'WED_ALL'
    if 'quarta-feira' in t and 'feira em arcos' in t:
        return 'WED_ALL'
    if 'segunda e quarta-feira' in t:
        return 'MON_WED_ALL'
    if 'de segundas, tercas, quintas e sextas' in t:
        return 'MTTF_SCHOOL'
    if '2a, 3a e 5a' in t or '2ª, 3ª e 5ª' in t:
        return 'MTT_SCHOOL'
    if 'durante o periodo escolar' in t or 'no periodo escolar' in t or 'periodo escolar' in t:
        if '4a feira' in t or '4ª feira' in t or '4ªs feira' in t or '4a feira' in t:
            if 'excepto feriados e 4' in t or 'excepto feriados 4' in t:
                return 'MTTF_SCHOOL'
            if 'a 4' in t or 'as 4' in t or 'à 4' in t:
                # "à 4ªs feiras" / "às 4ªs feiras" only Wednesdays
                if re.search(r'a[s]? 4', t):
                    return 'WED_SCHOOL'
        if 'segunda, quarta e sexta' in t:
            return 'MWF_SCHOOL'
        if 'segunda a sexta' in t:
            return 'WD_SCHOOL'
        if 'quarta-feira' in t or 'quartas-feiras' in t:
            return 'WED_SCHOOL'
        return 'WD_SCHOOL'
    if 'so a quarta-feira' in t:
        return 'WED_SCHOOL'
    if 'quarta-feira, fora' in t or 'quarta-feira fora' in t:
        return 'WED_OUT'
    if 'segunda, quarta e sexta' in t:
        return 'MWF_SCHOOL'
    if 'segunda a sexta' in t:
        if 'exceto feriados' in t or 'exepto feriados' in t:
            return 'WD_ALL_NOHOL'
        if 'periodo escolar' in t:
            return 'WD_SCHOOL'
        # unqualified / "dias úteis"
        return 'WD_ALL_NOHOL'
    if 'dias uteis' in t:
        return 'WD_ALL_NOHOL'
    return None

def parse_meta(txt):
    lines = [normalize_space(l) for l in txt.splitlines() if l.strip()]
    def find(pattern, default=""):
        for l in lines:
            m = re.search(pattern, l)
            if m:
                return m.group(1).strip()
        return default
    op = find(r'Operador:\s*(.+)$')
    ver = find(r'Versão:\s*(\d+)')
    dat = find(r'Data:\s*(\d{4}-\d{2}-\d{2})')
    ti = None
    for i, l in enumerate(lines):
        if 'LINHA MUNICIPAL' in l or 'LINHA INTERMUNICIPAL' in l:
            ti = i; break
    ml = None
    for i, l in enumerate(lines):
        if 'MUNICIPAL LINE' in l:
            ml = i; break
    if ti is not None and ml is not None and ml > ti:
        title = ' '.join(lines[ti+1:ml]).strip()
    else:
        title = ''
    return title, op, ver, dat

CONNECTORS = {'de', 'da', 'do', 'das', 'dos', 'e', 'a', 'à', 'em', 'no', 'na', 'por', 'com', 'para'}
KEEP_UPPER = {'CCT', 'EBS', 'Z.I.', 'S.', 'ST.', 'EN', 'EN13', 'EB23/S', 'EB23', 'EB2/3', 'R.', 'J.', 'C.C.T.', 'I', 'II', 'III', 'IV'}
def pretty_title(s):
    s = normalize_space(s)
    # split on spaces and dashes, keep dash spacing
    parts = re.split(r'(\s+|[–—-])', s)
    out = []
    idx = 0
    for p in parts:
        if not p or p.isspace() or p in ('–', '-', '—'):
            out.append(p); continue
        low = p.lower()
        up = p.upper()
        # tokens with dots/abbreviations or digits
        core = p.strip('()').upper()
        if up in KEEP_UPPER or core in KEEP_UPPER or any(ch.isdigit() for ch in p) or '.' in p or '/' in p:
            out.append(up if p.isupper() or '.' in p else p.title())
        elif p.startswith('(') and p.endswith(')') and p[1:-1].isupper() and len(p) <= 6:
            out.append(p)
        elif idx > 0 and low in CONNECTORS:
            out.append(low)
        else:
            out.append(low[:1].upper() + low[1:].lower() if len(low) > 1 else low.upper())
        idx += 1
    res = ''.join(out)
    res = re.sub(r'\s*([–—-])\s*', r' \1 ', res)
    res = normalize_space(res)
    return res

def main():
    parsed = json.load(open(PARSED, encoding="utf-8"))
    class_rows = {os.path.basename(r["file"]): r for r in json.load(open(CLASS, encoding="utf-8"))}
    coords_existing = json.load(open(COORDS, encoding="utf-8"))
    routes = []
    skipped = {}
    # stable order by municipality/page order then filename
    def muni_of(fn):
        return fn.split("__")[0].replace("linhas-municipais-", "")
    order_m = list(PREFIX.keys())
    for muni in order_m:
        files = sorted([fn for fn in parsed if muni_of(fn) == muni])
        idx = 0
        for fn in files:
            base = os.path.basename(fn)
            if fn in AVIC_ARCOS_PDFS:
                # Converted below with fixed IDs from AVIC complementary official timetable pages
                continue
            if fn in SKIP_PDFS:
                skipped[fn] = SKIP_PDFS[fn]
                continue
            idx += 1
            route_id = f"{PREFIX[muni]}_{idx:02d}"
            txt_path = os.path.join(ROOT, "raw", "text", base[:-4] + ".txt")
            txt = open(txt_path, encoding="utf-8", errors="replace").read()
            title, op, ver, dat = parse_meta(txt)
            notes = []
            if fn in EXTRA_NOTES:
                notes.append(EXTRA_NOTES[fn])
            if fn in CORRECTION_NOTES:
                notes.append(CORRECTION_NOTES[fn])
            if not op:
                op = "Operador não indicado no PDF"
            if not title:
                # fallback to anchor label
                title = class_rows[base]["label"]
            long_name = pretty_title(title)
            # footnotes / rule mapping
            defs = extract_footnotes(txt)
            if fn in FOOTNOTE_OVERRIDES:
                defs.update(FOOTNOTE_OVERRIDES[fn])
            ref_markers = {m.strip(')') for b in parsed[fn] for col in b["markers"] for m in col}
            marker_rule = {}
            for k, v in defs.items():
                r = v if v in SR.RULES else footnote_to_rule(v)
                if r is None:
                    if k in ref_markers:
                        raise RuntimeError(f"Unmapped footnote {fn} {k}: {v}")
                    continue
                marker_rule[k] = r
            # all referenced markers must be mapped
            for m in sorted(ref_markers):
                if m not in marker_rule:
                    raise RuntimeError(f"Marker {m} without footnote in {fn}; defs={defs}")
            if not ref_markers and 'a' not in marker_rule:
                if fn in FOOTNOTE_OVERRIDES:
                    pass
                else:
                    # no footnote and no marker (alvaraes has footnote a extracted; others?)
                    if fn.endswith('alvaraes_y_viana_do_castelo_via_z.i._s._romao.pdf'):
                        marker_rule['a'] = 'WD_SCHOOL'
            # footnote descriptions for route_desc
            if defs:
                notes.append("Legendas PDF: " + "; ".join(f"{k}) {v}" for k, v in sorted(defs.items())))
            fixes = TIME_FIXES.get(fn, {})
            directions = []
            skipped_blocks_notes = []
            for bi, block in enumerate(parsed[fn]):
                # determine markers per column; default to a) if absent
                col_markers = []
                for ci in range(block["columns"]):
                    ms = block["markers"][ci]
                    if not ms:
                        ms = ["a)"]
                    markers_letters = sorted({m.strip(')') for m in ms})
                    rule_keys = []
                    for m in markers_letters:
                        if m not in marker_rule:
                            raise RuntimeError(f"Marker {m} not defined in {fn} block {bi} col {ci}")
                        rule_keys.append(marker_rule[m])
                    col_markers.append(SR.service_key_from_markers(rule_keys))
                # Build trips (one per column)
                trips = []
                max_times = 0
                for ci in range(block["columns"]):
                    stops = []
                    times = []
                    for ri, row in enumerate(block["rows"]):
                        val = row["cells"][ci]
                        if (bi, ri, ci) in fixes:
                            val = fixes[(bi, ri, ci)]
                        if val in (None, "X"):
                            continue
                        label = normalize_space(row["stop"])
                        # per-route / muni label fixes
                        label = PDF_LABEL_FIXES.get(fn, {}).get(label, label)
                        label = LABEL_FIXES.get(muni, {}).get(label, label)
                        if label in MUNI_TO_EXISTING.get(muni, {}):
                            key = MUNI_TO_EXISTING[muni][label]
                            display = key.split('|')[-1] if key.startswith('MUNI_SHARED|') else key
                        else:
                            key = f"MUNI:{muni}:{label}"
                            display = label
                        stops.append(key)
                        times.append(val)
                    max_times = max(max_times, len(times))
                    trips.append({"stops": stops, "times": times, "service": col_markers[ci], "annotation": col_markers[ci]})
                # Skip blocks with <2 stops/times per trip (e.g. "Saídas Escola" alone)
                if max_times < 2:
                    if any("Saídas Escola" in r["stop"] for r in block["rows"]):
                        skipped_blocks_notes.append(
                            "O PDF indica apenas horas de saída da escola ('Saídas Escola') sem destino/paragens/horas de chegada; essas viagens de regresso não foram convertidas para não inventar horários.")
                    else:
                        skipped_blocks_notes.append(f"Bloco {bi} sem pelo menos 2 paragens com horas; ignorado.")
                    continue
                # Filter trips with <2 stops? If some column has 1 time in normal block, keep? report
                valid_trips = []
                for t in trips:
                    if len(t["stops"]) < 2:
                        raise RuntimeError(f"Trip with <2 stops in {fn} block {bi}: {t}")
                    # check non-decreasing
                    def tomin(s):
                        h, m = s.split(':'); return int(h)*60+int(m)
                    vals = [tomin(x) for x in t["times"]]
                    if any(vals[i] > vals[i+1] for i in range(len(vals)-1)):
                        raise RuntimeError(f"Decreasing times after fixes in {fn} b{bi}: {t['times']}")
                    valid_trips.append(t)
                # headsign from last stop of longest trip (in display labels)
                longest = max(valid_trips, key=lambda t: len(t["stops"]))
                last_key = longest["stops"][-1]
                # display headsign = stop label without MUNI prefix
                if last_key.startswith("MUNI:") or last_key.startswith("MUNI_SHARED|"):
                    headsign = last_key.split(":", 2)[-1] if last_key.startswith("MUNI:") else last_key.split("|", 1)[1]
                else:
                    headsign = last_key
                directions.append({
                    "id": f"{route_id}_{len(directions)+1}",
                    "headsign": headsign,
                    "stops": [t["stops"][0] for t in []],  # unused
                    "trips": [{
                        "times": t["times"],
                        "service": t["service"],
                        "annotation": t["annotation"],
                        "partial_stops": t["stops"],
                    } for t in valid_trips],
                    "partial_stops": {i: t["stops"] for i, t in enumerate(valid_trips)},
                })
                # set directions stops to union in order of longest trip for compatibility
                directions[-1]["stops"] = longest["stops"]
                # remove stops key in trips? builder uses partial_stops when present; ensure stops always stored as partial_stops
            if not directions:
                skipped[fn] = "Sem blocos convertíveis (apenas horas de saída ou dados insuficientes)."
                idx -= 1
                continue
            notes.extend(skipped_blocks_notes)
            routes.append({
                "id": route_id,
                "short_name": f"{SHORT[muni]} {idx:02d}",
                "long_name": long_name,
                "operator": op,
                "pdf": "pdf/" + base,
                "version": ver or "s/d",
                "date": dat or "s/d",
                "notes": " ".join(notes),
                "municipality": muni,
                "directions": directions,
            })
    # --- Arcos de Valdevez: 2 lines whose CIM PDF only prints route label + departure;
    # completed with AVIC official timetable pages (intermediate stops and arrival times).
    avic_path = os.path.join(ROOT, "raw", "avic", "schedules.json")
    if os.path.exists(avic_path):
        avic = json.load(open(avic_path, encoding="utf-8"))
        for item in avic["routes"]:
            base = os.path.basename(item["file"])
            txt_path = os.path.join(ROOT, "raw", "text", base[:-4] + ".txt")
            txt = open(txt_path, encoding="utf-8", errors="replace").read()
            title, op, ver, dat = parse_meta(txt)
            rid = AVIC_ARCOS_PDFS[base]
            num = rid.split("_")[1]
            short = f"Arcos {num}"
            if not op:
                op = "Salvador Alves Pereira & Filhos, Lda."
            directions = []
            for di, d in enumerate(item["directions"], start=1):
                stops = []
                for lab in d["stops"]:
                    label = normalize_space(lab)
                    if label in MUNI_TO_EXISTING.get("arcos-de-valdevez", {}):
                        key = MUNI_TO_EXISTING["arcos-de-valdevez"][label]
                        display = key
                    else:
                        key = f"MUNI:arcos-de-valdevez:{label}"
                        display = label
                    stops.append(key)
                directions.append({
                    "id": f"{rid}_{di}",
                    "headsign": d["headsign"],
                    "stops": stops,
                    "partial_stops": {0: stops},
                    "trips": [{"times": d["times"], "service": "WD_SCHOOL", "annotation": "a) Segunda a Sexta-feira, no período escolar (AVIC)", "partial_stops": stops}],
                })
            mid = "Giela" if "Giela" in item["file"] else "Prozelo"
            note = (f"PDF da CIM só indica partida/chegada da linha ('Arcos-{mid}-Sabadim 07:40' / 'Sabadim-{mid}-Arcos 17:15' no PDF; "
                    "paragens intermédias e horas de chegada completadas com a página oficial de horários da AVIC ("
                    + item["url"] + ", recolhida a " + avic["collected"] + "). "
                    "A AVIC dá a volta a partir das 17:10 (o PDF da CIM imprime 17:15); adotam-se as horas detalhadas da AVIC. "
                    "Legenda PDF: a) " + item["days"])
            routes.append({
                "id": rid,
                "short_name": short,
                "long_name": pretty_title(title),
                "operator": op,
                "pdf": item["file"],
                "version": ver or "s/d",
                "date": dat or "s/d",
                "notes": note,
                "municipality": "arcos-de-valdevez",
                "directions": directions,
            })

    # --- Melgaço: extra source from the municipal portal (not hosted on CIM site) ---
    if os.path.exists(os.path.join(ROOT, "raw", "melgaco", "Horarios-operadores-CCT.pdf")):
        mel_note = ("Fonte adicional: portal municipal de Melgaço (PDF 'Horários das carreiras municipais', criado a 2026-11-06). "
                    "O PDF só indica origem/destino e partida/chegada, sem paragens intermédias; convertidas apenas as paragens extremas. "
                    "Dias: dias úteis em período escolar + segundas e sextas em férias/pausas letivas (modelado como jul-ago aproximado).")
        def mdir(rid, idx, headsign, stops, times, svc, ann="", pstops=None):
            return {"id": f"{rid}_{idx}", "headsign": headsign, "stops": stops,
                    "partial_stops": {0: pstops} if pstops else {0: stops},
                    "trips": [{"times": times, "service": svc, "annotation": ann,
                               "partial_stops": pstops or stops}]}
        mel = [
            {"id": "MEL_01", "short_name": "Melgaço 01", "long_name": "São Gregório – Melgaço",
             "operator": "Transportes Santa Bárbara Lda", "pdf": "pdf/melgaco__Horarios-operadores-CCT.pdf",
             "version": "s/d", "date": "2026-11-06", "municipality": "melgaco",
             "notes": mel_note,
             "directions": [
                mdir("MEL_01", 1, "Melgaço", ["MUNI:melgaco:S. Gregório", "CCT Melgaço"], ["08:20", "08:47"], "WD_SCHOOL+MON_FRI_OUT"),
                mdir("MEL_01", 2, "S. Gregório", ["CCT Melgaço", "MUNI:melgaco:S. Gregório"], ["17:35", "18:02"], "WD_SCHOOL+MON_FRI_OUT"),
             ]},
            {"id": "MEL_02", "short_name": "Melgaço 02", "long_name": "Castro Laboreiro – Melgaço",
             "operator": "Mobilytaxi Unipessoal Lda", "pdf": "pdf/melgaco__Horarios-operadores-CCT.pdf",
             "version": "s/d", "date": "2026-11-06", "municipality": "melgaco",
             "notes": mel_note,
             "directions": [
                mdir("MEL_02", 1, "Melgaço", ["MUNI:melgaco:Castro Laboreiro", "CCT Melgaço"], ["08:05", "08:57"], "WD_SCHOOL+MON_FRI_OUT"),
                mdir("MEL_02", 2, "Castro Laboreiro", ["CCT Melgaço", "MUNI:melgaco:Castro Laboreiro"], ["17:35", "18:17"], "WD_SCHOOL+MON_FRI_OUT"),
             ]},
            {"id": "MEL_03", "short_name": "Melgaço 03", "long_name": "Penso – Melgaço",
             "operator": "Autocarros do Município (Melgaço)", "pdf": "pdf/melgaco__Horarios-operadores-CCT.pdf",
             "version": "s/d", "date": "2026-11-06", "municipality": "melgaco",
             "notes": mel_note + " Nota: no PDF, a chegada Melgaço->Penso é 18:15 em período escolar e 18:10 em férias (viagens separadas).",
             "directions": [
                {"id": "MEL_03_1", "headsign": "Melgaço", "stops": ["Penso", "CCT Melgaço"],
                 "partial_stops": {0: ["Penso", "CCT Melgaço"]},
                 "trips": [{"times": ["08:15", "08:50"], "service": "WD_SCHOOL+MON_FRI_OUT", "annotation": "", "partial_stops": ["Penso", "CCT Melgaço"]}]},
                {"id": "MEL_03_2", "headsign": "Penso", "stops": ["CCT Melgaço", "Penso"],
                 "partial_stops": {0: ["CCT Melgaço", "Penso"], 1: ["CCT Melgaço", "Penso"]},
                 "trips": [
                    {"times": ["17:30", "18:15"], "service": "WD_SCHOOL", "annotation": "período escolar", "partial_stops": ["CCT Melgaço", "Penso"]},
                    {"times": ["17:30", "18:10"], "service": "MON_FRI_OUT", "annotation": "férias escolares (segundas e sextas)", "partial_stops": ["CCT Melgaço", "Penso"]},
                 ]},
             ]},
        ]
        routes.extend(mel)
    json.dump({"routes": routes, "skipped": skipped}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("routes:", len(routes), "skipped:", len(skipped))
    for r in routes:
        ntrip = sum(len(d["trips"]) for d in r["directions"])
        print(f'{r["id"]:7s} {r["short_name"]:16s} {r["operator"][:35]:35s} dirs={len(r["directions"])} trips={ntrip:2d} {r["long_name"][:60]}')
    for k, v in skipped.items():
        print("SKIP", k, "->", v)

if __name__ == "__main__":
    main()
