# Alentejo e Oeste — recolha pessoal não oficial de horários (29/12/2026)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 51 sequências únicas de paragens e atribuído em `trips.txt`: 51 shapes, 8424 pontos, 145 viagens; 0 fallbacks OSRM. 4 paragens aproximadas a mais de 300 m do traçado não foram inseridas (daí `stop_too_far_from_shape`). Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `stop_too_far_from_shape` (4), `trip_coverage_not_active_for_next7_days` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.

**Aviso:** esta pasta contém uma **recolha pessoal, não oficial e não publicada** de
informação pública ao passageiro (horários, paragens, percursos) de operadores
rodoviários do Alentejo. Não é produzida, validada nem endossada pelos operadores,
CIMs ou autoridades de transporte. Os dados e PDFs originais continuam propriedade
dos respetivos titulares; não foi encontrada licença aberta declarada em nenhuma
das fontes. **Confirme autorização antes de redistribuir/publicar** (app, site,
API, PR ou dados abertos). Nada foi publicado (R2, Drive, PR, etc.).

- **Data da recolha/verificação:** 29/12/2026
- **Fuso:** `Europe/Lisbon`
- **Janela modelada no feed:** `2026-12-29` a `2027-12-31` (o fim é uma decisão de
  modelação; as APIs/PDFs não publicam data de fim de vigência)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros em todos os
  9 zips**; avisos documentados em `validation/summary.txt` e abaixo
- **Nota:** os feeds `taa`, `averomar`, `trimbal`, `trevo` e `alentejo-sul` são da
  1.ª fase (mantidos sem alterações). A 2.ª fase (PDFs/dados restantes) acrescentou
  `smat-portalegre.zip`, `rodoviaria-alentejo.zip` e `oeste-tejo-rapidas.zip`.
  A 3.ª fase acrescentou o add-on `rodoviaria-alentejo-restantes.zip` com as 7
  linhas atuais restantes da Rodoviária do Alentejo (o `rodoviaria-alentejo.zip`
  publicado com 8902/8205/8975 ficou inalterado).
- **Pastas:** `scripts/` (recolha e construção), `raw/` (JSON/HTML/CSV/STePP de
  apoio), `pdf/` (PDFs originais de evidência), `out/` (zips GTFS), `validation/`
  (relatórios JSON/HTML do validador)

## 1. Resultado em resumo

Foi possível converter **4 operadores/redes com dados estruturados atuais** (APIs
públicas dos próprios sites) para **GTFS pessoal**, com paragens geocodificadas
(coordenadas fornecidas pelos próprios operadores), viagens, `stop_times`,
calendário e `feed_info`/`attributions` com aviso de recolha pessoal não oficial:

| Feed (`out/`) | Operador / âmbito | Rotas | Paragens | Viagens | `stop_times` | Serviços | Erros |
|---|---|---:|---:|---:|---:|---:|---:|
| `taa-gtfs-2026-12-29.zip` | TAA — Transportes do Alto Alentejo (Alto Alentejo) | 46 | 547 | 338 | 5 289 | 32 | **0** |
| `averomar-gtfs-2026-12-29.zip` | AVEROMAR — Transportes do Alentejo Litoral | 58 | 681 | 597 | 13 043 | 39 | **0** |
| `trimbal-gtfs-2026-12-29.zip` | TRIMBAL / ABA — Baixo Alentejo (CIMBAL) | 52 | 567 | 492 | 6 644 | 37 | **0** |
| `trevo-gtfs-2026-12-29.zip` | TREVO / TRE — urbanos de Évora | 13 | 300 | 358 | 12 719 | 3 | **0** |
| **`alentejo-sul-gtfs-2026-12-29.zip`** | **Combinação dos 4 operadores** | **169** | **2 095** | **1 785** | **37 695** | **111** | **0** |

### 1.1. 2.ª fase — PDFs/dados restantes (SMAT Portalegre, Rodoviária do Alentejo, Rápidas Oeste/Tejo)

| Feed (`out/`) | Operador / âmbito | Rotas | Paragens | Viagens | `stop_times` | Serviços | Erros |
|---|---|---:|---:|---:|---:|---:|---:|
| `smat-portalegre.zip` | SMAT Portalegre — urbanos, interurbanos (21/12/2026) e ligação à CP (15/09/2026) | 10 | 43 | 92 | 1 126 | 2 | **0** |
| `rodoviaria-alentejo.zip` | Rodoviária do Alentejo — linhas atuais 8902 (Évora–Setúbal, 16/08/2025), 8205 (Arraiolos–Évora, 09/11/2026), 8975 (Cabrela–Vendas Novas, 01/04/2025) | 3 | 17 | 37 | 222 | 8 | **0** |
| `rodoviaria-alentejo-restantes.zip` | **Add-on** Rodoviária do Alentejo — linhas atuais 8178 (Montemor-O-Novo–Mora, 15/07/2026), 8202 (Redondo–Reguengos de Monsaraz, 01/06/2026), 8919 (Avis–Évora, 30/09/2026), 8937 (Arraiolos–Vale do Pereiro, 01/11/2025), 8076 (Évora–Sabugueiro, 03/11/2025), 8146 (Évora–Viana do Alentejo, 06/06/2025), 8931 (Reguengos de Monsaraz–Vila Viçosa, 01/05/2025) | 7 | 51 | 145 | 749 | 23 | **0** |
| `oeste-tejo-rapidas.zip` | **Parcial**: RDO Rápida Verde/Azul/Rosa + RodoLezíria Rápida Laranja/Vermelha (PDFs oficiais 2026) | 5 | 31 | 220 | 1 352 | 3 | **0** |

