# GTFS pessoal não oficial — MUV Viseu (24 linhas, operador Berrelhas)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`/`routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 153 sequências únicas de paragens e atribuído em `trips.txt`: 153 shapes, 53893 pontos, 489 viagens; 0 fallbacks OSRM. Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `missing_feed_contact_email_and_url` (1), `mixed_case_recommended_field` (433)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
Compilação pessoal, **não oficial**, de um feed GTFS do transporte urbano/concelhio do
MUV — Mobilidade Urbana de Viseu, construída a partir dos horários oficiais em vigor
desde **1 de dezembro de 2026** (recolha em **29 de dezembro de 2026**).

- Feed: `muv-viseu.zip` (GTFS estático, ficheiros na raiz)
- Ficheiros de trabalho: `gtfs/`, `raw/`, `scripts/`
- Validador: MobilityData `gtfs-validator` 9.0.1, `-c PT` → **0 erros**

## Fonte dos dados

### Horários (fonte primária)

- Câmara Municipal de Viseu — página *Mobilidade urbana e estacionamento › Tarifários e horários*:
  <https://www.cm-viseu.pt/pt/areas-servicos/mobilidade-urbana-estacionamento/tarifarios-e-horarios>
- PDFs oficiais por linha, versão completa (`raw/pdfs/completa/`), e versão reduzida A5
  (`raw/pdfs/reduzida/`, usada para os marcadores A/B do fim de semana dos circuitos C1/C2).
  Todos indicam expressamente «Em vigor a partir de 1 de dezembro de 2026».
- Foram usados os 25 PDFs completos: C1, C2, 01, 02, 03, 04 (circuitos 1 e 2), 05, 06, 07,
  08, 09, 11, 12, 12 variante, 13, 14, 15, 16, 16 variante, 17, 18, 19, 20, 21.
  A API pública não tem linha separada para a variante da 16; essas 2 viagens diárias
  foram integradas na rota `L16` (ver Limitações). A variante da 12 (`12V`) é rota própria.
- Tarifário oficial também descarregado (`raw/pdfs/web_tarifario_muv_2026.pdf`), mas não
  convertido para `fares.txt` (fora do âmbito desta compilação).

### API MUV (paragens/coordenadas e identificação das linhas)

- Linhas activas:
  `GET https://muv.pt/publictransportation/public/publictransportationline/simple/sortedbylinenr?archived=false&page=0&size=2000&path=true&language=pt`
- Registo de paragens (853 activas, 21 arquivadas):
  `GET https://muv.pt/publictransportation/public/publictransportationstop?archived=false&page=0&size=2000&language=pt`
- Detalhe por linha (`?stophours=true&language=pt`) descarregado para referência em
  `raw/lines/`, mas **não usado para os horários**: o detalhe da API está datado de
  2025-07-01 em quase todas as linhas (a L1 em 2026-09-17 e LC1/LC2 em setembro de 2026)
  e a L2 vem vazia; os PDFs de dezembro de 2026 são mais recentes e foram priorizados.
  As coordenadas das paragens existentes vieram do registo global de paragens da API
  (828 paragens usadas no feed).

### Coordenadas de paragens novas/em falta na API

Os PDFs de dezembro de 2026 incluem 31 paragens que não existem (ou têm outro nome) no
registo da API. Os nomes e coordenadas estão documentados par a par em
`scripts/stop_overrides.json` e em `stop_desc` no `stops.txt`:

- 8 rótulos reutilizam paragens oficiais da API por correspondência de nome/typo
  (`Carragosela - Centro 1`, `Cavernães - Alvelos 1`, `Cavernães - Bairo Corvos 1`,
  `Centro de Saúde 3`, `Estrada de Nelas - Teivas 2`, `Portela - Prof José Miguel 1`,
  `Rebordinho - Vale Lajes 1`, `São Cosmado`).
- 31 paragens novas: 12 com coordenadas directas de paragens/POI/localidades do
  OpenStreetMap (bus_stops com o mesmo nome, `Escola Básica n.º 2 de Mundão`,
  `Urbanização Colina Verde`, `Pindelo`, `Vilarinho`, `Sanguinhedo das Maçãs`, etc.) e
  19 estimadas/interpoladas ao longo da estrada ou com base em ruas/moradas OSM
  (ex.: `José F. Assunção 1/2/3`, `Estrada Rebordinho 5/6`, `M600`, `Vilar`,
  `Mundão - Rua Nascente 2/3`, `Mundão - Rua das Aveleiras 1/2`).
  Essas 19 coordenadas são aproximadas (não há paragem mapeada na API nem no OSM).

## Método

