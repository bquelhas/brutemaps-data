# Redes urbanas do Oeste (CIM Oeste) — recolha pessoal não oficial (29–30/12/2026)

**Aviso:** feed **pessoal, não oficial**, construído por transcrição dos PDFs atuais
publicados pela Rodoviária do Oeste (RDO) e pelos Municípios de Óbidos e Caldas da
Rainha. Não é produzido nem endossado pelos operadores, municípios ou OesteCIM.
Os PDFs e horários são propriedade dos respetivos titulares e **não foi encontrada
licença aberta declarada**: confirme autorização antes de redistribuir/publicar
(oficialmente, app, site, API ou dados abertos).

- **Recolha/verificação:** 29–30/12/2026
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-29` a `2027-12-31` (fim de modelação; OBI termina a `2027-06-30`)
- **Validador:** MobilityData GTFS Validator (`-c PT`) — **0 erros**
- **Fontes e hashes:** `raw/SOURCES.md`; PDFs em `raw/pdf/`
- **Build:** `scripts/build_oeste_urbanas.py` + `scripts/oeste_data.py` + `scripts/gtfs_common.py`

## 1. Resultado

| Rede / município | Operador / marca | Rotas | Paragens | Viagens | `stop_times` | Fonte (PDF) |
|---|---|---:|---:|---:|---:|---|
| Alcobaça | CHITA — Transportes Urbanos de Alcobaça (Linha Pedro 2 padrões + Linha Inês) | 3 | 57 | 23 | 612 | `rdo_alcobaca_2026.pdf` (em vigor 15/09/2025; tarifário 2026) |
| Bombarral | e...peras Mobilidade+Bombarral (Pó, Salgueiro, Urbano, Vale Covo) | 4 | 38 | 24 | 372 | `bombarral.pdf` (em vigor 24/06/2025) |
| Lourinhã | Dinobus — Mobilidade+Lourinhã | 1 | 23 | 12 | 281 | `torres_vedras_dinobus.pdf` (em vigor 22/09/2025) |
| Óbidos | OBI — Transporte do Concelho de Óbidos | 7 | 66 | 16 | 211 | `obidos_inverno_2026_2027.pdf` (7/09/2026–30/06/2027) |
| Peniche | Circuito Urbano de Peniche | 1 | 22 | 7 | 175 | `rdo_peniche_2026.pdf` (PDF atual 05/01/2026; horário base 30/11/2020) |
| Caldas da Rainha | TOMA (Laranja, Verde, Azul 2 sentidos, Reforço escolar) | 5 | 67 | 70 | 1 776 | PDFs `toma_Horario_*.pdf` na página `mcr.pt/viver/toma` |
| **Total** | | **21** | **273** | **152** | **3 427** | |

**Contagens por rota:** Peniche 7 viagens; CHITA Pedro Aljubarrota/Maiorga 3,
Pedro Bárrio 3, Inês 17; e...peras Pó 2, Salgueiro 2, Urbano 12, Vale Covo 8;
Dinobus 12; OBI Seg1/Seg2/Seg3 2+2+2, Terças/Quintas 4, Quartas 1/2 2+2,
Sextas 2; TOMA Laranja 19, Verde 20, Azul Poente→Nascente 15, Azul
Nascente→Poente 15, Reforço 1. `scripts/build_oeste_urbanas.py` gera o zip
determinístico em `out/oeste-urbanas.zip`.

## 2. Calendários (conforme fonte)

- **`UTIL`**: segunda a sexta, excluindo feriados nacionais de Portugal continental
  (1/1, 26/3, 28/3, 25/4, 1/5, 27/5, 10/6, 15/8, 5/10, 1/11, 1/12, 8/12 e 25/12/2027).
- **`SAT`** / **`UTIL_SAT`**: sábados (e, nos serviços com indicação “Sábado”, também
  os dias úteis) — **não** se aplicam feriados municipais nem alterações de época
  festiva publicadas em avisos separados.
- **CHITA (Alcobaça):** Linha Pedro (ambas as tabelas): colunas 1–2 também ao sábado
  (“Sábado das 08h45 às 13h04”), 3.ª coluna só dias úteis. Linha Inês: 17 viagens
  `UTIL`; colunas 2–7 (08:05, 08:40, 09:15, 09:50, 10:25, 12:10) também ao sábado
  (“sábado das 08h05 às 12h44”); domingos e feriados não se efetua.
- **e...peras:** Pó `UTIL` (o cartaz indica “Segunda a Sexta”), Salgueiro
  `TUE_FRI` (“Terça a Sexta”); Urbano e Vale Covo: dias úteis (`UTIL`).
- **Dinobus:** dias úteis; 12 viagens; a paragem `Marteleira - Piscinas` só é
  servida nas viagens 2–6 (as restantes são diretas, com +30 min no regresso).
- **OBI (Óbidos):** horário de inverno de 7/09/2026 a 30/06/2027, apenas dias
  úteis: segundas (3 padrões), terças/quintas, quartas (2 padrões) e sextas. As
  viagens usam os dias da semana indicados no PDF; o período de verão não está
  publicado/convertido.
- **Peniche:** 7 viagens `UTIL`, segunda a sexta excepto feriados (o PDF não tem
  serviço de sábado/domingo).
- **TOMA:** Laranja (19 viagens) e Verde (20) com as viagens 2–10 também ao sábado;
  Azul 2 sentidos com bloco de sábado separado (6 viagens por sentido em
  `UTIL_SAT`); Reforço escolar da Linha Verde só em `SCHOOL` (dias úteis do
  calendário escolar aproximado 2026/27: 2.º período 04/01–19/03/2027, 3.º
  05/04–30/06/2027, interrupções de Carnaval/Páscoa; set–dez/2027 aproximado a
  13/09–17/12/2027).
- **Feriados municipais e alterações sazonais não modelados** (é preciso confirmar
  nos avisos dos municípios: ex.: Óbidos, Caldas da Rainha, Alcobaça, etc.).

## 3. Coordenadas e paragens

- Paragens com correspondência em **STePP 2024 (operador RDO, 34)**: coordenadas
  oficiais; restantes paragens geocodificadas por OSM/Nominatim (cache em
  `raw/geocode_cache.json`) ou coordenadas curadas a partir de STePP/OSM,
  **aproximadas** quando a rua/paragem não tem correspondência exata (indicado em
  `stop_desc`).
- Em **Peniche**, o PDF combina alguns nomes numa só coluna temporal (`Campo da
  Feira / Prageira`, `Praia Peniche de Cima / Praia da Gamboa`,
  `B.º St.ª Maria | B.º Calvário`, `P.S.P. | Escola D. Luís de Ataíde`,
  `Largo dos Remédios / E. S. de Tecnologia do Mar`,
  `Cemitério / Bairro Luís de Camões`, `Ribeira Velha | Fortaleza`,
  `Alfândega | Zona Industrial`): foi criada uma paragem por coluna (25 colunas →
  22 `stop_id` únicos após reutilização de `Cruz das Almas`, `Escola 1º Ciclo N.º1`
  e `Gare R.T.`). Não foram inventados tempos.
- **CHITA Linha Pedro — Bárrio:** o PDF imprime `Pinhal Fanheiro / Rotunda`
  09:49/12:24/16:19 **depois** de `Junta de Freguesia do Bárrio` 09:55/12:30/16:25
  (hora decrescente). As três células contraditórias foram **omitidas**; nenhuma
  hora foi inventada.
- **TOMA Linha Azul Nascente→Poente:** o PDF tem uma coluna `Rugby` sem qualquer
  hora publicada em todas as viagens; os cabeçalhos `Colégio` e `Rugby` foram
  agregados numa paragem `Colégio / Rugby` (26 colunas temporais).
- Em paradas repetidas no mesmo padrão (ex.: `Quinta da Roda / Adega Cooperativa`
  na Linha Inês, `Quinta do Telheiro` etc.) reutiliza-se o mesmo `stop_id` quando
  a paragem é a mesma; o validador assinala 9 pares `stops_too_close` por paragens
  distintas com coordenadas coincidentes/aproximadas (ex.: Paços do Concelho e
  Paços do Concelho/Balcão do Município; pares de Bombarral).

## 4. Validação

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i out/oeste-urbanas.zip -o validation/oeste-urbanas -c PT
```

