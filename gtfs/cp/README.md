# CP — GTFS oficial com traçados OSM (derivado) — **PUBLICADO (30/12/2026)**

**Estado a 30/12/2026:** feed derivado **publicado** em
`https://bquelhas.github.io/brutemaps-data/gtfs/cp/cp.zip` e ligado no
catálogo `gtfs-pt.json` (nome com atribuição OSM, licença `CC-BY-4.0 + ODbL-1.0`).
O autor decidiu activar já o feed; a confirmação escrita da CP (CC BY 4.0 dos
horários + ODbL 1.0 dos traçados OSM) continua pendente e por isso a entrada
mantém `"confirmar": true`. A 30 dez 2026 o autor decidiu **incluir o CP nos packs
públicos** (fonte derivada nos packs continentais e pack nacional `cp`), mantendo
a atribuição OSM e a licença mista.

- **Fonte oficial:** `https://publico.cp.pt/gtfs/gtfs.zip` (ZIP de 354 007 B,
  SHA-256 `1d4ea8157178a99faf109910d9e383f724a456c461189f769f998946b46caa25`,
  7 ficheiros, sem `shapes.txt`; 191 rotas, 1 820 viagens, 457 paragens).
  Licença dos horários/paragens: **CC BY 4.0** (CP — Comboios de Portugal, E.P.E.;
  confirmar antes de publicar).
- **ZIP derivado (publicado):** 3 353 449 B, SHA-256
  `2dc563db243a05e135178002f9bfa5c0300524b9978859f658f1c0f3f0153a50`.
  Licença do derivado: horários/paragens **CC BY 4.0** (CP) + traçados
  **ODbL 1.0** (© OpenStreetMap contributors).
- **Conteúdo:** `shapes.txt` novo (0 → 439 933 pontos; **180 shapes únicos**
  para **259 padrões** de 191 rotas, deduplicados por geometria), `trips.txt`
  (só preenche `shape_id`; todas as outras colunas/viagens iguais),
  `feed_info.txt` e `attributions.txt` novos (2 linhas: CP CC BY 4.0 + OSM
  ODbL 1.0). `agency`, `routes`, `stops`, `stop_times`, `calendar` e
  `calendar_dates` ficam **byte a byte iguais**; IDs e calendários intactos.
- **Cobertura:** **259/259 padrões** (257 por relação OSM + **2 costurados**
  Aveiro → Leça do Balio: Linha de Aveiro 2829189 → Porto Campanhã + Linha de
  Leixões 22791545 → Leça do Balio; 1 015 pts, 76,24 km, máx. **30,7 m**).
  Validação ≤ **150 m** em todas as paragens: **0 >150 m**; máximo global
  **126,7 m** (Figueira da Foz), como no plano.
- **Validação MobilityData 9.0.1 (`-c PT`): 0 erros**; avisos: herdados
  `duplicate_route_name` 186 e `unexpected_enum_value` 55 (route_type 109) +
  `stop_too_far_from_shape` 3 (máx. 125,5 m, Figueira da Foz); info
  `trip_with_shape_dist_traveled_but_no_shape_distances` 1 820 (o `shapes.txt`
  não leva `shape_dist_traveled`: o `stop_times.txt` oficial tem distâncias
  por rota que divergem entre padrões que partilham a mesma geometria; sem
  distâncias no shape não há erros nem avisos de distância e mantém-se o
  `stop_times.txt` intacto).
- **PBF/proveniência:** Geofabrik `portugal-latest.osm.pbf` fresco de
  30/12/2026 (432 326 794 B, SHA-256
  `e202b6d76d0f689db15cc0df95f7069a065bb18ac7da1ef3befb6d34e1c0624e`);
  snapshot OSM das 175 relações `route=train` da CP em
  `gtfs/tracados-osm/fonte/osm-relacoes-cp.json.gz` (2 144 338 B, SHA-256
  `a9745b520dca69be874e87ead884be2076739bf44f477c5ceaff2eef0e6d474f`).
  Estatísticas por shape em `relatorio.json` e `relatorio.csv`.

## Pendente / notas

1. **Confirmação escrita da CP** para o feed derivado (CC BY 4.0 dos horários +
   ODbL 1.0 dos traçados OSM) — a entrada do catálogo mantém `confirmar: true`.
2. **Packs:** CP entrou por decisão do autor (30 dez 2026) nos packs de Portugal
   continental (`porto`…`braganca` e `braga`) e no pack nacional `cp`; Madeira e
   Açores ficam sem CP (0 viagens lá).
3. Actualização semanal: `.github/workflows/gtfs-tracados-osm.yml` inclui
   `cp` em `--feeds` (snapshot `osm-relacoes-cp.json.gz` versionado).

## Regenerar (na torre ou PC com shapely)

```sh
python3 gtfs/tracados-osm/atualizar.py --feeds cp \
  --osm-json gtfs/tracados-osm/fonte/osm-relacoes-cp.json.gz \
  --osm-meta gtfs/tracados-osm/fonte/osm-relacoes-cp.meta.json \
  --validator /caminho/gtfs-validator.jar --publicar
```
