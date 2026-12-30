# Redes urbanas do Oeste (CIM Oeste) — recolha pessoal não oficial (29–30/12/2026)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 61 sequências únicas de paragens e atribuído em `trips.txt`: 61 shapes, 15553 pontos, 388 viagens; 0 fallbacks OSRM. 2 paragens aproximadas a mais de 300 m do traçado não foram inseridas (daí `stop_too_far_from_shape`). Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `stop_too_far_from_shape` (2), `stops_too_close` (10)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.

**Aviso:** feed **pessoal, não oficial**, construído por transcrição dos PDFs atuais
publicados pela Rodoviária do Oeste (RDO), pelos Municípios de Alcobaça, Bombarral,
Lourinhã, Óbidos, Peniche, Caldas da Rainha (TOMA), Nazaré (ONDA), Torres Vedras
(TUT/Barraqueiro Oeste), Alenquer/Carregado (TUC/Boa Viagem), Sobral de Monte Agraço
(Boa Viagem) e Arruda dos Vinhos (TUA-C.A.S.A.). Não é produzido nem endossado pelos
operadores, municípios ou OesteCIM. Os PDFs e horários são propriedade dos respetivos
titulares e **não foi encontrada licença aberta declarada** em nenhuma das fontes:
confirme autorização antes de redistribuir/publicar (oficialmente, app, site, API ou
dados abertos).

