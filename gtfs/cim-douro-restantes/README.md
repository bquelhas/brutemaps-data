# CIM Douro — Transdev SIM Armamar e Moimenta e linhas AVT em falta (recolha pessoal não oficial, 30/12/2026)

**Aviso:** feed **pessoal e não oficial**, construído a partir dos PDFs públicos de horários
da Transdev (`transdev.pt/horarios/douro`, secção «Soluções Integradas de Mobilidade»).
Não é produzido, validado nem endossado pela Transdev Interior, S.A., pela CIM Douro nem
pelas autoridades de transporte. **Nenhuma fonte declara licença aberta**: use apenas em
contexto pessoal e confirme autorização antes de redistribuir/publicar.

- **Recolha/verificação:** 30/12/2026
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (fim de modelação; os PDFs não indicam fim)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
- **Build:** `scripts/build_feed.py` (offline, a partir de `fonte/*.json`) +
  `add_shapes_osrm.py` (shapes aproximados) + `scripts/gtfs_common.py`
- **Ficheiro:** `cim-douro-restantes.zip`

## 1. Resultado

**18 rotas, 38 viagens, 130 paragens, 452 `stop_times`, 1 agência, 6 serviços,
35 shapes OSRM (6 901 pontos), 15 exceções em `calendar_dates.txt`.**

| Operador / serviço | Rotas | Viagens | Observação |
|---|---:|---:|---|
| Transdev Interior — **MoimentaSIM / Mobilidade à Beirinha** (edição jul/2026) | 11 | 24 | 9 circuitos rurais (códigos STePP 3637–3645) + 2 circuitos urbanos (o PDF traz Circulação Grande e Curta; STePP tem um só código 3646) |
| Transdev Interior — **ArmamarSIM** (edição jan/2018, ainda ligada no site oficial) | 7 | 14 | Queimadela, Fontelo, Quintas, Cimbres, Sto. Adrião, Goujoim, Marmelal |
| **Auto Viação do Tâmega (AVT)** | — | — | **Não incluído**: sem horários atuais públicos localizados; ver secção 5 |

### Fontes

- Página oficial: <https://www.transdev.pt/horarios/douro> (consultada em 30/12/2026;
  secção **Soluções Integradas de Mobilidade (SIM)**).
- **Mobilidade à Beirinha / MoimentaSIM** — PDF «SIM Moimenta — Mobilidade à Beirinha»,
  edição de **julho de 2026**, 14 páginas, `sim-moimenta-info-site-2607`:
  <https://www.transdev.pt/media/36/download?inline>
  SHA-256 `cac9be307eebf38c55141c8191e01cd01a9de9ecba9df82b29d865709ec4877e`.
- **ArmamarSIM** — PDF «SIM Armamar — ArmamarSIM», edição de **janeiro de 2018**
  (metadados do PDF: criado em 13/08/2019), 10 páginas, `SIM Armamar_info site_1908`:
  <https://www.transdev.pt/media/38/download?inline>
  SHA-256 `5a26aee38d4d5bf7c36ca586343d7493cc9bbcf8e6f40e21a6e70a52f1c8b45e`.
  **Aviso de atualidade:** é uma edição antiga, embora continue a ser o PDF oficial
  publicado na página da Transdev em 30/12/2026. Não foi possível confirmar com o
  operador que os horários de 2018 ainda estão em vigor; trate-se como aproximação
  documentada até confirmação.
- Códigos de linha MoimentaSIM: STePP (serviços Transdev Interior, S.A., lista pública
  consultada em 30/12/2026): 3637 Sanfins, 3638 Sarzedo, 3639 Cabaços, 3640 Pêva,
  3641 Nagosa, 3642 Pêra Velha, 3643 Castelo, 3644 Alvite, 3645 Mileu, 3646 Circuito
  Urbano. No PDF os circuitos urbanos Grande e Curta são apresentados em separado;
  foram modelados como `3646` (Grande) e `3646C` (Curta). O ArmamarSIM não tem códigos
  numéricos no PDF; usaram-se nomes `AS-*`.
- Os horários extraídos estão em `fonte/moimenta_sim_2026-07.json` e
  `fonte/armamar_sim_2018-01.json`; os PDFs originais não são versionados.

## 2. Calendários

- `calendar.txt` + `calendar_dates.txt` explícitos de **2026-12-30 a 2027-12-31**:
  serviços `MON`, `TUE`, `WED`, `THU`, `FRI` e `MTWTF` (dias úteis).
- Os PDFs indicam o dia da semana de cada circuito; não indicam épocas escolares nem
  serviço de sábado/domingo. Assumiu-se serviço anual nos dias indicados, com exclusão
  dos feriados nacionais de Portugal continental (1 jan, Sexta-feira Santa, Páscoa,
  25 abr, 1 mai, Corpo de Deus, 10 jun, 15 ago, 5 out, 1 nov, 1 dez, 8 dez, 25 dez).
