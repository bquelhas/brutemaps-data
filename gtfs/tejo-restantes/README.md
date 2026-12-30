# Lezíria do Tejo — lacunas urbanas e Rodoviária do Tejo (recolha pessoal não oficial, 30/12/2026)

**Aviso:** feed **pessoal e não oficial**, junta serviços públicos atuais que
faltavam nos feeds do grupo/Lezíria: **Scalabus** (urbanos de Santarém), **TUC**
(urbano do Cartaxo) e a linha **Azambuja–Rio Maior** da RodoLezíria (horário
em vigor desde 27/04/2026). Construído a partir de horários e PDFs oficiais
publicados pelos operadores/câmaras; não é produzido, validado nem endossado
por eles. **Nenhuma fonte declara licença aberta**: dados e PDFs continuam
propriedade dos titulares. Use apenas em contexto pessoal; confirme autorização
antes de redistribuir/publicar (app, site, API ou dados abertos).

- **Recolha/verificação:** 30/12/2026
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (fim de modelação)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
  (1 aviso `route_long_name_contains_short_name` e 6 informações
  `big_gap_in_service`; com 55 `shapes.txt` OSRM aproximados, 8 903 pontos,
  0 fallbacks).
- **Build:** `scripts/build_tejo_restantes.py` (lê o PDF do Scalabus com
  `pdftotext -bbox` e `pdftoppm`); `add_shapes_osrm.py` para os shapes.

## 1. Resultado

- **6 rotas**, **69 paragens** (19 com coordenadas aproximadas),
  **166 viagens**, **1 644 `stop_times`**, **3 agências** (Scalabus, TUC,
  RodoLezíria), **5 serviços** e **514 exceções** de calendário.
- **55 shapes OSRM aproximados** (`router.project-osrm.org`; cache local em
  `raw/osrm_*.json`; script `add_shapes_osrm.py`), atribuídos em `trips.txt`.

| Rota (`route_short_name`) | Agência | Viagens | Conteúdo |
|---|---|---:|---|
| `SC1` Scalabus 1 — Quinta da Besteira ↔ Retail Park (via Escolas/CNEMA) | Scalabus | 65 | dias úteis (incl. PE/PNE), sábados/domingos/feriados, noite e escolas |
| `SC2` Scalabus 2 — Estação CP ↔ Terminal Rodoviário | Scalabus | 26 | 13 + 13 viagens de dias úteis |
| `SC3` Scalabus 3 — Estação CP ↔ Politécnico | Scalabus | 33 | dias úteis, PE/PNE e reforços escolares |
| `SC4` Scalabus 4 — Estação CP ↔ Terminal (via ESA/Enfermagem) | Scalabus | 22 | 12 + 10 viagens de dias úteis (algumas só PE) |
| `TUC` Transporte Urbano do Cartaxo (circuito urbano) | TUC Cartaxo | 16 | 11 circuitos dias úteis (08–18h) + 5 sábados (08–12h) |
| `Az-RM` Azambuja – Rio Maior | RodoLezíria | 4 | 2 ida + 2 volta, dias úteis todo o ano (PDF 22/04/2026) |

## 2. Fontes e método

### Scalabus — Transportes Urbanos de Santarém
- **Fontes atuais:** <http://www.scalabus.pt/> (PDF `catalogo/cartaz_scalabus_abril23.at26.pdf`,
  edição de janeiro/2026, «Em vigor a partir de: 24 abril 2023») e
  <https://www.rodotejo.pt/urbanas/> (link oficial para o mesmo cartaz; liga
  também a «Santarém» em `scalabus.pt`). O PDF tem 4 linhas (Scalabus 1–4),
  tabelas de dias úteis, sábados/domingos/feriados, noite e escolas.
- **Parsing:** `pdftotext -bbox` para a grelha de horas e `pdftoppm` a 72 dpi
  para ler as cores de fundo das células (cinzento = só Período Escolar;
  verde = viatura da linha verde; laranja = ligação ao serviço Rápida; azul =
  ligação ao Complexo Aquático 11 jul–16 set). Colunas com cinzento parcial
  (ex.: SC1 14:22 com continuação só PE para Esc. Ginestal/Esc. Mem Ramires;
  SC1 11:04 com início só PE em Bairro Girão; SC3 14:10/18:30 com extensão
  PE; SC4 colunas só PE) foram divididas em viagem PE (paragens todas) e
  viagem PNE (apenas células brancas). O asterisco no Politécnico da viagem
  SC3 08:10 («só segue até ao Politécnico em PNE») não tem hora publicada:
  a viagem foi modelada só até ao Terminal Rodoviário e a continuação não foi
  inventada. O ícone vermelho «3» sob o SC1 07:24 («segue ao Politécnico em
  período escolar») também não tem hora publicada e não foi modelado.