- **0 erros**. Avisos/notas: `missing_recommended_file` (`shapes.txt` não existe),
  `stops_too_close` (9 pares, coordenadas coincidentes/aproximadas),
  `big_gap_in_service` (info: pausa letiva de Páscoa / serviços escolares),
  `trip_headsign_matches_intermediate_stop` (info: OBI Qua1 regressa a
  `Óbidos (Vila)` que é paragem intermédia no mesmo padrão circular).
- Relatórios completos em `validation/oeste-urbanas/report.json` / `report.html`.

## 5. Limitações e lacunas

- **Sem `shapes.txt`** nem tarifários (apenas horários/paragens/percursos).
- **Dados extraídos de PDFs raster/desenhados** (CHITA, Bombarral, Dinobus, TOMA,
  Peniche): transcrição manual/verificação visual + extração `pdftotext -bbox`/OCR;
  pequenas diferenças de grafia de nomes de paragem face a STePP estão indicadas.
- **CHITA/Bombarral/Dinobus:** o PDF não publica fim de vigência; assume-se a
  janela de modelação até 31/12/2027 (os horários podem mudar sem aviso).
  Bombarral: Pó opera segunda a sexta (`UTIL`) e Salgueiro terça a sexta
  (`TUE_FRI`), conforme os cartazes.
