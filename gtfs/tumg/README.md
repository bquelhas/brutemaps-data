# TUMG — Marinha Grande: sem feed novo (verificado a 30/12/2026)

A pasta Google Drive do NAP #10230 (`https://drive.google.com/drive/folders/1QH90GAg1X49uo4x3PLuG1_Bkd6xKHyjP`,
publisher CIMRL/TRENMO) continua a ter **apenas 4 ficheiros**: `cimrl.zip`
(16 nov 2026), `mobilis.zip` (9 dez 2026), `pombus.zip` (16 nov 2026) e
`tumg.zip` (16 nov 2026, 136 929 B, SHA-256
`baa3cd00c47f540b18d1797ea5df8825da120c8fce37a5761654905b681e3866`,
id Google Drive `1ttAzAvxnF5iE9zqU1uE7nmdMLkMUfykq`).

O `tumg.zip` é ainda o feed antigo de 2025, **caducado** e **inválido** no
MobilityData GTFS Validator 9.0.1 (`-c PT`):

- `ERROR invalid_character` (3)
- `ERROR missing_required_field` (2)
- `WARNING expired_calendar` (5), `missing_recommended_file` (1),
  `missing_recommended_field` (221), `route_color_contrast` (1),
  `stop_without_stop_time` (3), `stops_too_close` (3),
  `trip_coverage_not_active_for_next7_days` (1)

Por isso **não há entrada `tumg`** no catálogo nem nos packs. A Marinha Grande
continua coberta regionalmente pelo `cimrl` (103 paragens no concelho). Pedir à
CIMRL/TRENMO/Município da Marinha Grande um feed TUMG 2026/2027 válido e com
licença declarada (o NAP #10230 é CC BY 4.0, herdado).

Rascunho de pedido (enviar a CIMRL `https://cimregiaodeleiria.pt/`,
TRENMO `geral@trenmo.com`/`info.gtfs@trenmo.com` e Município da Marinha Grande):

> **Assunto:** GTFS atualizado da TUMG (Marinha Grande) para 2026/2027
>
> Bom dia. A pasta do NAP #10230 só contém o `tumg.zip` de 2025, cujo calendário
> terminou a 15/09/2026 e que tem erros de validação (`missing_required_field`,
> `invalid_character`). Podem publicar uma versão TUMG 2026/2027 válida na mesma
> pasta (ou indicar URL)? Obrigado. — brute maps,
> `https://github.com/bquelhas/brutemaps-data/issues`

A recolha do feed CIMRL/Mobilis/POMBUS já é feita por `gtfs/gohub/build.py`
(modo `existing`); quando o `tumg.zip` for substituído por um ficheiro válido,
basta acrescentar `NETWORKS["tumg"]` e validar (0 erros) antes de publicar.