- **Calendários:** `TJ_SVC_pe` = dias escolares (2026/27 oficial 04/01–19/03 e
  05/04–30/06/2027, excluindo Carnaval 08–10/02; 2027/28 aproximado a
  13/09–17/12/2027); `TJ_SVC_pne` = dias úteis fora do calendário escolar;
  `TJ_SVC_wd` = dias úteis (excluindo feriados nacionais); `TJ_SVC_satsunhol`
  = sábados + domingos + feriados; `TJ_SVC_sat` = só sábados (última coluna
  azul da tabela «Sábados, Domingos e Feriados»). Feriados municipais, greves
  e avisos sazonais não modelados.
- **Noite:** as viagens SC1 Noite depois da meia-noite foram codificadas em
  horas GTFS >24:00 (`24:13`, `24:30`, `25:13`, `25:30`) no serviço de dias
  úteis, para se referirem à noite do dia útil anterior.
- **Paragem `São Bento*`:** a nota do PDF diz «Paragem em frente à Esc. Sá da
  Bandeira»; usada a mesma paragem `SC_SA_BANDEIRA` (coordenadas da Escola
  Sá da Bandeira). O resto das paragens foi geocodificado com Nominatim/OSM
  (endereços/paragens reais quando existiam) e aproximado quando não havia
  resultado (ver `scripts/geocode_cache.json`; 19 paragens `approx` no total
  do feed, incluindo os urbanos do Cartaxo).

### TUC — Transporte Urbano do Cartaxo
- **Fontes atuais:** página municipal
  <https://www.cm-cartaxo.pt/informacao/tuc-transporte-urbano-do-cartaxo>
  (horário: segunda a sexta, partidas de hora a hora entre as 08:00 e as
  19:00; sábados entre as 08:00 e as 13:00; partida na Praça 15 de Dezembro)
  e o PDF oficial «Itinerário Atual» (Outubro 2025,
  `tuc_itinerario.pdf`, 39 paragens 01–39, sendo 01 e 39 a Praça 15 de
  Dezembro). O «Relatório Anual 2024» da Câmara Municipal
  (`TUC_relatorio_2024_tabela_modelo_20fev2026.pdf`) indica **1 linha, 20,5 km,
  média de 11 circuitos por dia útil e 5 por fim de semana/feriado**.
  O PDF `Urbana_CARTAXO.pdf` alojado em rodotejo.pt é apenas uma folha
  tarifária (2013/2021) sem horários; não foi usado como timetable.
- **Modelação:** circuito único 01→02→…→38→01 (39 paragens no `stop_times`,
  a última repetindo a Praça 15 de Dezembro). Foram criados 11 circuitos por
  dia útil (partidas 08:00–18:00, de hora a hora) e 5 ao sábado (08:00–12:00),
  coerentes com a média de 11/5 circuitos do relatório e com o ciclo de 60 min
  de um único veículo. **Só a partida de hora certa da Praça 15 de Dezembro é
  publicada oficialmente**; a chegada à Praça foi assumida aos +60 min e as
  horas intermédias das outras 37 paragens são **estimadas** em proporção à
  distância geográfica acumulada (haversine) e gravadas com `timepoint=0`
  (não são horários oficiais; substituir quando a Câmara publicar horas de
  passagem). O antigo serviço TUC à estação de Santana (2021/2023, 06:50/07:50
  e 17:50/19:00) não consta do mapa de itinerário de Outubro 2025 nem da
  página atual e **não** foi incluído.

### RodoLezíria — Azambuja–Rio Maior
- **Fonte:** aviso oficial da RodoLezíria de 22/04/2026,
  `https://www.rodotejo.pt/wp-content/uploads/Info-RLZ_novos-horáriosAz-RM.pdf`
  («Novos horários a partir de 27 de abril de 2026 — linha Azambuja–Rio Maior,
  dias úteis, todo o ano»), notícia em
  <https://www.rodotejo.pt/aviso-novos-horarios-azambuja-rio-maior-a-partir-de-27-de-abril>.
- **Horários exatos:** ida 07:25/19:25 Azambuja → 07:33/19:33 Aveiras de Baixo
  → 07:39/19:39 Aveiras de Cima → 07:45/19:45 Alcoentre → 08:00/20:00 Asseiceira
  → 08:08/20:08 Rio Maior; volta 06:45/18:45 Rio Maior → 06:53/18:53 Asseiceira
  → **sem paragem em Alcoentre** → 07:09/19:09 Aveiras de Cima → 07:15/19:15
  Aveiras de Baixo → 07:23/19:23 Azambuja. Coordenadas das 6 paragens
  reutilizadas do feed `rodoleziria` (STePP/Nominatim). Esta linha não estava
  no feed `rodoleziria` (o motor Bitcliq não a devolvia nos pares consultados;
  complementa a 5551/6092).

## 3. Validação

```bash
java -jar /root/gtfs-validator.jar -i tejo-restantes.zip -o validation -c PT
```

