# Carris — GTFS oficial com traçados OSRM para as viagens sem `shape_id` (derivado) — **PUBLICADO (30/12/2026)**

**Estado a 30/12/2026:** feed derivado **publicado** em
`https://bquelhas.github.io/brutemaps-data/gtfs/carris/carris.zip` e ligado no
catálogo `gtfs-pt.json` (URL derivada, nome com atribuição OpenStreetMap,
licença `CC-BY-4.0 + ODbL-1.0`). A entrada `carris` original não tinha
`confirmar` (o GTFS oficial da Carris é CC BY 4.0), por isso não é acrescentado
`confirmar: true`. **Fora de packs** (decisão do autor; este trabalho não mexe em packs).

- **Fonte oficial:** `https://gateway.carris.pt/gateway/gtfs/api/v2.8/GTFS`
  (ZIP de 50 239 090 B, SHA-256
  `0accae0201c56a389c29d4ebbac6c80f02daa1f9e8c513032acfec8a56b226d7`,
  `feed_version` `20261230`, validade `20261230`–`20270114`; 9 ficheiros:
  `agency`, `calendar`, `calendar_dates`, `feed_info`, `routes`, `shapes`,
  `stops`, `stop_times`, `trips`; 1 agência, 178 rotas, 92 657 viagens,
  2 352 paragens, 2 601 374 `stop_times`, **301 shapes** oficiais).
  Licença dos horários/paragens: **CC BY 4.0** (Carris — Companhia Carris de
  Ferro de Lisboa, S.A.).
- **ZIP derivado (publicado):** 47 404 531 B, SHA-256
  `c550dbdb18cb3e5f3150017a8577afde906337a6c4e5977f110e85938836e6c4`.
  Licença do derivado: horários/paragens **CC BY 4.0** (Carris) + traçados
  **ODbL 1.0** (© OpenStreetMap contributors).
- **Conteúdo:** 301 shapes oficiais **intactos** + **11 shapes OSRM** novos
  (6 376 pontos; 312 shapes no total); `trips.txt` só ganha `shape_id` nas
  **2 901 viagens** que o não tinham; `stop_times.txt` mantém horas, paragens,
  sequências e todos os campos, com o ajuste mínimo de
  `shape_dist_traveled` descrito abaixo; `feed_info.txt` actualizado com
  atribuição/contacto e `feed_version` `20261230+osm-d6a3725a`;
  `attributions.txt` novo (2 linhas: Carris CC BY 4.0 + OSM ODbL 1.0).
  `agency`, `calendar`, `calendar_dates`, `routes` e `stops` ficam **byte a
  byte iguais** à fonte.

## Cobertura antes/depois

| | Antes (oficial) | Depois (derivado) |
|---|---:|---:|
| Viagens com `shape_id` | 89 756 / 92 657 (**96,87 %**) | **92 657 / 92 657 (100 %)** |
| Viagens sem `shape_id` | **2 901** em 5 linhas (6 `route_id`) | **0** |
| Shapes | 301 oficiais | 301 oficiais intactos + 11 OSRM = **312** |
| Paragens >150 m do shape (todos os shapes) | 0 nos 301 oficiais | **0** (máx. oficial 25,2 m; máx. novo 53,1 m) |

Linhas tratadas (os 11 padrões únicos de paragens; nenhum reutilizou um shape
oficial porque nenhuma sequência exacta de paragens coincide com viagens que já
tinham `shape_id`):

| Linha | `route_id` | Viagens sem shape | Padrões | Shapes OSRM novos | Pontos | Máx. paragem | >150 m |
|---|---|---:|---:|---|---:|---:|---:|
| **71B** | `278_0` | 274 | 1 (circular) | `osm-1f0b6cb77e55` | 621 | 42,3 m | 0 |
| **746** | `108_0` | 1 082 | 2 | `osm-647cc2240907`, `osm-9575038ddd9c` | 626 + 654 | 12,7 m | 0 |
| **758** | `150_4` | 10 | 2 | `osm-5605cc953373`, `osm-81c0e51d6fd9` | 275 + 158 | 10,6 m | 0 |
| **783** | `203_0`, `203_2` | 1 149 | 4 | `osm-da9e47784ad0`, `osm-46de2189ea4f`, `osm-838a0d027f08`, `osm-1083b7a974e8` | 774 + 801 + 775 + 656 | 13,6 m | 0 |
| **799** | `120_0` | 386 | 2 | `osm-7a2f0ff60737`, `osm-9331ff412c2b` | 551 + 485 | 53,1 m | 0 |
| **Total** | | **2 901** | **11** | **11** | **6 376** | **53,1 m** | **0** |

