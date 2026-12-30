# GTFS pessoal (não oficial) — CIM Alto Minho / Autoridade de Transportes do Alto Minho

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 228 sequências únicas de paragens e atribuído em `trips.txt`: 228 shapes, 66572 pontos, 544 viagens; 8 paragens aproximadas a mais de 300 m do traçado não foram inseridas (daí `stop_too_far_from_shape`). Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `stop_too_far_from_shape` (8), `stops_too_close` (66)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
Recolha pessoal, **não oficial e não publicada**, dos horários públicos ao passageiro
publicados pela CIM Alto Minho em
<https://www.cim-altominho.pt/pt/transportes-publicos/>, mais a página municipal de
Melgaço (<https://www.cm-melgaco.pt/viver/areas-de-atividade/centro-coord-de-transportes/>).

- **Data de recolha:** 2026-12-29 (complemento a 2026-12-30: 2 linhas de Arcos de
  Valdevez completadas com as páginas oficiais de horários da AVIC; 3 linhas escolares
  de Viana revistas sem fonte oficial completa para os regressos).
- **Âmbito convertido:** rede inter-regional/intermunicipal da CIM (16 linhas) +
  **todos os concelhos com PDFs na CIM**: Caminha (3), Arcos de Valdevez (13 de 13 PDFs),
  Monção (9), Paredes de Coura (5), Ponte da Barca (7), Ponte de Lima (23), Valença (6),
  Viana do Castelo (14) e Vila Nova de Cerveira (3); e ainda Melgaço (3 linhas municipais
  do portal municipal). Total: **102 linhas** no feed completo.
- **Validação:** MobilityData GTFS Validator **9.0.1**, `-c PT`: **0 erros em todos os
  14 zips** (avisos documentados abaixo).
- **Não foi publicado nada** (R2, Drive, PR, etc.).

> Nota de acesso: `cim-altominho.pt` não resolvia em DNS nesta máquina; foi usado o mesmo
> site em `https://www.cim-altominho.pt/...`. O HTML das 11 subpáginas da CIM e o
> manifesto dos 101 PDFs ficam em `raw/manifest.json`.

## Ficheiros produzidos

| Caminho | Conteúdo |
|---|---|
| `pdf/` | 101 PDFs da CIM + `melgaco__Horarios-operadores-CCT.pdf` (portal municipal) |
| `raw/transportes-publicos.html`, `raw/linhas-*.html` | Páginas-fonte da CIM (11 subpáginas, incluindo Melgaço sem PDFs) |
| `raw/avic/` | Páginas públicas de horários da AVIC para `Arcos de Valdevez – Giela – Sabadim` e `Arcos de Valdevez – Prozelo – Sabadim` (paragens intermédias e horas de chegada), `schedules.json` e HTML de evidência (recolha 2026-12-30) |
| `raw/viana_escolas_verificacao.md` | Reverificação (2026-12-30) das 3 linhas escolares de Viana (VCT_05/06/07): PDFs CIM v02/v01, plano municipal 2021/2022, aviso do AEB 2026/2027, AVIC, Auto Viação do Minho e TuViana; só `Saídas Escola` sem destino/paragens/chegada |
| `raw/melgaco/` | Página e manifesto do portal de Melgaço (PDF das carreiras + imagem) |
| `raw/manifest.json` | URLs, etiquetas, data de recolha, páginas, camada de texto/OCR dos 101 PDFs da CIM |
| `raw/classification.csv` / `.json` | Classificação dos 101 PDFs da CIM (concelho, linha, sentidos/dias, estado, notas) |
| `raw/text/` | Extração `pdftotext -layout` dos PDFs com camada de texto |
| `raw/ocr/`, `raw/ocr400/` | OCR Tesseract (`por`, 300/400 dpi) dos 12 PDFs inter-regionais que são imagem/scan |
| `raw/parsed_municipal.json` | Tabelas extraídas por `scripts/parse_pdfs.py` (bbox do `pdftotext`) |
| `raw/geocode_cache.json` | Cache Nominatim (OSM) usada na geocodificação (1 req/s) |
| `data/stops_coords.json` | Coordenadas das paragens inter/Caminha (fase anterior) |
| `data/stops_coords_municipal.json` | Coordenadas das 322 novas paragens municipais (+ origem/nota) |
| `data/municipal_routes.json` | Transcrição dos 80 PDFs municipais + 3 linhas de Melgaço (gerada por `scripts/transcribe_municipal.py`) |
| `scripts/` | `fetch_site.py`, `parse_pdfs.py`, `service_rules.py`, `transcribe_municipal.py`, `geocode.py`, `geocode_municipal.py`, `build_gtfs.py`, `classify.py`, `validate_all.sh` |
| `gtfs/*.zip` | 14 feeds GTFS (inter, Caminha, inter+Caminha, municipais, completo, 8 concelhos, Melgaço) |
| `validation/report-*.json`, `validation/summary.txt` | Relatórios MobilityData 9.0.1 |

## Contagens e validação

Todos os zips foram validados com:

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i <zip> -o /tmp/val_cim_alto_minho_<nome> -c PT
```

| Feed | Linhas | Paragens | Viagens | `stop_times` | Agências | Erros | Avisos |
|---|---:|---:|---:|---:|---:|---:|---:|
| `cim-alto-minho-inter.zip` | 16 | 76 | 140 | 772 | 6 | **0** | 3 |
| `cim-alto-minho-caminha.zip` | 3 | 10 | 10 | 36 | 1 | **0** | 1 |
| `cim-alto-minho-inter-caminha.zip` | 19 | 84 | 150 | 808 | 6 | **0** | 3 |
| `cim-alto-minho-municipais.zip` (todos os municipais, inclui Caminha e Melgaço) | 86 | 358 | 424 | 2141 | 14 | **0** | 57 |
| `cim-alto-minho-completo.zip` (inter + todos os municipais) | 102 | 405 | 564 | 2913 | 15 | **0** | 67 |
| `cim-alto-minho-arcos-de-valdevez.zip` | 13 | 46 | 44 | 204 | 1 | **0** | 8 |
| `cim-alto-minho-moncao.zip` | 9 | 49 | 34 | 230 | 2 | **0** | 5 |
| `cim-alto-minho-paredes-de-coura.zip` | 5 | 26 | 22 | 143 | 1 | **0** | 2 |
| `cim-alto-minho-ponte-da-barca.zip` | 7 | 46 | 42 | 306 | 2 | **0** | 4 |
| `cim-alto-minho-ponte-de-lima.zip` | 23 | 57 | 132 | 449 | 8 | **0** | 9 |
| `cim-alto-minho-valenca.zip` | 6 | 49 | 30 | 265 | 1 | **0** | 15 |
| `cim-alto-minho-viana-do-castelo.zip` | 14 | 61 | 94 | 446 | 3 | **0** | 18 |
| `cim-alto-minho-vila-nova-de-cerveira.zip` | 3 | 12 | 9 | 48 | 1 | **0** | 2 |
| `cim-alto-minho-melgaco.zip` | 3 | 4 | 7 | 14 | 3 | **0** | 1 |

Avisos (todos os zips têm 0 erros; pormenor em `validation/summary.txt`):

- `missing_recommended_file: shapes.txt` — não há `shapes.txt` (sem geometria de viagem).
- `stops_too_close` — pares de paragens à mesma coordenada: sobretudo paragens locais
  sem resultado Nominatim que foram interpoladas a partir das paragens vizinhas, e
  paragens distintas no mesmo local (ex.: `Valença C.C.T.`/`Valença Terminal`,
  `Gondomil`/`Gondomil - Pedreiras`, `S. Pedro da Torre`/`S. Pedro - Ponte Romana`).
  Está marcado como aproximado em `stop_desc`.
- `trip_coverage_not_active_for_next7_days` — na validação de 2026-12-30 já não ocorre
  em nenhum zip (as viagens “fora do período escolar” de julho/agosto continuam a existir,
  mas a janela de validação já não as penaliza neste dia).
- `big_gap_in_service` (info) — lacuna letiva de julho/agosto nos serviços escolares.
- Sem avisos de `fast_travel`, `leading_or_trailing_whitespaces` ou nomes curtos longos
  após correções.

## Cobertura por concelho

**101 PDFs da CIM** (18 inter + 83 municipais): **96 convertidos** + **3 convertidos
parcialmente** (escolas de Viana) + **2 duplicados arquivados** (inter). **0 pendentes.**
As 2 linhas de Arcos que o PDF só listava com partida/chegada foram completadas com as
páginas oficiais da AVIC (`raw/avic/`). Mais 1 PDF de Melgaço (fora da CIM)
com 3 linhas municipais. **89 PDFs** da CIM têm camada de texto; **12** são scan/OCR.

| Concelho / rede | PDFs CIM | Convertidos | Parciais/sem conversão | Observações |
|---|---:|---:|---:|---|
| Inter-regional / Intermunicipal | 18 | 16 | 2 arquivados | 12 scan/OCR + 6 texto; 1 duplicado antigo + 1 duplicado com título invertido |
| Caminha | 3 | 3 | 0 | Fase anterior |
| Arcos de Valdevez | 13 | 13 | 0 | `Arcos–Giela–Sabadim` (ARV_12) e `Arcos–Prozelo–Sabadim` (ARV_13) completadas com o horário oficial detalhado da AVIC (paragens intermédias e chegada) |
| Melgaço (CIM) | 0 | — | — | CIM remete para portal municipal; ver fonte adicional abaixo |
| Monção | 9 | 9 | 0 | |
| Paredes de Coura | 5 | 5 | 0 | |
| Ponte da Barca | 7 | 7 | 0 | 2 PDFs com gralhas de horas corrigidas |
| Ponte de Lima | 23 | 23 | 0 | 1 PDF sem versão/data/operador |
| Valença | 6 | 6 | 0 | |
| Viana do Castelo | 14 | 14 (11 completos + 3 parciais) | 0 | Linhas municipais/freguesia e escolares, **não é a TUViana urbana** (ver abaixo); 3 escolas revistas a 2026-12-30 (`raw/viana_escolas_verificacao.md`) |
| Vila Nova de Cerveira | 3 | 3 | 0 | |
| **Melgaço (extra, cm-melgaco.pt)** | 1 PDF | 3 linhas (MEL_01..03) | 0 | Carreiras municipais com origem/destino e partida/chegada (sem paragens intermédias) |

**Viana do Castelo / TUViana:** os 14 PDFs da página “Linhas Municipais - Viana do
Castelo” são linhas municipais/freguesia e escolares (Afife, Alvarães, Castelo do Neiva,
Deocriste, Escolas de Barroselas/Castelo do Neiva/Monte da Ola, Forjães, Fragoso, Geraz do
Lima–Lanheses/Viana, Nogueira, Outeiro, Portela de Susã), operadas por Courense, Auto
Viação do Minho e Transcunha. **Não são a rede urbana TUViana**, que não foi duplicada.

**Melgaço (fonte adicional):** a página da CIM não tem PDFs; o portal municipal tem
`1_Horarios-operadores-CCT.pdf` (criado 2026-11-06) com 3 carreiras municipais
(S. Gregório–Melgaço, Castro Laboreiro–Melgaço, Penso–Melgaço), só com origem/destino e
partida/chegada (convertidas as paragens extremas; sem paragens intermédias). As
carreiras intermunicipais do mesmo PDF duplicam a rede CIM/INTER e os expressos
nacionais/internacionais estão fora do âmbito. A imagem `Horarios_2026_7.jpg` (set/2026)
tem horários diferentes dos do PDF de nov/2026 e não foi convertida.

## Linhas convertidas

Todas as linhas são autocarro (`route_type=3`), `agency_timezone=Europe/Lisbon`.
A tabela completa das 19 linhas inter/Caminha está no histórico do repositório; abaixo
ficam as linhas municipais e de Melgaço (dias detalhados em `raw/classification.csv` e
`routes.txt`).

#### Arcos de Valdevez (13 linhas)

| ID | Linha | Operador | PDF | Viagens |
|---|---|---|---|---:|
| ARV_01 | Circulações Feira – Arcos de Valdevez | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 8 |
| ARV_02 | Eiras – Aguiã – Arcos de Valdevez | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 4 |
| ARV_03 | Eiras – Extremo - Arcos de Valdevez | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 4 |
| ARV_04 | Ermelo – Arcos de Valdevez | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 4 |
| ARV_05 | Miranda – Arcos de Valdevez | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 2 |
| ARV_06 | Padroso - Arcos de Valdevez | Salvador Alves Pereira & Filhos, Lda. | v02 2026-03-17 | 2 |
| ARV_07 | Sistelo – Arcos de Valdevez | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 4 |
| ARV_08 | Soajo – Arcos de Valdevez | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 4 |
| ARV_09 | Távora - Arcos de Valdevez | Salvador Alves Pereira & Filhos, Lda. | v02 2026-03-17 | 4 |
| ARV_10 | Travassos – Arcos de Valdevez | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 2 |
| ARV_11 | Vilarinho de Souto – Arcos de Valdevez | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 2 |
| ARV_12 | Arcos de Valdevez – Giela – Sabadim | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 + AVIC 2026-12-30 | 2 |
| ARV_13 | Arcos de Valdevez – Prozelo – Sabadim | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 + AVIC 2026-12-30 | 2 |

`ARV_12` e `ARV_13` foram acrescentadas no fim da numeração para preservar os IDs
existentes. Os PDFs da CIM só indicam “Arcos–Giela–Sabadim 07:40 / Sabadim–Giela–Arcos
17:15” e “Arcos–Prozelo–Sabadim 07:40 / Sabadim–Prozelo–Arcos 17:15”, sem paragens
intermédias nem horas de chegada. Completaram-se com as páginas públicas de horários da
AVIC (recolha 2026-12-30, `raw/avic/`), que dão, em dias úteis do período escolar:

- Giela: ida Arcos 07:40 → Giela 08:05 → Sabadim 08:30; volta Sabadim 17:10 → Giela
  17:35 → Arcos 17:50;
- Prozelo: ida Arcos 07:40 → Prozelo 08:05 → Sabadim 08:30; volta Sabadim 17:10 →
  Prozelo 17:35 → Arcos 18:00.

**Discrepância documentada:** o PDF da CIM imprime a partida da volta às 17:15, enquanto
a página atual da AVIC indica 17:10 (com chegada a Arcos às 17:50/18:00); adotaram-se as
horas detalhadas da AVIC.

#### Monção (9 linhas)

| ID | Linha | Operador | PDF | Viagens |
|---|---|---|---|---:|
| MON_01 | Albergaria - Tangil | Auto Viação Melgaço, Lda. | v01 2025-10-20 | 2 |
| MON_02 | Anhões - Monção | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 4 |
| MON_03 | Cavenca - Monção | Auto Viação Melgaço, Lda. | v01 2025-10-20 | 4 |
| MON_04 | Cortes - Monção | Auto Viação Melgaço, Lda. | v01 2025-10-20 | 2 |
| MON_05 | Extremo – Monção | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 4 |
| MON_06 | Gondomil - Monção | Auto Viação Melgaço, Lda. | v01 2025-10-20 | 4 |
| MON_07 | Portela de Alvite - Monção | Auto Viação Melgaço, Lda. | v01 2025-10-20 | 4 |
| MON_08 | Tangil - Monção | Auto Viação Melgaço, Lda. | v01 2025-10-20 | 4 |
| MON_09 | Trute – Pias – Monção | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 6 |

#### Paredes de Coura (5 linhas)

| ID | Linha | Operador | PDF | Viagens |
|---|---|---|---|---:|
| PDC_01 | Cerdeira – Paredes de Coura | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 6 |
| PDC_02 | Parada – Vascões – Paredes de Coura | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 3 |
| PDC_03 | Rubiães - Infesta - Paredes de Coura | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 4 |
| PDC_04 | S. Martinho de Coura - Paredes de Coura | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 5 |
| PDC_05 | Sobreiro - Paredes de Coura | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 4 |

#### Ponte da Barca (7 linhas)

| ID | Linha | Operador | PDF | Viagens |
|---|---|---|---|---:|
| PDB_01 | Azias – Ponte da Barca | Barquense- Agência de Viagens e Turismo, Lda. | v01 2025-10-20 | 7 |
| PDB_02 | Fonte Coberta – Ponte da Barca | Salvador Alves Pereira & Filhos, Lda. | v03 2026-11-09 | 4 |
| PDB_03 | Lavradas – Ponte da Barca | Barquense- Agência de Viagens e Turismo, Lda. | v01 2025-10-20 | 6 |
| PDB_04 | Lindoso – Ponte da Barca | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 6 |
| PDB_05 | Lourido – Ponte da Barca | Barquense- Agência de Viagens e Turismo, Lda. | v01 2025-10-20 | 7 |
| PDB_06 | Porto Bom – Ponte da Barca | Salvador Alves Pereira & Filhos, Lda. | v01 2025-10-20 | 6 |
| PDB_07 | Vila Nova de Muía – Ponte da Barca | Barquense- Agência de Viagens e Turismo, Lda. | v01 2025-10-20 | 6 |

#### Ponte de Lima (23 linhas)

| ID | Linha | Operador | PDF | Viagens |
|---|---|---|---|---:|
| PDL_01 | Arcozelo (EBS) – Refóios | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 3 |
| PDL_02 | Ardegão – S. Julião de Freixo (Escola) | Minho Bus-Transportes do Minho, Sociedade Unipessoal Lda. | v01 2025-10-20 | 4 |
| PDL_03 | Cadém – S. Julião de Freixo (Escola) | Transdev Norte, S.A. | v01 2025-10-20 | 4 |
| PDL_04 | Estorãos – Ponte de Lima | Auto Viação do Minho, Lda. | v02 2026-03-17 | 6 |
| PDL_05 | Facha – Ponte de Lima | Transcunha - Transportes Rodoviários de Viana, Lda | v01 2026-03-30 | 6 |
| PDL_06 | Felgueiras – Refoios – Arcozelo (EBS) – Ponte de Lima | Operador não indicado no PDF | s/d | 4 |
| PDL_07 | Fontão – Lanheses | Auto Viação do Minho, Lda. | v01 2026-03-30 | 3 |
| PDL_08 | Fontão – Ponte de Lima | Ovnitur - Viagens e Turismo, S.A. | v01 2025-10-20 | 8 |
| PDL_09 | Fornelos – Ponte de Lima | Esteves, Braga & Andreia, Lda. | v01 2025-10-20 | 7 |
| PDL_10 | Freixo (por Rebordões) – Ponte de Lima | Minho Bus-Transportes do Minho, Sociedade Unipessoal Lda. | v01 2025-10-20 | 15 |
| PDL_11 | Gondufe – Ponte de Lima | Minho Bus-Transportes do Minho, Sociedade Unipessoal Lda. | v01 2025-10-20 | 7 |
| PDL_12 | Labruja – Ponte de Lima | Transdev Norte, S.A. | v01 2025-10-20 | 7 |
| PDL_13 | Poiares – S. Julião de Freixo (Escola) | Minho Bus-Transportes do Minho, Sociedade Unipessoal Lda. | v01 2025-10-20 | 3 |
| PDL_14 | Mato (por Calvelo e Rebordões) – Ponte de Lima | Transdev Norte, S.A. | v01 2025-10-20 | 9 |
| PDL_15 | Rebordões Souto – Ponte de Lima | Ovnitur - Viagens e Turismo, S.A. | v01 2025-10-20 | 7 |
| PDL_16 | Refóios – Ponte de Lima | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 5 |
| PDL_17 | Ribeira – Ponte de Lima | Ovnitur - Viagens e Turismo, S.A. | v01 2025-10-20 | 7 |
| PDL_18 | Rio Mau – Ponte de Lima | Esteves, Braga & Andreia, Lda. | v01 2025-10-20 | 6 |
| PDL_19 | S. Julião de Freixo (Escola) – Cabaços e Fojo Lobal | Minho Bus-Transportes do Minho, Sociedade Unipessoal Lda. | v01 2025-10-20 | 1 |
| PDL_20 | S. Julião de Freixo (Escola) – Vitorino de Piães | Minho Bus-Transportes do Minho, Sociedade Unipessoal Lda. | v01 2025-10-20 | 3 |
| PDL_21 | Serdedelo – Ponte de Lima | Transcunha - Transportes Rodoviários de Viana, Lda | v01 2026-03-30 | 6 |
| PDL_22 | Vila Chã – Ponte de Lima | Transcunha - Transportes Rodoviários de Viana, Lda | v01 2026-03-30 | 5 |
| PDL_23 | Vilar do Monte – Ponte de Lima | Auto Viação do Minho, Lda. | v02 2026-03-17 | 6 |

`PDL_06` não indica versão/data/operador no PDF (operador preenchido como “Operador não
indicado no PDF”). `PDL_14` tem título “LINHA INTERMUNICIPAL” no PDF mas está na página
municipal de Ponte de Lima.

#### Valença (6 linhas)

| ID | Linha | Operador | PDF | Viagens |
|---|---|---|---|---:|
| VAL_01 | Cerdal - Passos - Valença | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 5 |
| VAL_02 | Fontoura - Valença | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 7 |
| VAL_03 | Cerdal (Gondelim) - Valença | Empresa de Transportes Courense, Lda. | v02 2026-11-27 | 5 |
| VAL_04 | S. Bento da Lagoa - Valença | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 5 |
| VAL_05 | S. Pedro da Torre - Valença | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 3 |
| VAL_06 | Sanfins - Valença | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 5 |

#### Viana do Castelo (14 linhas — municipais/freguesia, não TUViana)

| ID | Linha | Operador | PDF | Viagens |
|---|---|---|---|---:|
| VCT_01 | Afife – Viana do Castelo | Empresa de Transportes Courense, Lda. | v01 2026-03-16 | 4 |
| VCT_02 | Alvarães – Viana do Castelo (via Z.I. S. Romão) | Auto Viação do Minho, Lda. | v01 2025-10-20 | 1 |
| VCT_03 | Castelo do Neiva – Viana do Castelo | Auto Viação do Minho, Lda. | v03 2025-11-10 | 22 |
| VCT_04 | Deocriste – Viana do Castelo | Transcunha - Transportes Rodoviários de Viana, Lda | v01 2026-03-30 | 5 |
| VCT_05 | Escola de Barroselas | Auto Viação do Minho, Lda. | v02 2026-03-16 | 2 |
| VCT_06 | Escola de Castelo do Neiva | Auto Viação do Minho, Lda. | v02 2026-03-16 | 2 |
| VCT_07 | Escola de Monte da Ola | Auto Viação do Minho, Lda. | v02 2026-03-16 | 2 |
| VCT_08 | Forjães – Viana do Castelo | Auto Viação do Minho, Lda. | v02 2025-11-05 | 12 |
| VCT_09 | Fragoso – Viana do Castelo | Auto Viação do Minho, Lda. | v01 2025-10-20 | 10 |
| VCT_10 | Geraz do Lima – Lanheses | Transcunha - Transportes Rodoviários de Viana, Lda | v01 2026-03-30 | 5 |
| VCT_11 | Geraz do Lima – Viana do Castelo | Transcunha - Transportes Rodoviários de Viana, Lda | v01 2026-03-30 | 5 |
| VCT_12 | Nogueira – Viana do Castelo | Auto Viação do Minho, Lda. | v01 2026-03-30 | 8 |
| VCT_13 | Outeiro – Viana do Castelo | Transcunha - Transportes Rodoviários de Viana, Lda | v01 2026-03-30 | 8 |
| VCT_14 | Portela de Susã – Viana do Castelo | Auto Viação do Minho, Lda. | v01 2025-10-20 | 8 |

VCT_05, VCT_06 e VCT_07 (escolas): convertidas as viagens de ida para a escola; os PDFs
atuais da CIM (versão 02, 2026-03-16) indicam apenas horas de “Saídas Escola” por dia
semana, sem destino/paragens/horas de chegada. Reverificado a 2026-12-30 na página da
CIM (versão 02 inalterada; os PDFs antigos versão 01, 2025-10-20, de Barroselas e
Castelo do Neiva também só tinham `Saídas Escola`), no catálogo da AVIC (não publica
estas linhas), no site da Auto Viação do Minho (`avminho.pt`: só lista as suas 10
carreiras, sem estas três linhas escolares), em `transportesviana.pt` (o bundle JS só
tem a rede urbana TuViana, linhas 1/2/4/6–14, sem estas linhas) e no aviso de
transportes escolares do Agrupamento de Escolas de Barroselas para 2026/2027
(2026-09-10). O plano municipal de transportes escolares 2021/2022 (anexos da CM Viana,
`file/3644`) tem quadros antigos com “Saídas da Escola” e “voltas completas” sem horas
de chegada e com horários diferentes dos atuais; o plano de 2026/2027 não foi publicado
(não transcrito na ata da CM de 2026-10-27, arquivado). O aviso do AEB 2026/2027 só dá
horas de saída da escola (13:40, 17:10 exceto 4.ª feira, 18:05 exceto 4.ª feira), sem
destino/paragens/chegada, e diverge do PDF da CIM (18:40 às 2.ª/3.ª/5.ª feira e 17:10
exceto 4.ª feira); as horas de ida do aviso também diferem pontualmente do PDF da CIM
(ex.: Alvas 07:40 vs 07:15; Mujães 08:05 vs 08:00). Sem destino/paragens/horas de
chegada oficiais atuais para os regressos, essas viagens continuam sem modelação (não se
inventam horários). Transcrição literal e fontes em `raw/viana_escolas_verificacao.md`.

#### Vila Nova de Cerveira (3 linhas)

| ID | Linha | Operador | PDF | Viagens |
|---|---|---|---|---:|
| VNC_01 | Cornes - Vila Nova Cerveira | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 3 |
| VNC_02 | Sapardos - Vila Nova Cerveira | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 3 |
| VNC_03 | Vila Meã – Vila Nova de Cerveira | Empresa de Transportes Courense, Lda. | v01 2025-10-20 | 3 |

#### Melgaço — fonte adicional do portal municipal (3 linhas)

| ID | Linha | Operador | PDF | Viagens |
|---|---|---|---|---:|
| MEL_01 | São Gregório – Melgaço | Transportes Santa Bárbara Lda | s/d 2026-11-06 | 2 |
| MEL_02 | Castro Laboreiro – Melgaço | Mobilytaxi Unipessoal Lda | s/d 2026-11-06 | 2 |
| MEL_03 | Penso – Melgaço | Autocarros do Município (Melgaço) | s/d 2026-11-06 | 3 |

Dias de Melgaço: dias úteis em período escolar + segundas e sextas em férias/pausas
letivas. No `MEL_03`, a chegada Melgaço→Penso é 18:15 em período escolar e 18:10 em
férias (viagens separadas). O PDF só dá paragens extremas.

## Calendários e validade

- `feed_start_date=20261229`, `feed_end_date=20271231` — **validade assumida** para a
  compilação, não declarada oficialmente. Versões/datas dos PDFs: entre 2025-03-30 e
  2026-11-27 (os 101 da CIM) e PDF de Melgaço criado a 2026-11-06.
- `calendar.txt` + `calendar_dates.txt` (exception_type=2) removem feriados nacionais
  portugueses no intervalo (Ano Novo, Sexta-feira Santa, Páscoa, 25 de Abril, 1 de Maio,
  10 de Junho, 15 de Agosto, 5 de Outubro, 1 de Novembro, 1 e 8 de Dezembro, Natal).
- **Período escolar:** aproximado como Seg–Sex em setembro–junho (removidos julho e
  agosto de 2027), sem calendário escolar oficial nem férias do Natal/Páscoa.
- **Fora do período escolar / férias escolares:** aproximado como julho–agosto.
  `Quartas-feiras em tempo de férias escolares` e `Quarta-feira de 15 em 15 dias`
  (Valença/Gondelim) foram modeladas como todas as quartas-feiras de julho/agosto — as
  semanas pares/ímpares não são indicadas no PDF.
- Regras especiais: `MWF_OUT+...`, `WED_OUT`, `MTTF` (Seg/Ter/Qui/Sex, sem 4.ª),
  `MTT` (Seg/Ter/Qui), `MON_WED`, `WD_NO_AUG`, `WD_NO_JULAUG`, `WD_CARNIVAL` (exclui
  3.ª feira de Carnaval 2027-02-09, 24 e 31 de dezembro), `MON_FRI_OUT` (Melgaço).
- **Castelo do Neiva–Viana** (VCT_03): o PDF não tem legenda para `a)`; assumido
  Seg–Sex excepto feriados.
- **Labruja** (PDL_12): `a)` “Segunda a sexta-feira, excepto julho e agosto” modelado
  sem julho/agosto e sem feriados; `b)` Seg–Sex todo o ano excepto feriados.
- Feriados municipais não são tratados. Shapes OSRM aproximados em `shapes.txt` (ver nota no início).

### Correcções de gralhas evidentes nos PDFs

Inter/Caminha (fase anterior): S. Martinho `13:35→16:35` (INTER_01); Âncora
`16:02→16:12` (INTER_03); Lanhelas `18:55→18:10` (INTER_05); Bárrio `14:04→14:40`
(INTER_11); S. M. Geraz do Lima `14:00→14:05` (INTER_12).

Municipais (registadas em `scripts/transcribe_municipal.py`):

- ARV_07 Sistelo: Couto `13:35→12:35` (volta); ARV_08 Soajo: Portela do Mezio
  `12:55→13:55`, Soajo `13:15→14:15`, Paradela `13:25→14:25`.
- PDB_03 Lavradas: ida a) 12:25 (`12:30..12:59` impressos com horas erradas); volta a)
  13:45 (horas impressas +1h; Bruzende 14:05).
- PDB_07 Vila Nova de Muía: ida b) Lages `15:55→12:55`, R. Francisco `14:00→13:00`,
  Fontes `14:35→13:05`; volta a) 13:45 (horas +1h a partir de Agr. Escolas).
- PDL_04 Estorãos: Lourinhal `13:50→14:00` (volta); PDL_07 Fontão–Lanheses: volta
  `14:39..14:55→13:39..13:55`; PDL_10 Freixo por Rebordões: `07:20→08:20` e
  `14:45→13:45` (volta b).
- VAL_01 Cerdal–Passos: Cristelo Covo `17:05→13:05`; VAL_02 Fontoura: S. Julião
  Alminhas `13:35→12:35`, S. Pedro da Torre `12:05→13:05`; VAL_04 S. Bento da Lagoa:
  Cerdal–Mira `00:00→12:50`.
- VCT_13 Outeiro: Valadares `14:45→12:45`; VCT_07 Escola Monte da Ola: Alvarães
  Cruzeiro `08:10→08:00`.
- Normalização de etiquetas com gralhas: `Cersal→Cerdal`, `Crsitelo→Cristelo`,
  `Terminar→Terminal`, `Cento de Emprego→Centro de Emprego`, `Grouvelas→Grovelas`,
  `Portela de Suzã→Portela de Susã`, além de variantes `S. Julião Freixo→S. Julião de
  Freixo`, `Agrup. Escola→Agr. Escolas Ponte da Barca`, etc.
- **PDL_04 Estorãos**: a paragem `Escola Arcozelo` tem marca `b)` “vai à escola de
  Arcozelo apenas em período escolar”; a condição não foi modelada em separado (a
  paragem aparece em todas as viagens `a)`).
- **VCT_05/06/07**: viagens “Saídas Escola” não modeladas por falta de destino/paragens/horas de chegada nas fontes oficiais atuais (ver acima).
- **Arcos**: 2 PDFs sem paragens/hora de chegada não convertidos (ver acima).
- **Valença/Gondelim**: legenda `c)` de 15 em 15 dias fora do período escolar
  aproximada a todas as quartas-feiras de julho/agosto.

## Paragens e geocodificação

- **405 paragens** no feed completo (358 no municipal + 76 no inter, com 29 partilhadas);
  322 paragens municipais novas geocodificadas por Nominatim/OSM, com cache em
  `raw/geocode_cache.json` e 1 req/s (Giela e Prozelo geocodificadas em 2026-12-30 para
  ARV_12/ARV_13). Reutilizaram-se paragens existentes quando o nome
  e o local coincidem (ex.: `Ponte de Lima`, `Valença`, `Monção`, `Viana do Castelo`,
  `Friestas`, `Ganfei`, `Albergaria`, `Barbeita`, `Valinha`, `Refóios`, `Reboreda`,
  `Bravães`, `Arão`). `Gondomil` é partilhada entre Monção e Valença.
- **Sem coordenadas oficiais de paragem.** Muitas são o centro da localidade, não a
  paragem exacta. 62 paragens municipais não têm resultado Nominatim directo:
  - 59 foram interpoladas entre as paragens vizinhas da mesma viagem e marcadas em
    `stop_desc` como `APROXIMADO` (`data/stops_coords_municipal.json`, origem
    `approx:neighbor`);
  - 3 têm coordenadas manuais aproximadas: `Valença - EB23/S` (escola sem OSM; aproximada
    na vila), `Escola C+S (Castelo do Neiva)` (aproximada no centro de Castelo do Neiva),
    `Urgeira (Escola Superior)` (Escola Superior de Ciências Empresariais de Valença).
  - `Rio Mau` (PDL_18) foi geocodificado como Rio Mau (Vila Verde), concelho vizinho,
    por não existir Rio Mau em Ponte de Lima no OSM; `Forjães` (Esposende) e `Fragoso`
    (Barcelos) também ficam em concelhos vizinhos (rotas municipais de Viana que chegam
    lá). `Estorãos`, `Facha (Casal/Caseiros/Trás-o-rio)`, `Fontão`, entre outros,
    partilham coordenadas aproximadas (avisos `stops_too_close` documentados).
- Antigas paragens inter/Caminha mantêm as coordenadas da fase anterior
  (`data/stops_coords.json`).

## Limitações e o que falta

1. **3 escolas de Viana** (VCT_05/06/07): viagens de regresso (“Saídas Escola”) não
   convertidas por falta de destino/paragens/horas de chegada nas fontes oficiais atuais.
   Revistos a 2026-12-30 os PDFs CIM v02/v01, o plano municipal 2021/2022 (antigo e só
   com partidas), o aviso do AEB 2026/2027 (só partidas, diverge da CIM), a AVIC,
   `avminho.pt` e `transportesviana.pt` (TuViana); nenhum publica o regresso detalhado
   atual (`raw/viana_escolas_verificacao.md`).
2. **Arcos de Valdevez (Giela–Sabadim, Prozelo–Sabadim):** completadas com a AVIC, mas
   os PDFs da CIM continuam a indicar a volta às 17:15; a AVIC indica 17:10 (adotado) e
   as paragens intermédias/chegadas vêm só da página da AVIC, não dos PDFs da CIM.
3. **Horários escolares:** calendário escolar aproximado (set–jun; férias de Natal/Páscoa
   não distinguidas); pode haver dias a mais/menos. Serviços “fora do período escolar”
   limitados a julho/agosto; `c)` de 15 em 15 dias aproximado.
4. **Coordenadas:** sem pontos oficiais de paragem; 62 sem resultado Nominatim directo
   (59 interpoladas, 3 manuais; marcadas como aproximadas); várias partilham coordenadas aproximadas
   (`stops_too_close`). Sem `shapes.txt`, tempo real, tarifas ou acessibilidade.
5. **PDFs com gralhas:** correções acima são interpretações documentadas; os PDFs
   originais ficam em `pdf/` para auditoria.
6. **Melgaço:** só convertidas as 3 carreiras municipais; PDF só dá origem/destino e
   partida/chegada (sem paragens intermédias); a imagem de set/2026 tem horários
   diferentes e não foi usada; intermunicipais/expressos fora do âmbito.
7. **TUViana:** rede urbana de Viana do Castelo não foi duplicada; os 14 PDFs de Viana
   são linhas municipais/freguesia e escolares.
8. **Estado:** compilação pessoal não oficial, não validada pela CIM, municípios ou
   operadores.

## Licença e atribuição

- Os horários PDF são informação pública ao passageiro publicada pela **CIM Alto Minho**,
  pelo **Município de Melgaço** e pelos municípios/operadores indicados em cada PDF; os
  PDFs originais mantêm os direitos dos respectivos autores. As páginas de horários da
  **AVIC** usadas para completar ARV_12/ARV_13 são informação pública ao passageiro do
  operador/grupo AVIC; também não foi identificada licença aberta explícita. Não há
  licença aberta explícita identificada para os PDFs.
- Esta compilação GTFS é **pessoal e não oficial**, sem garantia; deve ser redistribuída
  com atribuição a `cim-altominho.pt`, ao município de Melgaço e aos
  operadores/municípios. `feed_info.txt` e `attributions.txt` apontam para
  <https://www.cim-altominho.pt/pt/transportes-publicos/>, listam os operadores e os
  municípios abrangidos.
- Coordenadas: © OpenStreetMap contributors, dados ODbL (Nominatim); cache em
  `raw/geocode_cache.json`.

## Reprodução

```bash
python3 scripts/fetch_site.py          # descarrega páginas e 101 PDFs da CIM (se necessário)
python3 scripts/parse_pdfs.py          # tabelas dos PDFs municipais via pdftotext -bbox
python3 scripts/transcribe_municipal.py# transpõe tabelas + correções + AVIC (Arcos) -> data/municipal_routes.json
python3 scripts/geocode_municipal.py   # geocodifica paragens novas (cache Nominatim, 1 req/s)
python3 scripts/build_gtfs.py          # gera todos os feeds em gtfs/*.zip
./scripts/validate_all.sh              # valida todos os zips (MobilityData 9.0.1, -c PT)
python3 scripts/classify.py            # actualiza raw/classification.{csv,json}
```
