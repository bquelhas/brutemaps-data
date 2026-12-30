# A Onda — Lagos (urbano) — GTFS TRENMO, integração experimental não oficial

> **Aviso de licença:** feed **experimental e não oficial** (dados GTFS públicos
> da TRENMO para a rede urbana de Lagos, integrados por decisão do autor sem
> licença aberta confirmada). Não é produzido nem endossado pela TRENMO, Câmara
> Municipal de Lagos ou A Onda. **Licença desconhecida**: sem licença no feed,
> `gtfs.trenmo.com`, Mobility Database ou NAP Portugal; o Transitland indica
> «CC BY-ND 4.0» (`create_derived_product=no`), indício não confirmado e
> contraditado pelo NAP para Loulé. Por decisão do autor a 30/12/2026 foi
> integrado experimentalmente, com pedido de licença/registo NAP em
> `gtfs/algarve/README.md` (AMAL/TRENMO/municípios). Se o operador pedir a
> remoção, retirar; se confirmarem CC BY 4.0, actualizar licença e atribuição.

- **Rede:** A Onda — Mobilidade Urbana de Lagos (urbano)
- **Mobility Database:** `tld-4316`
- **Fonte:** <https://drive.google.com/uc?export=download&id=1aPfsxHqopxxcjV8HlRzImzxh_a6zRxGp>
  (TRENMO / Google Drive)
- **Recolha/verificação:** 30/12/2026; zip original 571 038 B, SHA-256
  `3abcc8e378c300794a5e6089cee05f2616938a384c1b6f3f244a450d8a156923`
  (`feed_version` 20261211; janela `2026-12-15`–`2027-12-31`)
- **Agência:** `aonda` — «A Onda - Mobilidade Urbana» (`Europe/Lisbon`, `pt`,
  282 762 944, `http://aonda.pt/`)
- **Build:** `gtfs/gohub/build.py algarve-a-onda` (modo `existing`; mantém a
  janela real do `feed_info` de origem, normaliza IDs/inteiros/`agency_lang`,
  remove `fare_*`/colunas não standard, ordena shapes, junta `calendar_dates`
  duplicados, exclui serviços não usados e gera `feed_info.txt`/`attributions.txt`
  com aviso experimental; zip determinístico). Raw/validação em `raw/` e
  `validation/` (ignorados pelo git; evidência local/privada).
- **Validação:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**;
  avisos: `missing_recommended_field` (564 `trip_headsign` em falta na origem),
  info `big_gap_in_service` (34) e `service_window_outside_feed_period` (11;
  calendário histórico 2025–2026 da fonte anterior à janela do `feed_info`).
- **Zip publicado:** `algarve-a-onda.zip` (376 047 B, SHA-256
  `119927007b05c725e4bf2e5b8c1e49473089ada8117182df747255567c9607a6`)

## Resultado

**1 agência, 10 rotas, 614 viagens, 306 paragens, 16 913 `stop_times`,
89 shapes (40 128 pontos), 11 calendários, 2 063 `calendar_dates`.**

Rotas: 1 Onda Vermelha, 2 Onda Azul, 3 Onda Rosa, 4 Onda Amarela, 5 Onda Laranja,
6 Onda Verde, 7 Onda Castanha, 8 Onda Lilás, 9 Onda Turquesa, 10 Onda Cinza.

Nota de normalização: a fonte tem **2 `stop_times` intermédias sem hora**
(`timepoint=0`, viagem `4-1-011-FE-U-08h42-Burgau`, sequências 42 e 44) — é
válido em GTFS e foi preservado sem inventar horas; o validador interno passou a
aceitar `arrival_time`/`departure_time` ambos vazios nesse caso (a MobilityData
já os aceitava).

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
cd gtfs/gohub && python3 build.py algarve-a-onda && python3 validar.py algarve-a-onda
```

Validar com MobilityData 9.0.1 (`-c PT`) e actualizar contagens/hashes neste
README, `gtfs-pt.json` e o board `boards/algarve-a-onda`.
