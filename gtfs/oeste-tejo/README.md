# Oeste/Tejo — GTFS pessoal não oficial (RDO, RodoLezíria e grupo Rodoviária do Tejo)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 670 sequências únicas de paragens e atribuído em `trips.txt`: 670 shapes, 308751 pontos, 1426 viagens; 9 paragens aproximadas a mais de 300 m do traçado não foram inseridas (daí `stop_too_far_from_shape`). Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `duplicate_trips` (13), `fast_travel_between_consecutive_stops` (831), `fast_travel_between_far_stops` (266), `mixed_case_recommended_field` (1504), `stop_too_far_from_shape` (13), `stops_too_close` (119), `trip_coverage_not_active_for_next7_days` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
**Aviso:** esta pasta contém uma **recolha pessoal, não oficial** de informação pública
ao passageiro (horários, paragens, percursos) de operadores rodoviários do Oeste / Tejo,
obtida do motor de horários Bitcliq dos sites dos operadores, de PDFs oficiais e de
referências públicas (STePP/CIMLT). Não é produzida, validada nem endossada pelos
operadores, CIMs ou autoridades de transporte. Os dados e PDFs originais continuam
propriedade dos respetivos titulares; **não foi encontrada licença aberta declarada**
em nenhuma das fontes. **Confirme autorização antes de redistribuir/publicar** (app,
site, API, PR ou dados abertos).

- **Data da recolha/verificação:** 30/12/2026
- **Fuso:** `Europe/Lisbon`
- **Janela modelada no feed:** `2026-12-30` a `2027-12-31` (o fim é uma decisão de
  modelação; os horários podem mudar)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros em todos os
  zips**; avisos documentados em `validation/*/report.json` e abaixo.

## 1. Resultado em resumo

| Feed (`out/`) | Operador / âmbito | Rotas | Paragens | Viagens | `stop_times` | Serviços | Erros |
|---|---|---:|---:|---:|---:|---:|---:|
| `rdo-oeste.zip` | Rodoviária do Oeste — RDO + Rápida Verde, Azul e Rosa | 111 | 584 | 996 | 8 538 | 22 | **0** |
| `rodoleziria.zip` | RodoLezíria — Lezíria do Tejo (RZ, Rápida Laranja, Vermelha e RCS) | 56 | 392 | 508 | 3 502 | 19 | **0** |
| `oeste-tejo.zip` | Combinado RDO + RodoLezíria | 167 | 898 | 1504 | 12 040 | 32 | **0** |

## 2. Fontes e método

### Motor Bitcliq (fonte dos horários atuais)
Os sites oficiais `rodoviariadooeste.pt` (RDO) e `rodotejo.pt`/`rodoleziria.pt`
(Rodoviária do Tejo / RodoLezíria) usam o mesmo motor de pesquisa Bitcliq:
`https://rtejo-search-engine.bitcliq.com/JsonHandler.ashx` (site `s=rt`; os sites
`s=rdo`, `s=rdl` e `s=m2` partilham a mesma base mas listam subconjuntos distintos de
origens). Endpoints públicos descobertos e usados:

- `t=o&s=rt|rdo|rdl|m2` — lista de origens/paragens (2 616 códigos únicos no conjunto
  dos sites; `rdo` 678, `rt` 1 344, `rdl` 915, `m2` 936).
- `t=d&s=rt&o=<código>` — destinos possíveis de cada origem (usado como pista e para
  nomes de paragens; **não é uma matriz completa**: alguns pares existentes não
  aparecem no `t=d`, pelo que a descoberta não dependeu só dele).
- `t=s&s=rt&o=<o>&d=<d>&dt=<data>` — viagens/circulações entre um par O/D. Com `dt=`
  vazio devolve **todas** as circulações do par, com `Frequency`, `Period`,
  `OperatorCode`, `OperatorLogo` e `CirculationCode` (prefixo = número de linha).
  Foram consultados 2 114 pares candidatos (3 passagens: 477 + 697 + 940, 0 erros),
  derivados de: todos os serviços STePP 2024 dos operadores RDO (34), RT (102) e
  RodoLezíria (1033), a lista CIMLT de 12/2025, os pares das Rápidas e as direções
  inversas/amostra aleatória.
- `t=i&s=rt&o=<o>&d=<d>&c=<circulation>` — string `HH:MM PARAGEM | ...` com as
  paragens intermédias e horas de uma circulação. É o único endpoint com essas horas;
  cada pedido demora ~2–14 s, não há endpoint em lote e a base só resolve `dt` até
  2026 (ver §3). Foram obtidas as paragens intermédias de todas as circulações
  representativas e, para as restantes, interpoladas (ver §3).
- `t=n`/`t=w` — notas e avisos atuais do operador (calendário escolar/férias,
  aviso de período não escolar). `PrintPdf.ashx` gera um PDF de horários por par O/D
  sem paragens intermédias.

