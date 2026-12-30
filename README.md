# brutemaps-data

Linhas de metro e comboio suburbano (OpenStreetMap, ODbL) por quadrícula de 0,2°, para a brute maps. Atualizado todas as semanas pelo GitHub Actions (`build_cells.py`, cidades em `cities.txt`). Servido em https://bquelhas.github.io/brutemaps-data/cells/<lat>_<lon>.json.

Dados © OpenStreetMap contributors, ODbL.

## Painéis de paragens (`boards/`)
`build_boards.py` (todos os dias, GitHub Actions) converte GTFS oficiais que o Transitous ainda não tem em
ficheiros pequenos que a brute maps lê ao tocar numa paragem: `boards/index.json` (redes e retângulos),
`boards/<rede>/meta.json` (linhas, destinos, serviços ativos por dia), `t/<x>_<y>.json` (paragens e
partidas por quadrícula de 0,02°) e `s/<linha>_<sentido>.txt` (traçado, polyline precisão 5).

Fontes: Minho Access Point (CIM do Cávado, Guimabus, Barcelos, V. N. de Famalicão — **CC-BY 4.0**),
Busway (SIT Região de Coimbra, CIRA Região de Aveiro), CIM do Tâmega e Sousa, SMTUC (gtfs.smtuc.pt / API estática).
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
sha256, fontes) e `packs/<cidade>.rpk.gz`. As fontes abertas usam a licença do catálogo; os packs regionais
incluem também recolhas pessoais/experimentais (marcadas como tal no índice, sem licença aberta declarada).
Se uma fonte falhar ou encolher muito, fica publicado o pacote anterior.

Porto: STCP (**CC0**), Metro do Porto (**CC BY 4.0 + ODbL 1.0**, feed derivado
`gtfs/metro-porto/metro-porto.zip` com traçados © OpenStreetMap contributors), UNIR / Transportes
Metropolitanos do Porto (**CC BY 4.0**), Metrobus (**ODbL**, traçado © OpenStreetMap contributors).
Os dados são dos operadores; aqui só mudam de formato. Alto Tâmega: Flaviamobil (TML GO Hub,
plano 2027 `E7QUK`, **CC BY 4.0**); Lisboa inclui Carris, Carris Metropolitana, Fertagus, MTS,
Mobicascais, Transtejo/Soflusa (plano activo do TML GO Hub) e TCB Barreiro.

**CP, Metro de Lisboa, SMTUC e TUB (decisão do autor, 30 dez 2026):** todos os packs de Portugal
continental incluem o **CP** derivado (`gtfs/cp/cp.zip`, **CC BY 4.0 + ODbL 1.0**, traçados
© OpenStreetMap contributors); há ainda o pack nacional `cp` (zona 36.8–42.3 N, -9.7–-6.0 E) para
viagens interzonais, tentado depois das zonas locais. Lisboa inclui o **Metro de Lisboa** derivado
(`gtfs/metro-lisboa/metro-lisboa.zip`, **CC BY 4.0 + ODbL 1.0**, traçados OSM), Coimbra inclui o
**SMTUC** (`gtfs/smtuc/smtuc.zip`, feed oficial, licença não especificada) e o novo pack **Braga**
inclui o **TUB** (`https://www.tub.pt/developer/gtfs/feed/tub.zip`, feed oficial, licença não
especificada) e o CP. Madeira e Açores não levam CP (0 viagens lá).

Zonas: Porto, Lisboa, Coimbra, Aveiro, Tâmega e Sousa, Alto Tâmega, Médio Tejo, Trás-os-Montes, Madeira
(com Porto Santo Line), Algarve (VAMUS + 6 urbanos e Loulé), Alentejo, Beira Interior, Douro, Oeste,
Bragança, Braga (TUB), Açores (redes das ilhas + Atlânticoline) e `cp` (nacional continental).
**Minho:** retirado dos packs a 30 dez 2026 — o Minho Access Point ainda só tem feeds de 2026
(Cávado L1/L2, Guimabus, Barcelos e Famalicão terminam a 31 dez 2026) e o CIM do Ave só tem o
feed de recurso 2027 em `gtfs/cim-ave` (fora dos packs até haver GTFS oficial 2027). Até lá a app
usa o GTFS directo do catálogo (`gtfs-pt.json`) para essa zona; o pack volta quando houver feeds
2027 válidos. Reconstrução manual de uma zona com `--so <cidade>` (os outros packs ficam intactos).

