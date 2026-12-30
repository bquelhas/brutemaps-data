# VAMUS Algarve — regional (GTFS TRENMO, integração experimental não oficial)

> **Aviso de licença:** feed **experimental e não oficial** (dados GTFS públicos
> publicados pela **TRENMO** para a VAMUS/AMAL, mas integrados por decisão do autor
> sem licença aberta confirmada). Não é produzido nem endossado pela TRENMO, AMAL,
> VIZUR ou pelos municípios do Algarve. **Licença desconhecida**: não há licença
> no feed, no site `gtfs.trenmo.com`, na Mobility Database nem no NAP Portugal; o
> Transitland indica «CC BY-ND 4.0» (`create_derived_product=no`) para os 8 feeds
> do Algarve — incluindo Loulé, que tem CC BY 4.0 no NAP — pelo que é apenas um
> indício não confirmado (e CC BY-ND não permite obras derivadas). Por decisão do
> autor a 30/12/2026 o feed foi integrado experimentalmente, com pedido de licença
> e registo no NAP preparado em `gtfs/algarve/README.md` (AMAL/TRENMO/municípios).
> Se o operador/AMAL pedir a remoção, retirar o feed; se confirmarem CC BY 4.0,
> actualizar licença e atribuição.

- **Rede:** VAMUS Algarve — transporte rodoviário regional, 16 concelhos (operado
  por VIZUR; dados publicados pela TRENMO)
- **Mobility Database:** `tld-4315`
- **Fonte:** <https://drive.google.com/uc?export=download&id=1CM8O4ndsfSJhka42SxFUZ9eB-wE10NqX>
  (`gtfs.trenmo.com`, Google Drive da TRENMO)
- **Recolha/verificação:** 30/12/2026; zip original 2 717 188 B, SHA-256
  `41dcf2ed7b7d59167e10dd9c894a1c5f6fffae11eb58cac1a639f830c8a141ce`
  (`feed_version` 20261028; janela `2026-10-31`–`2027-12-31`)
- **Agência:** `vizur` — «Vamus Algarve» (`Europe/Lisbon`, `pt`, 300 074 830)
- **Build:** `gtfs/gohub/build.py vamus` (modo `existing`; normaliza IDs/inteiros,
  `agency_lang`, mantém a janela real do `feed_info` de origem, remove
  `fare_*`/colunas não standard, ordena shapes, junta `calendar_dates`
  duplicados, exclui serviços não usados e gera `feed_info.txt`/`attributions.txt`
  com aviso experimental; zip determinístico). Raw/validação em `raw/` e
  `validation/` (ignorados pelo git; evidência local/privada).
- **Validação:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**;
  avisos: `missing_recommended_field` (1 306 `trip_headsign` em falta na origem),
  info `big_gap_in_service` (134), `service_window_outside_feed_period` (28;
  calendário histórico 2025–2026 da fonte anterior à janela do `feed_info`) e
  `transfer_walking_speed_too_fast` (1).
- **Zip publicado:** `vamus.zip` (1 809 836 B, SHA-256
  `1537df02eae675f673f9ad7a05fdcd7c21232a68453d4655f6797de0a06867bb`)

## Resultado

**1 agência, 72 rotas, 1 308 viagens, 2 852 paragens, 42 549 `stop_times`,
329 shapes (180 321 pontos), 28 calendários, 4 981 `calendar_dates`, 26
transfers.** Corresponde às linhas regionais numeradas (1–130) entre os 16
concelhos do Algarve; a versão de origem trazia também o serviço `EB-U` sem
viagens, que a normalização removeu (com as suas 412 `calendar_dates`). Horários,
paragens e calendários das viagens ficaram intactos (coordenadas arredondadas a
6 casas, como nos restantes feeds).

## Limitações

- Feed **experimental e não oficial**, integrado sem licença aberta confirmada;
  ver aviso e pedido em `gtfs/algarve/README.md`.
- Avisos informativos de calendário histórico (2025–2026) e intervalos de serviço
  herdados da fonte; os preços/tarifários originais (`fare_attributes.txt`,
  `fare_rules.txt`) não são reproduzidos no feed normalizado.
- Sem `trip_headsign` em muitas viagens (limitação da fonte, não bloqueante).
- Os dados são a fotografia de 30/12/2026; actualizar quando a TRENMO publicar
  nova versão no mesmo URL (ou URL novo no `gtfs/algarve/README.md`).

## Actualizar

```sh
cd gtfs/gohub && python3 build.py vamus && python3 validar.py vamus
```

Validar com MobilityData 9.0.1 (`-c PT`) e actualizar contagens/hashes neste
README, `gtfs-pt.json` e o board `boards/vamus` (`python3 build_boards.py vamus`
na torre, porque o board usa o URL publicado).