- **Recolha/verificação:** 29–30/12/2026
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-29` a `2027-12-31` (fim de modelação; OBI termina a `2027-06-30`)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
- **Fontes e hashes:** `raw/SOURCES.md`; PDFs em `raw/pdf/`
- **Build:** `scripts/build_oeste_urbanas.py` + `scripts/oeste_data.py` +
  `scripts/oeste_urbanos_restantes.py` + `scripts/gtfs_common.py` (lê `raw/pdf/`,
  `raw/stepp_stops_rdo_ra.json` e `raw/geocode_cache.json`; gera `out/oeste-urbanas.zip`)

## 1. Resultado

| Rede / município | Operador / marca | Rotas | Paragens | Viagens | `stop_times` | Fonte (PDF) |
|---|---|---:|---:|---:|---:|---|
| Alcobaça | CHITA — Transportes Urbanos de Alcobaça (Linha Pedro 2 padrões + Linha Inês) | 3 | 57 | 23 | 612 | `rdo_alcobaca_2026.pdf` (em vigor 15/09/2025; tarifário 2026) |
| Bombarral | e...peras Mobilidade+Bombarral (Pó, Salgueiro, Urbano, Vale Covo) | 4 | 38 | 24 | 372 | `bombarral.pdf` (em vigor 24/06/2025) |
| Lourinhã | Dinobus — Mobilidade+Lourinhã | 1 | 23 | 12 | 281 | `torres_vedras_dinobus.pdf` (em vigor 22/09/2025) |
| Óbidos | OBI — Transporte do Concelho de Óbidos | 7 | 66 | 16 | 211 | `obidos_inverno_2026_2027.pdf` (7/09/2026–30/06/2027) |
| Peniche | Circuito Urbano de Peniche | 1 | 22 | 7 | 175 | `rdo_peniche_2026.pdf` (PDF atual 05/01/2026; horário base 30/11/2020) |
| Caldas da Rainha | TOMA (Laranja, Verde, Azul 2 sentidos, Reforço escolar) | 5 | 67 | 70 | 1 776 | PDFs `toma_Horario_*.pdf` na página `mcr.pt/viver/toma` |
| **Nazaré** | **ONDA — Transportes Urbanos da Nazaré** (Linhas 1–4) | **4** | **18** | **42** | **569** | `nazare_onda_v2.pdf` (criação 26/01/2026; em vigor 01/02/2026) |
| **Torres Vedras** | **TUT — Transportes Urbanos de Torres Vedras** (Barraqueiro Oeste; 794 Roxa, 796 Verde, 797 Vermelha, 798 Amarela, 799 Azul) | **5** | **29** | **119** | **959** | PDFs `tut_794/796/797/798/799_*.pdf` (2026) |
| **Alenquer (Carregado)** | **TUC — Transporte Urbano do Carregado** (Boa Viagem, linha 9) | **1** | **7** | **60** | **456** | `bv_9_tuc.pdf` (em vigor 22/09/2025) |
| **Sobral de Monte Agraço** | **Boa Viagem 65** — circular via Braçal | **1** | **15** | **9** | **157** | `bv_65_sobral.pdf` (em vigor 15/09/2026) |
| **Arruda dos Vinhos** | **TUA-C.A.S.A.** — Transportes Urbanos de Arruda (circuitos 1–3) | **3** | **34** | **6** | **90** | `arruda_tua_casa_2026_10_26.pdf` (a partir de 26/10/2026) |
| **Total** | | **35** | **376** | **388** | **5 658** | |

**Contagens por rota nova:**
- **ONDA Nazaré:** L1 Sítio 3 viagens (38 `stop_times`); L2 Pederneira 10 (152);
  L3 Porto de Abrigo–Sítio–Fanhais 7 (80); L4 Circular Urbana 22 (299:
  14 anuais + 6 duplicadas para horário de verão/inverno + 2 sazonais 15/07–15/09).
- **TUT:** 794 Catefica 21 viagens (15 úteis + 6 sábados/domingos/feriados;
  213 `stop_times`); 796 Paúl 20 (14+6; 160); 797 Sarge 20 (14+6; 160);
  798 Serra da Vila 20 (14+6; 160); 799 Hilarião 38 (30+8; 266).
- **TUC 9:** 60 viagens (28 úteis + 16 sábados + 16 domingos/feriados; 456).
- **Boa Viagem 65:** 9 viagens (7 anuais úteis + 2 escolares úteis; 157).
- **TUA-C.A.S.A.:** circuito 1 (2.ªs e 4.ªs feiras) 2 viagens (30);
  circuito 2 (3.ªs e 6.ªs feiras) 2 (24); circuito 3 (5.ªs feiras) 2 (36).

`scripts/build_oeste_urbanas.py` gera o zip determinístico em `out/oeste-urbanas.zip`.

## 2. Calendários (conforme fonte)

- **`UTIL` / `TUT_UTIL` / `TUC_UTIL` / `SOB_AU` / `NAZ_UTIL`:** segunda a sexta,
  excluindo feriados nacionais de Portugal continental (1/1, 26/3, 28/3, 25/4, 1/5,
  27/5, 10/6, 15/8, 5/10, 1/11, 1/12, 8/12 e 25/12/2027).
- **`SAT` / `UTIL_SAT` / `TUC_SAT`:** sábados. **`FDS_FER` / `TUT_FDS_FER` /
  `TUC_SUN_FER`:** sábados, domingos e feriados nacionais (consoante a fonte:
  TUT “Sábados, Domingos e Feriados”; TUC “Sábados” e “Domingos e Feriados”).
  Não se aplicam feriados municipais nem alterações de época festiva publicadas em
  avisos separados.
- **CHITA (Alcobaça):** Linha Pedro (ambas as tabelas): colunas 1–2 também ao sábado
  (“Sábado das 08h45 às 13h04”), 3.ª coluna só dias úteis. Linha Inês: 17 viagens
  `UTIL`; colunas 2–7 (08:05, 08:40, 09:15, 09:50, 10:25, 12:10) também ao sábado
  (“sábado das 08h05 às 12h44”); domingos e feriados não se efetua.
- **e...peras:** Pó `UTIL` (o cartaz indica “Segunda a Sexta”), Salgueiro
  `TUE_FRI` (“Terça a Sexta”); Urbano e Vale Covo: dias úteis (`UTIL`).
- **Dinobus:** dias úteis; 12 viagens; a paragem `Marteleira - Piscinas` só é
  servida nas viagens 2–6 (as restantes são diretas, com +30 min no regresso).
- **OBI (Óbidos):** horário de inverno de 7/09/2026 a 30/06/2027, apenas dias
  úteis: segundas (3 padrões), terças/quintas, quartas (2 padrões) e sextas.
  O período de verão não está publicado/convertido.
- **Peniche:** 7 viagens `UTIL`, segunda a sexta excepto feriados.
- **TOMA:** Laranja (19 viagens) e Verde (20) com as viagens 2–10 também ao sábado;
  Azul 2 sentidos com bloco de sábado separado (6 viagens por sentido em
  `UTIL_SAT`); Reforço escolar da Linha Verde só em `SCHOOL` (dias úteis do
  calendário escolar aproximado).
- **ONDA Nazaré:** Linhas 1, 2 e 3 em `NAZ_UTIL` (2.ª a 6.ª feira exceto
  feriados, como indica cada tabela). Linha 4 (`Sábados, Domingos e Feriados`):
  - viagens anuais em `NAZ_FDS_FER` (sábados, domingos e feriados nacionais);
  - as duas colunas verdes (partida 13:25 e 19:30) “Efetua-se 15/07 a 15/09”:
    `NAZ_VERAO_EXTRA` = sábados/domingos/feriados entre 15/07 e 15/09/2027;
  - a legenda azul diz “No horário de verão, a partir da carreira das 14:55, a
    saída do Interface não passa pela Praça Dr Manuel Arriaga”: desde a viagem das
    14:55 (inclusive) até 21:55, as viagens foram duplicadas em `NAZ_FDS_FER_INV`
    (com Praça) e `NAZ_FDS_FER_VER` (sem Praça), aplicando o horário de verão legal
    de `Europe/Lisbon` (último domingo de março a último domingo de outubro; 2027:
    28/03–31/10). A viagem das 14:10 mantém a Praça todo o ano.
- **TUT (Torres Vedras):** cada coluna é uma viagem circular completa
  (Terminal→…→Terminal); `Dias úteis` e `Sábados, Domingos e Feriados` conforme as
  duas tabelas de cada PDF. A **linha 795 TUT Praia 2026** (Praia Azul–Vimeiro) só
  vigorou de 01/07 a 06/09/2026 (expirada) e **não** foi incluída. A página do
  município fala em linha “branca” mas o PDF atual da 794 designa-a “Roxa”.
- **TUC (Carregado):** `TUC_UTIL` (A-U), `TUC_SAT` (A-S) e `TUC_SUN_FER`
  (A-DF). Horas após a meia-noite convertidas para `24:xx`/`25:xx`. A última
  coluna do PDF imprime apenas `01:05 Carregado (Estação) → 01:11 Urb. Barrada`;
  foi mantida tal como publicada (2 paragens).
- **Boa Viagem 65 (Sobral):** `SOB_AU` (A-U, anual dias úteis) e `SOB_EU`
  (E-U, escolar dias úteis, calendário escolar aproximado). Códigos E-U nas
  colunas 4 e 8 do PDF.
- **TUA-C.A.S.A. (Arruda):** circuito 1 `ARR_MON_WED` (2.ªs e 4.ªs feiras =
  segundas e quartas), circuito 2 `ARR_TUE_FRI` (3.ªs e 6.ªs feiras = terças e
  sextas), circuito 3 `ARR_THU` (5.ªs feiras = quintas); duas viagens por dia
  (09:30 e 15:30, esta +6 h). Serviço gratuito; sábados suspensos conforme o PDF.
- **Calendário escolar (referência):** `G.school_days()` aproxima os períodos
  letivos de 2026/27 (4/01–19/03 e 5/04–30/06/2027, Carnaval 8–10/02) e
  set–dez/2027 (13/09–17/12/2027, porque o calendário 2027/28 não estava
  publicado). Usado no Reforço TOMA, na linha 65 e nas viagens escolares.
- **Feriados municipais e alterações sazonais não modelados** (confirmar nos
  avisos dos municípios/operadores).

## 3. Coordenadas e paragens

- Paragens com correspondência em **STePP 2024 (operador RDO, 34)**: coordenadas
  oficiais; restantes paragens geocodificadas por OSM/Nominatim ou coordenadas
  curadas a partir de STePP/OSM, **aproximadas** quando a rua/paragem não tem
  correspondência exata (indicado em `stop_desc`).
- **ONDA Nazaré:** 18 paragens; coordenadas STePP/OSM para Terminal, Mercado,
  Praça Dr Manuel Arriaga, Bombeiros, Externato, Sítio/Santuário, Pederneira
  (Cercina), Cooperativa, Nova Nazaré, Camping, Fanhais e Porto de Pesca;
  **aproximadas**: `Zona Comercial`, `Camarção` e `Fanhais | Saída` (a ~40 m do
  Centro). O PDF funde numa linha nomes alternativos (`Sítio | Praça Vasco da Gama
  | Santuário`, `Pederneira | Miradouro | Cercina`, `Fanhais | Centro | Saída` em
  Linha 3): foi criada uma paragem por linha temporal, sem inventar tempos.
- **TUT Torres Vedras:** 29 paragens (nomes dos cabeçalhos de “Localidades” dos
  PDFs; a lista completa de bullets à esquerda não tem horas e não foi usada para
  inventar tempos intermédios). Coordenadas OSM/Nominatim; **aproximadas**:
  `João Pereira`, `SCUT` e `Arneiros` (escolhida a paragem de Arneiros/Louriceira
  por estar no percurso leste da 794). `Terminal` e `Terminal TVD` foram unificados;
  `Arena` (799) foi unificado com `Arena Shopping` (797); corrigida a grafia
  `Fisíca`→`Física`.
- **TUC Carregado:** 7 paragens, todas OSM/Nominatim (inclui a Estação de
  Carregado, Vala do Carregado, e a paragem TUC já existente `Urb. Barrada (Centro
  de Saúde)`).
- **Boa Viagem 65 (Sobral):** 15 paragens; OSM/Nominatim; **aproximadas**:
  `Fetais (Lg. do Café)` e `Quinta Velha da Corujeira` (entre paragens conhecidas
  do mesmo percurso).
- **TUA-C.A.S.A. (Arruda):** 34 paragens (localidades do PDF municipal);
  OSM/Nominatim; **aproximada**: `Casais da Granja`. As paragens repetidas no
  mesmo circuito (`Arruda – Terminal`, `Casal do Telheiro`, `S. Tiago dos Velhos`,
  `N.ª Sr.ª da Ajuda`, `Mata`, `Pederneira`…) reutilizam o mesmo `stop_id`.
- Em **Peniche**, o PDF combina alguns nomes numa só coluna temporal: foi criada
  uma paragem por coluna (25 colunas → 22 `stop_id` únicos). Não foram inventados
  tempos.
- **CHITA Linha Pedro — Bárrio:** o PDF imprime `Pinhal Fanheiro / Rotunda`
  09:49/12:24/16:19 **depois** de `Junta de Freguesia do Bárrio` 09:55/12:30/16:25
  (hora decrescente). As três células contraditórias foram **omitidas**; nenhuma
  hora foi inventada.
- **TOMA Linha Azul Nascente→Poente:** coluna `Rugby` sem qualquer hora; cabeçalhos
  `Colégio` e `Rugby` agregados em `Colégio / Rugby`.
- O validador assinala 10 pares `stops_too_close` por paragens distintas com
  coordenadas coincidentes/aproximadas (ex.: Paços do Concelho e Paços do Concelho/
  Balcão do Município; pares de Bombarral; paragens repetidas de TUT/Arruda).

## 4. Validação

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i out/oeste-urbanas.zip -o validation -c PT
```