**SMAT Portalegre (`smat-portalegre.zip`)** — transcrição verificada visualmente dos
PDFs atuais (`pdf/portalegre/`, renders a 400 dpi em `raw/portalegre/render/`,
OCR auxiliar em `raw/portalegre/ocr/` e imagens das tabelas em
`raw/portalegre/images/`). Inclui:
- **Urbanas (21/12/2026):** Carreira 13 (4 viagens úteis + 3 fim de
  semana/feriados), 2A (6+8 viagens úteis), 2 (21+15 úteis; 7+6 fim de
  semana/feriados) e 12 (2 viagens fim de semana/feriados); 10 rotas/20
  padrões no total com as interurbanas e CP.
- **Interurbanas (21/12/2026, dias úteis):** PTGI014 (2 viagens), PTGI015 (3
  padrões/viagens), PTGI016 (2+3), PTGI017 (1), PTGI018 (1).
- **Estação CP (15/09/2026):** 4 viagens úteis + 4 fins de semana/feriados;
  `Estação CP` tem `arrival_time` 10:40/13:35/… e `departure_time` 11:10/14:25/…
  (espera pelo comboio conforme PDF).
- **Omitido/limitações:** a `Linha Azul` (10 partidas úteis Hospital→Hospital
  com percurso indicado mas **sem horas intermédias nem de chegada**) não foi
  modelada para não inventar; a coluna `Esc. Sec. S. Lourenço` da Carreira 13 vem
  sempre `-` nos 4 horários e foi omitida (sem passagem horária publicada); a
  nota `a) Só vai ao Campus IPP nos sábados` (C2/C12 fim de semana) fica
  registada mas os horários de sábado/domingo são os da tabela única (não há
  horário dominical alternativo publicado); `tolerâncias` não modeladas em
  separado. Calendário: dias úteis Mon–Fri exceto feriados nacionais; fim de
  semana/feriados = Sáb/Dom + feriados nacionais. Coordenadas: 10 paragens
  SMAT/STePP 2024, restantes OSM/Nominatim + TAA/STePP; cada `stop_desc` indica a
  fonte (paragens rurais/ruas sem resultado exato marcadas como aproximadas).

**Rodoviária do Alentejo (`rodoviaria-alentejo.zip` + `rodoviaria-alentejo-restantes.zip`)** — PDFs em
`pdf/rodoviaria-alentejo/`:
- **Atuais identificados:** `rod_S319.pdf` (linha 8319, 01/06/2026),
  `rod_S923.pdf` (linha 8923, 01/09/2026), `rod_E902E.pdf` (linha 8902,
  16/08/2025), e ainda `rod_E919.pdf` (8919, 30/09/2026), `rod_E937.pdf` (8937,
  01/11/2025), `rod_E178.pdf` (8178, 15/07/2026), `rod_E202.pdf` (8202,
  01/06/2026), `rod_E076.pdf` (8076, 03/11/2025), `rod_E205.pdf` (8205,
  09/11/2026), `rod_E146A.pdf` (8146, 06/06/2025), `rod_E975.pdf` (8975,
  01/04/2025), `rod_E931.pdf` (8931, 01/05/2025) — os últimos descarregados do
  site atual em `raw/rodoviaria-alentejo/probe/` e copiados para `pdf/`.
- **Antigos (não usados):** `rod_P068.pdf` (17/09/2020), `rod_B956.pdf`
  (23/04/2021), `rod_E104.pdf` (01/09/2022); tabelas tarifárias `2027_tabela_*`.
- **`rodoviaria-alentejo.zip` (3 linhas, inalterado):** `8902 Évora–Setúbal`
  (26 viagens; `stop_times` extraídos de `pdftotext -bbox` por
  `scripts/extract_e902e.py`; notas a) não em Agosto, b) escolar, c) rápidos;
  viagens parciais e direções conforme tabela; tempos de passagem em falta/dashes
  omitidos, não inventados); `8205 Arraiolos–Évora (por Igrejinha)` (período
  escolar/não escolar; notas de feriado municipal de Évora 29/06 e 2.ª feira de
  Páscoa/3.ª feira de Carnaval no não escolar); `8975 Cabrela–Vendas Novas`
  (escolar/não escolar; nota 3.ª feira de Carnaval). Coordenadas: STePP
  Rodoviária do Alentejo (linhas 8902/8205/8975).
