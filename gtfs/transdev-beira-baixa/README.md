# Transdev Interior — Beira Baixa (CIMBB) — GTFS pessoal **não oficial** (recolha de 30/12/2026)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 80 sequências únicas de paragens e atribuído em `trips.txt`: 80 shapes, 41399 pontos, 103 viagens; 0 fallbacks OSRM. 32 paragens aproximadas a mais de 300 m do traçado não foram inseridas (daí `stop_too_far_from_shape`). Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `fast_travel_between_consecutive_stops` (6), `fast_travel_between_far_stops` (2), `mixed_case_recommended_field` (117), `stop_too_far_from_shape` (39), `stops_too_close` (51), `trip_coverage_not_active_for_next7_days` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
**Aviso importante:** este feed é uma **recolha pessoal, não oficial e não afiliada** da
informação pública ao passageiro da Transdev Interior, SA / Beira Baixa. Não é produzido,
validado nem endossado pela Transdev, pela CIM Beira Baixa ou pelos municípios. A
informação horária pertence aos seus autores; foi recolhida para uso pessoal a partir dos
PDFs oficiais de `transdev.pt/horarios/beira-baixa`. **Confirme a autorização aplicável
antes de redistribuir oficialmente** (site, app, API ou dados abertos). Os PDFs originais
estão em `raw/transdev/pdfs/` e os seus direitos continuam dos respetivos titulares.

- **Data da recolha:** 30/12/2026
- **Fonte principal (horários):** <https://www.transdev.pt/horarios/beira-baixa>
  (20 PDFs; edições de julho/setembro/outubro de 2026, alguns de janeiro de 2025)
- **Fonte principal (paragens/coordenadas):** STePP 2024 (operador 37 — Rodoviária da
  Beira Interior; operador 1097 — Transdev Interior), API pública Mobicab
  (`https://mcb.elevensystems.pt/api/stops`), paragens OSM (`highway=bus_stop`),
  localidades OSM (`place=*`, Overpass) e Nominatim/OSM (cache em
  `raw/nominatim_cache.json`); ver secção de coordenadas.
- **Validade modelada no feed:** `2026-12-30` a `2027-12-31` — decisão de modelação; os
  PDFs não indicam data de fim
- **Fuso:** `Europe/Lisbon`
- **Feed pronto a publicar:** `transdev-beira-baixa.zip`

## Resultado

- **19 rotas regulares** (os 20 PDFs do site: 1007–1205; a linha sazonal **1052 Boom
  Festival** foi excluída por ser um serviço de evento sem calendário 2027 publicado).
- **240 paragens**, **103 viagens**, **1 513 stop_times**.
- **17 serviços** (`calendar.txt` + 697 exceções em `calendar_dates.txt`).
- Validação MobilityData 9.0.1 (`-c PT`): **0 erros**; avisos: `shapes.txt` em falta,
  nomes de paragem em maiúsculas (`mixed_case_recommended_field`, 117),
  `stops_too_close` (51 pares — paragens com e sem `(X)` no mesmo local),
  `fast_travel_*` (6+2 — células de horário oficiais com poucos minutos entre paragens
  distantes, ex. 1023 `Zebreira–Cegonhas`, e paragens intermedias aproximadas),
  cobertura escolar só a partir de 04/01/2027; informações de intervalos de serviço e
  headsign.

| Linha | Percurso | Viagens |
|---|---|---:|
| 1007 | Idanha-a-Nova – Termas de Monfortinho (por São Domingos) | 6 |
| 1008 | Idanha-a-Nova – Termas de Monfortinho (por Monsanto) | 5 |
| 1009 | Castelo Branco – Idanha-a-Nova (por Oledo) | 7 |
| 1010 | Castelo Branco – Oleiros | 2 |
| 1013 | Castelo Branco – Idanha-a-Nova (por Ladoeiro) | 2 |
| 1015 | Castelo Branco – Vale da Senhora da Póvoa | 12 |
| 1018 | Castelo Branco – Perais | 2 |
| 1021 | Castelo Branco – Fratel (por Vila Velha de Ródão) | 2 |
| 1023 | Idanha-a-Nova – Rosmaninhal | 9 |
| 1028 | Meimão – Penamacor | 6 |
| 1032 | Idanha-a-Nova – Segura | 8 |
| 1106 | Carregais – Proença-a-Nova | 4 |
| 1109 | Castelo Branco – Sertã | 9 |
| 1122 | Fórneas – Proença-a-Nova | 7 |
| 1135 | Padrão de São Pedro – Proença-a-Nova | 7 |
| 1139 | Vale da Mua – Proença-a-Nova | 3 |
| 1159 | Proença-a-Nova – Cunqueiros | 4 |
| 1176 | Sobreira Formosa – Fratel (por Vale da Mua e IC8) | 3 |
| 1205 | Salvador – Penamacor | 5 |

