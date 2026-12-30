# GTFS pessoal (não oficial) — Transdev/ALSA Beiras e Serra da Estrela (carreiras regionais)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 172 sequências únicas de paragens e atribuído em `trips.txt`: 172 shapes, 84396 pontos, 237 viagens; 24 paragens aproximadas a mais de 300 m do traçado não foram inseridas (daí `stop_too_far_from_shape`). Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `duplicate_trips` (1), `fast_travel_between_consecutive_stops` (13), `fast_travel_between_far_stops` (6), `missing_feed_contact_email_and_url` (1), `missing_recommended_field` (50), `mixed_case_recommended_field` (328), `stop_too_far_from_shape` (22), `stops_too_close` (112), `trip_coverage_not_active_for_next7_days` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
Recolha pessoal e **não oficial** feita em **30 de dezembro de 2026** a partir dos
**50 horários PDF oficiais** publicados pela Transdev em
<https://www.transdev.pt/horarios/beiras-serra-estrela> (região Beiras e Serra da
Estrela). Não é um feed oficial nem tem endosso da Transdev Portugal / Transdev
Interior, S.A. Não foi publicado em nenhum catálogo.

## Fontes

- Página oficial: <https://www.transdev.pt/horarios/beiras-serra-estrela> (HTML
  arquivado em `raw/transdev_bse.html`).
- 50 PDFs de carreiras (media IDs 138–188 + outros), descarregados em 2026-12-30 para
  `raw/pdf/`; lista com URL, media id e sha256 em `raw/manifest.json` e
  `raw/transdev_catalog.json`.
- Texto extraído com `pdftotext -layout` (`raw/text/`) e `pdftotext -bbox-layout`
  (`raw/transdev_bbox.tar.gz`), processado por `scripts/parse_transdev_bbox.py`,
  `scripts/export_transdev.py` e `scripts/resolve_stops.py`.
- Coordenadas de paragens: gazetteer local construído com **OpenStreetMap** (consulta
  Overpass de `node["place"]` na região 39.9–41.7 N, 8.6–6.3 W; `raw/osm_places.json`
  no tar `raw/transdev_stops_resolved.tar.gz`), **GeoNames PT** (CC BY 4.0) e cache
  pontual de Nominatim/Photon; o resto foi interpolado ao longo da sequência da
  carreira. **Não são coordenadas oficiais de paragem** (a Transdev não publica
  coordenadas nos PDFs).

## O que foi convertido

**50 rotas, 237 viagens, 579 paragens, 3 014 `stop_times`, 23 `service_id`s;
sem `shapes.txt`.** `Europe/Lisbon`.

- Inclui as 50 carreiras da página (Fundão, Guarda, Covilhã, Belmonte, Almeida,
  Celorico da Beira, Manteigas, Sabugal, Trancoso, Mêda, Pinhel, Figueira de Castelo
  Rodrigo, Fornos/Algodres, etc.), incluindo as linhas escolares 4000–4117.
- Cada tabela (`IDA`/`VOLTA`) do PDF é uma direção; cada coluna de horas é uma
  viagem. Códigos de serviço interpretados a partir das legendas dos PDFs:
  - `E` escolar; `FE` férias escolares; dígitos 2–6 = segundas a sextas (ex. `4E`,
    `246FE`, `3A6FE` = terça a sexta em férias);
  - `A` = agosto; `XA` = exceto agosto; `XJA` = exceto julho e agosto;
  - `MT`/`EMT`/`FEMT` = dia de mercado em Trancoso (sexta-feira, confirmado nos
    PDFs 4021/4032 com cabeçalho «6ª feira»); `FT` = feira de Tabuaço (sábado, PDFs
    com cabeçalho «Sábados»);
  - `FEMC` (mercado de Celorico da Beira), `FEFS` (feira de Sernancelhe),
    `FP`/`EFP`/`FEFP` (feira de Penedono) e `35MF` (terças/quintas, feira de
    Sabugal): os dias exatos de feira não são indicados no PDF, por isso foram
    aproximados como dias úteis (ou de férias/escolares conforme o código; `35MF`
    restrito a terças/quintas).
- Calendário: `calendar_dates.txt` explícito **2026-12-30 a 2027-12-31**; calendário
  escolar aproximado (letivo 4 jan–30 jun sem Carnaval 8–10 fev e Páscoa 29 mar–2
  abr; 13 set–31 dez sem Natal a partir de 20 dez; férias no resto; feriados
  nacionais excluídos dos dias úteis).
- Linhas com apenas uma direção no PDF (1310 Almeida–Escalhão e 1539 Faia–Guarda):
  ficam só com a direção publicada.

## Validação

MobilityData GTFS Validator **9.0.1**, `-c PT`, `transdev-bse.zip`: **0 erros**
(`validation/report.json`). Contagens: 50 rotas, 237 viagens, 579 paragens, 1 agência,
0 shapes.

Avisos: `missing_recommended_file` (sem `shapes.txt`),
`missing_recommended_field` (agency_id em `routes.txt`), `mixed_case_recommended_field`
(nomes dos PDFs em maiúsculas), `stops_too_close` (paragens com o mesmo nome/variante
`(X)` na mesma localidade), `duplicate_trips` (4051), `fast_travel_between_consecutive_stops`
(13, sobretudo 1309 Escarigo–Guarda por paragens sem coordenada exata),
`fast_travel_between_far_stops` (6) e `trip_coverage_not_active_for_next7_days`
(algumas carreiras só escolares, sem serviço em 30 dez–5 jan).

## Limitações

- **Não oficial**; coordenadas aproximadas (gazetteer OSM/GeoNames/interpolação);
  algumas paragens pequenas não existem no gazetteer e ficam interpoladas entre
  paragens vizinhas (cerca de 300 ocorrências; ver `raw/transdev_stops_resolved.tar.gz`).
- Sem shapes oficiais, sem tarifários, sem acessibilidade, sem tempo real.
- As tabelas dos PDFs têm notas de «Ligação com a linha …» que não são modeladas como
  correspondências; os serviços «Soluções Integradas de Mobilidade (SIM)» / flexíveis
  (ex.: TrancosoSIM) não estão incluídos.
- A CIM Beiras e Serra da Estrela tem outros urbanos (Guarda, Fundão, Seia, Gouveia,
  etc.) sem GTFS/API/PDF localizados nesta recolha; o único urbano publicado é o da
  Covilhã (`gtfs/covilha-mobilidade`) e o outro operador regional coberto é a
  Transdev nesta pasta.

## Licença / aviso

Recolha pessoal de horários públicos, **sem licença aberta declarada** pela Transdev.
Uso pessoal/experimental; para publicação oficial pedir GTFS e autorização à Transdev
Portugal / Transdev Interior, S.A. e à CIM Beiras e Serra da Estrela. Dados
geográficos © OpenStreetMap contributors (ODbL) e GeoNames (CC BY 4.0).
