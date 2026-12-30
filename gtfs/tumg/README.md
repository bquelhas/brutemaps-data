# TUMG — Marinha Grande: GTFS pessoal não oficial 2026/2027 (dos PDFs oficiais)

> **Aviso:** feed **pessoal e não oficial**, feito por recolha/transcrição dos horários
> públicos em PDF de `www.tumg.pt` (atualizados a 14/09/2026). Não é produzido,
> validado nem endossado pela **TUMG — Transportes Urbanos da Marinha Grande, E.M.,
> Unipessoal, S.A.**, pelo Município da Marinha Grande, pela CIM Região de Leiria ou
> pela TRENMO. Se a TUMG/publicador vier a publicar um GTFS oficial, use esse.
> **Não foi identificada uma licença aberta específica para estes PDFs** (o NAP do IMT
> #10230 tem licença CC BY 4.0 para o GTFS regional/antigo; a confirmação para o TUMG
> 2026/2027 está pedida — ver «Contactos e pedido»). A conversão é pessoal, sem
> garantia; os dados mantêm os direitos da TUMG/Município.

- **Data de recolha/conversão:** 30/12/2026
- **Fontes:** `https://www.tumg.pt/transportes-urbanos/` e páginas de linha
  (`https://www.tumg.pt/transportes-urbanos/linha-…/`), PDFs oficiais em `raw/pdf/`
  (18 ficheiros; hashes em `raw/SOURCES.md` e `data/timetables.json`)
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (os PDFs não indicam data de fim;
  fim assumido como nos restantes feeds pessoais)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
  (1 aviso `fast_travel_between_consecutive_stops` herdado de uma célula do PDF da
  16N; ver «Validação»)
- **Resultado:** **18 rotas, 227 viagens, 302 paragens, 5 476 `stop_times`,
  40 shapes aproximados (5 250 pontos), 1 agência, 5 serviços (`WD`, `SAT`,
  `SAT_SUMMER`, `SUN_HOL`, `NIGHT_SUMMER`), 10 exceções em `calendar_dates.txt`**
- **Ficheiro:** `gtfs/tumg/tumg.zip`
  (`https://bquelhas.github.io/brutemaps-data/gtfs/tumg/tumg.zip`)

## Contexto

O NAP do IMT #10230 (CIM Região de Leiria / TRENMO) só tem o `tumg.zip` de 2025
(136 929 B, SHA-256 `baa3cd00c47f540b18d1797ea5df8825da120c8fce37a5761654905b681e3866`,
caducado a 15/09/2026 e inválido no validador). O site oficial `www.tumg.pt` não tem
GTFS/zip, mas tem os **PDFs atuais por linha** (linhas 1–16, 5/6, 7/8, 14V, 14N, 16N
e N), vetoriais (sem OCR), com atualização de **14/09/2026** (14V a 29/06/2026;
14N/16N de 2024; N sem data no PDF, página modificada a 29/06/2026). Este feed
converte esses PDFs atuais; o `tumg.zip` antigo foi usado **só** para coordenadas
das paragens (por alinhamento das sequências) e para comparação.

A página `transportes-urbanos` do site associa às linhas **14V, N, 14N e 16N** o
aviso «Esta linha funciona exclusivamente no período de Verão» (popups de
funcionamento do site, recolhidos em `raw/transportes_urbanos.html`). Por isso esses
quatro serviços são modelados apenas na janela de Verão — **não circulam em
dezembro de 2026 / inverno de 2027**. O site tem também avisos antigos de 2024/2025
(Natal 2024/2025) sem aplicação direta ao período atual.

## Fontes (PDFs oficiais, recolha de 30/12/2026)

