# Traçados OSM para GTFS oficiais (Metro Lisboa, Metro Porto e CP)

Ferramentas que substituem `shapes.txt` só com retas entre estações (ou sem
`shapes.txt`) por traçados reais do OpenStreetMap, mantendo **intactos** IDs,
viagens, paragens, `stop_times` e calendários do GTFS oficial. A geometria OSM
é distribuída sob **ODbL 1.0** (© OpenStreetMap contributors); os horários e
paragens originais mantêm a licença do operador (**CC BY 4.0** no Metro Lisboa,
Metro Porto e CP). Cada zip derivado leva `attributions.txt` com as duas
atribuições e `feed_info.txt` actualizado.

## Regras

- Limiar de validação: **150 m** entre cada paragem GTFS e a polilinha proposta.
  Qualquer paragem acima do limiar rejeita a proposta e mantém o shape original.
- Nunca substitui um shape bom da fonte (ex.: **Metro Porto D** `DG`/`DR`,
  Metrobus M1). Só actua em shapes `chordlike` (só retas entre estações) ou
  `missing` (sem `shapes.txt`, caso da CP).
- Match por relações `type=route` filtradas por modo/operador/rede, projeção
  local equiretangular (erro <0,5 % em Portugal), exigência de 0 inversões de
  ordem, corte entre a primeira e a última paragem e validação final.
- CP: fallback de **costura** para Aveiro → Leça do Balio (Linha de Aveiro
  2829189/7263156 + Linha de Leixões 22791545/22791546); se a costura não
  validar ≤150 m, o padrão fica sem shape e é reportado.
- Sempre que o feed oficial muda, os shapes são recalculados a partir do
  snapshot/PBF; a validação e as invariantes (ficheiros inalterados, IDs,
  contagens, calendários) correm antes de publicar.

## Ficheiros

| Ficheiro | Função |
|---|---|
| `gerar_tracados_osm.py` | gerador canónico (`--feed metro-lisboa|metro-porto|cp`): lê o zip oficial + relações OSM (`--osm-json`), detecta shapes maus, casa/corta/valida, escreve zip determinístico e relatórios JSON/CSV por shape. |
| `extract_osm.py` | extrai do PBF da Geofabrik as relações de rota (pyosmium, 3 passagens); `--pbf`/`--out`. |
| `atualizar.py` | actualização prática do Metro Lisboa e Metro Porto (descarrega GTFS oficiais, usa o snapshot ou `--refresh-osm` para PBF fresco, valida com `validar.py` e, opcionalmente, MobilityData, e publica `gtfs/<feed>/`). |
| `validar.py` | validação interna sem Java (estrutura, IDs, calendários, atribuição ODbL+CC BY e distância paragens→shape ≤150 m). |
| `fonte/osm-relacoes-metro.json.gz` | snapshot das 28 relações OSM de metro (Lisboa + Porto) extraído do PBF Geofabrik de 30/12/2026 (432 326 794 B, SHA-256 `e202b6d76d0f689db15cc0df95f7069a065bb18ac7da1ef3befb6d34e1c0624e`). |
| `fonte/osm-relacoes-metro.meta.json` | proveniência do snapshot (URL, bytes, SHA-256, data, IDs, licença ODbL). |

Feeds publicados: `../metro-lisboa/` e `../metro-porto/`.
CP preparado mas **não publicado** (ver secção seguinte).

## CP — pronto, à espera de confirmação escrita

O gerador já cobre a CP (`--feed cp`, 259 padrões de 191 rotas): 257 por
relação OSM + 2 costurados Aveiro→Leça do Balio, 180 shapes únicos, 439 933
pontos, 0 paragens >150 m (máx. 126,7 m em Figueira da Foz), 0 erros
MobilityData (`-c PT`; 3 avisos novos `stop_too_far_from_shape` ≤125,5 m e
info `trip_with_shape_dist_traveled_but_no_shape_distances` 1 820 porque o
`shapes.txt` não leva `shape_dist_traveled`, para não misturar distâncias de
rotas diferentes que partilham geometria).

**Não está no catálogo `gtfs-pt.json` nem publicado** enquanto não houver
confirmação escrita da CP para o feed derivado (regra do autor: CP, Metro de
Lisboa, SMTUC e TUB não entram em pacotes públicos sem confirmação; o catálogo
continua com a URL oficial da CP e `confirmar: true`). Para activar:

1. obter confirmação escrita da CP (CC BY 4.0 + traçados OSM ODbL 1.0);
2. correr `python3 gtfs/tracados-osm/atualizar.py --feeds cp --refresh-osm --validator ... --publicar`
   (ou usar o snapshot CP preparado no branch local `gtfs/cp-tracados-osm`,
   `fonte/osm-relacoes-cp.json.gz`); criar `gtfs/cp/` e rever avisos/relatório;
3. apontar a entrada `cp` de `gtfs-pt.json` para
   `https://bquelhas.github.io/brutemaps-data/gtfs/cp/cp.zip`, actualizar
   `licenca`/atribuição e retirar `confirmar` quando o autor o decidir;
4. incluir `cp` em `--feeds` do workflow semanal (opcional) e rever packs
   (não mexer em packs sem confirmação explícita).