- **0 erros**. Avisos: `route_long_name_contains_short_name` (nome da rota TUC
  contém o `route_short_name` TUC). Infos: `big_gap_in_service` (férias
  escolares nos serviços PE/PNE). Sem `missing_recommended_file` (shapes
  presentes). Relatório local em `validation/report.json` / `report.html`.
- Nota: `add_shapes_osrm.py build` gera shapes **aproximados** (snapping OSRM;
  as 19 paragens com coordenadas aproximadas podem originar pequenos desvios).

## 4. O que fica de fora / pedidos

- **25 linhas RT antigas:** ver o mapeamento atualizado em
  `../rodoviaria-do-tejo/README.md`. A maioria já está noutro feed (`cimrl`,
  `rmtejo-ii`, `rdo-oeste`, `rodoleziria` ou `tejo-restantes`); continuam sem
  equivalente atual confirmado, entre outras, `0364` (Nazaré–Torres Novas),
  `5021` (Cardigos–Gavião; a 622 cobre só até Cardigos/Mação), `8859` (Fátima
  CEF–Gândara dos Olivais), `992` (Casal Duro–Fátima via Moita do Martinho) e
  variantes escolares sem horário público atual (`4221` via Azóia de Baixo,
  `4531` Casais Monizes–Valverde, `9593` via V. Gunha/Pernelhas).
- **RodoLezíria 417/453/454 (Alpiarça–Gouxaria)/456/517/523/529/650/657 etc.**
  constam das autorizações provisórias da CIMLT (prorrogação de 02/12/2025) e
  algumas foram observadas em relatórios de qualidade de 2025, mas não são
  devolvidas pelo motor nem têm horário atual estruturado publicado; os PDFs
  de 2021 ainda alojados em rodotejo.pt estão desatualizados e não foram
  convertidos sem confirmação. **Alpiarça:** o circuito urbano de 2013 e o
  serviço atual USO (transporte a pedido em táxi, Regulamento n.º 986/2025,
  circuitos Frade/Frade–Santarém/Santarém aos sábados) são a pedido, não
  carreira regular; detalhes em `../transporte-flexivel/README.md`. Não
  entraram em GTFS.
- **Ribatejana Verde:** confirmado que `../ribatejana-verde/ribatejana-verde.zip`
  já cobre as carreiras 901–942/Magos Bus de Benavente, Salvaterra de Magos e
  Coruche (26 rotas) — não foram duplicadas aqui.
- **Pedido de dados/licença:** à CIMLT (Autoridade de Transportes da Lezíria
  do Tejo, +351 243 303 240, `geral@cimlt.eu`), ao Grupo Rodoviária do Tejo /
  RodoLezíria (`rodoleziria@rodoleziria.pt`; linha de apoio 249 78 78 78,
  `rodotejo@rodotejo.pt`) e à Câmara Municipal do Cartaxo (243 700 250,
  `correio@cm-cartaxo.pt`): pedir GTFS estático oficial (ou ficheiros-fonte
  com linhas, paragens georreferenciadas, horários, calendários/validades) do
  Scalabus, TUC e RodoLezíria (incluindo as linhas 417/453/454/517/523/529/
  657 e as 25 RT antigas) e licença de reutilização (CC BY 4.0/ODbL) ou
  autorização escrita para publicar GTFS pessoais não oficiais.

## 5. Ficheiros

| Caminho | Conteúdo |
|---|---|
| `tejo-restantes.zip` | GTFS pessoal (3 agências, 6 rotas, 69 paragens, 166 viagens, 1 644 stop_times, 55 shapes) |
| `scripts/build_tejo_restantes.py` | build reproduzível (Scalabus a partir do PDF + TUC + Azambuja–Rio Maior) |
| `scripts/gtfs_common.py` | writer GTFS comum |
| `scripts/geocode_cache.json` | coordenadas e fonte de cada paragem (Nominatim/OSM, rodoleziria ou aproximada) |
| `add_shapes_osrm.py` | script canónico de shapes OSRM |
| `raw/pdf/`, `raw/SOURCES.md` | PDFs originais e hashes (não versionados) |
| `validation/` | relatório MobilityData (não versionado) |

### Hashes SHA-256 das fontes usadas (30/12/2026)

- `scalabus_rede.pdf` — `743d9fa08784c6de93b4bf313d3aaea5a686de234379675bf6f630aaa184844c`
- `tuc_itinerario.pdf` (Outubro 2025) — `6074ce17f16301991417bd00a77f840055a474ff5bb2cb4fcd108168bcf9bd2d`
- `tuc_relatorio_2024.pdf` — `2de3225881bb77993796c3a3e4093bdc9d7973d25c4a43611609832c07258f05`
- `Info-RLZ_novos-horariosAz-RM.pdf` — `8b66a5eff3f4f9d13a0a65673ea1e6ac4d30a0b0ebc1a4bd2fdbff13e183ea55`