| Linha | PDF (em `raw/pdf/`) | «Horário em vigor» | Página modificada | SHA-256 (12) |
|---|---|---|---|---|
| 1 | `01-TUMG-linha-verde-1-2.pdf` | 14/09/2026 | 14/09/2026 | `009e29affda2` |
| 2 | `02-TUMG-linha-verde-2-2.pdf` | 14/09/2026 | 14/09/2026 | `f78fca43a5c4` |
| 3 | `03-TUMG-linha-azul-3-2.pdf` | 14/09/2026 | 14/09/2026 | `6b8346c8b4bc` |
| 4 | `04-TUMG-linha-azul-4-2.pdf` | 14/09/2026 | 14/09/2026 | `cc711e1d0178` |
| 5/6 | `05-06-TUMG-linha-amarela-5-6-2.pdf` | 14/09/2026 | 14/09/2026 | `626b34f5e438` |
| 7/8 | `07-08-TUMG-linha-amarela-7-8-2.pdf` | 14/09/2026 | 14/09/2026 | `8f28d4b5a011` |
| 9 | `09-TUMG-linha-vermelha-9-2.pdf` | 14/09/2026 | 14/09/2026 | `4d1b32e951a6` |
| 10 | `10-TUMG-linha-vermelha-10-1.pdf` | 14/09/2026 | 14/09/2026 | `378df53b977e` |
| 11 | `11-TUMG-linha-roxa-11-1.pdf` | 14/09/2026 | 14/09/2026 | `34ff18d90ec7` |
| 12 | `12-TUMG-linha-roxa-12-1.pdf` | 14/09/2026 | 14/09/2026 | `e81e60d43ac7` |
| 13 | `13-TUMG-linha-rosa-1.pdf` | 14/09/2026 | 14/09/2026 | `c937dcd56065` |
| 14 | `14-TUMG-linha-laranja-14-1.pdf` | 14/09/2026 | 14/09/2026 | `2e631686e4f7` |
| 14V | `14-TUMG-linha-laranja-14V.pdf` | 29/06/2026 | 29/06/2026 | `68f24ad08b5e` |
| 14N | `14-TUMG-linha-laranja-14N.pdf` | 29/06/2024 | 13/07/2024 | `ce1bc8a9ac8b` |
| 15 | `15-TUMG-linha-laranja-15-1.pdf` | 14/09/2026 | 14/09/2026 | `4aa454f70ac8` |
| 16 | `16-TUMG-linha-branca-16-1.pdf` | 14/09/2026 | 14/09/2026 | `243ee497544f` |
| 16N | `16-TUMG-linha-branca-16N.pdf` | 05/07/2024 | 09/07/2025 | `177e74c1b033` |
| N | `Linha-N-Noturna.pdf` | (sem data no PDF; página 29/06/2026) | 29/06/2026 | `2e421e27d963` |

Coordenadas das paragens: **GTFS TUMG 2025** do NAP #10230 (usado apenas para
coordenadas; 300 dos 302 `stop_id` usados) + **2 paragens novas** geocodificadas em
OSM/Nominatim (ver «Paragens e limitações»). Os PDFs são vetoriais; a extração usa
`pdftotext -bbox-layout`, com validação de monotonia e contagens contra o feed de
2025. `data/timetables.json` guarda os horários extraídos; `data/stops.json` as
paragens e a origem das coordenadas.

## O que foi convertido

**18 rotas / 26 padrões / 227 viagens / 302 paragens / 5 476 `stop_times` / 40 shapes
(5 250 pontos)**. As colunas coloridas dos PDFs indicam os serviços: nos PDFs as
colunas podem ser só «Dias úteis», só «Sábados» ou «Dias úteis e Sábados»; nos
horários da 14V há colunas «Sábados» e «Domingos e Feriados»; nas noturnas há
colunas por partida (as viagens que passam a meia-noite usam horas GTFS `24:xx`–
`26:xx` para ficarem no dia de serviço anterior, ex.: 00:20 → `24:20:00`).