## Fontes e proveniência

- `raw/transdev/lines.json` — lista oficial das 20 carreiras (código, percurso, URL).
- `raw/transdev/pdfs/` — os 20 PDFs originais.
- `raw/transdev/parsed_schedules.json` — tabelas extraídas por `scripts/parse_pdfs.py`.
- Coordenadas: `raw/stepp_op37.json` e `raw/stepp_transdev_interior.json` (extraídos do
  STePP 2024, FileGDB `PT_29042024_stepp.zip`, EPSG:3857 → WGS84), `raw/mobicab_stops.json`,
  `raw/osm_bus_stops_bb.json`, `raw/osm_places_bb.json`, `raw/nominatim_cache.json`.

### Nota sobre GTFS oficial

Em 30/12/2026 não foi encontrado GTFS público da Transdev Interior / CIM Beira Baixa no
site da Transdev, no NAP do IMT (241 fichas), no Transitous (`feeds/pt.json`) ou na
Mobility Database/Transitland. O NAP tem os dados antigos da STePP 2024 (operadores
Transdev Interior 1097/134/204/162 e Rodoviária da Beira Interior 37), usados apenas
como fonte de coordenadas de paragens; os horários vêm dos PDFs atuais.

## Extração e método

1. **PDFs** (`scripts/parse_pdfs.py`, `pdftotext -bbox-layout`):
   - PDFs vectoriais (Illustrator) com tabelas lado a lado (`IDA`/`VOLTA` numa página
     landscape) ou em duas páginas (`1015`), com uma linha de códigos de serviço no
     cabeçalho e códigos alinhados sob cada coluna.
   - As colunas são agrupadas pelos centros X das horas; o nome da paragem são as
     palavras à esquerda da primeira coluna; os códigos de rodapé são agrupados por
     coluna (incluindo fragmentos como `5`+`2U`+`E` → `52UE`). Linhas de legenda e a
     nota legal na margem direita foram filtradas.
   - Validação interna: 20/20 PDFs, 40 secções, 103 viagens; nenhuma célula estranha;
     **1 correção documentada**: no PDF 1109, a paragem `CARVALHAL` na coluna 5 da volta
     imprime `19:43` (entre `18:40` e `18:45`), corrigido para `18:43`.
2. **Calendários:**
   - Códigos: `E` escolar (seg–sex); `FE` férias escolares (dias úteis fora dos períodos
     letivos); `4E`/`5E`/`46E`/`2345E`/`2346E`/`2356E`/`246E`/`5FE` = dias letivos
     (ou férias escolares, nos `FE`) com os dias da semana indicados pelos dígitos
     (`2`=segunda … `6`=sexta); `35` (terças/quintas), `5` (quintas), `2356`
     (seg/ter/qui/sex) = anual nesses dias úteis, sem restrição escolar;
     `52UE` = escolar, segundas-feiras e última quinta-feira de cada mês.
   - `MFE` (linha 1106) = férias escolares no dia de mercado de Proença-a-Nova;
     assume-se a **2.ª quinta-feira de cada mês** (fonte: `cm-proencanova.pt/609/mercados-e-feiras`,
     "Mercado Mensal de Proença-a-Nova — 2.ª quinta-feira do mês"). `52UE` segue a mesma
     fonte/critério da última quinta-feira.
   - Colunas sem código: `Dias úteis` → serviço anual seg–sex (excluindo feriados);
     exceção: na linha 1176 a 2.ª coluna está sob `Domingos` → só domingos.
   - **Feriados nacionais** excluídos; feriados municipais não modelados; a linha 1176
     não tem serviço em feriados (só domingos, como no PDF).
   - Calendário escolar oficial (Despacho n.º 8368/2024, alterado pelo Despacho
     n.º 10430/2026): 2.º período 04/01–19/03/2027; 3.º período modelado até 11/06/2027
     (último dia de 5.º–8.º/10.º; 1.º ciclo até 30/06 não modelado); 1.º período de
     2027/28 de 13/09 a 17/12/2027.
