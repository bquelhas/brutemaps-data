# MobiViseuDãoLafões (VDL Mobilidade) — GTFS pessoal **não oficial** (recolha de 30/12/2026)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 738 sequências únicas de paragens e atribuído em `trips.txt`: 738 shapes, 257952 pontos, 1089 viagens; Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `stops_too_close` (3), `trip_coverage_not_active_for_next7_days` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
**Aviso importante:** este feed é uma **recolha pessoal, não oficial e não afiliada** da
informação pública ao passageiro da MobiViseuDãoLafões / VDL Mobilidade (Transdev) e da
CIM Viseu Dão Lafões. Não é produzido, validado nem endossado pelo operador, pela CIM ou
pela Eleven Systems. A informação horária pertence aos seus autores; foi recolhida para
uso pessoal a partir dos PDFs oficiais e da plataforma pública do operador. **Confirme a
autorização aplicável antes de redistribuir oficialmente** (site, app, API ou dados
abertos). Os PDFs originais estão em `raw/pdfs/` e os seus direitos continuam dos
respetivos titulares.

- **Data da recolha:** 30/12/2026
- **Fonte principal (horários):** índice oficial `https://vdl.elevensystems.pt/api/cms/Schedules/Career`
  (167 PDFs em `https://mobiviseudaolafoes.pt/downloads/schedules/<linha>.pdf`, edição de
  21/09/2026, "Este horário anula e substitui os anteriormente publicados")
- **Fonte principal (paragens/coordenadas):** API pública da plataforma de acompanhamento
  `https://vdl.elevensystems.pt/api/stops` (4 394 paragens) e `.../api/routes?active=false`
  (167 rotas, cores)
- **Validade modelada no feed:** `2026-12-30` a `2027-12-31` — decisão de modelação; os
  PDFs não indicam data de fim
- **Fuso:** `Europe/Lisbon`
- **Feed pronto a publicar:** `mobi-viseu-dl.zip`

## Resultado

- **167 rotas / 167 PDFs de horário** (todas as linhas do índice oficial, incluindo as
  25 circulares de um só sentido; as 81 rotas marcadas como ativas a 30/12/2026 e as
  restantes linhas escolares/sazonais).
- **1 089 viagens**, **2 712 paragens** (paragens físicas da API usadas após desambiguação
  por rota; 2 295 nomes normalizados únicos nos PDFs), **33 791 stop_times**.
- **39 códigos de serviço** (`calendar.txt` + 1 875 exceções em `calendar_dates.txt`).
- Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `shapes.txt` em falta,
  3 pares de paragens muito próximas, cobertura escolar só a partir de 04/01/2027;
  informação de intervalos letivos e de headsign de circular).

## Fontes e proveniência

- Índice CMS: `raw/cms_schedules.json` (167 registos com `id`, `nameShort`, `name`, `fileName`).
- PDFs: `raw/pdfs/<linha>.pdf` (167 ficheiros, ~23 MB, edição de 21/09/2026).
- Paragens/rotas: `raw/stops.json` (4 394 paragens com coordenadas), `raw/routes.json`
  (167 rotas/cores).
- Horários extraídos: `raw/parsed_schedules.json` (gerado por `scripts/parse_pdfs.py`).

### Nota sobre o "GTFS oficial" referido pela PAROU

A página da PAROU para a MobiViseuDãoLafões afirma que os horários vêm de "dados abertos
(GTFS), atualizados todos os dias". Em 30/12/2026 **não foi possível localizar qualquer
URL público de GTFS** da VDL/Transdev/CIM Viseu Dão Lafões: foram verificados o site
`mobiviseudaolafoes.pt` (incluindo `/Schedule`, `/Terms`, `/Privacy`, `robots.txt` e
caminhos comuns `/gtfs*`, `/downloads/gtfs*`), a API `vdl.elevensystems.pt/api/*`, o
portal de dados abertos `dadosabertos.cimvdl.pt` (0 conjuntos GTFS/mobilidade), o
NAP do IMT (`MultimodalSupplies/Search`, 241 fichas, nenhuma da VDL), o Transitous
(`feeds/pt.json`, sem VDL), a Mobility Database e o Transitland. O feed foi por isso
construído a partir do PDF oficial de cada linha e da API pública de paragens.

## Extração e método

1. **PDFs** (`scripts/parse_pdfs.py`, `pdftotext -bbox-layout`):
   - Os PDFs são gerados pela Eleven Systems com tabelas vectoriais em uma ou duas
     colunas (`IDA`/`VOLTA` lado a lado ou em páginas separadas, e continuações
     `(cont.)`).
   - As colunas foram obtidas pelos centros X dos códigos de serviço do cabeçalho; cada
     hora/`–` foi associada à coluna mais próxima; os nomes das paragens são as palavras
     à esquerda da primeira coluna; linhas de legenda/rodapé ignoradas.
   - Validação interna: 167/167 documentos, 309 secções, 1 089 colunas de viagem; nenhuma
     linha sem horas; nenhuma viagem com horas decrescentes.