- **0 erros** (MobilityData 9.0.1). Avisos/notas: `missing_recommended_file`
  (`shapes.txt` não existe), `stops_too_close` (10 pares, coordenadas
  coincidentes/aproximadas), `big_gap_in_service` (info: pausa letiva de Páscoa /
  serviços escolares), `trip_headsign_matches_intermediate_stop` (info: padrões
  circulares em que o destino coincide com paragem intermédia).
- Relatórios completos em `validation/report.json` / `validation/report.html`.

## 5. Limitações e lacunas

- **Shapes OSRM aproximados** nem tarifários (apenas horários/paragens/percursos).
- **Dados extraídos de PDFs raster/desenhados** (CHITA, Bombarral, Dinobus, TOMA,
  Peniche, **ONDA Nazaré**): transcrição manual/verificação visual (Nazaré
  inspecionada a 440 dpi) + extração `pdftotext -bbox`/OCR; pequenas diferenças de
  grafia de nomes de paragem face a STePP estão indicadas.
- **CHITA/Bombarral/Dinobus/TUT:** o PDF não publica fim de vigência; assume-se a
  janela de modelação até 31/12/2027 (os horários podem mudar sem aviso).
- **TOMA:** os PDFs oficiais atuais no site do município (`mcr.pt/viver/toma`) têm
  datas de criação antigas (2018–2021) e são a única fonte pública atual; o
  calendário escolar é aproximado.