Validação geométrica interna (distância de cada paragem à polilinha do shape,
projeção equiretangular): **312 shapes / 315 padrões / 8 467 paragens de
padrão**, máximo global **53,1 m** (paragem `10819` Colégio Militar (Metro),
linha 799, nos dois sentidos), **0 >150 m**. Os 301 shapes oficiais mantêm o
máximo de 25,2 m e 0 >150 m (não pioram; linhas e geometria originais
preservadas byte a byte).

## Método

1. Descarrega o GTFS oficial actual (User-Agent `brutemaps-data-carris-shapes/1.0`)
   e detecta viagens com `shape_id` vazio.
2. Agrupa-as pela **sequência exacta de paragens** (`stop_times` ordenado por
   `stop_sequence`). Se existir outra viagem, com shape oficial, com a mesma
   sequência, reutiliza esse shape (validando ≤150 m; actualmente **0** casos).
3. Caso contrário, pede a geometria rodoviária ao **OSRM** (`driving`,
   `router.project-osrm.org`, fallback `routing.openstreetmap.de`) com as
   paragens como waypoints, um pedido de cada vez com pausa ≥1 s. O resultado
   fica em cache versionado em `fonte/osrm-carris.json.gz` (11 padrões,
   9 980 B, SHA-256
   `2fd166ce4c4d7eba8d4587298524e6677baf351fab3c602fd7fa5edb390be520`,
   provider `osrm`, extraído a 30/12/2026; ver
   `fonte/osrm-carris.meta.json`). Em builds seguintes só se pedem padrões
   novos; o build actual usou **0 pedidos HTTP** (tudo em cache).
4. Valida todas as paragens do padrão contra a polilinha OSRM (limiar **150 m**).
   Uma proposta que exceda o limiar ou falhe o OSRM **não é aplicada**: as
   viagens desse padrão ficam sem `shape_id` e a falha é registada em
   `relatorio.json`/`relatorio.csv` (nunca há fallback para linha recta nem
   invenção de horários/paragens). Neste build **0 falhas**.
5. `shape_dist_traveled` dos shapes novos é interpolado entre a projeção das
   paragens no shape e as distâncias do `stop_times` oficial (extrapolação
   linear nos extremos; escala uniforme se as âncoras forem inválidas), para
   não introduzir erros de distância no validador.
6. Zip determinístico (datas fixas `2026-01-01`, ordem de ficheiros ordenada,
   gzip do snapshot com `mtime=0`): o mesmo oficial + snapshot gera o mesmo
   SHA-256.

### Único ajuste nos `stop_times` oficiais (erros herdados da fonte)

O GTFS oficial da Carris tem **3 704 erros** MobilityData 9.0.1
`trip_distance_exceeds_shape_distance` (e 24 714 avisos
`trip_distance_exceeds_shape_distance_below_threshold`): em 28 418 viagens com
shape oficial, o último `stop_times.shape_dist_traveled` excede em 1 m ou mais
a distância máxima do shape oficial (até ~92 m nos casos extremos). Como os
shape ids e os shapes oficiais têm de ficar intactos, o derivado **limita
( clamp ) apenas esses 28 418 valores de `shape_dist_traveled`** (um por
viagem, no último `stop_sequence`) ao máximo do respectivo shape. **Nenhuma
hora, paragem, sequência, serviço, calendário ou trip é alterada** — verificado
linha a linha nos 2 601 374 `stop_times` (`stop_times_schedule_fields_identical:
true`, `stop_times_shape_dist_changed_rows: 28418`). Isto elimina os 3 704
erros da fonte mantendo os 301 shapes bons tal como estão.

## Atribuição e validação

- **Atribuição:** `attributions.txt` com duas linhas — `carris-source`
  (`Carris - Companhia Carris de Ferro de Lisboa, S.A. — horários e paragens
  (CC BY 4.0)`, agência `1`, produtor/operador) e `osm-shapes`
  (`© OpenStreetMap contributors — traçados OSRM (ODbL 1.0)`); `feed_info.txt`
  menciona ambas as licenças e acrescenta `feed_contact_url`.
- **Validação interna** (`gtfs/carris/validar.py`, reutiliza
  `gtfs/tracados-osm/validar.py`): `ok: true`, 0 erros; 92 657 viagens, 312
  shapes, 145 136 pontos de shape; geometria 53,1 m máx., 0 >150 m.