1. **Extracção rigorosa dos PDFs** (`scripts/parse_pdfs.py`):
   - Labels das paragens lidos da linha de texto (`pdftotext -layout`).
   - Cada hora/`–` é mapeado à sua coluna pela coordenada X (`pdftotext -bbox-layout`),
     o que trata correctamente células em branco (paragem não servida / fim de percurso),
     símbolos `–` e matrizes de várias páginas.
   - PDFs de duas colunas lado a lado (`12V`, `16V`): cada bloco é lido em separado e as
     colunas homólogas dos dois blocos são alinhadas (viagens que atravessam os dois
     blocos, ex.: `PINDELO → Escola → …`).
   - `LC1` e `LC2`: dias úteis em duas páginas (partidas 1–20 e 21–39, somadas) e fim de
     semana separado em **Sábados** e **Domingos/Feriados** conforme os marcadores
     `A`/`B` da versão reduzida (Sábado: 17 partidas; Domingo/Feriado: 11 partidas).
   - Dias úteis = segunda a sexta; Sábados = sábado; Domingos e Feriados conforme a nota
     dos PDFs (inclui terça-feira de Carnaval e 2.ª feira de Páscoa).
2. **Paragens e rotas** (`scripts/build_gtfs.py`): correspondência por nome normalizado
   (sem acentos/espaços) com o registo da API + `scripts/stop_overrides.json` para
   alias/paragens novas. 24 rotas (as 24 linhas activas da API; `L16V` fundida em `L16`,
   `12V` rota própria).
3. **Calendário** (`calendar.txt` + `calendar_dates.txt`): 3 serviços base
   (`MUV_UTEIS` seg–sex, `MUV_SAB` sábado, `MUV_DOM_FER` domingo) e excepções nos
   feriados nacionais portugueses, terça-feira de Carnaval, Segunda-feira de Páscoa e
   feriado municipal de Viseu (21 de setembro), em que o serviço de dias úteis/sábado é
   substituído por `MUV_DOM_FER`.
4. **Correcção de gralhas dos PDFs**: 20 horas oficialmente não-monótonas em 7 linhas
   foram ajustadas ao mínimo (gralhas de hora ±1h/±10h ou fixação ao vizinho), sem
   inventar viagens; lista completa em `raw/build_meta.json` (`repairs`) e resumo abaixo.
5. **Validação** com MobilityData 9.0.1.

## Validade

- `feed_start_date` / início dos serviços: **2026-12-01** (data em que os PDFs entram em vigor).
- `feed_end_date` / fim dos serviços: **2027-12-31** (data-limite assumida; os PDFs não
  indicam fim de validade — actualizar quando saírem novos horários).
- `agency_timezone`: `Europe/Lisbon`.

## Contagens

| Ficheiro | Registos |
|---|---:|
| agency.txt | 1 agência |
| routes.txt | 24 rotas |
| stops.txt | 859 paragens (828 da API + 31 novas) |
| trips.txt | 489 viagens |
| stop_times.txt | 24 859 paragens de viagem |
| calendar.txt | 3 serviços |
| calendar_dates.txt | 32 excepções (16 datas) |
| feed_info.txt | 1 |
| attributions.txt | 3 |

Viagens por linha (Dias úteis / Sábados / Domingos e feriados):

| Linha | API id | Úteis | Sáb. | Dom./Fer. | Total |
|---|---:|---:|---:|---:|---:|
| LC1 | 23 | 39 | 17 | 11 | 67 |
| LC2 | 24 | 39 | 17 | 11 | 67 |
| L1 | 36 | 13 | 5 | 4 | 22 |
| L2 | 2 | 9 | 4 | 3 | 16 |
| L3 | 3 | 11 | 3 | 3 | 17 |
| L4-I (Circuito 1) | 4 | 7 | 3 | 3 | 13 |
| L4-II (Circuito 2) | 5 | 9 | – | – | 9 |
| L5 | 6 | 11 | 3 | 3 | 17 |
| L6 | 7 | 11 | 3 | 3 | 17 |
| L7 | 8 | 8 | 3 | 4 | 15 |
| L8 | 9 | 13 | 4 | 3 | 20 |
| L9 | 10 | 13 | 3 | 3 | 19 |
| L11 | 12 | 12 | 3 | 3 | 18 |
| L12 | 13 | 9 | 3 | 3 | 15 |
| 12V (variante) | 30 | 3 | – | – | 3 |
| L13 | 14 | 14 | 4 | 3 | 21 |
| L14 | 15 | 8 | 3 | 3 | 14 |
| L15 | 16 | 11 | 3 | 3 | 17 |
| L16 | 17 | 9 | 4 | 3 | 16 |
| L16V (variante, fundida em L16) | 17 | 2 | – | – | 2 |
| L17 | 18 | 11 | 3 | 3 | 17 |
| L18 | 19 | 11 | 3 | 3 | 17 |
| L19 | 20 | 12 | 3 | 3 | 18 |
| L20 | 21 | 7 | 3 | 3 | 13 |
| L21 | 22 | 13 | 3 | 3 | 19 |
| **Total** | | | | | **489** |

Nota: não existe linha 10 na API nem nos PDFs (a numeração salta de 9 para 11).

## Validação (MobilityData gtfs-validator 9.0.1)