- **OBI:** só o horário de inverno 2026/2027 (7/9/2026–30/6/2027) está no feed; o
  serviço de verão não está publicado no PDF arquivado.
- **Peniche:** o rodapé do PDF indica “Data de entrada em vigor 30.11.2020”, mas o
  ficheiro atual (05/01/2026, tarifário 01/01/2026) é o PDF publicado pela RDO;
  confirmar se o horário se mantém.
- **ONDA Nazaré:** tabelas do PDF raster; horas transcritas coluna a coluna sem
  interpolação. A interpretação de “horário de verão” como horário legal de
  `Europe/Lisbon` é uma decisão de modelação (a fonte não data essa nota; a legenda
  verde 15/07–15/09 é distinta). O `Interface | Terminal` é a mesma paragem no
  início/fim dos circuitos; as viagens 08:40 e 12:05 da Linha 3 são curtas
  (Interface–Mercado–Porto de Pesca–Interface) tal como a tabela publica.
- **TUT Torres Vedras:** só as paragens com hora publicada nas tabelas
  (“Localidades”) estão no feed; as paragens intermédias dos bullets não têm horas
  e não foram interpoladas. A linha sazonal 795 (2026) expirou e a 795 de 2027
  ainda não está publicada. O PDF da 794 tem `18:17`/`20:17` em Esc. Madeira Torres
  (inversão aparente face a 18:11/20:11, mas coerente com Terminal 18:20/20:20);
  foi mantido como publicado.
