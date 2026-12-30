# Vai e Vem — Portimão (urbano) — GTFS TRENMO, integração experimental não oficial

> **Aviso de licença:** feed **experimental e não oficial** (dados GTFS públicos
> da TRENMO para a rede urbana de Portimão, integrados por decisão do autor sem
> licença aberta confirmada). Não é produzido nem endossado pela TRENMO, Câmara
> Municipal de Portimão ou Vai e Vem. **Licença desconhecida**: sem licença no
> feed, `gtfs.trenmo.com`, Mobility Database ou NAP Portugal; o Transitland indica
> «CC BY-ND 4.0» (`create_derived_product=no`), indício não confirmado e
> contraditado pelo NAP para Loulé. Por decisão do autor a 30/12/2026 foi
> integrado experimentalmente, com pedido de licença/registo NAP em
> `gtfs/algarve/README.md` (AMAL/TRENMO/municípios). Se o operador pedir a
> remoção, retirar; se confirmarem CC BY 4.0, actualizar licença e atribuição.

- **Rede:** Vai e Vem — Circuito Urbano de Portimão (urbano)
- **Mobility Database:** `tld-4317`
- **Fonte:** <https://drive.google.com/uc?export=download&id=1Ii02y25MCOilAaQixsZNs1rcgdvNoYCs>
  (TRENMO / Google Drive)
- **Recolha/verificação:** 30/12/2026; zip original 577 677 B, SHA-256
  `e1000bb6e35d3fdb063b6384e89a618f983b97a409d91746a4e4f181dfa82c0a`
  (`feed_version` 20261218; janela `2027-01-01`–`2027-12-31`)
- **Agência:** `vaievem` — «Vai e Vem - Circuito Urbano» (`Europe/Lisbon`, `pt`,
  282 415 104, <https://vamusalgarve.pt/#/pt/portimao/notices>)
- **Build:** `gtfs/gohub/build.py algarve-vai-e-vem` (modo `existing`; mantém a
  janela real do `feed_info` de origem, normaliza IDs/inteiros/`agency_lang`,
  remove `fare_*`/colunas não standard, ordena shapes, junta `calendar_dates`
  duplicados, exclui serviços não usados e gera `feed_info.txt`/`attributions.txt`
  com aviso experimental; zip determinístico). Raw/validação em `raw/` e
  `validation/` (ignorados pelo git; evidência local/privada).
- **Validação:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**;
  avisos: `missing_recommended_field` (887 `trip_headsign` em falta na origem),
  `route_color_contrast` (1: rota `001P`, `#FAC400` com texto branco), info
  `big_gap_in_service` (29), `future_feed` (1: início a 1 jan 2027 na data de
  validação 30 dez 2026), `service_window_outside_feed_period` (8; calendário
  histórico 2025–2026 da fonte) e `transfer_walking_speed_too_fast` (1).
- **Zip publicado:** `algarve-vai-e-vem.zip` (415 030 B, SHA-256
  `acfaee454189bead3b120ecd0ce5c93a3b8315f10fad942ca038ff3e26cfd2f2`)

## Resultado

**1 agência, 16 rotas, 887 viagens, 477 paragens, 21 602 `stop_times`,
94 shapes (35 769 pontos), 8 calendários, 2 040 `calendar_dates`, 5 transfers.**

Rotas (nome curto): 1P, 11, 12, 13, 14, 15, 16, 21N, 21P, 30, 33, 34, 35, 36,
37 e 38.

## Limitações

- Feed **experimental e não oficial**, integrado sem licença aberta confirmada;
  ver aviso e pedido em `gtfs/algarve/README.md`.
- Avisos informativos de calendário histórico (2025–2026), intervalos de serviço
  e contraste de cor herdados da fonte; os tarifários originais não são
  reproduzidos.
- Sem `trip_headsign` em muitas viagens (limitação da fonte, não bloqueante).
- Fotografia de 30/12/2026; actualizar quando a TRENMO publicar nova versão no
  mesmo URL (ou URL novo registado em `gtfs/algarve/README.md`).

## Actualizar

```sh
cd gtfs/gohub && python3 build.py algarve-vai-e-vem && python3 validar.py algarve-vai-e-vem
```

Validar com MobilityData 9.0.1 (`-c PT`) e actualizar contagens/hashes neste
README, `gtfs-pt.json` e o board `boards/algarve-vai-e-vem`.
