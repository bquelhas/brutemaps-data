# brutemaps-data

Linhas de metro e comboio suburbano (OpenStreetMap, ODbL) por quadrícula de 0,2°, para a brute maps. Atualizado todas as semanas pelo GitHub Actions (`build_cells.py`, cidades em `cities.txt`). Servido em https://bquelhas.github.io/brutemaps-data/cells/<lat>_<lon>.json.

Dados © OpenStreetMap contributors, ODbL.

## Painéis de paragens (`boards/`)
`build_boards.py` (todos os dias, GitHub Actions) converte GTFS oficiais que o Transitous ainda não tem em
ficheiros pequenos que a brute maps lê ao tocar numa paragem: `boards/index.json` (redes e retângulos),
`boards/<rede>/meta.json` (linhas, destinos, serviços ativos por dia), `t/<x>_<y>.json` (paragens e
partidas por quadrícula de 0,02°) e `s/<linha>_<sentido>.txt` (traçado, polyline precisão 5).

Fontes: Minho Access Point (CIM do Cávado, Guimabus, Barcelos, V. N. de Famalicão — **CC-BY 4.0**),
Busway (SIT Região de Coimbra, CIRA Região de Aveiro), CIM do Tâmega e Sousa, SMTUC (dados.gov.pt).
Os dados são dos operadores; aqui só mudam de formato.

### Redes com board próprio (`prebuilt=True`)
Duas redes não vêm de GTFS: têm gerador próprio e o board é **mantido no repo**. O `build_boards.py`
não as reconstrói; só as mantém no `index.json` (sem `prebuilt=True` a atualização diária apagava-as):

| rede | gerador | geometria | horário |
| --- | --- | --- | --- |
| `metrobus-porto` (M1) | `generators/metrobus_porto.py` | relações OSM 20295428/20295429, versionadas em `generators/fontes/` | frequências oficiais do Metro do Porto (10/15 min) |
| `teleferico-gaia` (GONDOLA) | `generators/teleferico_gaia.py` | way OSM 107436948 + estações, no próprio gerador | horário sazonal da Gaia Cable Car (10:00-18:00/19:00/20:00) |

Os dois são **frequências**, não viagens reais: **todas as datas vão em `approx`** (a app mostra "~")
e o horário segue fins de semana, feriados nacionais (data fixa + Corpo de Deus = Páscoa + 60; Carnaval
não é feriado nacional e fica dia útil) e o fecho do teleférico a 25 dez. A janela de `days` vai de ontem
até **31 dez do ano seguinte** (~13 meses), por isso não desaparecem no fim de 2026.

Regenerar e validar (sem rede, sem chaves, só Python 3 padrão):

```sh
./regenerate_prebuilt.sh                       # ontem .. 31 dez do ano seguinte
./regenerate_prebuilt.sh --ate 2028-12-31      # outra janela
```

Isto corre `build_boards.py metrobus-porto teleferico-gaia` (só reescreve o `index.json`, mantendo as
outras redes da versão anterior) e `validar_prebuilt.py` (schema do `LocalBoards`, dias, frequências,
traçados e uma simulação do `plan()` numa data de 2027). É o mesmo que o workflow mensal
`.github/workflows/prebuilt.yml` faz no dia 1 às 04:00 UTC; o job diário das 02:00 continua a
reconstruir as redes GTFS e o `index.json` sem lhes tocar.

Verificar em produção:

```sh
curl -s https://bquelhas.github.io/brutemaps-data/boards/index.json | grep -E 'metrobus-porto|teleferico-gaia'
curl -s https://bquelhas.github.io/brutemaps-data/boards/metrobus-porto/meta.json | python3 -c 'import json,sys; d=json.load(sys.stdin)["days"]; print(min(d), max(d), len(d))'
```

### Zonas tarifárias (`boards/zones/`)
`build_zones.py`: zonas Andante (Porto) desenhadas a partir da zona de cada paragem do metro e da STCP
(OTP da Porto Digital, CC0): células de Voronoi cortadas a 1,2 km, com **as fronteiras entre zonas
diferentes** (uma aresta de Voronoi = uma linha, não o contorno de cada polígono, que duplicava as
linhas partilhadas) e uma etiqueta por zona. **Aproximadas** — a fronteira oficial é entre paragens,
não uma linha no terreno.

## Horários por cidade (`packs/`)
`build_packs.py` (às segundas, `.github/workflows/packs.yml`) junta os GTFS de uma cidade num só ficheiro com
quatro semanas de horários, para calcular viagens no próprio aparelho: `packs/index.json` (datas, tamanho,
sha256, fontes) e `packs/<cidade>.rpk.gz`. Só entram fontes com licença aberta. Se uma falhar ou encolher
muito, fica publicado o pacote anterior.

Porto: STCP (**CC0**), Metro do Porto (**CC BY 4.0**), UNIR / Transportes Metropolitanos do Porto (**CC BY 4.0**),
Metrobus (**ODbL**, traçado © OpenStreetMap contributors). Os dados são dos operadores; aqui só mudam de formato.

Zonas: Porto, Lisboa, Minho, Coimbra, Aveiro, Tâmega e Sousa, Alto Tâmega, Médio Tejo, Trás-os-Montes e Madeira.
`packs/<cidade>.paragens.json` traz só as paragens (`[nome, lat, lon, 1 se não for só autocarro]`), para o mapa.
CP, Metro de Lisboa, SMTUC e TUB ficam de fora enquanto não houver autorização escrita. Uma zona que falhe não
trava as outras.