| Rota (`route_id` / nome) | Padrões / sentido | Viagens | Serviços |
|---|---|---:|---|
| 1 — Linha Verde 1 (Garcia e Pilado, circular) | 1 | 15 | 12 WD + 3 SAT (3 colunas comuns) |
| 2 — Linha Verde 2 (Garcia, circular) | 1 | 13 | WD |
| 3 — Linha Azul 3 (Ordem, via Amieirinha) | 1 | 8 | WD |
| 4 — Linha Azul 4 (Ordem, via Guarda Nova) | 1 | 12 | 9 WD + 3 SAT |
| 5/6 — Linha Amarela 5/6 (Zona Industrial) | 1 | 19 | 16 WD + 3 SAT (3 colunas comuns) |
| 7/8 — Linha Amarela 7/8 (Cemitério Casal Galego) | 2 (ida/volta) | 4 | 2 WD + 2 SAT |
| 9 — Linha Vermelha 9 (Pero Neto, via Trutas) | 1 (2 variantes de paragens) | 13 | WD |
| 10 — Linha Vermelha 10 (Pero Neto e Amieira, via Embra) | 1 | 15 | 12 WD + 3 SAT (2 comuns + 1 só Sáb.) |
| 11 — Linha Roxa 11 (Picassinos, via Embra) | 1 | 13 | WD |
| 12 — Linha Roxa 12 (Picassinos e Albergaria, via Comeira) | 1 | 15 | 12 WD + 3 SAT (2 comuns + 1 só Sáb.) |
| 13 — Linha Rosa 13 (Moita) | 1 | 13 | 10 WD + 3 SAT (3 comuns) |
| 14 — Linha Laranja 14 (Vieira de Leiria) | 2 (ida/volta) | 16 | 12 WD + 4 SAT |
| 14V — Linha Laranja 14V (Verão) | 2 (ida/volta) | 10 | 4 SAT_SUMMER + 6 SUN_HOL |
| 14N — Linha Laranja 14N/A noturna (Verão) | 2 (ida/volta) | 6 | 6 NIGHT_SUMMER |
| 15 — Linha Laranja 15 (Vieira de Leiria / Praia da Vieira) | 2 (Praia e Vila/Indústria) | 25 | 17 WD + 8 SAT |
| 16 — Linha Branca 16 (São Pedro de Moel) | 2 (ida/volta) | 14 | 10 WD + 4 SAT |
| 16N — Linha Branca 16N noturna, São Pedro de Moel (Verão) | 2 (ida/volta) | 8 | 8 NIGHT_SUMMER |
| N — Linha Noturna, MG / São Pedro / Praia / Vieira (Verão) | 2 (ida/volta) | 8 | 8 NIGHT_SUMMER |

### Calendário (`Europe/Lisbon`)

- **`WD`** — segunda a sexta, **excluindo feriados nacionais e o feriado municipal
  da Marinha Grande** (Quinta-feira da Ascensão; `2027-05-06`). Feriados na janela:
  2027-01-01, 03-26, 03-28, 04-25, 05-01, 05-06 (municipal), 05-27, 06-10, 08-15,
  10-05, 11-01, 12-01, 12-08 e 12-25.
- **`SAT`** — sábados, excluindo feriados (por isso 2027-05-01 e 2027-12-25 não têm
  serviço regular de sábado). O GTFS tem 254 dias `WD`, 50 `SAT`, 9 `SAT_SUMMER`,
  9 `SUN_HOL` e 18 `NIGHT_SUMMER`.
- **`SAT_SUMMER` / `SUN_HOL` (14V)** — sábados de Verão; domingos e feriados de Verão
  (o PDF distingue «Sábados» de «Domingos e Feriados»). Em 2027 o único feriado
  dentro da janela de Verão é 15/08, que já é domingo.
- **`NIGHT_SUMMER` (14N, 16N, N)** — sextas, sábados e vésperas de feriados dentro
  da janela de Verão, tal como os PDFs indicam («Sexta, Sábados e Véspera(s) de
  Feriado»). As viagens que partem depois da meia-noite estão no dia de serviço
  anterior com horas `24:xx`–`26:xx`.
