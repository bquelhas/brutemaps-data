# Metro do Porto — GTFS oficial com traçados OSM (derivado)

**Estado a 30/12/2026:** feed derivado publicado em
`https://bquelhas.github.io/brutemaps-data/gtfs/metro-porto/metro-porto.zip` e
servido no catálogo `gtfs-pt.json` (entrada `metro-porto`).

- **Fonte oficial:** `https://www.metrodoporto.pt/metrodoporto/uploads/document/file/794/google_transit.zip`
  (versão `2026-09-01`–`2026-12-31`). ZIP de origem: 378 715 B, SHA-256
  `a80b753a9f462984f56ff25c7d165f42d5bda7ff38a3ddec1f1c95c1efcfa528`.
  Licença dos horários/paragens: **CC BY 4.0** (Metro do Porto, S.A.).
- **ZIP derivado:** 414 066 B, SHA-256 `91bb8009c2158ac46feaf476d996fac08c0aa934a6b813dd05b04d58ce24dff6`.
  Licença mista: horários/paragens **CC BY 4.0** (Metro do Porto) + traçados
  **ODbL 1.0** (© OpenStreetMap contributors).
- **O que muda:** `shapes.txt` (10 dos 12 shapes substituídos por via OSM:
  A, B, C, E e F, nos 2 sentidos; 366 → 5 878 pontos), `feed_info.txt`
  (atribuição/versão) e novo `attributions.txt`. **A linha D (`DG`/`DR`) fica
  intacta** (36 pontos, 11,26 km, troço curvo real; máx. 0,3 m às paragens —
  nunca se substitui um shape bom da fonte). Todos os outros ficheiros ficam
  byte a byte iguais: 7 rotas, 2 941 viagens, 85 paragens, 64 317 `stop_times`,
  19 serviços — sem alterações; mantêm-se `shape_id`, `shape_pt_sequence` e o
  `shape_dist_traveled` fica em branco como na fonte (a fonte não usa distâncias
  em shapes/stop_times).
- **Método:** relações OSM `route=light_rail` do Metro do Porto (6064924,
  5750428, 6065644, 15866972, 6064750), recortadas entre a primeira e a última
  paragem; o corte remove as caudas extra de A/F (A: 20,59 → 15,58 km; F:
  20,59 → 16,33 km por sentido). Validação ≤ **150 m** em todas as paragens,
  0 acima do limiar; máximo **45,5 m** (Póvoa de Varzim, B). PBF Geofabrik de
  30/12/2026 (432 326 794 B, SHA-256
  `e202b6d76d0f689db15cc0df95f7069a065bb18ac7da1ef3befb6d34e1c0624e`).
  Estatísticas por shape em `relatorio.json` e `relatorio.csv`.

## Cobertura por linha (soma dos 2 sentidos)

| Linha | Shapes | Pontos antes → depois | km antes → depois | Nota |
|---|---:|---:|---:|---|
| A (`AG`/`AR`) | 2 | 66 → 1 226 | 41,18 → 31,16 | remove cauda extra; pior 44,8 m (Campanhã) |
| B (`BG`/`BR`) | 2 | 72 → 1 392 | 64,88 → 66,94 | pior 45,5 m (Póvoa de Varzim) |
| C (`CG`/`CR`) | 2 | 48 → 1 138 | 36,48 → 39,06 | pior 44,8 m (Campanhã) |
| **D (`DG`/`DR`)** | **2** | **72 → 72** | **22,52 → 22,52** | **mantido da fonte** (shape bom, 0,3 m) |
| E (`EG`/`ER`) | 2 | 42 → 938 | 31,28 → 33,34 | pior 44,8 m (Campanhã) |
| F (`FG`/`FR`) | 2 | 66 → 1 112 | 41,18 → 32,66 | remove cauda extra |
| **Total** | **12** | **366 → 5 878** | **237,52 → 225,68** | **10 substituídos + 2 mantidos** |

## Validação MobilityData 9.0.1 (`-c PT`)

- **0 erros** no derivado (e na origem).
- Sem avisos novos do traçado (todos os stops ≤45,5 m do shape). Avisos
  herdados da fonte: `expired_calendar` 12, `feed_expiration_date7_days` 1,
  `missing_feed_contact_email_and_url` 1, `missing_recommended_field` 14,
  `trip_coverage_not_active_for_next7_days` 1 (total 29; origem 30).

## Actualizar

```sh
python3 gtfs/tracados-osm/atualizar.py --validator /caminho/gtfs-validator.jar --publicar
python3 gtfs/tracados-osm/atualizar.py --refresh-osm --validator /caminho/gtfs-validator.jar --publicar
```

O workflow semanal `.github/workflows/gtfs-tracados-osm.yml` actualiza o PBF/
snapshot e reconstrói Metro Lisboa e Metro Porto, validando antes de publicar.
