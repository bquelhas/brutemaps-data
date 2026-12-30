# Barraqueiro Oeste — carreiras interurbanas (recolha pessoal não oficial, 30/12/2026)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 205 sequências únicas de paragens e atribuído em `trips.txt`: 205 shapes, 40226 pontos, 578 viagens; Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `duplicate_trips` (1), `fast_travel_between_consecutive_stops` (4), `fast_travel_between_far_stops` (4), `mixed_case_recommended_field` (3), `stops_too_close` (12), `trip_coverage_not_active_for_next7_days` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
**Aviso:** feed **pessoal e não oficial**, construído por transcrição cuidada dos PDFs
atuais publicados pela Barraqueiro Oeste, Lda. em
`https://barraqueiro-oeste.pt/horarios-em-pdf/` (consulta e recolha em 30/12/2026).
Não é produzido, validado nem endossado pela Barraqueiro Oeste, pela OesteCIM ou pelas
autoridades de transporte. **Nenhuma fonte declara licença aberta**: os dados e PDFs são
propriedade dos respetivos titulares. Use apenas em contexto pessoal; **confirme
autorização antes de redistribuir/publicar** (app, site, API ou dados abertos).

- **Recolha/verificação:** 30/12/2026
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (fim de modelação; os PDFs não indicam fim de vigência)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
- **Fontes e hashes:** `raw/SOURCES.md`; PDFs em `raw/pdf/`
- **Build:** `scripts/barraqueiro_pdf.py` + `scripts/build_barraqueiro.py` + `scripts/gtfs_common.py`
- **Coordenadas:** `raw/geocode_cache.json` (STePP 2024 op. 113 + OSM/Nominatim + curadoria)

## 1. Resultado

- **48 carreiras**, **578 viagens**, **269 paragens** (259 nomes únicos; 8 homónimos em
  localidades diferentes foram mantidos como paragens distintas, 10 entradas extra),
  **4 140 `stop_times`**.
- **13 serviços calendarizados** (dias úteis anuais/escolares/não escolares, sábados,
  domingos/feriados e verão; 1 026 exceções em `calendar_dates.txt`).
- Sem `shapes.txt`, sem tarifários e sem geometria inventada; `trip_headsign` é o último
  destino servido. `route_short_name` = número da carreira; `route_long_name` = título do PDF.

| Carreiras (PDFs usados) | Viagens |
|---|---:|
| 204 Ericeira–Torres Vedras / 240 Escravilheira–Torres Vedras | 9 + 10 |
| 221 Mafra–Torres Vedras | 26 |
| 241 Coutada–Freiria (Esc. Básica), 242 Freiria–Gentias, 243 Freiria–Portela de Belmonte, 244 Freiria–Sendieira | 4 + 4 + 4 + 4 |
| 701 Lisboa–Torres Vedras via A8 Venda do Pinheiro / 702 via N8 Loures | 9 + 50 |
| 703 Póvoa de Penafirme–Torres Vedras via Ponte Rol / 704 Praia de Santa Cruz–Torres Vedras via Palhagueiras | 77 + 32 |
| 705 via Ribamar, 706 via Capelas, 735 via Atalaia | 22 + 13 + 7 |
| 708 Torres Vedras–Rocha Forte, 709 Cadaval–T. Vedras (Pero Moniz), 710 Cadaval–T. Vedras (Tojeira), 711 Maxial–T. Vedras via Sevilheira | 9 + 5 + 8 + 7 |
| 713–717 / 733 / 734 (Freiria–Torres Vedras pelas varias ligações; 733 Bordinheira; 734 Asseiceira) | 11 + 6 + 1 + 7 + 8 + 5 + 2 |
| 718 Portela do Bispo–Torres Vedras via Casal Barbas | 8 |
| 720 Torres Vedras–Venda do Pinheiro (Runa, Póvoa da Galega) | 4 |
| 722 Ervideira–Torres Vedras (Melroeira, Tourinha) | 10 |
| 723 Lourinhã–Lourinhã via Atalaia | 6 |
| 724 Carrasqueira–Lourinhã via Ribeira dos Palheiros | 21 |
| 728 Merceana–Torres Vedras via Serra de São Julião e Zibreira | 39 |
| 731 Sevilheira–Torres Vedras via Matacães | 3 |
| 732 Casais Larana–Torres Vedras via Campelos | 26 |
| 746 Cadaval (Esc. Básica)–Rechaldeira via Avenal, 747 Casal Cabreiro–Cadaval (Esc. Básica) via Vale Francas | 11 + 7 |
| 750 Encarnação–Ext. Póvoa Penafirme | 12 |
| 751 Ameal–Ext. Póvoa Penafirme | 16 |
| 752 Ext. Póvoa Penafirme–Ext. Póvoa Penafirme via Valongo, 753 Ext. Póvoa Penafirme–Lourinhã | 10 + 3 |
| 754 Casas Novas–Ext. Póvoa Penafirme | 15 |
| 760 Azueira–Freiria (Esc. Básica) | 4 |
| 763 Casal de Moinho Frade–Freiria (Esc. Básica) | 7 |
| 765 Casais Larana–Maxial (Esc. Básica), 766 Maxial–Monte Redondo, 767 Ameal–Maxial (Esc. Básica) | 6 + 6 + 6 |
| 768 Ribamar (Esc. Básica)–Lourinhã, 769 Atalaia (Esc. Básica)–Ribamar (Esc. Básica) | 9 + 2 |
| 770 EB Padre Vítor Melícias–Gibraltar | 7 |