3. **Paragens e coordenadas** (`scripts/build_gtfs.py`, `scripts/geocode_stops.py`):
   - 231 nomes únicos nos PDFs; 240 paragens no feed porque alguns nomes existem em dois
     locais diferentes (`(X)`/`Praça`/variantes) ou têm paragens distintas.
   - Correspondência directa em STePP 2024 / API Mobicab / OSM para ~95 nomes; aliases
     (`ALTO DE TORNEIROS`→`ALTO DOS TORNEIROS`, `CATRAIA DO PINHAL BASTO`→`CATRAIA
     PINHAL BASTO`, `GAVIÃO DE RODÃO`→`GAVIÃO DO RÓDÃO`, `LAMEIRA DA ORDEM`→`LAMEIRA
     DE ORDEM`, `MAIXIAIS`→`MAXIAIS`, `VALES`/`ATALAIA`→`ATALAIAS`, etc.) e
     localidades OSM/Nominatim (Overpass em `osm_places_bb.json`) para as restantes.
   - **49 paragens** têm coordenadas aproximadas/estimadas (marcadas em `stop_desc`):
     interpolação linear/temporal entre paragens vizinhas na rota (por exemplo
     `RECHOUSO`, `SALGUEIRINHO`, `SÃO DOMINGOS`, `CABEÇO VERMELHO`, `ALTO DO
     PESSEGUEIRO` na 1007/1032, `CELULOSE DO TEJO`/`SALGUEIRAL (X)` na 1021,
     `PEDRAS BRANCAS` na 1159) ou interpolação para preencher lugares sem candidato
     (ex.: `PONTE DA FRÓIA`, `PORTELA DOS BEZERRINS`, `ISNA DE SÃO CARLOS`,
     `VALE D’ÁGUA`). O `stop_desc` indica a fonte ou que é aproximada.
   - `PENAMACOR (LARGO DO JARDIM)`/`PENAMACOR (PRAÇA DO CONDE)` usam o centro de
     Penamacor; `VALE DA SENHORA DA PÓVOA` usa o centro da vila (40.2746, -7.2024);
     `PICOTEIRA` usa OSM `Picoteira Fundeira`; `PADRÃO DE SÃO PEDRO` usa OSM `Padrão`.
   - Paragens `(X)` são mantidas como paragens próprias (coordenada igual à paragem
     homónima quando não há ponto distinto no OSM), daí os avisos `stops_too_close`.

## Limitações e pressupostos

- Validade assumida (30/12/2026–31/12/2027); os PDFs não publicam fim de vigência.
- Linha sazonal **1052 (Boom Festival)** fora do feed: só opera durante o festival (sem
  datas 2027 publicadas).
- Horários escolares: `Domingos`/feriados e alterações municipais não modelados; o 1.º
  ciclo até 30/06 não é distinguido.
- A linha 1023 imprime `Zebreira 17:12 → Cegonhas 17:17` (5 min para ~16 km) e várias
  linhas têm paragens no mesmo minuto a 2–5 km; mantêve-se o horário oficial (avisos
  `fast_travel`), sem inventar minutos.
- Sem `shapes.txt`, sem tarifários e sem tempo real.

## Validação

```bash
java -jar /root/gtfs-validator.jar -i transdev-beira-baixa.zip -o validation -c PT
```

Relatório em `validation/report.json` (cópia em `validation_report.json`); MobilityData
`gtfs-validator` **9.0.1**, `-c PT`, **0 erros**; 6+2 avisos `fast_travel_*`, 117
`mixed_case_recommended_field` (topónimos em maiúsculas do PDF), 51 `stops_too_close`,
`missing_recommended_file` (`shapes.txt`) e `trip_coverage_not_active_for_next7_days`.

## Como actualizar

```bash
cd gtfs/transdev-beira-baixa
python3 scripts/parse_pdfs.py raw/transdev/pdfs raw/transdev/parsed_schedules.json
python3 scripts/geocode_stops.py   # só se necessário; cache em raw/nominatim_cache.json
python3 scripts/build_gtfs.py
java -jar /root/gtfs-validator.jar -i transdev-beira-baixa.zip -o validation -c PT
```

## Licença

Recolha pessoal não oficial de informação pública ao passageiro (PDFs de
`transdev.pt/horarios/beira-baixa`, coordenadas STePP/IMT 2024, Mobicab e OSM/Nominatim).
**Sem licença aberta declarada**; não afiliada à Transdev Interior, CIM Beira Baixa ou
municípios. Se o operador/CIM disponibilizar GTFS oficial ou pedir a remoção, este feed
deve ser substituído/retirado.