**Operadores no motor (30/12/2026):** `RDO` (Rodoviária do Oeste), `RV` (Rápida Verde),
`RA` (Rápida Azul), `RR` (Rápida Rosa), `RZ` (RodoLezíria; logo `RodoLeziria.jpg`),
`RL` (Rápida Laranja), `RE` (Rápida Vermelha), `RCS` (Rápida Caldas da Rainha–Santarém),
`RDL` (Rodoviária do Lis), `M2` (Meio / RMTejo), `GB` (GIRA Batalha) e nenhum registo
com `OperatorCode` `RT` (ver §5). Foram incluídos nos feeds apenas os operadores
pedidos: RDO (`RDO`+`RV`+`RA`+`RR`) e RodoLezíria (`RZ`+`RL`+`RE`+`RCS`); `RDL` e
`M2` estão excluídos por já existirem feeds oficiais (`cimrl` e `rmtejo-ii`) e `GB`
é outro operador.

### Referências estáticas (sem horários)
- **STePP 2024 (IMT)** — `raw/stepp/servicos.csv` e `raw/stepp/paragens_relevant.csv`:
  usados apenas como pista de números/nomes de linha, sequências de paragens e
  **coordenadas** (X/Y em EPSG:3857 convertidas para WGS84). Não foi usado como feed
  atual nem para horários. Muitas linhas urbanas/locais antigas já não existem no
  motor atual.
- **CIMLT — Prorrogação das Autorizações Provisórias RodoLezíria (03/12/2025,
  `pdf/cimlt/…pdf`)**: 93 linhas autorizadas, usadas como lista de números/nomes e
  para confirmar o âmbito da RodoLezíria. 56 desses números têm viagens atuais no
  motor; 45 não são devolvidos pelo motor (linhas antigas/escolares/urbanas
  descontinuadas ou não carregadas).
- **PDFs oficiais das Rápidas** (`pdf/rdo/`, `pdf/tejo/`, já convertidos em
  `oeste-tejo-rapidas`): usados para confirmar as linhas/cores e comparar horários
  (Rápida Verde, Azul, Rosa, Laranja e Vermelha, esta última com `OperatorCode RE`).
- **OpenStreetMap/Nominatim**: geocodificação de paragens sem coordenadas STePP
  (cache em `raw/oeste-tejo/geocode_cache2.json`).

### Limpeza/modelação
- Horas de viagens que passam a meia-noite convertidas para horas GTFS >24:00;
  pequenas inversões de horário na fonte regularizadas para o minuto anterior (sem
  inventar horários).
- `route_short_name` = número de linha do motor; `route_long_name` = designação
  STePP/CIMLT (ou par origem–destino quando não há designação); `route_type=3`.
- `feed_info`/`attributions` com aviso de recolha pessoal não oficial; sem licença
  aberta declarada.

## 3. Calendários e paragens intermédias

- **Calendários:** construídos a partir de `Frequency` (ex.: `Dias úteis`,
  `Todos os Dias`, `Sábados, domingos e feriados`, `Domingos e feriados`,
  `Aos sábados (excepto se feriado)`, `Às 4as (excepto se feriado)`, etc.) e
  `Period` (`Todo o Ano`, `Período Esc`, `Férias Esc.` e períodos sazonais
  `DD/MMaDD/MM`), cruzados com os feriados nacionais portugueses de 2027 e o
  calendário escolar/férias das notas do motor (RDO: 04/01–19/03 e 05/04–30/06/2027;
  férias 16/12/2026–03/01/2027, 08–10/02, 20/03–04/04, 01/07–12/09/2027). Sondagens
  ao vivo (15/16/22/23 dez 2026) confirmaram que o motor aplica o calendário de
  **férias a partir de 16/12/2026** (nota RDO) mesmo a linhas RZ/RDL. O filtro de
  data do motor não reconhece períodos em 2027, por isso os calendários de 2027
  foram construídos pelas etiquetas `Frequency`/`Period` e notas. **Set–dez 2027**
  é aproximado (13/09–15/12 letivo; 16–31/12 férias) por o calendário 2027/28 não
  estar publicado na data da recolha. `Dias úteis` exclui feriados nacionais
  (confirmado em 01/01/2027); `Excepto sábados e domingos` foi modelado como
  Mon–Fri (inclui feriados) e `3as a Sábados…` / `Às 6as (ou 5as se véspera…)`
  seguem a letra da fonte. Feriados municipais não são modelados (a fonte também
  não os modela).
- **Paragens intermédias:** Foram obtidas por `t=i` as paragens intermédias de **1504 de 1504** circulações (100% exatas; nenhuma interpolada).
- **Coordenadas:** **898** paragens canónicas: **834** geocodificadas por STePP 2024 (X/Y EPSG:3857→WGS84) e/ou Nominatim/OSM, e **64** aproximadas pelo contexto/vizinhança da rota (nomes abreviados/rurais sem resultado); fontes: Nominatim/context=62, STePP/Nominatim=772, approx_context=40, approx_neighbor=24.

