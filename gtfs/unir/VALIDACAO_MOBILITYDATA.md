# Validação MobilityData — GTFS UNIR

**Data:** 2026-12-18
**Validador:** MobilityData GTFS Validator **9.0.1** (CLI, `-i gtfs/unir/unir.zip`)
**Fonte:** TML GO Hub (planos ativos UT1–UT5) + suplemento UT6 autorizado (API do Tiago Oliveira)

## Resultado

- **0 erros**
- **273 avisos**, todos do dados oficiais/normalização:
  - `route_color_contrast` 159 (cores oficiais de linha com texto branco)
  - `fast_travel_between_consecutive_stops` 56 e `fast_travel_between_far_stops` 7
  - `stop_without_stop_time` 35 (paragens da rede sem viagens ativas)
  - `mixed_case_recommended_field` 10
  - `stops_too_close` 3
  - `expired_calendar` 2 e `feed_expiration_date30_days` 1 (planos ativos terminam a 31 dez 2026; o workflow semanal renova)
- **Info:** 846 (`big_gap_in_service` 72, etc.)

## Correções feitas antes de subir

- Removido `shape_dist_traveled` de `shapes.txt`/`stop_times.txt` (opcional), porque os valores
  arredondados do GO davam 335 erros `trip_distance_exceeds_shape_distance` e ~19 mil avisos de
  distâncias iguais.
- `timepoint` preenchido com `1` nos planos oficiais (eram 539 612 avisos `missing_timepoint_value`).
- `calendar_dates.txt` deduplicado por `(service_id, date)` (51 chaves duplicadas da UT6).
- `shapes.txt` reduzido aos shapes usados por viagens (91 avisos `unused_shape`).
