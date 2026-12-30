# GIRO — Albufeira (urbano) — GTFS TRENMO, integração experimental não oficial

> **Aviso de licença:** feed **experimental e não oficial** (dados GTFS públicos
> da TRENMO para a rede urbana de Albufeira, integrados por decisão do autor sem
> licença aberta confirmada). Não é produzido nem endossado pela TRENMO, Câmara
> Municipal de Albufeira ou GIRO. **Licença desconhecida**: sem licença no feed,
> `gtfs.trenmo.com`, Mobility Database ou NAP Portugal; o Transitland indica
> «CC BY-ND 4.0» (`create_derived_product=no`), indício não confirmado e
> contraditado pelo NAP para Loulé. Por decisão do autor a 30/12/2026 foi
> integrado experimentalmente, com pedido de licença/registo NAP em
> `gtfs/algarve/README.md` (AMAL/TRENMO/municípios). Se o operador pedir a
> remoção, retirar; se confirmarem CC BY 4.0, actualizar licença e atribuição.

- **Rede:** GIRO — Transportes Urbanos de Albufeira (urbano)
- **Mobility Database:** `tld-4320`
- **Fonte:** <https://drive.google.com/uc?export=download&id=1tkKV40lQlFcLiJhq8SwZQdxNVjFclRCA>
  (TRENMO / Google Drive)
- **Recolha/verificação:** 30/12/2026; zip original 282 527 B, SHA-256
  `ea253173907c1098fd5e58f7ccf403084145ef0d90f0124c9b155e069c2b6799`
  (`feed_version` 20261218; janela `2027-01-01`–`2027-12-31`)
- **Agência:** `giro` — «GIRO - Transportes Urbanos» (`Europe/Lisbon`, `pt`,
  289 580 611, <https://vamusalgarve.pt/#/pt/albufeira/schedules>)
- **Build:** `gtfs/gohub/build.py algarve-giro-albufeira` (modo `existing`;
  mantém a janela real do `feed_info` de origem, normaliza IDs/inteiros/
  `agency_lang`, remove `fare_*`/colunas não standard, ordena shapes, junta
  `calendar_dates` duplicados, exclui serviços não usados e gera
  `feed_info.txt`/`attributions.txt` com aviso experimental; zip determinístico).
  Raw/validação em `raw/` e `validation/` (ignorados pelo git; evidência
  local/privada).
- **Validação:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**;
  avisos: `missing_recommended_field` (611 `trip_headsign` em falta na origem),
  info `big_gap_in_service` (22), `future_feed` (1: início a 1 jan 2027 na data
  de validação 30 dez 2026) e `service_window_outside_feed_period` (13;
  calendário histórico 2025–2026 da fonte anterior à janela do `feed_info`).
- **Zip publicado:** `algarve-giro-albufeira.zip` (214 582 B, SHA-256
  `382a6e94dbe579aed684cdc542e58cd5a93c5379f2b52cf7fc87398e567524c6`)

## Resultado

**1 agência, 11 rotas, 611 viagens, 230 paragens, 17 117 `stop_times`,
33 shapes (13 230 pontos), 13 calendários, 2 559 `calendar_dates`.**

Rotas: 1 Circular Albufeira (via Vale Navio), 2 Circular Albufeira (via Pq.
Lúdico), 3 Circular Albufeira (via Marina), 4 Circular Albufeira (via Vale
Pedras), 5 Circular Fontaínhas (via Ferreiras), 6 Terminal – Rocha Baixinha,
7 Circular AlgarveShopping – Guia – Galé, 8 Circular Galé – Guia –
AlgarveShopping, 9 Vale Sta. Maria – Patã de Baixo (via Terminal), 10 Circular
Centro Histórico, 11 Circular Ferreiras (via Fontaínhas).

## Limitações

- Feed **experimental e não oficial**, integrado sem licença aberta confirmada;
  ver aviso e pedido em `gtfs/algarve/README.md`.
- Avisos informativos de calendário histórico (2025–2026) e intervalos de serviço
  herdados da fonte; os tarifários originais não são reproduzidos.
- Sem `trip_headsign` em muitas viagens (limitação da fonte, não bloqueante).
- Fotografia de 30/12/2026; actualizar quando a TRENMO publicar nova versão no
  mesmo URL (ou URL novo registado em `gtfs/algarve/README.md`).

## Actualizar

```sh
cd gtfs/gohub && python3 build.py algarve-giro-albufeira && python3 validar.py algarve-giro-albufeira
```

Validar com MobilityData 9.0.1 (`-c PT`) e actualizar contagens/hashes neste
README, `gtfs-pt.json` e o board `boards/algarve-giro-albufeira`.