## 4. Validação e avisos (0 erros)

Validado com `java -jar gtfs-validator.jar -i <zip> -o <pasta> -c PT` (MobilityData
9.0.1, md5 `0e1421d82ac93a51ba040cc61d5f3b7d`). Relatórios em `validation/<feed>/`.
Resumo: `rdo-oeste.zip`: 0 erros, 1376 avisos, 67 infos. `rodoleziria.zip`: 0 erros, 1410 avisos, 33 infos. `oeste-tejo.zip`: 0 erros, 2735 avisos, 83 infos.

Avisos principais (não são erros):
- `missing_recommended_file: shapes.txt` — não foram gerados `shapes.txt` (o motor
  não publica geometria; não foi usado OSRM).
- `fast_travel_between_consecutive_stops` / `fast_travel_between_far_stops` —
  horários ao minuto entre paragens rurais próximas/distantes e coordenadas
  aproximadas; não foram inventados tempos.
- `mixed_case_recommended_field` — nomes de linha/paragem em maiúsculas da fonte.
- `stops_too_close`, `trip_headsign_matches_intermediate_stop`,
  `duplicate_trips`, `trip_coverage_not_active_for_next7_days`,
  `too_many_consecutive_stop_times_with_same_time`, `big_gap_in_service`.

## 5. Lacunas e limitações

1. **Rodoviária do Tejo (SA) — sem viagens `RT` no motor em 30/12/2026:** as 46
   linhas `RT` da STePP 2024 aparecem hoje sob `RDL` (16), `M2` (5), `RZ` (1) e `RDO` (2), ou não são devolvidas (25). `M2`/Meio está no feed oficial `rmtejo-ii` e
   `RDL`/Rodoviária do Lis no `cimrl` (ambos CC-BY-4.0); as linhas de Lezíria/Oeste
   estão neste feed (`rodoleziria`/`rdo-oeste`). Não foi criado um zip vazio
   `rodoviaria-do-tejo`; o feed combinado `oeste-tejo.zip` cobre a oferta atual do
   grupo no motor.
2. **Linhas urbanas do Oeste:** as linhas urbanas de Peniche, TOMA/TOMAl, Óbidos
   OBI, Alcobaça e Caldas (STePP RDO) não são devolvidas pelo motor principal;
   estão noutro feed (`oeste-urbanas`). Nas 49 linhas RDO da STePP 2024 ausentes do
   motor incluem-se essas urbanas e linhas rurais/antigas descontinuadas.
3. **CIMLT/RodoLezíria:** das 93 linhas autorizadas em 12/2025, 48 têm viagens no
   motor; 45 linhas (ex.: 6, 173, 404, 405, 1071–1077, 1392) não são devolvidas.
4. **Paragens intermédias:** todas as 1 504 circulações foram consultadas por
   `t=i` (horas exatas); não foi usada interpolação. O script
   `synthesize_intermediates.py` existe apenas como salvaguarda para reexecuções
   mais lentas/limitadas (marcaria as viagens interpoladas).
5. **Calendário 2027/28 aproximado**; feriados municipais, greves, alterações
   sazonais/festivas e tolerâncias não modelados. O motor não publica shapes,
   tarifas nem tempo real.
6. **Validade:** `2026-12-30..2027-12-31` é uma janela de modelação; verifique e
   regenere periodicamente.
7. **Licença:** nenhuma fonte declara licença aberta; uso pessoal apenas.

## 6. Como atualizar

Ver `scripts/` (cópia do worktree de trabalho). Ordem típica:
```bash
python3 scripts/fetch_destinations.py
python3 scripts/fetch_destinations_rdo.py
python3 scripts/fetch_destinations_rdl.py
python3 scripts/parse_rodoleziria_pdf.py
python3 scripts/plan_queries.py
python3 scripts/fetch_search_pairs.py raw/oeste-tejo/query_plan.json raw/bitcliq/search_pairs.json 8
python3 scripts/plan_pass2.py && python3 scripts/fetch_search_pairs.py raw/oeste-tejo/query_plan2.json raw/bitcliq/search_pairs2.json 8
python3 scripts/plan_pass3.py && python3 scripts/fetch_search_pairs.py raw/oeste-tejo/query_plan3.json raw/bitcliq/search_pairs3.json 8
python3 scripts/make_circ_tasks.py
python3 scripts/fetch_intermediates.py raw/oeste-tejo/circ_tasks.json raw/bitcliq/intermediates.json 3
python3 scripts/synthesize_intermediates.py
python3 scripts/resolve_stops.py
python3 scripts/geocode_unresolved.py && python3 scripts/resolve_stops.py
python3 scripts/fill_missing_coords.py
python3 scripts/build_feeds.py --out out
for f in rdo-oeste rodoleziria oeste-tejo; do
  java -jar /tmp/opencode/gtfs-validator.jar -i out/$f.zip -o validation/$f -c PT
done
```