- **TOMA:** os PDFs oficiais atuais no site do município (`mcr.pt/viver/toma`) têm
  datas de criação antigas (2018–2021) e são a única fonte pública atual; a
  tabela de preços de 2025 é mais recente, mas os horários não foram republicados.
  O calendário escolar é aproximado.
- **OBI:** só o horário de inverno 2026/2027 (7/9/2026–30/6/2027) está no feed; o
  serviço de verão não está publicado no PDF arquivado.
- **Peniche:** o rodapé do PDF indica “Data de entrada em vigor 30.11.2020”, mas o
  ficheiro atual (05/01/2026, tarifário 01/01/2026) é o PDF publicado pela RDO;
  confirmar se o horário se mantém.
- **ONDA Nazaré (não convertido):** os PDFs atuais `nazare_onda_v2.pdf`/
  `nazare_onda.pdf` (criação 26/01/2026; horários com “Entrada em vigor dia 01 de
  fevereiro de 2026”) estão arquivados em `raw/pdf/`, mas as tabelas são
  rasterizadas e a transcrição das 4 linhas (1 Sítio, 2 Pederneira, 3 Porto de
  Abrigo/Fanhais, 4 Circular Urbana, com dias úteis e fins de semana/feriados) não
  foi concluída nesta recolha. **Fonte para a próxima passagem:**
  `https://rodoviariadooeste.pt/wp-content/uploads/265-112-Rodovi%C3%A1ria-do-Oeste-ONDA-NAZAR%C3%89_HORARIOS-DIGITAIS_v2.pdf`
  (ou o espelho no site RodoTejo).
- **Outras redes regulares não convertidas / sem dados públicos:**
  - **RDO (interurbano/Rocaldas) e Barraqueiro Transportes/Boa Viagem:** só
    pesquisa origem/destino no motor Bitcliq (`rtejo-search-engine.bitcliq.com`),
    sem lista de linhas/GTFS; não foram convertidas (ver trabalho irmão
    `alentejo-oeste`). Inclui carreiras urbanas/interurbanas de Alenquer, Arruda
    dos Vinhos, Cadaval, Sobral de Monte Agraço, Torres Vedras e as ligações
    interurbanas do Oeste. **Pedir GTFS oficial à OesteCIM/RDO/Barraqueiro e à
    RodoTejo.**
  - **Serviços sazonais/especiais RDO** (arquivados como referência na API de
    meios da RDO, não incluídos no feed regular): “Rodopraias” (circuitos de praia
    de verão 2025/2026), “Foz Shuttle” (Caldas–Foz do Arelho, verão), “Óbidos +
    Connect” (shuttle), serviço “Chora” (Peniche), novos horários pontuais
    Caldas–Vila Nova/Vale Serrão e Lourinhã–Torres Vedras.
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
  operador/município pedir, retirar o feed.

## 6. Ficheiros

| Caminho | Conteúdo |
|---|---|
| `oeste-urbanas.zip` | GTFS pessoal (21 rotas, 273 paragens, 152 viagens, 3 427 stop_times) |
| `scripts/build_oeste_urbanas.py`, `scripts/oeste_data.py`, `scripts/gtfs_common.py` | construção reproduzível (lê `raw/pdf/` na workspace e `raw/geocode_cache.json`) |
| `raw/pdf/` | PDFs originais (usados + versões anteriores/Nazaré + mapas TOMA) |
| `raw/SOURCES.md` | origem, data e SHA-256 de cada PDF |
| `raw/geocode_cache.json` | cache de geocodificação OSM/Nominatim |
| `validation/oeste-urbanas/` | relatório MobilityData (`report.json`, `report.html`) |