- **MobilityData GTFS Validator 9.0.1 (`-c PT`): 0 erros** no derivado
  (resumo em `validacao.json`):
  - fonte oficial: **3 704 erros** (`trip_distance_exceeds_shape_distance`) +
    2 730 668 avisos + 92 862 infos;
  - derivado: **0 erros**, 2 705 963 avisos, 92 862 infos.
  - avisos herdados da fonte: `missing_recommended_field` 92 657 (trip_headsign
    vazio), `missing_timepoint_value` 2 601 374, `equal_shape_distance_*`
    3 878 + 8 002, `duplicate_trips` 8, `duplicate_route_name` 1,
    `stops_match_shape_out_of_order` 1, `feed_expiration_date30_days` 1,
    `stop_too_far_from_shape_using_user_distance` 31 (shapes oficiais) + **10
    novos** na circular 71B (mapeamento por `shape_dist_traveled` do
    `stop_times`; geometricamente o máximo é 42,3 m nesse padrão). O aviso
    `missing_feed_contact_email_and_url` da fonte desaparece com
    `feed_contact_url`.
- **Invariantes** em `relatorio.json`: ficheiros inalterados byte a byte
  (`agency`, `calendar`, `calendar_dates`, `routes`, `stops`), shapes oficiais
  prefixo byte a byte intacto, 301 shapes oficiais preservados, `shape_id` das
  89 756 viagens oficiais inalterado, `trips.txt` igual excepto os 2 901
  `shape_id` novos, `stop_times` igual excepto os 28 418 valores limitados,
  todos os shapes referenciados existem, atribuição presente.

## Limitações / notas

- São **traçados rodoviários aproximados** (OSRM `driving`), não shapes
  oficiais da Carris; podem divergir de faixas/corredores de autocarro, sentidos
  proibidos ou alterações de trânsito. Não substituem shapes oficiais onde
  existam (os 301 mantêm-se) e não servem para horários — estes continuam
  exactamente os oficiais.
- No 71B (circular) as paragens estão a ≤42,3 m do shape, mas o validador
  reporta 10 avisos de distância usando as distâncias do `stop_times` (a
  geometria OSRM e a geometria original têm comprimentos de troço ligeiramente
  diferentes); não são erros.
- Se algum padrão novo falhar o OSRM ou a validação ≤150 m, o build continua e
  publica as restantes linhas; o padrão falhado fica sem `shape_id` e é listado
  em `summary.failed_patterns` / `failed_reason` no CSV (não se inventam
  traçados).
- O snapshot OSRM fixa a geometria actual; o workflow faz pedidos novos (com
  throttle) apenas para sequências de paragens que não estejam em cache. A
  disponibilidade do OSRM público pode atrasar uma actualização; nesse caso o
  zip publicado mantém-se (o workflow falha e não publica parcialmente).
- Avisos herdados da fonte (nomes duplicados, viagens duplicadas, paragens
  fora de ordem, `missing_timepoint_value` etc.) mantêm-se; a fonte oficial
  actualiza diariamente e o workflow semanal acompanha-a.
- **Packs:** Carris continua fora de packs (não alterado aqui; outro trabalho
  trata disso).
- Evidências pesadas (`validation/`, `raw/`, PDFs) ficam no workdir da torre,
  **não** no `main`; só `carris.zip`, `relatorio.*`, `validacao.json`,
  `README.md`, scripts e snapshot `fonte/` são versionados.

## Actualização

Workflow semanal `.github/workflows/gtfs-carris.yml` (segunda-feira, 04:30 UTC;
também `workflow_dispatch`): descarrega o GTFS oficial actual, corre
`atualizar.py` com validação interna + MobilityData 9.0.1 (`-c PT`, 0 erros
obrigatórios), valida também a fonte para registar a base, actualiza
`gtfs/carris/` e faz commit/push normal (com `git pull --rebase --autostash`
em caso de corrida) e reconstrução do GitHub Pages.

Regenerar à mão (na torre, com Java e `/root/gtfs-validator.jar`; o PC não é
preciso para o trabalho pesado):

```sh
python3 gtfs/carris/atualizar.py --workdir /tmp/brutemaps/carris/build \
  --validator /root/gtfs-validator.jar --validate-source --publicar
```

Só construir offline (usa o snapshot versionado; falha/padrões sem cache
ficam documentados e sem shape):

```sh
python3 gtfs/carris/gerar_tracados_carris.py \
  --src-zip /caminho/carris-oficial.zip \
  --osrm-json gtfs/carris/fonte/osrm-carris.json.gz \
  --out-zip /tmp/carris.zip \
  --report-json /tmp/relatorio.json --report-csv /tmp/relatorio.csv
python3 gtfs/carris/validar.py --zip /tmp/carris.zip
```

Ficheiros: `gerar_tracados_carris.py` (gerador/OSRM/validação geométrica/
escrita determinística), `atualizar.py` (download, validação interna e
MobilityData, publicação), `validar.py` (validador interno), `fonte/osrm-carris.*`
(snapshot OSRM + proveniência), `relatorio.json`/`relatorio.csv`
(relatórios por padrão/linha), `validacao.json` (resumo MobilityData fonte vs
derivado) e `carris.zip` (feed derivado publicado).
