# Gouveia — Transporte Urbano «Estrelinha» — recolha pessoal não oficial

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 4 sequências únicas de paragens e atribuído em `trips.txt`: 4 shapes, 2400 pontos, 11 viagens; 0 fallbacks OSRM. Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `stop_has_too_many_matches_for_shape` (6), `stops_too_close` (2)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.

**Aviso:** feed **pessoal, não oficial**, construído por transcrição do desdobrável
oficial do Município de Gouveia. Não é produzido nem endossado pelo Município de
Gouveia ou pelo operador Marques, Lda. **Não foi encontrada licença aberta
declarada** — confirme autorização antes de redistribuir/publicar.

- **Recolha/verificação:** 30/12/2026
- **Fonte:** `https://cm-gouveia.pt/wp-content/uploads/2024/06/Estrelinha-Desdobravel.pdf`
  (ligado em `https://www.cm-gouveia.pt/transportes-urbanos`; PDF em `raw/pdf/`,
  hash e página em `raw/SOURCES.md`)
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (o PDF não indica data de fim)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
  (`validation/gouveia-estrelinha/report.json`)
- **Build:** `scripts/build_gouveia.py` (offline a partir de `raw/geocode_cache.json`)

## Resultado

**1 rota circular («Estrelinha»), 11 viagens, 52 paragens, 546 `stop_times`**,
1 agência, 1 `service_id` (`WD`), 8 exceções em `calendar_dates.txt` (feriados
nacionais). Shapes OSRM aproximados em `shapes.txt` (ver nota no início).

- **11 partidas** da Central de Camionagem: 07:45, 09:00, 10:00, 11:00, 12:00,
  13:00, 14:00, 15:00, 16:00, 17:00 e 18:00; chegada 08:37–18:52.
- **Variantes da fonte preservadas:** o percurso industrial (Cruzamento de
  Nespereira → Urbanização Vale Amoroso → Zona Industrial 1/2 → Rotunda da Estrela
  1/2 → Urbanização Polins → Cruzamento de Vinhó) é servido nas partidas das 07:45,
  10:00, 12:00, 13:00, 14:00 e 18:00; o «circuito especial» por Rua Fernão Mendes /
  Urbanização Cabeço de Maria 1 / Lar da Santa Casa da Misericórdia / Urbanização
  Cabeço de Maria 2 é servido nas partidas das 13:00 e 15:00 (com +4 min nas
  paragens seguintes).
- **Dias úteis** (segunda a sexta, excluindo feriados nacionais): o serviço é
  descrito como percurso urbano de dias úteis; não há horário de sábado/domingo
  publicado.

### Paragens, coordenadas e avisos

- Paragens e ordem do PDF; 52 paragens únicas (nomes repetidos no percurso usam o
  mesmo `stop_id`).
- Coordenadas OSM/Overpass + Nominatim; onde OSM não tem a rua/paragem no perímetro
  urbano de Gouveia, usou-se uma posição aproximada dentro da cidade, marcada como
  `approx:` em `raw/geocode_cache.json` (ex.: Zona Industrial, Rotunda da Estrela,
  Urbanização Polins, Rua Miguel Torga, Rua da Cardia, Cabeço de Maria).
- Avisos do validador (não bloqueantes): `missing_recommended_file` (sem shapes) e
  `stops_too_close` (2).
- Shapes OSRM aproximados em `shapes.txt` (ver nota no início).

## Limitações

- Feed pessoal de transcrição manual; não substitui um GTFS oficial.
- O PDF não indica expressamente os dias da semana nem data de validade; assumiu-se
  serviço de dias úteis (sem fins de semana) e janela até 31/12/2027.
- Várias coordenadas de paragens são aproximadas (sem paragem/rua OSM).