- **`rodoviaria-alentejo-restantes.zip` (add-on, 7 linhas):** transcrição
  verificada visualmente dos PDFs atuais (`pdftotext -bbox` + renders em
  `raw/rodoviaria-alentejo/render/` e texto em `raw/rodoviaria-alentejo/text/`;
  construção em `scripts/build_rodoviaria_alentejo_restantes.py`):
  - `8178 Montemor-O-Novo–Mora` (15 viagens; escolar/não escolar, quarta-feira
    parcial Brotas/Mora, anomalia da fonte documentada abaixo; feriado municipal
    de Montemor-o-Novo 8/março);
  - `8202 Redondo–Reguengos de Monsaraz` (8 viagens; 3+3 escolares e 2 não
    escolares 3.ª/5.ª feira; visitas repetidas a Montoito (Cruztº.) modeladas
    com o mesmo `stop_id`; feriado municipal de Reguengos 13/junho, que em 2027
    calha a domingo);
  - `8919 Avis–Évora` (10 viagens; escolar com esperas publicadas em Estremoz e
    Vila Viçosa, regresso parcial de quarta Vila Viçosa→Borba; não escolar
    exceto agosto e serviço reduzido de agosto com partidas/chegadas parciais em
    Cano; 2.ª feira de Páscoa e 3.ª de Carnaval);
  - `8937 Arraiolos–Vale do Pereiro (por Igrejinha)` (5 viagens; só período
    escolar, 2.ª–6.ª e coluna de regresso 2.ª/3.ª/5.ª/6.ª Igrejinha→Arraiolos
    como no PDF; feriado municipal de Arraiolos 5.ª Feira da Ascensão =
    06/05/2027);
  - `8076 Évora–Sabugueiro` (15 viagens; escolar/não escolar, viagens parciais,
    espera em Arraiolos na última viagem escolar de regresso; não escolar via
    Ilhas de Arraiolos sem horas publicadas para Ilhas; feriado de Arraiolos e
    nota Páscoa/Carnaval);
  - `8146 Évora–Viana do Alentejo` (53 viagens; 6+5 escolares por dia útil;
    não escolar com 3 colunas 2.ª/4.ª/6.ª e 6 colunas 3.ª/5.ª feira, ida e
    volta; feriado municipal de Viana do Alentejo 13/janeiro confirmado no site
    oficial do município e aplicado às colunas escolares marcadas b); viagens
    das 13:05/13:45 não em agosto nas não escolares; notas Páscoa/Carnaval);
  - `8931 Reguengos de Monsaraz–Vila Viçosa (por Montes Juntos)` (39 viagens;
    escolar por grupos 2.ª–3.ª / 4.ª / 5.ª–6.ª feira com 6/7/6 colunas na ida e
    6/5/6 na volta, incluindo viagens parciais e uma viagem extra de quarta
    Montes Juntos→Alandroal; não escolar 1+2 viagens, com a viagem curta
    Vila Viçosa 17:20→Alandroal 17:35 marcada c) exceto agosto; feriado de
    Reguengos 13/junho e nota Páscoa/Carnaval).
  - **Ambiguidades/omissões documentadas (sem inventar horas):** (1) `8178`
    não escolar Mora→Montemor coluna b) imprime Brotas 14:00 → Ciborro 13:48 →
    S. Geraldo 13:58 → Montemor 14:16 (Brotas depois de Ciborro/S. Geraldo);
    como é contraditório, a paragem Brotas 14:00 foi omitida nessa viagem e
    mantiveram-se Ciborro 13:48 → S. Geraldo 13:58 → Montemor 14:16; (2) `8076`
    escolar Évora 18:30 → Graça 18:50 → Ilhas 19:04 → Arraiolos 19:02 (Ilhas
    depois de Arraiolos), pelo que a chamada a Ilhas 19:04 foi omitida nessa
    viagem (Graça 18:50 → Arraiolos 19:02 → Santana 19:23…); (3) `8076` coluna
    escolar Arraiolos 08:10→Sabugueiro 08:30 não publica horas em
    Santana/S. Pedro (células em branco), pelo que só as duas paragens com hora
    foram modeladas; (4) `8202` a paragem `Vigia` não existe na linha 8202 do
    STePP — usou-se a coordenada OSM/Nominatim `Albufeira da Vigia`
    (38.564081, -7.575487), marcada como aproximada em `stop_desc` e em
    `raw/rodoviaria-alentejo/geocode_cache.json`; (5) coordenadas: paragens das
    linhas 8178/8202/8919/8937/8076/8931 do STePP Rodoviária do Alentejo
    (operador 112); em `8146`, Monte Mira/Vale Anciada/Aguiar vêm do STePP
    ABA (serviço 1046/06, mesmas paragens R254) e Viana/Escola Viana do STePP
    Rodoviária do Alentejo (8052/8933), indicado em cada `stop_desc`.
- **Omitido:** `S319`/`S923` são atuais mas correspondem às linhas AVEROMAR
  8319/8923 já no feed `averomar` (não duplicadas); a nota c) do 8902 refere
  paragens nas Estações e em Silveiras (Café Oasis) sem linhas/tempos próprios
  na tabela; aproximação do calendário escolar 2026/27 e 2027/28 (ver §3).

**Oeste/Tejo (`oeste-tejo-rapidas.zip`, feed parcial)** — PDFs oficiais das
Rápidas em `pdf/rdo/` e `pdf/tejo/`, extraídos por `scripts/extract_rapidas.py`
(`pdftotext -bbox`):
- **RDO Rápida Verde** (Caldas da Rainha–Lisboa, 120 viagens: 44+44 úteis e
  16+16 sáb/dom/feriados; inclui as extensões publicadas em `INICIA EM`/`SEGUE
  ATÉ` a Cadaval/Alcobaça/Nazaré, 14 viagens; nota 4 “Apenas destino LISBOA”
  informativa não modelada; alguns percursos parciais como na tabela).