`packs/<cidade>.paragens.json` traz só as paragens (`[nome, lat, lon, 1 se não for só autocarro]`), para o mapa.
CP, Metro de Lisboa, SMTUC e TUB entraram nos packs por decisão do autor (30 dez 2026), mantendo a
atribuição e as licenças de cada fonte no `index.json` (SMTUC/TUB: feed oficial com licença não
especificada). Uma zona que falhe não trava as outras; um feed que falhe isola a sua zona e mantém o
pacote anterior. Cada entrada do `index.json` inclui também `fuso` (`Europe/Lisbon` / `Atlantic/Madeira`).

## Horários por região da Europa (`packs/`, `build_packs_eu.py`)
`build_packs_eu.py` lê o catálogo da Mobility Database (`feeds_v2.csv`) e gera os mesmos pacotes
`packs/<id>.rpk.gz` / `packs/<id>.paragens.json`, actualizando `packs/index.json` sem tocar nas entradas
portuguesas nem noutras já existentes. Só entram feeds GTFS estático, com `status` vazio/`active`, URL
`https` e licença claramente aberta: Etalab 2.0, ODbL 1.0, PDDL 1.0, OGL 3.0 (e OGL-ROU),
CC0/PDM, CC-BY/BY-SA, MIT, ODC-BY-1.0, `LDA-MITRAMS` (NAP Espanha), `CC-BY-4.0` Belgian Mobility,
`DL-DE-BY-2.0` (NVBW Baden-Württemberg), Trafiklab CC0, `OD-CH` (termos Open Data
`opentransportdata.swiss`), IODL 2.0 (`dati.gov.it`), Licence Mobilités
(`lafabriquedesmobilites.fr`) e TFI CC-BY-4.0 (licença oficial NTA, substitui a divergência
CC-BY-SA do Transitous). Ficam de fora vazias, NC/ND, desconhecidas, BusOne/`proxy.busone.app`,
`mdb-1172` (VMT Turíngia, CC-BY-ND), GTT Turim (`mdb-2687`/RT, não comercial), MDV
`mdb-2360` (zip inválido sem GTFS), `mdb-3462/3463`, `mdb-3718/3719` e não se copiam chaves do
Transitous.
As contagens são impressas no relatório da execução.

**Autenticação e espelho do MDB:** se o URL directo exigir autenticação
(`urls.authentication_type` não vazio/0, `api_key_parameter_name` ou `authentication_info`) e existir
`urls.latest` https, o feed entra só pelo espelho público `files.mobilitydatabase.org/<id>/latest.zip`,
sem chaves. Sem autenticação, tenta-se primeiro o `direct_download` e o `latest` fica como alternativa
(o espelho também safa os feeds cujo URL directo devolve 401/403).