Comando usado:

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i muv-viseu.zip -o /tmp/val_muv -c PT
```

Resultado (29 dez 2026): **0 erros**. Relatório guardado em
`raw/validation_report.json` / `raw/validation_report.html`.

Avisos/informações (não bloqueantes):

- `missing_feed_contact_email_and_url` (1): feed pessoal sem contacto público próprio.
- `missing_recommended_file` (1): sem `shapes.txt` (ficheiro opcional; `shapes` não incluído).
- `mixed_case_recommended_field` (433 `stop_name`): nomes oficiais com acrónimos
  (`COMV`, `IPV`, `PIC`, `EN2`, …) e algumas formas maiúsculas da API.
- `INFO too_many_consecutive_stop_times_with_same_time` (1): viagem `MUV_L14_SAB_01`
  com vários horários iguais às 08:20 após correcção de monotonicidade (ver Limitações).

## Limitações

- **Todas as 24 linhas têm viagens extraídas dos PDFs oficiais**; nenhuma linha ficou
  sem viagens. Ainda assim, há correcções/estimativas:
  - **Gralhas de horário nos PDFs oficiais** (20 correcções em L6, L7, L12, L13, L14,
    L20, L21; ex.: L6 sáb. `19:32→18:22`; L12 útil `18:34→17:34`; L13 útil
    `09:17→19:17` e `20:20→19:20`; L21 útil `08:51→07:51`; L7 `Casal de Mundão - Centro 2`
    repetidamente 1 min antes da paragem anterior). A L14 (sábado) tem um bloco de horas
    oficialmente incoerente; a correcção mínima gera uma sequência de 08:20 repetida.
  - **Paragens novas de dez/2026 fora da API**: 31 paragens com coordenadas estimadas
    ou de OSM (19 estimadas/interpoladas; 12 directas de OSM). Ver
    `scripts/stop_overrides.json`.
  - **L16 variante**: as 2 viagens diárias da variante foram integradas na rota `L16`
    (a API não tem linha própria; o PDF é um folheto separado). A rota `L16` tem assim
    18 viagens úteis (9+4+3 da linha principal + 2 da variante) em vez de 16.
  - **12V**: rota própria `12V`, só dias úteis (3 viagens), conforme o PDF.
  - **L4-II**: só dias úteis (9 viagens); o PDF não apresenta sábados/domingos.
  - **C1/C2**: o fim de semana foi separado em Sábados (17 viagens) e Domingos/Feriados
    (11 viagens) com base na legenda A/B da versão reduzida.
  - **Shapes OSRM aproximados**: as geometrias de `pathDirection0` da API são antigas e não
    foram usadas; o feed é só de paragens/horários.
  - **Sem tarifas** (`fares.txt`): o tarifário oficial foi descarregado mas não
    convertido.
  - **Data de fim assumida** 2027-12-31; os PDFs não indicam o fim de validade.
  - **API desactualizada**: detalhe da L2 vazio e paragens/horários da API de 2025;
    os horários vêm exclusivamente dos PDFs de 2026-12-01.
  - `stop_times` usa `arrival_time = departure_time` (os PDFs dão uma única hora por
    paragem); não há tempos de passageiro/real-time, transferências, `frequencies` ou
    acessibilidade.

## Licença e atribuição

- Compilação pessoal **não oficial**, disponibilizada «tal como está», sem garantia e
  sem endosso da Câmara Municipal de Viseu, MUV ou Berrelhas. Não usar como única fonte
  para viagens críticas; confirmar sempre nos canais oficiais do MUV.
- Horários e informação de serviço: © Câmara Municipal de Viseu / MUV — Mobilidade
  Urbana de Viseu (operador Berrelhas); PDFs públicos consultados nas fontes acima.
- Coordenadas estimadas com base em OpenStreetMap: © contribuidores do OpenStreetMap,
  licença ODbL 1.0.
- Trabalho de compilação/scripts: licença CC BY 4.0, mantendo-se os direitos das
  fontes originais sobre os respectivos dados.

## Estrutura e reprodução

```text
muv-viseu/
├── muv-viseu.zip              # feed GTFS (só ficheiros GTFS na raiz)
├── gtfs/                      # ficheiros GTFS descomprimidos
├── raw/
│   ├── pdfs/                  # PDFs oficiais completos, reduzidos e tarifário
│   ├── txt/                   # pdftotext -layout de apoio
│   ├── lines.json, stops.json, stophourtypes.json, lines/
│   ├── parsed_schedules.json  # matrizes extraídas dos PDFs
│   ├── build_meta.json        # contagens, correcções, feriados
│   └── validation_report.*    # relatório MobilityData 9.0.1
└── scripts/
    ├── fetch_data.sh          # recolha API + PDFs
    ├── parse_pdfs.py          # extracção dos PDFs (bbox/layout)
    ├── stop_overrides.json    # aliases + 31 paragens novas e proveniência
    ├── build_gtfs.py          # construção do GTFS + zip
    └── validate_gtfs.sh       # validação MobilityData
```

Reproduzir (requer `curl`, `pdftotext`/poppler, Python 3 stdlib e Java + `gtfs-validator.jar`):

```bash
bash scripts/fetch_data.sh
python3 scripts/parse_pdfs.py
python3 scripts/build_gtfs.py
bash scripts/validate_gtfs.sh
```