- **RDO Rápida Azul** (Peniche–Lisboa, 74 viagens: 29+29 úteis e 8+8
  sáb/dom/feriados; serviço `OE_NOTURNO` para a viagem 00:30 Lisboa→Peniche que
  o rodapé diz efetuar-se de terça a sábado exceto no dia seguinte a feriado;
  mantém-se a anomalia da fonte 19:25 duplicado em Marteleira/Lourinhã no
  regresso de fim de semana, que gera o único aviso `fast_travel`).
- **RDO Rápida Rosa** (Caldas da Rainha–Leiria, 8 viagens úteis; 9 paragens).
- **RodoLezíria Rápida Laranja** (Alpiarça/Almeirim/Santarém–Lisboa, 16 viagens
  úteis; algumas viagens parciais só com 2 paragens, conforme tabela).
- **RodoLezíria Rápida Vermelha** (Rio Maior–Lisboa, 2 viagens úteis).
- **Calendário:** dias úteis Mon–Fri exceto feriados nacionais (assunção para
  “Dias úteis”; os PDFs dizem “sujeitos a alterações em férias e épocas
  festivas”, não modeladas); `Sáb. Dom. Feriados` = Sáb/Dom + feriados
  nacionais. Viagens que passam da meia-noite foram convertidas para horas
  GTFS >24:00 (ex.: 24:00, 24:15), sem alterar os minutos publicados.
- **Não convertido:** redes completas RDO/Rodoviária do Tejo/RMTejo II/
  RodoLezíria/Barraqueiro Oeste via motor Bitcliq (continua por O/D, lento,
  sem lista de linhas; endpoints/pares testados em `raw/sites/rdo_search.js`,
  `tejo_search.js`, `raw/bitcliq/rdo_resolved_pairs.json`,
  `rdo_sample_date.json`); urbanas/interurbanas de RT/RDO; verificou-se que o
  plano ativo RMTejo II (`DHDVR`, TML GO Hub, 01/10/2026–31/12/2027; rotas em
  `raw/oeste-tejo/rmtejo_ii_routes.txt`) **não** contém as 5 Rápidas (não há
  Lisboa/Lisboa Campo Grande nas rotas), pelo que não há duplicação com esse
  feed; possível sobreposição de Rápida Rosa com a Região de Leiria não foi
  verificada por estar fora desta pasta.

Contagens completas e avisos por feed: `validation/summary.txt` (todos os 9
zips sem erros; os novos feeds têm apenas `missing_recommended_file: shapes.txt`
e, em `oeste-tejo-rapidas`, 1 `fast_travel...` da anomalia acima; o add-on
`rodoviaria-alentejo-restantes.zip` tem `missing_recommended_file: shapes.txt`,
`trip_coverage_not_active_for_next7_days` (serviços escolares só a partir de
04/01/2027) e avisos informativos `big_gap_in_service` e
`trip_headsign_matches_intermediate_stop`).

### Fontes estruturadas usadas (verificadas ao vivo em 29/12/2026)

- **TAA:** front-end público Opt.MoveMe3 em <https://www.transportesaltoalentejo.pt/>.
  Endpoints públicos usados: `provider/lines/TAA`, `provider/paths/<ids>`,
  `schedule/<lineId>`, `trip/<lineId>/<direction>/<scheduleIds>` (cabeçalho
  `ApiKey` calculado como no JS público do site). Guardado em `raw/optmove/TAA/`.
- **AVEROMAR (Alentejo Litoral):** mesmo front-end Opt.MoveMe3 em
  <https://transportesalentejolitoral.pt/> (`provider/lines/AVEROMAR`).
  Guardado em `raw/optmove/AVEROMAR/`. As linhas 8023, 8319, 8923, etc. coincidem
  com os PDFs atuais da Rodoviária do Alentejo para o Litoral (ex.: `S319`/`S923`)
  e a tabela tarifária 2027 `AVPUBL2027_GERAL_averomar.XLS`; é o operador atual da
  rede do Alentejo Litoral.
- **TRIMBAL / ABA (Baixo Alentejo / CIMBAL):** front-end Opt.MoveMe3 em
  <https://trimbal.pt/> (`provider/lines/TRIMBAL`), gerido para a ABA — Autocarros
  do Baixo Alentejo. Guardado em `raw/optmove/TRIMBAL/`. Cobre a rede intermunicipal
  do Baixo Alentejo (linhas 1–54; 52 linhas no feed).
- **TREVO / TRE (Évora urbano):** BFF público do site
  <https://www.trevo.com.pt/> (`POST https://external-website-bff.api.ubirider.com/network/getInfo`,
  `operatorID=EBUS`, `agencyID=133`): `network/getNetwork`,
  `network/getRouteDetails`, `network/getRouteSchedules`. Guardado em
  `raw/trevo/`. 13 rotas (carreiras 21–34, 41, 25, 26 e Linhas Azul Sul/Norte;
  as rotas 7 e 12 têm `shortName` vazio na fonte e foram modeladas como `7`/`12`).

### Scripts

- `scripts/fetch_optmove.py` — recolha TAA, AVEROMAR, TRIMBAL.
- `scripts/fetch_trevo.py` — recolha TREVO.
- `scripts/gtfs_rules.py` — interpretação das notas/dias-tipo do Opt.MoveMe em
  datas de serviço.
- `scripts/build_gtfs.py` — construção dos 4 feeds + feed combinado.
- `scripts/portalegre_data.py`, `scripts/build_smat_portalegre.py` — transcrição e
  construção do feed SMAT Portalegre (OCR/verificação visual dos PDFs).