- **Janela de Verão 2027 (assumida):** `2027-06-29` a `2027-08-31`. O site diz que
  14V/N/14N/16N funcionam «exclusivamente no período de Verão», mas os PDFs não dão
  as datas de 2027; usou-se o «horário em vigor a 29/06» (14V/N) e a janela do
  GTFS oficial de 2026 (30/06–31/08) como referência. **Estas quatro linhas não têm
  serviço em dezembro de 2026–junho de 2027.** Confirmar a janela de 2027 com a TUMG.
- O PDF da linha N não traz data de vigência; usa-se como atual o que está publicado
  na página em 30/12/2026 (página modificada a 29/06/2026).
- **Sem calendário escolar:** os PDFs não distinguem períodos letivos; não foram
  inventados serviços escolares. As variantes de paragem que os PDFs têm (ex.: linha 9
  com passagem pela Escola Pinhal do Rei nalgumas viagens e pela Zona Industrial na
  viagem das 19:00; linha 10 com Escola Pinhal do Rei nalgumas viagens; linha 15 com
  dois circuitos em Vieira de Leiria; 14/16 ida e volta) foram preservadas célula a
  célula: **células em branco não geram `stop_times`** (a paragem não é servida nessa
  viagem).

## Validação e comparação com o GTFS antigo de 2025

**MobilityData GTFS Validator 9.0.1, `-c PT`: 0 erros, 1 aviso** (relatório em
`validation/report.json`, não versionado; cópia local/privada na evidência).

- Contagens do relatório: **18 rotas, 302 paragens, 40 shapes, 227 viagens,
  1 agência**.
- Único aviso: `fast_travel_between_consecutive_stops` (1) — viagem
  `16N_D1_NIGHT_SUMMER_001`, `Rotunda Posto de Turismo de São Pedro Moel` 20:56 →
  `Est. S. Pedro Moel 2` 20:58 (7,5 km em 2 min). É uma **gralha do PDF oficial da
  16N** (nas outras três colunas o mesmo troço leva 8 min: 22:34, 01:04, 02:34).
  Não se corrigiu/inventou a hora; a célula ficou como no PDF.