**Excluídos / não duplicados:**
- **TUT 794–799** (Torres Vedras): já estão no feed irmão `../oeste-urbanas/` (5 linhas
  regulares 794, 796, 797, 798, 799; 795 Praia 2026 expirada a 06/09/2026). PDFs arquivados
  em `raw/pdf/` mas fora do zip.
- **700**: o único PDF atual da 700 é o horário especial “Natal 2026 e Ano Novo 2027”
  (21/12/2026–03/01/2027), sem paragens nem horário regular; excluído por ser sazonal.
- **RDO / RodoLezíria** (`../rdo-oeste/`, `../rodoleziria/`) e **urbanos do Oeste**
  (`../oeste-urbanas/`): operadores/redes distintos, sem duplicação de carreiras.

## 2. Método e calendários

- `pdftotext -bbox` + agrupamento de linhas/colunas (as tabelas de várias carreiras por
  página, em landscape e com duas tabelas lado a lado, são separadas por região e por
  cabeçalhos de dias); os códigos de serviço são lidos da linha de códigos e da legenda
  de cada PDF (não foram inventados horários nem paragens; células `-`/`A8`/`*` não contam
  como paragem servida).
- **Códigos A/B/C/D** (legendas dos PDFs): prefixo **A** = anual, **B** = só período escolar,
  **C** = só período não escolar, **D** = período de verão. As restrições de dia da semana
  das legendas foram aplicadas: `BEE` = exceto 6.ª feira (Mon–Thu), `BBE` = 6.ª feira, `BCI` = 4.ª e 6.ª,
  `BDB` = 2.ª/3.ª/5.ª, `BBC` = 4.ª, `BEC` = excepto 4.ª; restantes B = dias úteis. As colunas sem código são serviço anual regular do cabeçalho
  de dias (dias úteis, sábados ou domingos/feriados).
- **Calendário escolar** (aproximado, o mesmo dos feeds irmãos): 2026/27 oficial
  04/01–19/03 e 05/04–30/06/2027 (interrupção de Carnaval 08–10/02/2027); 2027/28 aproximado
  a 13/09–17/12/2027. “Período não escolar” = dias úteis fora do calendário escolar.
- **Dias úteis** excluem os feriados nacionais de Portugal continental em 2027; **domingos e
  feriados** incluem domingos + feriados nacionais; sábados de serviços só “Sábados” excluem
  feriados, os de “Sábado, Domingos e Feriados” incluem-nos. Feriados municipais, greves e
  alterações sazonais/avisos à parte **não** são modelados.
- **Período de Verão (código D, 703/704)**: modelado como dias úteis de 01/07 a 12/09/2027
  (férias escolares de verão; aproximado — o PDF só diz “Período de Verão”).
