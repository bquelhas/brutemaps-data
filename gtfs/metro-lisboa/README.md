# Metro de Lisboa — GTFS oficial com traçados OSM (derivado)

**Estado a 30/12/2026:** feed derivado publicado em
`https://bquelhas.github.io/brutemaps-data/gtfs/metro-lisboa/metro-lisboa.zip`
e servido no catálogo `gtfs-pt.json` (entrada `metro-lisboa`; mantém-se
`confirmar: true` enquanto não houver confirmação escrita do operador).
A 30 dez 2026 o autor decidiu incluí-lo no pack `lisboa` (atribuição OSM e
licença `CC-BY-4.0 + ODbL-1.0`).

- **Fonte oficial:** `https://www.metrolisboa.pt/google_transit/googleTransit.zip`
  (precisa de User-Agent de browser; versão `23.04.01`, válida até 31 jul 2027).
  ZIP de origem: 610 155 B, SHA-256 `c772d461d091346116ee57a05cce3facd399776816fa76c02165ac7fbeddd789`.
  Licença dos horários/paragens: **CC BY 4.0** (Metropolitano de Lisboa, E.P.E.).
- **ZIP derivado:** 772 479 B, SHA-256 `01dab8bfa265a50a3b248a1eadee739ed197a0b063bcba8d8c4344914ed7221c`.
  Licença mista do derivado: horários/paragens **CC BY 4.0** (Metropolitano de
  Lisboa) + traçados **ODbL 1.0** (© OpenStreetMap contributors).
- **O que muda:** `shapes.txt` (os 36 shapes eram só retas entre estações: 380
  pontos → 8 087 pontos de via OSM), `feed_info.txt` (atribuição/versão) e novo
  `attributions.txt` (2 linhas: fonte CC BY 4.0 + OSM ODbL 1.0). **Todos os
  outros ficheiros ficam byte a byte iguais** (agency, routes, trips, stops,
  stop_times, calendar, calendar_dates, transfers, tarifários): 4 rotas, 5 106
  viagens, 74 paragens, 70 324 `stop_times`, 38 serviços — sem alterações.
  Mantêm-se os `shape_id`, `shape_pt_sequence` e a escala de
  `shape_dist_traveled` do `stop_times.txt` (interpolado pelas paragens).
- **Método:** relações OSM `route=subway` de Metropolitano de Lisboa
  (370761, 371021, 7734159, 7734160, 7734162), recortadas entre a primeira e a
  última paragem de cada shape e sentido; validação ≤ **150 m** em todas as
  paragens, com 0 paragens acima do limiar (máximo **113,1 m** em Marquês de
  Pombal, Azul; 0 acima de 150 m). PBF Geofabrik de 30/12/2026
  (432 326 794 B, SHA-256 `e202b6d76d0f689db15cc0df95f7069a065bb18ac7da1ef3befb6d34e1c0624e`);
  GeoJSON/estatísticas por shape em `relatorio.json` e `relatorio.csv`.

## Cobertura por linha (soma de shapes/sentidos/variantes)

| Linha | Shapes | Pontos antes → depois | km antes → depois | Pior paragem |
|---|---:|---:|---:|---|
| Azul (`Az`) | 14 | 162 → 2 703 | 112,92 → 121,04 | 113,1 m (Marquês de Pombal) |
| Amarela (`Am`) | 12 | 112 → 3 280 | 80,12 → 91,96 | 53,0 m (Cidade Universitária) |
| Verde (`Vd`) | 4 | 52 → 1 036 | 31,96 → 35,04 | 104,3 m (Baixa/Chiado) |
| Vermelha (`Vm`) | 6 | 54 → 1 068 | 44,62 → 46,90 | 106,2 m (São Sebastião) |
| **Total** | **36** | **380 → 8 087** | **269,62 → 294,94** | **113,1 m** |

## Validação MobilityData 9.0.1 (`-c PT`)

- **0 erros** no derivado (e na origem).
- Avisos herdados da fonte (57): `expired_calendar` 19, `missing_recommended_field` 2,
  `stops_too_close` 36; info `feed_valid_beyond_total_service_window` 1.
- Avisos novos do traçado OSM (18): `stop_too_far_from_shape` 16 (paragens entre
  100 m e 113,1 m do traçado; máximo em Marquês de Pombal) e
  `stop_too_far_from_shape_using_user_distance` 2 (máx. 106,1 m). Todos ≤150 m;
  a paragem GTFS está deslocada da via OSM, não se alteraram coordenadas de paragens.

## Actualizar

```sh
# snapshot OSM versionado + GTFS oficial actual (na raiz de brutemaps-data)
python3 gtfs/tracados-osm/atualizar.py --validator /caminho/gtfs-validator.jar --publicar
# ou reextrair também o PBF fresco da Geofabrik (precisa de osmium e shapely)
python3 gtfs/tracados-osm/atualizar.py --refresh-osm --validator /caminho/gtfs-validator.jar --publicar
```

O workflow semanal `.github/workflows/gtfs-tracados-osm.yml` faz o mesmo (PBF
fresco → snapshot → Metro Lisboa + Metro Porto → validação → commit/push) e
mantém o zip anterior se a validação falhar ou as viagens caírem >50 %.
