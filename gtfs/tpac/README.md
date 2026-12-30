# TPAC — Transportes do Alentejo Central (TAC) — recolha pessoal não oficial

Feed GTFS construído a **30/12/2026** a partir do front-end público **Opt.MoveMe3** do
operador **TPAC** (<https://tpac.pt/>), que expõe os horários públicos do operador
`TAC` nos mesmos endpoints usados pela TAA/AVEROMAR/TRIMBAL (`provider/lines/TAC`,
`provider/paths/…`, `schedule/<linha>`, `trip/<linha>/<sentido>/<ids>`), com o cabeçalho
público `ApiKey` calculado no próprio JS do site.

**Não é um feed oficial nem endossado pela CIMAC/TAC.** Não foi encontrada licença aberta
declarada; confirme autorização antes de redistribuir oficialmente (a app usa-o como os
restantes feeds pessoais do Alentejo, com atribuição). Os dados (horários, paragens e
percursos) continuam propriedade dos respetivos titulares.

## Contagens

- **55 rotas**, **478 viagens**, **669 paragens**, **8 389 `stop_times`**, **25 serviços**
- Fuso: `Europe/Lisbon`
- Janela modelada: **29 dez 2026 – 31 dez 2027** (o site não publica data de fim de vigência)
- `agency_id`/prefixo: `TPAC`; ids `TPAC_R<linha>`, `TPAC_<stopId>`, `TPAC_<tripId>`
- Validação **MobilityData GTFS Validator 9.0.1** (`-c PT`): **0 erros**
  - avisos: `fast_travel_between_consecutive_stops` (145), `fast_travel_between_far_stops` (67),
    `mixed_case_recommended_field` (55), `missing_recommended_file` (`shapes.txt`),
    `trip_coverage_not_active_for_next7_days` (1); infos: `big_gap_in_service` (61),
    `trip_headsign_matches_intermediate_stop` (2)
- 3 horas publicadas não monótonas foram limitadas à hora anterior (sem inventar horas);
  nenhuma viagem foi descartada.

## Notas

- Cobre a rede **regular** da CIMAC/TAC no Alentejo Central: 55 linhas, incluindo as linhas
  urbanas A/B/C de Vendas Novas (códigos 1004/1005/1006), que também aparecem no feed
  `vendas-novas-mais-perto` (PDF municipal de 2025) — possível sobreposição a ter em conta.
- O **transporte flexível/a pedido (TPF-AC)** é um serviço distinto, só com reserva e sem
  GTFS/GTFS-Flex público: ver `gtfs/transporte-flexivel/README.md`.
- Scripts: `scripts/fetch_optmove.py` (recolha pública, ritmo moderado), `scripts/gtfs_rules.py`
  (interpretação dos códigos de dia/excepção do Opt.MoveMe) e `scripts/build_gtfs.py` (build).
  As evidências `raw/`/`validation/` ficam fora do `main` (arquivo de evidências).
- Para actualizar: `cd gtfs/tpac && python3 scripts/fetch_optmove.py && python3 scripts/build_gtfs.py`,
  depois validar com o MobilityData e substituir `gtfs/tpac/tpac.zip`; o board reconstrói-se com
  `python3 build_boards.py tpac`.