- `scripts/extract_e902e.py`, `scripts/build_rodoviaria_alentejo.py` — extração
  `pdftotext -bbox` da linha 8902 e construção do feed Rodoviária do Alentejo.
- `scripts/build_rodoviaria_alentejo_restantes.py` — transcrição/construção do
  add-on com as 7 linhas restantes da Rodoviária do Alentejo (PDFs em
  `raw/rodoviaria-alentejo/text/` e renders em `raw/rodoviaria-alentejo/render/`).
- `scripts/extract_rapidas.py`, `scripts/build_oeste_tejo_rapidas.py` — extração
  dos PDFs das Rápidas e construção do feed parcial Oeste/Tejo.
- `scripts/geocode...`/cache — `raw/portalegre/geocode_cache.json`,
  `raw/oeste-tejo/geocode_cache.json` e
  `raw/rodoviaria-alentejo/geocode_cache.json`; coordenadas SMAT/STePP/TAA
  documentadas em `scripts/portalegre_data.py`,
  `scripts/build_oeste_tejo_rapidas.py` e
  `scripts/build_rodoviaria_alentejo_restantes.py`.
- `scripts/fetch...` não é necessário para reproduzir o build; os JSON originais
  estão em `raw/optmove/*/`, `raw/trevo/`, `raw/oeste-tejo/*.json` e
  `raw/rodoviaria-alentejo/E902E_parsed.json`.

Validação executada com:

```bash
for z in taa averomar trimbal trevo alentejo-sul; do
  java -jar /tmp/opencode/gtfs-validator.jar \
    -i out/${z}-gtfs-2026-12-29.zip -o /tmp/val_ale_${z} -c PT
done
for z in smat-portalegre rodoviaria-alentejo oeste-tejo-rapidas rodoviaria-alentejo-restantes; do
  java -jar /tmp/opencode/gtfs-validator.jar \
    -i out/${z}.zip -o /tmp/val_ale_${z} -c PT
done
```

## 2. Validação e avisos (0 erros em todos)

Relatórios completos: `validation/<feed>/report.json` e `report.html`;
resumo: `validation/summary.txt`.

Avisos principais (todos **não** são erros):

- `missing_recommended_file: shapes.txt` — não foram gerados `shapes.txt`
  (alguns operadores não fornecem geometria de viagem; o TREVO fornece polylines
  codificadas mas não foram convertidas para `shapes.txt`).
- `mixed_case_recommended_field` (`route_long_name`) — nomes de linha vêm em
  maiúsculas da fonte (ex.: `CUBA - FARO DO ALENTEJO`).
- `fast_travel_between_consecutive_stops` / `fast_travel_between_far_stops` —
  sobretudo TAA (57+16), AVEROMAR (233+86) e TRIMBAL (199+62): horários públicos
  ao minuto entre paragens rurais distantes, por vezes com o mesmo minuto em
  paragens consecutivas, e algumas coordenadas emanadas da API que não batem com
  a distância (ex.: AVEROMAR `Air Liquide Sines` com coordenada anómala na fonte).
  Não foram inventados tempos nem corrigidas coordenadas para além do ponto 4.
- `big_gap_in_service` (info) — lacunas letivas/Verão nos calendários escolares.
- `trip_coverage_not_active_for_next7_days` — em TAA/AVEROMAR/TRIMBAL: a semana
  de 29/12/2026 é período de férias escolares/Natal; muitos serviços escolares só
  recomeçam em 04/01/2027 (comportamento esperado, não erro).
- `duplicate_trips` — 2 pares no TAA com partidas/chegadas iguais em serviços
  distintos (mantidos como na fonte).
- `stops_too_close` — 1 par no TRIMBAL (coordenadas iguais na fonte); no feed
  combinado sobem para 118 por haver paragens de operadores diferentes no mesmo
  local.
- `too_many_consecutive_stop_times_with_same_time` (info, AVEROMAR) — paragens
  consecutivas com o mesmo minuto publicado.
- `trip_headsign_matches_intermediate_stop` (info) — destinos que também surgem
  como paragem intermédia em padrões circulares; no add-on `rodoviaria-alentejo-restantes`
  isso acontece nas viagens da linha 8202 que terminam em `Montoito (Cruztº.)`,
  paragem visitada mais de uma vez na mesma viagem (as restantes entradas são
  informativas).

## 3. Modelação de calendários e ambiguidades

- **Opt.MoveMe (TAA, AVEROMAR, TRIMBAL):** os `daytype` (ex.: `Dias Úteis`,
  `Segunda-Feira | ... | Sexta-Feira`) definem os dias-base; cada viagem tem
  notas de exceção (`A) Escolar`, `B) Não Escolar`, `Apenas Quarta-Feira`,
  `Julho e Agosto`, etc.). `scripts/gtfs_rules.py` interpreta essas 157 etiquetas
  únicas em datas concretas e gera `calendar.txt` + `calendar_dates.txt`
  (remoções/adicoes). Quando duas notas se aplicam à mesma viagem, são
  intersectadas.