- Horas que passam a meia-noite foram convertidas para `>24:00` (ex.: 703/704 termina 24:05).

## 3. Paragens e coordenadas

- As 269 paragens usam **STePP 2024 (operador 113 — Barraqueiro Transportes)** como fonte
  principal: cada sequência de paragens do PDF foi alinhada com as sequências do serviço
  homónimo da STePP; quando o nome do PDF não coincide literalmente, a paragem é escolhida
  dentro da mesma localidade/corredor. **76 paragens** estão marcadas `APROXIMADA` em
  `stop_desc` (correspondência não exata, fallback STePP de outro serviço do mesmo corredor,
  Nominatim/OSM ou interpolação entre paragens vizinhas).
- **Homónimos em localidades diferentes** foram mantidos separados (ex.: `Ribamar` 204 vs
  705; `Ventosa` 705 vs 746; `Murteira`, `Carreiras`, `Pero Moniz`, `Póvoa`, `Boavista`,
  `Paúl`): o cache é indexado por `carreira|paragem` e agrupa por nome+proximidade (<2 km).
- Coordenadas marcadas como interpoladas/aproximadas: `750 Casal da Cruz`, `751 Casal do
  Rego`, `751 Casal Areias/Casal das Areias` (junto a A-dos-Cunhados), `754 Casal Cruz`.
- Não há `shapes.txt`; os avisos `fast_travel_*` vêm sobretudo de paragens rurais próximas e
  coordenadas aproximadas.

## 4. Validação

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i barraqueiro-oeste-interurbano.zip \
  -o validation -c PT
```

- **0 erros**. Avisos: `missing_recommended_file` (`shapes.txt`), `stops_too_close` (12
  pares), `fast_travel_between_consecutive_stops` (4), `fast_travel_between_far_stops` (4),
  `mixed_case_recommended_field` (3), `duplicate_trips` (1), `trip_coverage_not_active_for_next7_days`
  (1 — serviços escolares/verão fora da semana corrente). Infos: `big_gap_in_service` (19),
  `trip_headsign_matches_intermediate_stop` (2). Relatório em
  `validation/report.json` / `validation/report.html`.

## 5. Limitações e pedido de licença

- **Sem licença aberta declarada** em `barraqueiro-oeste.pt`; uso pessoal apenas. Se a
  Barraqueiro Oeste/OesteCIM pedir, retirar o feed.
- Horários escolares/férias aproximados; feriados municipais e avisos sazonais não
  modelados; PDFs de 2022–2025 continuam publicados como atuais (ex.: 722/731/723/720),
  pelo que se assume que são a versão em vigor em 30/12/2026.
- **Pedido preparado (OesteCIM / Barraqueiro Oeste):** pedir o GTFS estático oficial (ou
  ficheiros-fonte: linhas, paragens com coordenadas, horários, calendários/validades) da
  rede interurbana, confirmação de licença de reutilização (idealmente CC BY 4.0 ou ODbL)
  ou autorização escrita para publicar um GTFS pessoal não oficial derivado dos PDFs, e a
  indicação da entidade responsável pela atualização. Contactos: Barraqueiro Oeste —
  `barraqueiro.oeste@rodest.pt` (261 910 380); OesteCIM — Autoridade de Transportes;
  Câmara de Torres Vedras — `mobilidade@promotorres.pt`.

## 6. Ficheiros

| Caminho | Conteúdo |
|---|---|
| `barraqueiro-oeste-interurbano.zip` | GTFS pessoal (48 rotas, 269 paragens, 578 viagens, 4 140 stop_times) |
| `scripts/barraqueiro_pdf.py`, `scripts/build_barraqueiro.py`, `scripts/gtfs_common.py` | extração dos PDFs e build reproduzível |
| `raw/pdf/` | 41 PDFs originais (34 usados + 700 sazonal + 794–799 TUT já em oeste-urbanas) |
| `raw/SOURCES.md` | origem, “em vigor” e SHA-256 de cada PDF |
| `raw/geocode_cache.json` | coordenadas por `carreira|paragem` (STePP/OSM/curadoria) |
| `raw/build_stats.json` | contagens do build |
| `validation/` | relatório MobilityData (`report.json`, `report.html`) |
