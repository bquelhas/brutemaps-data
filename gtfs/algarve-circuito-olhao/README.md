# Circuito Olhão (urbano) — GTFS TRENMO, integração experimental não oficial

> **Aviso de licença:** feed **experimental e não oficial** (dados GTFS públicos
> da TRENMO para o Circuito Olhão, integrados por decisão do autor sem licença
> aberta confirmada). Não é produzido nem endossado pela TRENMO, Câmara Municipal
> de Olhão ou CUBO. **Licença desconhecida**: sem licença no feed,
> `gtfs.trenmo.com`, Mobility Database ou NAP Portugal; o Transitland indica
> «CC BY-ND 4.0» (`create_derived_product=no`), indício não confirmado e
> contraditado pelo NAP para Loulé. Por decisão do autor a 30/12/2026 foi
> integrado experimentalmente, com pedido de licença/registo NAP em
> `gtfs/algarve/README.md` (AMAL/TRENMO/municípios). Se o operador pedir a
> remoção, retirar; se confirmarem CC BY 4.0, actualizar licença e atribuição.

- **Rede:** Circuito Olhão — transporte urbano de Olhão (operador CUBO)
- **Mobility Database:** `tld-4319` (`is_official=false` na MDB)
- **Fonte:** <https://drive.google.com/uc?export=download&id=1X5uXAYJ5ItxMhrnDZSz3v9-U3kgL6QbJ>
  (TRENMO / Google Drive)
- **Recolha/verificação:** 30/12/2026; zip original 50 554 B, SHA-256
  `6de752c48182aeafa184e99b00105e180d5d14f0ef523b5dc3c7c4411af0ee3b`
  (`feed_version` 20260821; janela `2026-08-25`–`2027-12-31`)
- **Agência:** `circuitoolhao` — «CUBO» (`Europe/Lisbon`, `pt`, 289 702 157,
  <https://www.vamusalgarve.pt/#/pt/olhao/notices>)
- **Build:** `gtfs/gohub/build.py algarve-circuito-olhao` (modo `existing`;
  mantém a janela real do `feed_info` de origem, normaliza IDs/inteiros/
  `agency_lang`, remove `fare_*`/colunas não standard, ordena shapes, junta
  `calendar_dates` duplicados, exclui serviços não usados e gera
  `feed_info.txt`/`attributions.txt` com aviso experimental; zip determinístico).
  Raw/validação em `raw/` e `validation/` (ignorados pelo git; evidência
  local/privada).
- **Validação:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**;
  único aviso/info: `service_window_outside_feed_period` (2; calendário histórico
  2025–2026 da fonte anterior à janela do `feed_info`).
- **Zip publicado:** `algarve-circuito-olhao.zip` (39 929 B, SHA-256
  `e91c0095ea80841771d8a165c020341c38d108c07e17ccd6a0c5d49d115565f6`)

## Resultado

**1 agência, 4 rotas, 129 viagens, 87 paragens, 3 206 `stop_times`,
9 shapes (2 218 pontos), 2 calendários, 37 `calendar_dates`.**

Rotas (sem `route_short_name` na fonte): 0001 Linha Azul, 0002 Linha Amarela,
0003 Linha Verde, 0004 Linha Azul A.

## Limitações

- Feed **experimental e não oficial**, integrado sem licença aberta confirmada;
  ver aviso e pedido em `gtfs/algarve/README.md`.
- Aviso informativo de calendário histórico (2025–2026) herdado da fonte; os
  tarifários originais não são reproduzidos.
- Fotografia de 30/12/2026; actualizar quando a TRENMO publicar nova versão no
  mesmo URL (ou URL novo registado em `gtfs/algarve/README.md`).

## Actualizar

```sh
cd gtfs/gohub && python3 build.py algarve-circuito-olhao && python3 validar.py algarve-circuito-olhao
```

Validar com MobilityData 9.0.1 (`-c PT`) e actualizar contagens/hashes neste
README, `gtfs-pt.json` e o board `boards/algarve-circuito-olhao`.
