# Seia — VAIeVEM (circuitos urbanos) — recolha pessoal não oficial

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 6 sequências únicas de paragens e atribuído em `trips.txt`: 6 shapes, 3459 pontos, 26 viagens; 0 fallbacks OSRM. Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `stop_has_too_many_matches_for_shape` (2), `stops_too_close` (1), `trip_coverage_not_active_for_next7_days` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.

**Aviso:** feed **pessoal, não oficial**, construído por transcrição das imagens
oficiais de horário do Município de Seia. Não é produzido nem endossado pelo
Município de Seia ou pelo operador. **Não foi encontrada licença aberta declarada** —
confirme autorização antes de redistribuir/publicar.

- **Recolha/verificação:** 30/12/2026
- **Fontes:** `https://cm-seia.pt/viver/mobilidade/vaievem` e as duas imagens
  oficiais de horário (`raw/imagens/horario-final.jpg` e
  `raw/imagens/horario-final_2.jpg`; hashes e URLs em `raw/SOURCES.md`)
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (as imagens não indicam data de fim)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
  (`validation/seia-vaievem/report.json`)
- **Build:** `scripts/build_seia.py` (offline a partir de `raw/geocode_cache.json`)

## Resultado

**2 rotas, 26 viagens, 47 paragens, 775 `stop_times`**, 1 agência, 2 códigos de
serviço (`WD` e `SCHOOL`, com 79 exceções em `calendar_dates.txt`). Shapes OSRM aproximados em `shapes.txt` (ver nota no início).

| Rota | Circuito | Viagens | Dias |
|---|---|---:|---|
| `CSR` (Circuito Urbano — Seia / São Romão) | 41 paragens (com repetições no percurso) | 11 | dias úteis (seg–sex, exceto feriados nacionais) |
| `CS` (Circuito Urbano — Seia) | 21 paragens (com repetições no percurso) | 15 | apenas período escolar |

- **Seia / São Romão:** partidas 07:57 (Estaleiro), depois de hora a hora às
  :06 de 09:06 a 18:06 da Porta da Estrela (HUB); as 11 viagens terminam na Porta
  da Estrela (HUB) :55. As paragens 6–7 (Barroca da Fonte / Quintela CISE) são
  servidas apenas nas viagens das 09:06, 13:06, 14:06 e 18:06; as paragens 21–23 e
  27–28 (Igreja Matriz, Bairro Operário, Fonte dos Namorados / Casal Novo,
  R. L. Pessoa Homem, R. Mariana Lencastre) apenas nas viagens das 08:06, 13:06,
  14:06 e 18:06, conforme as colunas da imagem oficial.
- **Circuito Urbano — Seia:** 15 viagens com partidas às 08:00, 08:30, 09:00,
  09:30, 12:00, 12:30, 13:00, 13:30, 14:00, 14:30, 15:00, 17:00, 17:30, 18:00 e
  18:30 (a primeira começa às 07:57 no Estaleiro); assinalado com `*` na imagem
  oficial como «interrupção do serviço em período de férias escolares».
- A página municipal indica ainda que o VAIeVEM funciona durante os dias úteis; o
  calendário escolar de 2027 é aproximado (períodos letivos oficiais 2026/27:
  04/01–19/03 e 05/04–30/06; set–dez/2027 aproximado a 13/09–17/12, com Carnaval
  08–10/02 e Páscoa 29/03–02/04 excluídos).

### Paragens, coordenadas e avisos

- Nomes e números de paragem das imagens oficiais; paragens comuns aos dois
  circuitos partilham o mesmo `stop_id` (47 paragens únicas).
- Coordenadas OSM/Overpass + Nominatim; várias paragens não existem em OSM e têm
  coordenada aproximada dentro de Seia/São Romão (marcadas `approx:` em
  `raw/geocode_cache.json`, ex.: Fisel, Martinhos, Instituto de Emprego, Quinta da
  Seromana, Porta da Estrela HUB, algumas paragens de São Romão).
- Avisos do validador (não bloqueantes): `missing_recommended_file` (sem shapes),
  `stops_too_close` (1) e `trip_coverage_not_active_for_next7_days` (1 — o circuito
  escolar só recomeça a 04/01/2027); INFO `big_gap_in_service` (2, férias
  escolares) e `trip_headsign_matches_intermediate_stop` (4).
- Shapes OSRM aproximados em `shapes.txt` (ver nota no início).

## Limitações

- Feed pessoal de transcrição manual das imagens; não substitui um GTFS oficial.
- O texto da página municipal refere contagens antigas (45 paragens/11 passagens e
  27 paragens/14 percursos no circuito escolar); as imagens oficiais de 2024
  publicadas na mesma página (11 e 15 viagens) foram a fonte usada.
- Calendário escolar de 2027 aproximado; coordenadas de várias paragens aproximadas.
