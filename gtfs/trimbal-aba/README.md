# Alentejo e Oeste — recolha pessoal não oficial de horários (29/12/2026)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 269 sequências únicas de paragens e atribuído em `trips.txt`: 269 shapes, 61468 pontos, 492 viagens; Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `fast_travel_between_consecutive_stops` (199), `fast_travel_between_far_stops` (62), `mixed_case_recommended_field` (52), `stops_too_close` (1), `trip_coverage_not_active_for_next7_days` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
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
  5 zips**; avisos documentados em `validation/summary.txt` e abaixo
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

Contagens completas e avisos por feed: `validation/summary.txt`.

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
- `scripts/fetch...` não é necessário para reproduzir o build; os JSON originais
  estão em `raw/optmove/*/` e `raw/trevo/`.

Validação executada com:

```bash
for z in taa averomar trimbal trevo alentejo-sul; do
  java -jar /tmp/opencode/gtfs-validator.jar \
    -i out/${z}-gtfs-2026-12-29.zip -o /tmp/val_ale_${z} -c PT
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
  como paragem intermédia em padrões circulares.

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

### Operadores rodoviários fora dos feeds convertidos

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
  origens em `s=rdo` e 1 344 em `s=rt`); não foi viável converter a rede completa
  nesta tarefa.
  - Evidência: `raw/sites/rdo_search.js`, `tejo_search.js`,
    `raw/bitcliq/rdo_resolved_pairs.json` (143 pares O/D resolvidos a partir
    das linhas STePP 2024), `raw/bitcliq/rdo_sample_date.json` (amostra
    exploratória: 47 pares com resultados, 167 circulações únicas, 22 `Row` numa
    data escolar; não exaustivo) e PDFs atuais das Rápidas em `pdf/rdo/` e
    `pdf/tejo/` (ex.: Rápida Verde/Azul/Rosa, Laranja/Vermelha; horários e
    tarifas atuais). **Não convertido.**
  - Nota: os avisos de 11/11/2026 (tempestade) são suspensões pontuais de um dia,
    não alterações permanentes.
- **Rodoviária do Alentejo (Alentejo Central/Baixo/Alto/Litoral, grupo
  Barraqueiro):** site ASP antigo `rodalentejo.pt` com pesquisa O/D
  (`html/busqueda.asp`) que devolve links para PDFs por linha em `XlsHtml/*.pdf`
  (ex.: `S923` 01/09/2026, `S319` 01/06/2026, `E902E` 16/08/2025; outros mais
  antigos como `P068` 17/09/2020, `B956` 23/04/2021, `E104` 01/09/2022). Não há
  índice/GTFS; os PDFs têm tabelas densas com múltiplos períodos escolares/não
  escolares e sentidos. **Não convertido** (amostra em
  `pdf/rodoviaria-alentejo/` + tabelas tarifárias 2027). No Litoral a oferta
  atual está na AVEROMAR (convertida); no Alto Alentejo na TAA (convertida).
- **SMAT Portalegre (urbanos e interurbanos):** página municipal
  <https://www.cm-portalegre.pt/municipes/servicos-municipalizados/transportes/horarios/>
  com PDFs atuais (horários urbanos e interurbanos a partir de 21/12/2026 e
  ligação à CP a partir de 15/09/2026, apesar do URL antigo `2022`). As tabelas
  são imagem/vetor sem camada de texto útil (`pdftotext` só extrai cabeçalhos);
  exigiriam OCR + geocodificação. Guardados em `pdf/portalegre/`. **Não
  convertido.**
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
| `out/*-gtfs-2026-12-29.zip` | 5 feeds GTFS validados (4 operadores + combinado) |
| `out/stats.json` | contagens e notas de limpeza/modelação por operador |
| `raw/optmove/{TAA,AVEROMAR,TRIMBAL}/` | JSON original (linhas, percursos, horários, viagens) |
| `raw/trevo/` | JSON original (rede, detalhes de rota, horários por data) |
| `raw/sites/`, `raw/bitcliq/` | HTML/JS/JSON de evidência (CIMs, NAP, PDFs, RDO/RT) |
| `pdf/` | PDFs originais de evidência (RDO, RT, Portalegre, Rodoviária do Alentejo, calendário RDO) |
| `validation/` | relatórios MobilityData 9.0.1 e `summary.txt` |
| `scripts/` | recolha, regras de calendário e construção GTFS |

## 6. Limitações e próximos passos

1. **Validade:** `2026-12-29..2027-12-31` é uma janela de modelação; os horários
   podem mudar (avisos de época festiva, alterações de serviço, greves, feriados
   municipais). Regenerar/verificar periodicamente.
2. **Calendário escolar 2027/2028** aproximado (set–dez 2027) e calendários
   escolares específicos de cada operador podem variar; as notas de exceção mais
   complexas estão assinaladas acima.
3. **Shapes OSRM aproximados** e **sem preços** (apenas horários/paragens/percursos).
4. **Oeste/Lezíria e Alentejo Central (Rodoviária do Alentejo) e Portalegre
   SMAT** não foram convertidos: RDO/RT só têm motor de pesquisa O/D lento
   (Bitcliq); Rodoviária do Alentejo só PDFs por linha; SMAT só PDFs
   imagem/sem texto. Para completar seria necessário: (a) enumerar/consultar
   todos os pares O/D do motor Bitcliq e extrair `t=i` por circulação (pesado,
   sujeito a termos do site); (b) OCR + transcrição validada dos PDFs de
   Portalegre; (c) parsers específicos dos PDFs da Rodoviária do Alentejo; ou
   (d) pedir GTFS oficiais aos operadores/CIMs/autoridades.
5. **Licença:** nenhuma fonte declara licença aberta; uso pessoal apenas.
