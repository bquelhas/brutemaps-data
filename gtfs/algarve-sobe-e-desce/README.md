# Sobe e Desce — Tavira (urbano) — GTFS TRENMO, integração experimental não oficial

> **Aviso de licença:** feed **experimental e não oficial** (dados GTFS públicos
> da TRENMO para a rede urbana de Tavira, integrados por decisão do autor sem
> licença aberta confirmada). Não é produzido nem endossado pela TRENMO, Câmara
> Municipal de Tavira, Junta de Freguesia de Tavira ou Sobe e Desce. **Licença
> desconhecida**: sem licença no feed, `gtfs.trenmo.com`, Mobility Database ou
> NAP Portugal; o Transitland indica «CC BY-ND 4.0»
> (`create_derived_product=no`), indício não confirmado e contraditado pelo NAP
> para Loulé. Por decisão do autor a 30/12/2026 foi integrado experimentalmente,
> com pedido de licença/registo NAP em `gtfs/algarve/README.md`
> (AMAL/TRENMO/municípios). Se o operador pedir a remoção, retirar; se
> confirmarem CC BY 4.0, actualizar licença e atribuição.

- **Rede:** Sobe e Desce — Transportes Urbanos de Tavira (urbano)
- **Mobility Database:** `tld-4322` (`is_official=false` na MDB)
- **Fonte:** <https://drive.google.com/uc?export=download&id=1C2KBOVsbm__ymWDgU1bXGbP0Gv3D2yo5>
  (TRENMO / Google Drive)
- **Recolha/verificação:** 30/12/2026; zip original 79 882 B, SHA-256
  `eaa3109ee8d46fe7b3521b44cf6b6cfadb25cac986aa281f8ed7022bf6c1ffb1`
  (`feed_version` 20261113; janela `2026-11-16`–`2027-12-31`)
- **Agência:** `sobeedesce` — «Sobe e Desce - Transportes Urbanos de Tavira»
  (`Europe/Lisbon`, `pt`, 281 322 546,
  <http://www.jftavira.pt/freguesia/informacoes-uteis/transportes>)
- **Build:** `gtfs/gohub/build.py algarve-sobe-e-desce` (modo `existing`;
  mantém a janela real do `feed_info` de origem, normaliza IDs/inteiros/
  `agency_lang`, remove colunas não standard, ordena shapes, junta
  `calendar_dates` duplicados, exclui serviços não usados e gera
  `feed_info.txt`/`attributions.txt` com aviso experimental; zip determinístico).
  Raw/validação em `raw/` e `validation/` (ignorados pelo git; evidência
  local/privada).
- **Validação:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**;
  info `big_gap_in_service` (25) e `service_window_outside_feed_period` (8;
  calendário histórico 2025–2026 da fonte anterior à janela do `feed_info`).
- **Zip publicado:** `algarve-sobe-e-desce.zip` (49 406 B, SHA-256
  `9f6ad9c75ebf1c26528d6e2d14d534eab56df40e4af108cd69a030f2cfe9159a`)

## Resultado

**1 agência, 2 rotas, 28 viagens, 51 paragens, 1 008 `stop_times`,
15 shapes (6 460 pontos), 8 calendários, 851 `calendar_dates`.**

Rotas (sem `route_short_name` na fonte): 0001 Linha Azul, 0002 Linha Vermelha.

## Limitações

- Feed **experimental e não oficial**, integrado sem licença aberta confirmada;
  ver aviso e pedido em `gtfs/algarve/README.md`.
- Avisos informativos de calendário histórico (2025–2026) e intervalos de serviço
  herdados da fonte.
- Fotografia de 30/12/2026; actualizar quando a TRENMO publicar nova versão no
  mesmo URL (ou URL novo registado em `gtfs/algarve/README.md`).

## Actualizar

```sh
cd gtfs/gohub && python3 build.py algarve-sobe-e-desce && python3 validar.py algarve-sobe-e-desce
```

Validar com MobilityData 9.0.1 (`-c PT`) e actualizar contagens/hashes neste
README, `gtfs-pt.json` e o board `boards/algarve-sobe-e-desce`.