- **MoimentaSIM:** Sanfins, Sarzedo, Cabaços e Peva à 2.ª feira; Nagosa à 3.ª; Castelo
  e Pêra Velha à 4.ª; Alvite à 5.ª; Mileu à 6.ª; circuitos urbanos de 2.ª a 6.ª.
- **ArmamarSIM:** Queimadela, Fontelo e Quintas à 2.ª; Cimbres à 3.ª; Sto. Adrião à 4.ª;
  Goujoim à 5.ª; Marmelal à 6.ª.
- **Não modelado (documentado):** os dois PDFs incluem viagens adicionais à 2.ª feira
  «se dia de feira em Moimenta» / «em Armamar» e o PDF de Moimenta acrescenta uma
  segunda tabela de fim de ano (feira de Moimenta) para Mileu. Não foi localizado o
  calendário oficial de dias de feira desses municípios; essas viagens foram omitidas
  para não inventar datas.
- **Paragens «a pedido» (símbolo de olho no PDF de Moimenta):** SEMITELA na Linha de
  Pêra Velha e ESPINHEIRO na Linha de Alvite não têm hora fixa e foram omitidas nas
  viagens regulares em que aparecem sem hora (em Pêra Velha/Trancoso o mesmo critério
  dos feeds irmãos). O PDF indica ainda localidades servidas apenas por transporte a
  pedido com reserva telefónica: 2.ª Segões e S. Martinho; 3.ª Fornos; 4.ª Semitela e
  Vila Chã de Caria; 5.ª Espinheiro, Quinta dos Caetanos e Beira Valente; 6.ª Vide.
  **Contacto SIM/Moimenta:** Central de Camionagem de Moimenta da Beira, 800 912 020.
- No ArmamarSIM, as localidades a pedido indicadas no PDF (Lapinha, Cardais e Ribeira
  da Goujoim) não constam das tabelas regulares e não foram incluídas.
- **Inconsistência da fonte corrigida:** na Linha de Cabaços (MoimentaSIM), o PDF
  imprime BALDOS 7.35 e logo a seguir BARRAGEM DO VILAR 7.33 (hora decrescente).
  Para o GTFS respeitar a ordem publicada, a hora de BARRAGEM DO VILAR foi fixada em
  07.35 (igual à paragem anterior), conforme documentado; a fonte deverá ser
  confirmada com o operador.

## 3. Paragens e coordenadas

- **130 paragens** canónicas: 84 com coordenadas de nós OSM/Overpass, 2 de Nominatim,
  11 de paragens já resolvidas no feed irmão `transdev-douro` e **33 aproximadas**
  (indicadas em `stop_desc` com «Coordenadas aproximadas»). As coordenadas aproximadas
  correspondem a paragens urbanas/rurais sem nó OSM próprio, colocadas por contexto
  da localidade/arruamento; não são coordenadas oficiais.
- Foram fundidas variantes óbvias da mesma paragem urbana (p. ex. `CENTRO SAUDE` /
  `CENTRO DE SAÚDE`, `STA CASA MISERICÓRDIA` / `SANTA CASA MISERICÓRDIA`,
  `AV REPUBLICA` / `AV. REPUBLICA`). Paragens com o mesmo topónimo em sentidos
  opostos mantêm IDs separados quando o PDF distingue `1`/`2`.
- `fonte/stops_coords.json` guarda o nome canónico, coordenadas e fonte de cada
  paragem.

## 4. Shapes, validação e limitações

- **Shapes OSRM aproximados (30/12/2026):** `add_shapes_osrm.py` gerou `shapes.txt`
  para 35 sequências únicas de paragens via `router.project-osrm.org` (fallback
  `routing.openstreetmap.de`): **35 shapes, 6 901 pontos, 38 viagens, 0 fallbacks,
  0 paragens omitidas por distância ao traçado**. Os shapes são **aproximados**
  (snapping OSRM; 33 paragens com coordenadas aproximadas podem originar pequenos
  desvios) e não oficiais.
- **Validação MobilityData GTFS Validator 9.0.1, `-c PT`, `cim-douro-restantes.zip`: 0 erros.**
  Avisos: `mixed_case_recommended_field` (64, nomes em maiúsculas),
  `stops_too_close` (18, paragens com coordenadas partilhadas/aproximadas),
  `trip_coverage_not_active_for_next7_days` (1, serviços semanais que não operam na
  primeira semana) e info `big_gap_in_service` (1). Relatório local em
  `validation/report.json` (não versionado).
- **Sem licença aberta declarada**; uso pessoal apenas. Sem tarifários, acessibilidade
  ou tempo real.