- **Calendário escolar usado como aproximação:** ano letivo oficial 2026/2027
  (Despacho n.º 8368/2024, alterado pelos Despachos n.º 9989/2025 e n.º 10430/2026):
  2.º período 04/01–19/03/2027 (interrupção de Carnaval 08–10/02), Páscoa
  22/03–02/04, 3.º período 05/04–30/06/2027. Para setembro–dezembro de 2027
  (ano 2027/2028 ainda não publicado na data da recolha) foi usado o intervalo
  aproximado 13/09–17/12/2027; está assinalado como aproximação no README e no
  código. As notas de **alguns PDFs oficiais** (RDO/RT) têm datas letivas
  ligeiramente diferentes (ex.: 1.º período 11–15/09 a 15/12/2026); essas não
  foram aplicadas aos feeds TAA/AVEROMAR/TRIMBAL/TREVO (não são as mesmas redes).
- **TRIMBAL — ambiguidade:** a nota `D) Nas quartas 3ªs. feiras do mês` (2
  viagens da linha 42) é ambígua; ficou sem restrição adicional para além das
  outras notas, assinalada em `out/stats.json` e aqui.
- **AVEROMAR — Verão:** `C) Verão (3ª, 5ª e sábado)` foi aproximado a julho–agosto
  (2 viagens da linha 8112); a fonte não define o intervalo exato.
- **TAA — feriados:** `A) Escolar, exceto Feriado Municipal Portalegre` exclui
  23 de maio (nota do PDF oficial da linha 8068 confirma 23/Maio). As notas
  `exceto Feriado Municipal Elvas` não foram aplicadas por não ter sido
  confirmada a data exata do feriado municipal; ficam como limitação.
- **TAA — nota complexa:** `2f Pas, 3f car, 6s.,Dom, 2f se F 5 se vesp F` (2
  viagens da linha 5560) foi aproximada a Páscoa/Carnaval/Sexta-feira Santa,
  domingos, segundas-feiras feriadas e quintas-feiras véspera de feriado;
  assinalada em `out/stats.json`.
- **TREVO:** calendários `A-U` (dias úteis), `A-S` (sábado) e `A-DF` (domingos e
  feriados) tal como devolvidos pelo BFF; as 8 datas de exceção de feriado
  devolvidas (01/01, 26/03, 27/05, 10/06, 05/10, 01/11, 01/12, 08/12/2027) são
  removidas de `A-U` e adicionadas a `A-DF`, tal como no site.
- **Limpeza mínima de `stop_times` (documentada em `out/stats.json`):**
  - `00:00` na API usado como sentinela de hora não publicada: 1 linha final no
    TAA e 1 no AVEROMAR removidas; 6 linhas intermédias no TRIMBAL ficaram sem
    `arrival_time`/`departure_time` (GTFS permite paragens intermédias sem hora).
  - Tempos publicados não monótonos (poucos minutos, geralmente por ordem de
    paragens em circuitos ou arredondamento): regularizados para o tempo anterior
    — TAA 2, AVEROMAR 28, TRIMBAL 8; TREVO 0. **Não foram inventados horários**;
    apenas se evitou que o validador rejeitasse horas decrescentes.
  - 1 viagem do AVEROMAR removida por ficar com menos de 2 paragens horárias
    após limpeza (`dropped_unusable_trips=1`).
  - Duplicados idênticos entre dias-tipo foram fundidos (TAA 6, AVEROMAR 7);
    nenhum conflito de horários.
- **Rodoviária do Alentejo — calendários e ambiguidades (add-on):** as linhas
  8178/8202/8919/8937/8076/8146/8931 usam o calendário escolar aproximado acima
  (`RA_*_ESC`), dias úteis exceto feriados nacionais e remoções específicas
  publicadas nos PDFs: feriado municipal de Montemor-o-Novo 08/03/2027 (8178),
  Arraiolos 06/05/2027 — 5.ª Feira da Ascensão (8937 e 8076), Viana do Alentejo
  13/01/2027 confirmado no site oficial do município (colunas escolares marcadas
  b da 8146), Reguengos de Monsaraz 13/06/2027 (domingo, sem efeito em dias
  úteis), 2.ª feira de Páscoa 29/03/2027 e 3.ª feira de Carnaval 09/02/2027 nas
  linhas cujos PDFs o indicam; agosto removido apenas das viagens/colunas marcadas
  “excepto Agosto” (8919/8146/8931) e o serviço de agosto da 8919 é modelado em
  separado. A linha 8202 não tem nota de Páscoa/Carnaval e a 8931 só exclui
  agosto na viagem curta marcada c). As duas células contraditórias da fonte
  (8178 Brotas 14:00 e 8076 Ilhas 19:04) foram omitidas nas respetivas viagens,
  sem inventar horas; os casos de `Vigia`/paragens sem coordenadas STePP estão
  marcados em `stop_desc`.
- **Coordenadas:** fornecidas pelas APIs do operador; única exceção: paragem
  AVEROMAR `22442` (`Santo Andre`, código 865) vem com coordenadas `(0, 0)` e foi
  aproximada com Nominatim/OSM para `38.061986, -8.785501` (Santo André,
  Santiago do Cacém), marcada em `stop_desc` e em `COORD_FIX` no script.

## 4. O que existe nas CIMs e outros operadores (verificado ao vivo em 29/12/2026)

### CIMs / autoridades de transporte — sem GTFS/API aberta

