# GTFS não oficiais

Feeds GTFS feitos por nós onde o operador não publica um. Servidos pelo GitHub Pages:

| Feed | Ficheiro | Validade |
|---|---|---|
| UNIR (rede de autocarros da AMP: UT1–UT5 ativos) | https://bquelhas.github.io/brutemaps-data/gtfs/unir/unir.zip | 11 nov 2026 – 31 dez 2026 |
| Metrobus do Metro Mondego (Coimbra – Lousã – Serpins) | https://bquelhas.github.io/brutemaps-data/gtfs/metro-mondego/metro-mondego.zip | 10 set 2026 – 31 mar 2027 |
| metroBus do Porto (M1 Casa da Música – Império) | https://bquelhas.github.io/brutemaps-data/gtfs/metrobus-porto/metrobus-porto.zip | 20 abr 2026 – 31 mar 2027 |

**Não são oficiais.** Se o operador publicar um GTFS, use esse. Erros: abrir uma issue neste repositório.

## Fontes
- **UNIR (AMP):** planos oficiais ativos publicados pelo **TML GO Hub** (organização TMP `53JAZ`,
  `https://go.tmlmobilidade.pt/hub/api/v1/53JAZ/plans`) — dados do GO com licença CC BY 4.0
  (a TMP não declara licença própria; atribuição no `attributions.txt`). `build.py` descarrega os
  planos ativos, junta-os num só GTFS standard (sem colunas do GO/TML), prefixa os IDs por
  operador e gera `feed_info.txt`/`attributions.txt`. **UT3** está incluído (o zip unificado do GO
  publicado a 1 dez não o trazia). **UT6** (2 linhas fluviais) não tem plano ativo no GO: é
  copiada da API do Tiago Oliveira (`fonte_AMP.py`), com autorização dele, incluindo as rotas
  UT4/UT5 que o Tiago lista mas não têm viagens. Validação independente com `validar.py` e
  comparação com a API do Tiago em `unir/VALIDACAO_TIAGO.md`. Os boards da app
  (`boards/unir`, gerados por `build_boards.py unir`) excluem a UT6 (`exclude_agencies`) até a
  autorização escrita/termos do Tiago Oliveira ficarem registados; o resto é só TML GO Hub.
- **Metro Mondego:** horários oficiais em PDF (metromondego.pt › Viajar › Horários, "Desde 10 de setembro
  2026"). Suburbanas (S1, S2) com a hora de cada viagem em cada paragem; urbanas (U1, U2, U3) por
  frequências (o PDF só dá 1.ª/última viagem e intervalos), com os tempos entre paragens das suburbanas.
- **metroBus do Porto:** regras oficiais de horário e frequência (metrobus.metrodoporto.pt): todos os dias
  06:30–22:00; dias úteis 10 min nas pontas (07:30–10:00, 16:30–19:30) e 15 min no resto; fins de semana e
  feriados 15 min; 12 min de ponta a ponta, repartidos pela distância.
- **Paragens e traçados:** relações do OpenStreetMap (network=Metro Mondego; M1 operador STCP).

## Licença
Os traçados e as paragens vêm do OpenStreetMap: estes feeds são distribuídos sob a
[Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/), © contribuidores do OpenStreetMap.
Horários: Metro Mondego e Metro do Porto (informação pública ao passageiro). Se algum operador pedir, o feed sai.

## Validação
Validador da MobilityData 8.0.1: Metro Mondego sem avisos; metroBus do Porto com 1 aviso
(`stops_match_shape_out_of_order` nas pontas: o traçado do OSM dá a volta às rotundas de Casa da Música e Império).

## Atualizar
Os feeds expiram a 31 mar 2027 de propósito (melhor nada do que horários errados). Quando os horários mudam:
- Metro Mondego: o site bloqueia pedidos fora de um browser; extrair o texto dos PDFs (com a posição de cada
  célula) para `metro-mondego/fonte/horarios-<data>.json`, mudar `SRC`/`START`/`END` em `build.py` e correr.
- `python build.py --fresh` volta a ler o OSM.
- **UNIR:** `cd gtfs/unir && python3 build.py && python3 validar.py` (descarrega os planos ativos
  do TML GO Hub e o suplemento UT6 da API autorizada do Tiago para `~/.cache/brutemaps/unir/`;
  `--fonte-dir` usa zips já guardados; `--sem-tiago` gera só com os planos oficiais). O zip é
  determinístico quando os planos e o suplemento não mudam.
