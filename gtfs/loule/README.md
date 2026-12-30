# Apanha-me! — Loulé (urbano) — GTFS oficial normalizado

- **Rede:** Apanha-me! — Transportes Urbanos de Loulé (Município de Loulé; dados publicados pela TRENMO)
- **Fonte oficial:** https://drive.google.com/uc?export=download&id=1w92h129CWNSoImBRZQOWT6KRPzSFwJ42
  (NAP Portugal #10216, `https://nap-portugal.imt-ip.pt/nap/multimodalsupplydetail/10216`)
- **Recolha:** 30/12/2026; zip original 96 861 B, SHA-256
  `c2e07d251ae3ebe274a7fa8f4843daa2b3b43333f71117fa945bb43c0f218d4e`
  (`feed_version` 20261125; janela `2026-11-30`–`2027-12-31`)
- **Licença:** **CC BY 4.0** — confirmada no registo NAP #10216
  (`contractOrLicence`: «Licença e grátis»; descrição «CC BY 4.0 (Creative Commons
  Attribution 4.0)»; proprietário: Município de Loulé). Atribuição no `attributions.txt`:
  «Município de Loulé — Apanha-me! (dados publicados pela TRENMO) — CC BY 4.0».
- **Fuso:** `Europe/Lisbon`
- **Build:** `gtfs/gohub/build.py loule` (modo `existing`; remove ficheiros não standard,
  normaliza IDs/inteiros, gera `feed_info.txt` e `attributions.txt`; zip determinístico).
- **Validação:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**;
  avisos: `missing_recommended_field` (42 viagens sem `trip_headsign`),
  info: `big_gap_in_service` (12). Relatório em `validation/report.json` / `report.html`.
- **Contagens:** 1 agência, **7 rotas**, **239 viagens**, **141 paragens**,
  **5 963 stop_times**, 18 shapes, 9 calendários, 1 172 `calendar_dates`, 5 transfers.

Rotas: 1 Amarela, 2 Azul, 3 Vermelha, 4 Verde, 5 Branca, 6 Roxa, 7 Verde Nocturna.

## Actualizar

```sh
cd gtfs/gohub && python3 build.py loule && python3 validar.py loule
```

O workflow diário `gtfs-gohub.yml` também reconstrói esta rede quando o Google Drive
publicar uma versão nova. Se o URL/ficheiro mudar, actualizar `NETWORKS["loule"]["url"]`.
