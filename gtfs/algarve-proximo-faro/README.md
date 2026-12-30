# Próximo — Faro (urbano) — GTFS TRENMO, integração experimental não oficial

> **Aviso de licença:** feed **experimental e não oficial** (dados GTFS públicos
> da TRENMO para a rede urbana de Faro, integrados por decisão do autor sem
> licença aberta confirmada). Não é produzido nem endossado pela TRENMO, Câmara
> Municipal de Faro ou Próximo. **Licença desconhecida**: sem licença no feed,
> `gtfs.trenmo.com`, Mobility Database ou NAP Portugal; o Transitland indica
> «CC BY-ND 4.0» (`create_derived_product=no`), indício não confirmado e
> contraditado pelo NAP para Loulé. Por decisão do autor a 30/12/2026 foi
> integrado experimentalmente, com pedido de licença/registo NAP em
> `gtfs/algarve/README.md` (AMAL/TRENMO/municípios). Se o operador pedir a
> remoção, retirar; se confirmarem CC BY 4.0, actualizar licença e atribuição.

- **Rede:** Próximo — Transportes Urbanos de Faro (urbano)
- **Mobility Database:** `tld-4321`
- **Fonte:** <https://drive.google.com/uc?export=download&id=1xNHjM7yl-SS1jCkGrvIBBlOhUkFfNBjY>
  (TRENMO / Google Drive)
- **Recolha/verificação:** 30/12/2026; zip original 233 664 B, SHA-256
  `34e761bda29b2b72d7f3fa1766d15289b0825285d023252ca6aa694a134b6944`
  (`feed_version` 20261218; janela `2027-01-01`–`2027-12-31`)
- **Agência:** `pxm` — «Próximo - Transportes Urbanos de Faro» (`Europe/Lisbon`,
  `pt`, 289 899 760, <https://www.proximo.pt/pt/>)
- **Build:** `gtfs/gohub/build.py algarve-proximo-faro` (modo `existing`;
  mantém a janela real do `feed_info` de origem, normaliza IDs/inteiros/
  `agency_lang`, remove `fare_*`/colunas não standard, ordena shapes, junta
  `calendar_dates` duplicados, exclui serviços não usados e gera
  `feed_info.txt`/`attributions.txt` com aviso experimental; zip determinístico).
  Raw/validação em `raw/` e `validation/` (ignorados pelo git; evidência
  local/privada).
- **Validação:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**;
  avisos: `missing_recommended_field` (639 `trip_headsign` em falta na origem),
  info `big_gap_in_service` (15), `future_feed` (1: início a 1 jan 2027 na data
  de validação 30 dez 2026) e `service_window_outside_feed_period` (9;
  calendário histórico 2025–2026 da fonte anterior à janela do `feed_info`).
- **Zip publicado:** `algarve-proximo-faro.zip` (188 316 B, SHA-256
  `8315b917b677ab0965a67e8e064c1c1c156cd3cbe8ad162c0a220ff3d426a6ed`)

## Resultado

**1 agência, 14 rotas, 745 viagens, 189 paragens, 18 846 `stop_times`,
29 shapes (8 443 pontos), 9 calendários, 1 323 `calendar_dates`.**

Rotas: 1, 1A, 2, 3, 4N, 4P, 5, 5A, 14, 15, 16, 17, 18, 19.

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
cd gtfs/gohub && python3 build.py algarve-proximo-faro && python3 validar.py algarve-proximo-faro
```

Validar com MobilityData 9.0.1 (`-c PT`) e actualizar contagens/hashes neste
README, `gtfs-pt.json` e o board `boards/algarve-proximo-faro`.