- **TUC Carregado:** a fonte tem uma última viagem parcial 01:05→01:11 (2 paragens);
  mantida. A linha é anual mas o PDF é de 22/09/2025 (verificar atualização).
- **Boa Viagem 65:** o calendário escolar é aproximado; a fonte é de 15/09/2026.
- **TUA-C.A.S.A. (Arruda):** serviço municipal gratuito, apenas 2 viagens por dia
  em cada circuito, dias fixos; feriados nacionais excluídos (a fonte não refere
  feriados); `Casais da Granja` com coordenada aproximada.
- **Outras redes regulares não convertidas / sem dados públicos:**
  - **RDO interurbano/Rocaldas e Barraqueiro Oeste/Boa Viagem interurbano:** a
    rede RDO/Rocaldas está no feed `rdo-oeste` (e TOMA aqui); os PDFs atuais da
    Boa Viagem (35 linhas) e Barraqueiro Oeste (41 PDFs / ~50 linhas) foram
    verificados a 30/12/2026, mas a conversão completa do interurbano não foi
    publicada por **licença incerta** e por exigir curadoria de geocodificação;
    ver `gtfs/boa-viagem/README.md`, `gtfs/barraqueiro-oeste/README.md` e
    `gtfs/rocaldas/README.md`, com pedido preparado. As linhas urbanas TUT (794–799),
    TUC (9) e 65 já estão neste feed; não há duplicação com `rdo-oeste`.
  - **Cadaval:** não foi encontrada rede urbana municipal regular no sítio oficial
    da Câmara (apenas transportes escolares e fundo de apoio); as ligações são
    asseguradas por RDO (linhas 563, 732, 737, 7371, 7372, 9491 no `rdo-oeste`) e
    Barraqueiro Oeste (709/710, 746/747 escolares). Sem feed urbano próprio.
  - **Alenquer (fora do Carregado):** as carreiras urbanas/rurais regulares são as
    linhas da Boa Viagem (1–97; ver `gtfs/boa-viagem/README.md`), documentadas mas
    não publicadas neste feed.
  - **Serviços sazonais/especiais RDO:** “Rodopraias” (circuitos de praia de verão),
    “Foz Shuttle” (Caldas–Foz do Arelho, verão), “Óbidos + Connect” (shuttle),
    serviço “Chora” (Peniche), TUT Praia 2026 (expirada) — não incluídos no feed
    regular.
  - **Transporte flexível / a pedido (documentado separadamente, sem GTFS):**
    - **Torres Vedras — Transporte de passageiros flexível (TPF):** serviço a pedido
      para freguesias a nascente do concelho, reserva telefónica (261 310 445) até
      ao dia útil anterior, sem horário fixo nem paragens públicas em GTFS
      (`https://cm-tvedras.pt/mobilidade/transporte-de-passageiros-flexivel`).
    - **OesteCIM — Sistema de transporte adaptado à procura (PAMUS/DRT):** ação de
      estudo/planeamento de transporte flexível na região Oeste
      (`api.oestecim.pt/uploads/1/1/Mobilidade/PAMUS/OesteCIM.13.07.pdf`);
      concurso público de dez/2026 para “transporte a pedido no circuito LINK”
      (Oeste/Vale do Tejo), ainda sem dados operacionais públicos.
    - **Transporte escolar municipal** (vários municípios): não é serviço regular
      público, não foi modelado.
- **Licença:** nenhuma fonte declara licença aberta; uso pessoal apenas. Se algum
  operador/município pedir, retirar o feed. Coordenadas OSM/Nominatim ©
  contribuidores do OpenStreetMap (ODbL).

## 6. Ficheiros

| Caminho | Conteúdo |
|---|---|
| `oeste-urbanas.zip` | GTFS pessoal (35 rotas, 376 paragens, 388 viagens, 5 658 `stop_times`; 4 agências) |
| `scripts/build_oeste_urbanas.py`, `scripts/oeste_data.py`, `scripts/oeste_urbanos_restantes.py`, `scripts/gtfs_common.py` | construção reproduzível (lê `raw/pdf/`, `raw/stepp_stops_rdo_ra.json`, `raw/geocode_cache.json`) |
| `raw/pdf/` | PDFs originais (usados + versões anteriores + mapas TOMA + TUT 795 sazonal) |
| `raw/SOURCES.md` | origem, data e SHA-256 de cada PDF |
| `raw/geocode_cache.json` | cache de geocodificação OSM/Nominatim |
| `validation/` | relatório MobilityData (`report.json`, `report.html`, `system_errors.json`) |