**País:** o país não vem só de `location.country_code`. O centro do bbox é validado contra uma bbox
aproximada de cada país europeu (com uma pequena margem) e há overrides explícitos para rótulos errados
conhecidos do MDB: `tdg-82683`/`tdg-84121` (DK'BUS/Transvilles → `fr` Hauts-de-France),
`tdg-76779`/`tdg-80437` (TAC/Distribus → `fr` Auvergne-Rhône-Alpes/Grand Est), `tdg-81026`
(liO Occitanie → `fr` Occitanie) e `mdb-1077` (OVapi/OpenOV → `nl`). Feeds cujo centro cai fora do
país indicado são excluídos como `pais_errado` (e listados no relatório).

Os feeds são agrupados por país + `location.subdivision_name` (ex.: `fr-auvergne-rhone-alpes`,
`gb-england`), ou só pelo país quando a subdivisão falta; variantes inglesas/francesas da mesma região
são unidas. Alimentadores cujo bbox tem mais de 5° numa direção (agregados nacionais, FlixBus/BlaBlaCar,
marítimos, etc.) são excluídos dos packs locais e listados no relatório; a `zona` de cada pack é a união
dos bboxes dos seus feeds. Grupos com mais de 30 feeds são divididos em subpacks `-1`, `-2`, … por
longitude do centro do bbox.

**Packs nacionais e fontes curadas (`--nacionais`):** com `--nacionais` entram, de forma controlada,
os agregados da allowlist `NACIONAIS_MDB` (TFI `mdb-2364` → `ie` com CC-BY-4.0, Trafiklab
`mdb-2661` → `se`, opentransportdata.swiss `mdb-3619` → `ch`, NVBW `mdb-2393` → `de-nvbw`,
DELFI `mdb-3215` → `de-delfi`) e as fontes curadas em `fontes_nacionais.json` (tabela pequena, sem
chaves): OpenOV NL CC0 → `nl`, 11 BODS regionais + NI em packs `gb-bods-<região>` (cada região BODS tem
centenas de MB de GTFS e juntas num só `gb` excediam a memória do runner e os 100 MiB por ficheiro do
git; National Rail fica de fora enquanto a licença composta RDG/RSP/NRE estiver em revisão),
opentransportdata.swiss 2027 + GTFS-Flex em `ch`,
os 9 recursos actuais do CKAN `rt-oraritb` da Toscana em `it-tuscany` (substituem os `tld-69xx` 404),
Vitrasa Vigo ODC-BY-1.0 em `es-galicia` e **134 fontes estáticas da Polónia** do config Transitous
(67 CC0-1.0, 58 MIT e 9 CC-BY-4.0; ficam de fora `ts-pl-manikar-stronie-slaskie` por ser CC-BY-NC-SA
e `ts-pl-oborniki-slaskie` pelo URL 404). As entradas curadas são descarregadas directamente dos URLs
oficiais/Transitous e deduplicadas por URL com o que já veio do MDB (o feed do MDB mantém-se quando
aplicável); se a `zona`/`bbox` vier nula (caso das PL), a zona é derivada das paragens válidas de
`stops.txt` do próprio GTFS — com cache em `cache/packs-europa/bbox-<id>.json` e reutilização do zip
já descarregado — e só em caso de falha de download/leitura se usa a bbox aproximada do país, com
aviso no stderr. Cada fonte PL usa o `nome` como `subdivisao` local e `pack` vazio, ficando em packs
por cidade/operador (`pl-rzeszow`, `pl-pks-rzeszow`, `pl-warszawa`, …); `--so` filtra antes de derivar
zonas, pelo que `--nacionais --so pl-rzeszow` só descarrega os feeds desse grupo. Sem `--nacionais`
nada disto é incluído (os feeds continuam a aparecer em `grandes`); o workflow semanal usa
`--nacionais`. Numa build completa sem `--so`/`--limite`, entradas antigas da Europa (fontes
`mdb-*`/`tdg-*`/`ts-*`) que já não pertencem a nenhum grupo são removidas do índice e do disco
(ex.: os antigos packs BE/CH só com feeds franceses).

As chaves de tempo real (`LIVE`) seguem `live_keys()` de `build_gtfs_package.py`/`RaptorLive.java`:
variantes específicas para `stcp`, `smtuc`, `carris`, `carris-metropolitana`, `unir` e `cp`, e para
qualquer fonte genérica do catálogo a chave exacta `fnv32(fonte + ':' + trip_id)` (variante 0).

Cada `agency_timezone` é lido de `agency.txt`; o `fuso` do pack é o do primeiro feed e as horas dos feeds
noutro fuso são acertadas como em `CityGtfs.java` (com truncagem da janela se a mudança de hora não for
a mesma). Os downloads ficam em `cache/packs-europa/` com ETag/Last-Modified quando o servidor os dá;
um grupo que falhe ou cuja fonte encolha (menos de 40 % das viagens, ou zero) mantém o pacote anterior e
os outros continuam. O gzip é escrito com `mtime=0` (reprodutível).

```sh
# todas as regiões (rede); com agregados nacionais; ou só alguns grupos / ensaio limitado:
python3 build_packs_eu.py --nacionais
python3 build_packs_eu.py --nacionais --so nl,be-flanders,ch,ie,de-nvbw,pl-rzeszow
python3 build_packs_eu.py --limite 1 --de 20260112 --dias 27 --saida packs
# offline, com zips <feed-id>.zip já descarregados:
python3 build_packs_eu.py --catalogo /tmp/opencode/gtfs/catalog.csv --zips /caminho/zips --saida packs
```

Actualização automática semanal: `.github/workflows/packs-eu.yml` (terça-feira, com cache dos zips em `cache/packs-europa/`). O trabalho divide a lista de grupos em 6 partes (`--parte K/6 --manifesto parte-K.json`), cada uma em máquina própria, e a etapa `fundir` junta os manifestos e os pacotes (`--fundir`, com limpeza das entradas antigas da Europa) antes de fazer commit/push. As partes podem ser reprodutíveis offline:

```sh
python3 build_packs_eu.py --nacionais --parte 1/6 --manifesto parte-1.json
python3 build_packs_eu.py --fundir partes --partes 6
```

Testes rápidos, sem rede: `python3 -m py_compile build_packs.py build_packs_eu.py test_build_packs_eu.py`
e `python3 test_build_packs_eu.py -v`.

## Tempo real (`rt.json`)
Catálogo online de endpoints GTFS-RT abertos para a app (`rt.json`): por fonte `id, nome, pais, bbox [sul,oeste,norte,este], url, url_updates, url_alerts, licenca, modo`. A app guarda uma cópia em cache (6 h) e usa o asset de recurso; só endpoints públicos, sem chaves.

## Actualização mensal de transportes (`atualizar_mensal.py` / `atualizar.sh`)

Script local (complemento dos workflows do GitHub Actions) que recolhe, constrói, valida
com o MobilityData GTFS Validator 9.0.1 e publica em `main` apenas os feeds cujo conteúdo
lógico mudou. **Uma fonte que falhe (rede, scrape, validação, colapso) fica registada e as
outras continuam.** Qualquer feed com erros de validação, 0 viagens ou que caia mais de
50 % face ao zip publicado (30 % na Rede Expressos) mantém a versão anterior e nunca é
publicado; nada é publicado sem 0 erros.

### Como correr

```sh
./atualizar.sh                          # comando único recomendado: equivalente a --tudo, com flock
python3 atualizar_mensal.py --tudo      # Rede Expressos + Gipsyy + API + pdf-check + publicar
python3 atualizar_mensal.py --seco      # só relatório (validade/catálogo/RT/workflows), não altera o repo
python3 atualizar_mensal.py             # Rede Expressos + Gipsyy (por omissão), publica o que mudar
python3 atualizar_mensal.py --api       # feeds API: TAA, AVEROMAR, TRIMBAL/ABA, TPAC, Trevo, Terceira, Faial, Beja, TUViana
python3 atualizar_mensal.py --api --sem-publicar --so tpac    # constrói/valida localmente um feed, sem git push
python3 atualizar_mensal.py --pdf-check # verifica fontes PDF/OCR/Drive e avisa alterações/expiração
python3 atualizar_mensal.py --so rede-expressos  # filtra (também aceita trimbal, trevo, tpac como atalhos)
python3 atualizar_mensal.py --dias 90   # alarga a janela de recolha Rede Expressos/Gipsyy
python3 atualizar_mensal.py --sem-workflows     # não consulta gh para o estado dos workflows
```

Estado e relatório ficam em `~/.local/state/brutemaps/`:
`transportes-mensal.log` (com rotação a 10 MiB), `relatorio-transportes-AAAA-MM.md`,
`ultima-execucao.json`, `pdf-check.json` e o lock `atualizar.lock`. Há notificação
`notify-send` no fim (resumo com feeds actualizados, falhas, PDF alterados e feeds a
expirar).

**Frequência recomendada:** local mensal (timer systemd `brutemaps-transportes-mensal.timer`,
dia 1 às 03:00, `Persistent=true`, corre `atualizar_mensal.py --tudo` no clone estável
`/home/bquelhas/projetos/brutemaps-data`); GitHub Actions diário/semanal para painéis,
GTFS regionais, derivados e packs (ver tabela). Correr também pontualmente `./atualizar.sh`
quando o autor quiser antecipar o relatório (`--seco` é leve e não mexe no repo).

### Local (PC) vs GitHub Actions — quem actualiza o quê

| Onde | O que actualiza | Comando/workflow | Cadência (UTC) |
|---|---|---|---|
| **Local (timer)** | Rede Expressos, Gipsyy, feeds API estruturados (TAA, AVEROMAR, TRIMBAL/ABA, TPAC, Trevo, Terceira, Faial, Beja, TUViana), monitores `--pdf-check`, relatório de validade/workflows | `atualizar_mensal.py --tudo` / `atualizar.sh` | mensal (dia 1 03:00) |
| **GitHub Actions** | Painéis de paragens das 84 redes (`build_boards.py`; zonas Andante com 3 tentativas) | `boards.yml` | diário 02:00 |
| **GitHub Actions** | GTFS regionais GO Hub + feeds existentes — 23 redes: Flaviamobil, RMTejo II, SIT Coimbra, Tâmega e Sousa, CIRA, SMTUC, CIMRL, Mobilis, Pombus, Loulé, **Algarve TRENMO/Drive — VAMUS + 6 urbanos**, CIM TTM, Cávado 1/2, Guimabus, Barcelos, Famalicão | `gtfs-gohub.yml` | diário 04:45 |
| **GitHub Actions** | Traçados OSM derivados (Metro Lisboa, Metro Porto, CP; PBF Geofabrik fresco + GTFS oficiais, MobilityData 0 erros, snapshots `osm-relacoes-metro` e `osm-relacoes-cp`) | `gtfs-tracados-osm.yml` | semanal (2.ª) 03:45 |
| **GitHub Actions** | UNIR (AMP; planos TML GO Hub + UT6) | `gtfs-unir.yml` | semanal (2.ª) 04:15 |
| **GitHub Actions** | Carris derivado com traçados OSRM (fonte oficial + derivado validados; 0 erros) | `gtfs-carris.yml` | semanal (2.ª) 04:20 |
| **GitHub Actions** | Packs de Portugal — 18 packs: Porto, Lisboa, Coimbra, Aveiro, Tâmega e Sousa, Alto Tâmega (`E7QUK`), Médio Tejo, Trás-os-Montes, Madeira (+ Porto Santo Line), Algarve, Alentejo, Beira Interior, Douro, Oeste, Bragança, Braga (TUB), Açores e `cp` nacional; CP nos packs continentais; Lisboa com Metro Lisboa e Coimbra com SMTUC (decisão do autor, 30 dez 2026); Minho fora até haver feeds 2027; falha numa zona mantém o pacote anterior | `packs.yml` | semanal (2.ª) 05:15 |
| **GitHub Actions** | Packs da Europa (6 partes em paralelo + fusão; cache em `cache/packs-europa`; região que falha mantém o pacote anterior e o fim do workflow fica vermelho como aviso) | `packs-eu.yml` | semanal (3.ª) 05:00 |
| **GitHub Actions** | Quadrículas OSM (metro/suburbano), AllThePlaces+Overture→R2, boards pré-construídos (Metrobus M1/Teleférico de Gaia; janela até 31 dez do ano seguinte) | `cells.yml` (2.ª 03:00, até 5 h), `places.yml` (2.ª 04:00), `prebuilt.yml` (dia 1 04:00) | semanal / mensal |
| **Manual (pessoa/IA)** | Feeds PDF/OCR/Drive com transcrição, `--pdf-check` só avisa; CIM Douro Rodonorte/Bragança concessionadas (myinfo atrás de Cloudflare), Oeste urbanas, Rocaldas, etc.; actualização do catálogo/boards/licenças | scripts determinísticos nas pastas (`gtfs/<id>/scripts/`) | quando a fonte muda |

Decisão sobre scripts determinísticos já existentes: **TUMG** (PDFs `tumg.pt`), **CIM do
Ave** (derivado do GTFS oficial 2026 com SHA fixo) e **Algarve TRENMO/Drive** ficam
monitorizados no `--pdf-check`; TUMG/CIM Ave continuam a exigir revisão/ajuste do parser e
janela (2027) quando a fonte mudar; Algarve já é actualizado diariamente no GitHub Actions
(`gtfs-gohub.yml`). **Traçados OSM** e **Carris** já correm nos workflows semanais; o
script local não os duplica.

Auditoria dos workflows (30 dez 2026): `boards.yml` mantém as 84 redes e uma falha de
rede/zona fica com o anterior; `packs.yml` testado manualmente a 30 dez rebuildou as 9
zonas PT sem falhas (índice com 213 entradas, Minho ausente) e, com CP/Metro Lisboa/SMTUC/TUB,
reconstruiu 16 packs (índice com 222 entradas: novos `cp` e `braga`); `gtfs-tracados-osm.yml` e
`gtfs-carris.yml` testados a 30 dez terminaram verdes com 0 erros MobilityData e sem
alterar zips (idênticos aos publicados). `cells.yml` foi corrigido para fazer
`pull --rebase` antes do push (o build de horas chocava com outros workflows; falhou a 28
dez) e para disparar o build do GitHub Pages; `prebuilt.yml` corrigiu o ano na mensagem de
commit. Nota: `packs-eu.yml` termina vermelho quando alguma região fica com o pacote
anterior (ex.: feeds polacos expirados), mas já publicou os restantes e o relatório diz
quais falharam — é um aviso, não perda dos dados.

**Revisão local prioritária (30 dez 2026):**
- **Expira a 31 dez 2026:** `metro-porto` (o feed oficial ainda só tem calendário até
  2026-12-31), `atlantic-ferries` (PDFs sazonais 2026; falta rever 2027) e os 5 feeds do
  **Minho** (`barcelos`, `cim-cavado-1`, `cim-cavado-2`, `famalicao`, `guimabus`; sem
  GTFS 2027 no Minho Access Point, já fora dos packs). O `gtfs-gohub.yml` diário e o
  `boards.yml` diário não rebentam, mas estas redes deixam de ter serviço/entram em falta
  quando a fonte publicar 2027 — actualizar URLs em `build_boards.py` e
  `gtfs/gohub/build.py` e reconstruir.
- **`smtuc`** expira a 30 jan 2027, mas é renovado diariamente pelo `gtfs-gohub.yml`
  (fonte oficial muda); verificar se o operador publica antes.
- **PDF/OCR e recolhas não oficiais** (AveiroBus, CIM Alto Minho, Açores, Alentejo,
  Oeste/Tejo, TUMG, Pinhel, Trancoso-SIM, Douro, ferries, etc.) só têm `--pdf-check` /
  relatório de validade; mudanças de PDF/layout exigem revisão humana.
- **Fim de 2027:** vários scripts usam janela fixa até 2027-12-31; em 2028 renovar
  calendários/feriados com o relatório e o `--pdf-check` como aviso.

### `--api` (feeds API/estruturados)

Corre em diretório temporário os scripts existentes de cada pasta (`gtfs/taa`,
`gtfs/averomar`, `gtfs/trimbal-aba`, `gtfs/tpac`, `gtfs/trevo-evora`, `gtfs/terceira`,
`gtfs/faial`, `gtfs/beja`, `gtfs/tuviana`), mapeia o zip final, valida e só substitui o
zip publicado se tiver 0 erros, viagens > 0 e sem colapso > 50 %. Compara o conteúdo
lógico (não timestamps do zip) para não fazer commits quando os dados são iguais. Actualiza
a tabela de validade em `gtfs/README.md` e os boards das redes que tenham board (TAA,
AVEROMAR, TRIMBAL, TPAC, Trevo, Terceira, Faial, Beja, TUViana).

### `--pdf-check` (nunca publica feeds PDF)

Consulta (sem OCR nem download pesado) páginas/índices/manifestos e cabeçalhos HTTP das
fontes PDF/OCR/Drive, compara com `pdf-check.json` e avisa no relatório se hashes/URLs/
ETags/Last-Modified mudaram ou se o zip expirou. **Nunca substitui nem publica
automaticamente feeds PDF/OCR** — mudanças exigem validação/revisão humana. Inclui:
AveiroBus, CIM Alto Minho, AzoresBus, Pico, Graciosa, Flores, Santa Maria, SMAT Portalegre,
Rodoviária do Alentejo (+restantes), Oeste/Tejo Rápidas, Ribatejana Verde, Barraqueiro
Oeste, Boa Viagem, TUMG, CIM Douro (Transdev SIM), Pinhel, Trancoso-SIM, Lezíria do Tejo
(Scalabus/TUC/Azambuja–Rio Maior), Atlânticoline, Atlantic Ferries, Porto Santo Line,
CIM do Ave/Minho Access Point, MUV Viseu, Covilhã, Lamego, Guarda, Régua, MobiCab,
MobiViseuDãoLafões, Transdev BSE/Douro/Beira Baixa, Vendas Novas, Gouveia, Seia, São Jorge
e as fontes TRENMO/Drive do Algarve (monitorização; o feed já é actualizado no GitHub).
Combinado com `--seco`, não actualiza o estado guardado.

### Relatório mensal

- **Validade por fonte do catálogo (`gtfs-pt.json`)**: mapeia cada uma das 95 fontes ao
  zip local (quando existe), lista grupos **expirados / <14 dias / 14–29 dias (<30) /
  30–45 dias** e identifica as fontes externas/derivadas sem zip local (não verificáveis
  por data local).
- **Packs** a expirar (≤14 dias), **endpoints RT** (`rt.json`) e **estado dos workflows do
  GitHub Actions** (via `gh api`, sem tokens no código; se `gh` não estiver autenticado o
  relatório diz «indisponível» e continua).
- **Fontes PDF/OCR** (`--pdf-check`): alterações, falhas de consulta e validade do zip.

### Testes

Sem rede: `python3 -m py_compile atualizar_mensal.py test_atualizar_mensal.py` e
`python3 -m unittest -v test_atualizar_mensal.py`. Teste leve de fumo:
`python3 atualizar_mensal.py --seco --sem-workflows` (usa `BRUTEMAPS_GH=0` se também quiser
evitar `gh`; os testes usam `BRUTEMAPS_GH=0`).

### Limitações do que ainda precisa de pessoa/IA

- Feed PDF/OCR cuja fonte muda (novo PDF, novo layout, OCR): o `--pdf-check` avisa, mas a
  transcrição/validação e publicação do feed continuam manuais.
- CIM Douro Rodonorte/Bragança concessionadas (myinfo/Rodonorte atrás de Cloudflare) e
  fontes sem URL estável/aberta (ex.: Oeste urbanas, Rocaldas) não entram no `--pdf-check`.
- Vários scripts de construção usam janela fixa até `2027-12-31` e feriados/calendário
  escolar de 2027; em 2028 é preciso rever/regerar e renovar feeds (o relatório de
  expiração e o `--pdf-check` avisam antes).
- A actualização de URLs de feeds externos no catálogo (`gtfs-pt.json`), boards,
  licenças/contactos e pedidos de autorização continua a ser decisão humana.
- `places.yml`/R2 e alguns workflows dependem de segredos do GitHub que não estão no PC.