- **CIM Oeste (OesteCIM):** site `oestecim.pt` é SPA; página de documentos
  (`oestecim.pt/547/documentos-uteis`) devolve shell JS (608 bytes), sem
  GTFS/API de horários; projeto Mobility Oeste, contratos/regulamentos e circuitos
  de praia (notícias/PDF). A oferta regular está publicada sobretudo pelos
  operadores (RDO/Rodoviária do Tejo).
- **CIM Alentejo Central (CIMAC):** `cimac.pt/autoridade-de-transportes/` e
  `mobilidade-e-transportes/`: relatórios/regulamentos e transporte flexível
  **TPAC / Transporte Público Flexível**; sem GTFS/API aberta. Operadores
  regulares: TAA (convertido), AVEROMAR, Rodoviária do Alentejo (PDFs por linha),
  TREVO (Évora, convertido).
- **CIM Alentejo Litoral (CIMAL):** `cimal.pt/pt/menu/1416/autoridade-de-transportes.aspx`:
  página de autoridade, PIACC e links para operadores; a oferta regular do
  litoral está agora no portal **AVEROMAR** (API estruturada convertida).
- **CIM Baixo Alentejo (CIMBAL):** `cimbal.pt` deu timeout de leitura a partir
  desta rede; a rede regular está no portal **TRIMBAL/ABA**
  (`trimbal.pt`, API estruturada convertida). O serviço **LINIS** é transporte
  flexível/a pedido (regulamentos DR 1017/2026 e 1613/2026; reserva telefónica),
  sem horários estáticos/GTFS.
- **CIM Alto Alentejo (CIMAA):** `cimaa.pt/areas-de-intervencao/mobilidade-e-transportes/`:
  **Tá a Pedido / TAAPedido** (transporte flexível) e notícias/regulamentos; a
  rede regular é operada pela **TAA** (API estruturada convertida).
- **CIM Lezíria do Tejo (CIMLT):**
  `cimlt.eu/areas-de-intervencao/autoridade-de-transportes/uso-transporte-a-pedido-da-leziria-do-tejo`:
  **USO — Transporte a Pedido** (táxi flexível, por concelho), regulamento
  986/2025 e documentos; sem GTFS/API. A rede regular é maioritariamente
  Rodoviária do Tejo / RMTejo II / RodoLezíria (ver abaixo).
- **NAP do IMT:** consultado ao vivo (`nAP` API `MultimodalSupplies/Search`,
  `raw/sites/nap_search.json`) — **241 fichas**; não há GTFS do Oeste/Alentejo
  (apenas `#10230 GTFS - Região de Leiria`, já noutra worktree/fora do âmbito).
  As fichas `#99 STePP RDO`, `#104 STePP Rodoviária do Alentejo`, `#113 STePP TRE`
  e `#128 STePP SMAT Portalegre` são dados STePP/IMT, não GTFS.

### Operadores rodoviários — estado após a 2.ª fase

- **Rodoviária do Oeste (RDO) e Rodoviária do Tejo (RT/RMTejo II/RodoLezíria):**
  os sites `rodoviariadooeste.pt` e `rodotejo.pt` publicam horários atuais
  apenas através do motor de pesquisa Bitcliq
  `https://rtejo-search-engine.bitcliq.com/JsonHandler.ashx`
  (`t=o`, `t=d`, `t=s&o=&d=&dt=`, `t=i&c=`) e `PrintPdf.ashx`. O motor devolve
  JSON estruturado por **par origem/destino** (partida, chegada, `Frequency`,
  `Period`, `CirculationCode`, `OperatorCode`; `t=i` devolve paragens intermédias
  em texto), e o `t=s` depende da data consultada. **Não existe endpoint de lista
  de linhas/circulações nem GTFS.** As consultas são lentas (aprox. 4–13 s por
  pedido nos testes) e são necessários milhares de pares O/D (os `t=o` têm 678
  origens em `s=rdo` e 1 344 em `s=rt`); a rede completa não foi convertida.
  - **Convertido parcialmente agora:** as 5 Rápidas dos PDFs oficiais em
    `pdf/rdo/` e `pdf/tejo/` → `out/oeste-tejo-rapidas.zip` (ver §1.1).
  - Evidência do motor: `raw/sites/rdo_search.js`, `tejo_search.js`,
    `raw/bitcliq/rdo_resolved_pairs.json` (143 pares O/D resolvidos a partir
    das linhas STePP 2024), `raw/bitcliq/rdo_sample_date.json` (amostra
    exploratória: 47 pares com resultados, 167 circulações únicas, 22 `Row` numa
    data escolar; não exaustivo). **Redes interurbanas/urbanas completas não
    convertidas.**
  - Nota: os avisos de 11/11/2026 (tempestade) são suspensões pontuais de um dia,
    não alterações permanentes.
- **Rodoviária do Alentejo (Alentejo Central/Baixo/Alto/Litoral, grupo
  Barraqueiro):** site ASP antigo `rodalentejo.pt` com pesquisa O/D
  (`html/busqueda.asp`) que devolve links para PDFs por linha em `XlsHtml/*.pdf`
  (ex.: `S923` 01/09/2026, `S319` 01/06/2026, `E902E` 16/08/2025; outros mais
  antigos como `P068` 17/09/2020, `B956` 23/04/2021, `E104` 01/09/2022). Não há
  índice/GTFS; os PDFs têm tabelas densas com múltiplos períodos escolares/não
  escolares e sentidos.
  - **Convertido agora:** linhas atuais 8902, 8205 e 8975 → `out/rodoviaria-alentejo.zip`
    e as 7 linhas atuais restantes 8178, 8202, 8919, 8937, 8076, 8146 e 8931 →
    `out/rodoviaria-alentejo-restantes.zip` (ver §1.1); `S319`/`S923` são atuais
    mas já estão na AVEROMAR (não duplicadas).
  - No Litoral a oferta atual está na AVEROMAR (convertida); no Alto Alentejo na
    TAA (convertida).