- **ArmamarSIM com edição de 2018**: ver aviso de atualidade acima.
- **Não duplicação:** as 44 carreiras Transdev Interior estão em `../transdev-douro/`;
  as linhas do grupo Rodonorte (Rodonorte, António Augusto Santos / Santos Viagens e
  Turismo, Empresa Alfandeguense, Sociedade de Transportes Carrazeda–Vila Flor) estão
  em `../cim-douro-rodonorte/`; os urbanos de Lamego em `../lamego/`; a TUPR do Peso da
  Régua em `../regua-tupr/`; as linhas Penedono–Viseu 900–903 (União de Sátão &
  Aguiar da Beira) em `../mobi-viseu-dl/`.

## 5. O que faltou: Auto Viação do Tâmega (AVT)

O Relatório Anual 2024 da CIM Douro (<https://cimdouro.pt/wp-content/uploads/2025/04/RELATORIO-ANUAL-2024.pdf>)
atribui à **Auto Viação do Tâmega, Lda.**:

- **Acordo bipartido (5 linhas):** `009600035`, `009600037`, `009600054`,
  `009600062`, `009600065`.
- **Acordo tripartido Peso da Régua (3 linhas):** `009600012B`, `009600032B`,
  `009600063B`.
- **Acordo tripartido Santa Marta de Penaguião (2 linhas):** `009600069B`,
  `009600071B`.

A lista pública de serviços do STePP (consultada em 30/12/2026) identifica os códigos
AVT 35 = Régua–Vila Real (por Sabroso), 37 = Régua–Vila Real (por Nogueira), 54 =
Régua–Vila Real (por Santa Marta), 62 = Régua–Soutelo, 65 = Régua–Sobrado, 12 =
Régua–Canelas, 32 = Estrada–Régua e 63 = Régua–Sedielos (por Oliveira); 69B/71B não
constam dessa lista. **Não foram encontrados horários atuais públicos** destas linhas
para conversão:

- `avtamega.com/Schedule` e `avtamega.pt/Schedule` (consultados em 30/12/2026): a
  página «horários» só lista **carreiras** através de `GET /api/Schedules/Career` e
  **expressos** através de `/api/Schedules/Express`; ambos devolveram HTTP 200 `[]`.
  O download de horários (`/api/Download/Schedule/<id>`) devolve HTTP 500. Não há
  PDF/lista de carreiras no site nem sitemap/robots que revele outro caminho.
- `avtamega.pt` / `avtamega.com` em arquivo.pt (WAYBACK/arquivo.pt, consulta
  30/12/2026): apenas avisos e tarifários antigos de **expressos** (2011–2019) e
  nenhum PDF de horário das carreiras CIM Douro; `web.archive.org` respondeu com
  bloqueio 429 a pedidos automáticos.
- CIM Douro: sem GTFS oficial publicado (TML GO Hub / NAP indicam CIM Douro «TBD»/sem
  feed). O relatório anual 2024 não inclui horários das linhas; o «Relatório Anual»
  de 2025 não estava disponível. O concurso público de 2025 foi revogado em
  17/12/2025 e as autorizações provisórias mantêm os operadores atuais.
- Câmaras de Peso da Régua e Santa Marta de Penaguião: as páginas públicas de
  transportes só publicam a rede urbana TUPR (já em `../regua-tupr/`) e transporte
  escolar/requerimentos; a notícia municipal de 2020 «Carreiras Reativadas» contém
  apenas serviços mínimos pandémicos antigos e não foi usada como horário atual.
- Agregadores (Moovit/PAROU/Rome2Rio): o Moovit lista apenas a linha AVT 12
  (Régua–Canelas) com horários de agregador que diferem da informação municipal de
  2020; serviu apenas como pista e não foi usado como fonte. O PAROU não tem AVT.

**Pedido preparado:** pedir à AVT e à CIM Douro o GTFS estático atual ou ficheiros
fonte (percursos, paragens com coordenadas, horários, calendários e validade) das 10
linhas acima, confirmação de quais operam atualmente e licença/autorização escrita
para publicar GTFS pessoal não oficial. Contactos: Auto Viação do Tâmega —
`geral@avtamega.pt`, tel. 276 332 351 (sede, Chaves) e escritório Peso da Régua
tel. 254 313 433; CIM Douro — `correio@cimdouro.pt` / `queixas.ati@cimdouro.pt`,
tel. 259 309 731. Pedir também à Transdev confirmação de atualidade do PDF do
ArmamarSIM (edição de janeiro de 2018).

## 6. Ficheiros

| Caminho | Conteúdo |
|---|---|
| `cim-douro-restantes.zip` | GTFS pessoal validado (18 rotas, 130 paragens, 38 viagens, 35 shapes) |
| `fonte/moimenta_sim_2026-07.json`, `fonte/armamar_sim_2018-01.json` | horários extraídos dos PDFs oficiais (com origem e notas) |
| `fonte/stops_coords.json` | coordenadas e fonte de cada paragem |
| `scripts/build_feed.py`, `scripts/gtfs_common.py` | build offline, determinístico |
| `add_shapes_osrm.py` | geração/cache dos shapes OSRM aproximados |
