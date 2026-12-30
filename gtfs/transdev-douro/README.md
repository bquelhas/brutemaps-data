# GTFS pessoal (não oficial) — Transdev Interior / Douro (carreiras regionais)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 183 sequências únicas de paragens e atribuído em `trips.txt`: 183 shapes, 86160 pontos, 277 viagens; 17 paragens aproximadas a mais de 300 m do traçado não foram inseridas (daí `stop_too_far_from_shape`). Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `missing_feed_contact_email_and_url` (1), `missing_recommended_field` (44), `mixed_case_recommended_field` (278), `stop_too_far_from_shape` (16), `stops_too_close` (92), `trip_coverage_not_active_for_next7_days` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
Recolha pessoal e **não oficial** feita em **30 de dezembro de 2026** a partir dos
**44 horários PDF oficiais** publicados pela Transdev em
<https://www.transdev.pt/horarios/douro> (região Douro). Não é um feed oficial nem
tem endosso da Transdev Portugal / Transdev Interior, S.A. Não foi publicado em
nenhum catálogo.

## Fontes

- Página oficial: <https://www.transdev.pt/horarios/douro> (HTML em
  `raw/transdev_douro.html`).
- 44 PDFs de carreiras (media IDs 94–137), descarregados em 2026-12-30 para
  `raw/pdf/`; manifesto com URL/media id/sha256 em `raw/manifest.json` e
  `raw/transdev_catalog.json`.
- Texto `pdftotext -layout` em `raw/text/`; bbox-layout em
  `raw/transdev_bbox.tar.gz`; scripts `parse_transdev_bbox.py`,
  `export_transdev.py`, `resolve_stops.py` e `build_transdev.py`.
- Coordenadas de paragens: gazetteer OSM (24 mil lugares da região) + GeoNames PT +
  cache Nominatim/Photon, com interpolação para os lugares ausentes; **não são
  coordenadas oficiais** (os PDFs só têm nomes).

## O que foi convertido

**44 rotas, 277 viagens, 412 paragens, 2 833 `stop_times`, 17 `service_id`s;
sem `shapes.txt`.** `Europe/Lisbon`.

- Carreiras 2900–2904, 3101–3102, 3207, 3306, 3401–3403, 3504, 3601–3610, 3666,
  3669, 3807–3808, 3911–3919, 3921, 3928, 4009–4014 e 4104 (Lamego, Moimenta da
  Beira, Sernancelhe, Tabuaço, São João da Pesqueira, Armamar, Tarouca, Alijó,
  Penedono, Mêda, Vila Nova de Foz Côa, Viseu, etc.).
- Mesma metodologia do feed `transdev-bse`: cada tabela IDA/VOLTA é direção e cada
  coluna é viagem; códigos `E`/`FE`, dígitos 2–6, `A` (agosto), `XA` (exceto agosto),
  `XJA` (exceto julho/agosto), `MT`/`EMT`/`FEMT` (mercado de Trancoso, sexta),
  `FT` (feira de Tabuaço, sábado, nos PDFs com cabeçalho Sábados), `FEMC`/`FEFS`/
  `FP`/`EFP`/`FEFP` (feiras locais, aproximadas como dias úteis/escolares/férias) e
  `35MF` (terças/quintas, feira de Sabugal).
- Calendário explícito (`calendar_dates.txt`) de **2026-12-30 a 2027-12-31**, com o
  mesmo calendário escolar aproximado dos restantes feeds (letivo 4 jan–30 jun sem
  Carnaval 8–10 fev e Páscoa 29 mar–2 abr; 13 set–31 dez sem Natal a partir de 20
  dez; férias nos restantes dias úteis; feriados nacionais excluídos).
- Linha 2904 (Contim–Régua) só tem uma tabela no PDF, fica com uma direção.

## Validação

MobilityData GTFS Validator **9.0.1**, `-c PT`, `transdev-douro.zip`: **0 erros**
(`validation/report.json`). Contagens: 44 rotas, 277 viagens, 412 paragens, 1 agência,
0 shapes.

Avisos: `missing_recommended_file` (sem `shapes.txt`), `missing_recommended_field`
(agency_id), `mixed_case_recommended_field` (nomes em maiúsculas), `stops_too_close`
(paragens `(X)`/variantes na mesma localidade) e
`trip_coverage_not_active_for_next7_days` (carreiras só escolares em 30 dez–5 jan).
Sem avisos de viagens rápidas depois da resolução das paragens.

## Limitações — o que falta da CIM Douro

- **Não oficial**; validade assumida até 2027-12-31. Coordenadas aproximadas por
  localidade (gazetteer OSM/GeoNames + interpolação; ver
  `raw/transdev_stops_resolved.tar.gz`). Sem shapes, tarifários ou tempo real.
- Este feed cobre apenas as **44 carreiras da Transdev Interior** publicadas na
  página Douro. **Não cobre** as restantes operadoras da CIM Douro (relatório anual
  2024: ~98 linhas no total):
  - **Rodonorte / Santos Viagens e Turismo / Empresa Alfandeguense** (grupo
    Rodonorte): horários só no motor `myinfo.4cloud.pt/IP/MotorBusca/rodonorte/Horarios.aspx?g=9`,
    que devolve **403 Cloudflare** a pedidos automatizados — não foi possível
    extrair.
  - **Auto Viação do Tâmega**: endpoint público `/api/Schedules/Career` do site
    devolveu lista vazia; sem horários estruturados localizados.
  - **União de Sátão & Aguiar da Beira**: sem horários públicos em linha localizados
    (parte das linhas passou para a mobilidade Viseu Dão-Lafões).
  - **Sociedade de Transportes Carrazeda–Vila Flor**: domínio/site não localizado.
  - **Urbanos do Peso da Régua**: sem fonte pública de horários localizada.
  - **Urbanos de Lamego (Verdinho)**: foram convertidos no feed separado
    `gtfs/lamego` (17 linhas, API Eleven/Vale do Ave).
- Soma desta recolha: **61 linhas** (44 Transdev + 17 Lamego) dos ~98 da CIM Douro.

## Licença / aviso

Recolha pessoal de horários públicos, **sem licença aberta declarada**. Uso
pessoal/experimental; para publicar oficialmente pedir GTFS e autorização à Transdev
Interior, S.A., Rodonorte e restantes operadoras, com intermediação da CIM Douro.
Dados geográficos © OpenStreetMap contributors (ODbL) e GeoNames (CC BY 4.0).