- **SMAT Portalegre (urbanos e interurbanos):** página municipal
  <https://www.cm-portalegre.pt/municipes/servicos-municipalizados/transportes/horarios/>
  com PDFs atuais (horários urbanos e interurbanos a partir de 21/12/2026 e
  ligação à CP a partir de 15/09/2026, apesar do URL antigo `2022`). As tabelas
  são imagem/vetor sem camada de texto útil (`pdftotext` só extrai cabeçalhos);
  foram transcritas com OCR + verificação visual e geocodificadas → **convertido**
  em `out/smat-portalegre.zip` (ver §1.1). `pdf/portalegre/` contém os originais.
- **ABA — Autocarros do Baixo Alentejo:** atualmente opera a rede intermunicipal
  do Baixo Alentejo no portal **TRIMBAL** (convertido).
- **TRE — Transportes Rodoviários de Évora:** opera os urbanos de Évora no portal
  **TREVO** (convertido).
- **STePP 2024 (IMT, FileGDB 79 MB):** usado **apenas como pista de operadores/
  linhas** (por exemplo, para resolver pares O/D da RDO/RT no motor Bitcliq);
  **não** foi usado como feed atual nem para horários do GTFS. Extraído em
  `raw/stepp/` (`servicos.csv`, `paragens_relevant.csv`).

## 5. Ficheiros principais

| Caminho | Conteúdo |
|---|---|
| `out/*-gtfs-2026-12-29.zip` | 5 feeds GTFS da 1.ª fase (4 operadores + combinado) |
| `out/smat-portalegre.zip`, `out/rodoviaria-alentejo.zip`, `out/oeste-tejo-rapidas.zip`, `out/rodoviaria-alentejo-restantes.zip` | 4 feeds GTFS da 2.ª/3.ª fase (3 novos + parcial Rápidas + add-on com as 7 linhas restantes da Rodoviária do Alentejo) |
| `out/stats*.json` | contagens e notas de limpeza/modelação por feed |
| `raw/optmove/{TAA,AVEROMAR,TRIMBAL}/` | JSON original (linhas, percursos, horários, viagens) |
| `raw/trevo/` | JSON original (rede, detalhes de rota, horários por data) |
| `raw/portalegre/` | renders 400 dpi, imagens das tabelas, OCR e cache Nominatim |
| `raw/rodoviaria-alentejo/` | `E902E_parsed.json`, textos/renders dos PDFs `E178/E202/E919/E937/E076/E146A/E931`, cache Nominatim `geocode_cache.json` |
| `raw/oeste-tejo/` | JSON extraído das 5 Rápidas, cache Nominatim e rotas do RMTejo II |
| `raw/sites/`, `raw/bitcliq/` | HTML/JS/JSON de evidência (CIMs, NAP, PDFs, RDO/RT) |
| `pdf/` | PDFs originais de evidência (RDO, RT, Portalegre, Rodoviária do Alentejo, calendário RDO) |
| `validation/` | relatórios MobilityData 9.0.1 e `summary.txt` |
| `scripts/` | recolha, extração PDF, regras de calendário e construção GTFS |

## 6. Limitações e próximos passos

1. **Validade:** `2026-12-29..2027-12-31` é uma janela de modelação; os horários
   podem mudar (avisos de época festiva, alterações de serviço, greves, feriados
   municipais). Regenerar/verificar periodicamente.
2. **Calendário escolar 2027/2028** aproximado (set–dez 2027) e calendários
   escolares específicos de cada operador podem variar; as notas de exceção mais
   complexas estão assinaladas acima.
3. **Shapes OSRM aproximados** e **sem preços** (apenas horários/paragens/percursos).
4. **O que ficou por converter / limitações conhecidas:** redes completas
   RDO/RT/RMTejo II/RodoLezíria/Barraqueiro Oeste via motor Bitcliq (só Rápidas
   convertidas; continuar exigiria enumerar milhares de pares O/D e `t=i`,
   lento/sujeito a termos do site); Linha Azul de Portalegre (sem horas de
   chegada/intermédias) e tolerâncias da Carreira 2/12; alterações
   sazonais/festivas das Rápidas. Rodoviária do Alentejo: as 7 linhas atuais
   restantes estão no add-on, mas as duas células contraditórias (8178 Brotas
   14:00; 8076 Ilhas 19:04) e as chamadas sem hora publicada (8076 Ilhas/Santana
   em viagens não escolares; 8202 Montoito/`Vigia` aproximada) ficam omitidas ou
   aproximadas como documentado em §1.1/§3; a coordenação com futuros GTFS
   oficiais/CIMs continua a ser necessária. Para completar: (a) mais
   parsers/transcrição validada dos PDFs; (b) campanha no motor Bitcliq se
   autorizada; ou (c) pedir GTFS oficiais aos operadores/CIMs/AT.
5. **Licença:** nenhuma fonte declara licença aberta; uso pessoal apenas.