2. **Paragens** (`scripts/build_gtfs.py`):
   - Os 2 295 nomes normalizados dos PDFs são associados à API `stops.json` (4 394
     paragens físicas; vários nomes repetem-se em sentidos ou locais diferentes).
   - Em cada secção de rota foi aplicada uma programação dinâmica para escolher, entre
     as paragens candidatas com o mesmo nome, aquela que minimiza a distância total
     entre paragens consecutivas (evita associar "Vilar (X)" ou "Casais" a outra
     localidade). O resultado são 2 712 paragens físicas distintas (algumas com o mesmo
     nome em sentidos opostos) — os `stop_id` são `VDL_<id da API>`.
   - **1 paragem** existe nos PDFs mas não na API: `Canas de Senhorim - Piscinas`
     (`VDL_NLS_1207_OSM`), coordenadas do nó OSM `12959827801` (ref `NLS_1207`, rede
     MobiViseuDãoLafões, `40.5062414, -7.8993244`). As restantes 2 294 paragens usam
     exactamente as coordenadas da API.
3. **Calendários:** códigos dos PDFs modelados com o calendário escolar oficial do
   continente (Despacho n.º 8368/2024, com a alteração do Despacho n.º 10430/2026):
   - `A-*` anual (ano inteiro), `E-*` escolar (dias letivos), `FE-*` férias escolares
     (dias úteis fora dos períodos letivos), `EIMP-*` meses ímpares (Jan/Mar/Mai/Set/Nov),
     `EPAR-*` meses pares (Fev/Abr/Jun/Out/Dez), `AGO-3` terças de agosto, `XAGO-U` dias
     úteis exceto agosto; sufixos `U`=seg–sex, `S`=sábado, `2`–`6`=2.ª–6.ª feira.
   - Início do 2.º período 04/01/2027, fim do 3.º período modelado até **11/06/2027**
     (último dia de 5.º–8.º/10.º anos; o 1.º ciclo continua até 30/06, não modelado em
     separado) e 1.º período de 2027/28 de 13/09 a 17/12/2027.
   - **Feriados nacionais** (ver `HOLIDAYS` no script) excluídos de todos os serviços;
     os PDFs não publicam serviço de domingos nem código de feriados (só `A-S` sábados),
     pelo que **não há viagens aos domingos** e os feriados em dia útil ficam sem serviço.
     Feriados municipais não foram modelados.
   - **Dias de mercado de Aguiar da Beira** (`A-MAGB`, `E-MAGB`, `E-XMAGB`, `FE-MAGB`, nas
     linhas 200 e 201): a fonte municipal indica feira quinzenal à segunda-feira; o feed
     assume o ciclo de 14 dias ancorado em **04/01/2027** (1.ª e 3.ª segunda-feira de cada
     quinzena) — verificado que o calendário público de feiras começa em 04/01/2027;
     é uma aproximação (a paridade exacta não vem no PDF).
   - `MAGB` aplicado só nas linhas 200/201; `E-XMAGB` nas segundas-feiras letivas que não
     são de mercado.
4. **Não modelado:** `shapes.txt`, tarifários (`fare_*`/`fares.txt`), tempos em tempo real,
   serviços flexíveis "IR e VIR", paragens sem horário publicado (os PDFs só listam as
   paragens servidas em cada viagem; não se inventaram horas em células `–`).

## Limitações e pressupostos

- Validade assumida (30/12/2026–31/12/2027) — os PDFs não têm data de fim; se o operador
  publicar novos PDFs, repetir a recolha.
- Cerca de 15% das paragens da API não são usadas por nenhum dos PDFs (2 712 de 4 394
  paragens físicas); não foram incluídas.
- O serviço escolar de 2027/28 só cobre o 1.º período (13/09–17/12/2027); o resto do ano
  letivo fica fora da janela.
- Não são modeladas alterações de feriados municipais (ex.: feriado de Viseu, 21/09, que
  aliás é servido pelo MUV e não pela VDL; feriados de Mangualde, Castro Daire, etc.).
- O `route_long_name` usa o título dos PDFs (ex.: "Carregal do Sal - Viseu via Nelas e
  Santar"); o `stop_name` usa o texto do PDF (com maiúsculas/minúsculas conforme o PDF,
  desambiguação por nome normalizado).

## Validação

```bash
java -jar /root/gtfs-validator.jar -i mobi-viseu-dl.zip -o validation -c PT
```

Relatório em `validation/report.json` (cópia em `validation_report.json`); MobilityData
`gtfs-validator` **9.0.1**, `-c PT`, **0 erros**. Avisos: `missing_recommended_file`
(`shapes.txt`), `stops_too_close` (3 pares de paragens no mesmo local), 
`trip_coverage_not_active_for_next7_days` (serviços escolares só arrancam a 04/01/2027);
informações: `big_gap_in_service` (85) e `trip_headsign_matches_intermediate_stop` (46,
circulares/paragens repetidas).

## Como actualizar

```bash
cd gtfs/mobi-viseu-dl
# 1. descarregar índice, PDFs, paragens e rotas (em /tmp ou na torre)
python3 scripts/parse_pdfs.py raw/pdfs raw/parsed_schedules.json
python3 scripts/build_gtfs.py
java -jar /root/gtfs-validator.jar -i mobi-viseu-dl.zip -o validation -c PT
```

Os scripts são autónomos (só `pdftotext` do Poppler e Python 3 stdlib).

## Licença

Recolha pessoal não oficial de informação pública ao passageiro (horários publicados em
`mobiviseudaolafoes.pt` e paragens da API `vdl.elevensystems.pt`). **Sem licença aberta
declarada**; não afiliada à VDL Mobilidade, Transdev, CIM Viseu Dão Lafões ou Eleven
Systems. Se o operador ou a CIM disponibilizar um GTFS oficial ou pedir a remoção, este
feed deve ser substituído/retirado.