| Feed | Rotas | Viagens | Paragens | `stop_times` | Validação 9.0.1 `-c PT` |
|---|---:|---:|---:|---:|---|
| **novo `tumg.zip` (2026/2027, PDFs)** | 18 | 227 | 302 | 5 476 | **0 erros**, 1 aviso (`fast_travel` na 16N) |
| antigo `tumg.zip` 2025 (NAP #10230) | 17 (ficheiro) | 221 | 303 | 5 412 | **2 erros** (`missing_required_field` 2) + **3 `invalid_character`**; avisos `expired_calendar` 5, `missing_recommended_field` 221, `missing_recommended_file` 1, `route_color_contrast` 1, `stop_without_stop_time` 3, `stops_too_close` 3, `trip_coverage_not_active_for_next7_days` 1 (o validador conta 0 rotas/agências no antigo por causa dos campos em falta) |

### Anomalias da fonte (documentadas, sem inventar horários)

1. **Linha 12, viagem 17:15, `Jardim Infância Pedrulheira`: o PDF diz `10:00`**
   entre 17:03 e 18:48 (deveria ser ~17:48; o GTFS 2025 tinha 17:48). A célula foi
   omitida nessa viagem (paragem não servida no GTFS), em vez de inventar a hora.
2. **Linha 14 (volta), viagem 15:35 de Largo da República, `Rua 9 de abril`: o PDF
   diz `15:24`** depois de Câmara 15:49 (deveria ser ~15:55; o GTFS 2025 tinha
   15:55). Célula omitida nessa viagem (a viagem termina em Câmara no GTFS).
3. **16N, volta 20:56 → 20:58** (acima): mantida como no PDF; gera o único aviso.
4. Alteração de nome em 2026: a paragem **`Parque da Cerca`** (linhas 11 e 12)
   substitui, na mesma posição e minuto, a antiga `Rua Infante D. Henrique` do GTFS
   2025; como não é uma paragem existente no ficheiro antigo, foi criada com a
   coordenada média das duas paragens antigas `Rua Infante D. Henrique` (na mesma
   rua, junto ao limite sul do Parque da Cerca, bbox OSM 39,74774–39,75125 /
   -8,93666–-8,93420; ~12 m entre elas). **Coordenada aproximada.**
5. **Linha N: `Est. S. Pedro Moel - Restaurante Paris`** não existia com esse nome
   no GTFS 2025 (que tinha `Est. S. Pedro de Moel 1` na ida e `… 2` na volta, a
   ~270 m/50 m). Foi criada com o ponto OSM/Nominatim do **Residencial Paris**
   (restaurante, Estrada de São Pedro de Moel: 39,746074, -8,943586), a ~50 m da
   paragem 2 antiga. **Coordenada aproximada.**

## Paragens e limitações

- **302 paragens** = 300 `stop_id` do GTFS TUMG 2025 (alinhados por sequência de
  rota/sentido, preservando plataformas direcionais separadas) + 2 novas
  (`TUMG_PC`, `TUMG_RP`); **206 nomes distintos** (várias paragens direcionais do
  mesmo nome/lado da rua mantêm IDs separados, como no feed antigo). Coordenadas
  das 300 antigas: GTFS TUMG 2025 (NAP #10230), maioritariamente exatas para as
  paragens; as 2 novas são aproximadas/geocodificadas OSM/Nominatim.
- **Sem `stop_desc`/códigos de paragem**; os nomes de exibição são o nome mais
  frequente nos PDFs de 2026 por `stop_id`, com normalização ligeira (ex.:
  `Rua 9 de Abril`, `Estádio Municipal` sem a nota `(1)`), podendo variar entre
  linhas no PDF original (ex.: `Av. Victor Gallo / Cemitério` vs `… (cemitério)`,
  `Rua Dr./Dom João Pereira Venâncio`, `Av. Eng.º/Engº Arala Pinto`).
- **Shapes OSRM aproximados:** `add_shapes_osrm.py` gerou **40 shapes (5 250
  pontos)** a partir de `router.project-osrm.org`/`routing.openstreetmap.de`
  (cache `raw/osrm_*.json`, ignorado); 0 fallbacks e 0 paragens fora do traçado.
  São traçados rodoviários aproximados, **não shapes oficiais**, e não substituem
  um GTFS oficial. O validador não deu avisos de shape.
- **Horários:** apenas o horário planeado dos PDFs, ao minuto; sem tempos reais,
  sem `block_id`, sem tarifas, sem acessibilidade, sem bilhética. As paragens em
  branco por viagem são omitidas (não interpoladas).
- **Feriados:** `WD` e `SAT` excluem feriados nacionais e municipal (Ascensão);
  `SUN_HOL` (14V) inclui domingos e feriados de Verão; `NIGHT_SUMMER` inclui
  vésperas de feriado. Não há horário especial de Natal/Ano Novo/Festas publicado
  nos PDFs atuais; avisos antigos de 2024/2025 no site não foram aplicados a 2026/27.
  Feriados municipais/regionais além da Ascensão da Marinha Grande não foram
  modelados; outras alterações pontuais anunciadas no site sem PDF não entram.
- **Sazonalidade:** 14V, N, 14N e 16N só no Verão (janela 2027 assumida
  29/06–31/08); nos restantes meses não há serviço dessas 4 linhas. As linhas 1–13,
  14, 15 e 16 circulam o ano todo (exceto feriados e sábados feriados); os PDFs
  não têm data de fim — validade até 31/12/2027 é assumida.
- **Sem licença aberta confirmada** para os PDFs/horários TUMG; pedir confirmação
  e GTFS oficial (ver abaixo).

## Ficheiros

| Caminho | Descrição |
|---|---|
| `tumg.zip` | feed GTFS (18 rotas; inclui `shapes.txt` OSRM aproximado) |
| `data/timetables.json` | horários/paragens extraídos dos PDFs (com metadados das fontes) |
| `data/stops.json` | 302 paragens (id, nome, lat/lon, origem da coordenada) |
| `data/feed_summary.json` | contagens finais e resumo da validação |
| `scripts/fetch_sources.py` | recolha online das páginas/PDFs atuais + `tumg_2025.zip` (NAP #10230) para `raw/` |
| `scripts/parse_pdfs.py` | extração `pdftotext -bbox-layout`, alinhamento com paragens antigas, validação de monotonia; gera `data/timetables.json` e `data/stops.json` |
| `scripts/build_gtfs.py` | construção offline do `tumg.zip` a partir de `data/` (calendários, feriados, Verão, atribuições) |
| `add_shapes_osrm.py` | gera `shapes.txt` aproximado por OSRM (cache em `raw/`) |
| `scripts/validate.sh` | valida com MobilityData 9.0.1 (`-c PT`) e resume avisos |
| `scripts/summarize.py` | atualiza `data/feed_summary.json` a partir do zip e do relatório |
| `raw/` | **não versionado** — PDFs oficiais, páginas, `SOURCES.md`, `tumg_2025.zip`, cache OSRM (evidência; arquivar em privado se necessário) |
| `validation/` | **não versionado** — relatório do validador |

Reproduzir (online para `fetch`/OSRM; o resto é offline):

```sh
cd gtfs/tumg
python3 scripts/fetch_sources.py        # www.tumg.pt + NAP #10230 (verifica SHA-256)
python3 scripts/parse_pdfs.py           # precisa de pdftotext
python3 scripts/build_gtfs.py
python3 add_shapes_osrm.py fetch --zip tumg.zip
python3 add_shapes_osrm.py build --zip tumg.zip
./scripts/validate.sh                   # precisa de java + gtfs-validator.jar
python3 scripts/summarize.py
```

## Contactos e pedido (GTFS oficial + licença)

- **TUMG — Transportes Urbanos da Marinha Grande, E.M., Unipessoal, S.A.**,
  Rua Pereira Crespo S/N, 2430-243 Marinha Grande — `geral@tumg.pt` —
  +351 244 570 260 — <https://www.tumg.pt/>
- **CIM Região de Leiria** — `cimrl@cimregiaodeleiria.pt` —
  <https://cimregiaodeleiria.pt/> (NAP #10230, publisher TRENMO)
- **TRENMO** — `geral@trenmo.com` / `info.gtfs@trenmo.com`
- **IMT/NAP #10230** — `tsalgado@imt-ip.pt`
- **brute maps / brutemaps-data** — <https://github.com/bquelhas/brutemaps-data/issues>

> **Assunto:** GTFS oficial da TUMG (Marinha Grande) 2026/2027 e confirmação de licença
>
> Bom dia. A pasta do NAP #10230 continua só com o `tumg.zip` de 2025 (136 929 B,
> SHA-256 `baa3cd00…`, caducado a 15/09/2026 e com erros de validação). O site
> `www.tumg.pt` tem os horários atuais em PDF das linhas 1–16/14V/N/14N/16N
> (atualizados a 14/09/2026; 14V/N/14N/16N só no período de Verão), mas não publica
> GTFS. Fiz uma conversão pessoal não oficial desses PDFs para uso próprio
> (`https://bquelhas.github.io/brutemaps-data/gtfs/tumg/tumg.zip`, 0 erros
> MobilityData 9.0.1). Podem publicar na mesma pasta um `tumg.zip` oficial
> 2026/2027 válido (ou indicar URL), confirmar se os dados TUMG podem ser
> redistribuídos com a licença CC BY 4.0 herdada do NAP #10230 e indicar a janela
> exata do período de Verão de 2027? Obrigado. — brute maps,
> `https://github.com/bquelhas/brutemaps-data/issues`
