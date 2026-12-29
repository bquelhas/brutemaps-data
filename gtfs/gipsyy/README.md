# Gipsyy — GTFS pessoal (serviços Gipsyy com Portugal, 2026-12-29..2027-03-31)

Recolha **pessoal e não oficial** da API pública do site `gipsyy.com/pt`
(`api.gipsyy.com/api/trips`), feita em 2026-12-29. Não publicar como se fosse oficial.

## O que é a Gipsyy em Portugal

A Gipsyy é um operador/marketplace ibérico. No site, as ligações domésticas portuguesas
(Lisboa–Porto, Lisboa–Coimbra, Porto–Coimbra, Lisboa–Albufeira, Porto–Braga, …) são vendidas
mas **operadas pela Rede Expressos** (`company_name: "REDE EXPRESSOS"`). A própria Gipsyy
(`company_name: "GIPSYY"`, `is_gipsyy_bus: true`, sem troca de autocarro) opera os corredores
internacionais que tocam Portugal:

- **Cascais / Lisboa ↔ Setúbal ↔ Évora ↔ Badajoz ↔ Mérida ↔ Madrid** (alguns autocarros
  continuam para Barcelona, França e Paris; aqui ficam truncados em Madrid);
- **Porto ↔ Aveiro ↔ Viseu ↔ Vilar Formoso ↔ Salamanca ↔ Madrid** (Porto–Aveiro–Viseu é o
  serviço doméstico português operado pela Gipsyy).

Este feed contém apenas os serviços **operados pela Gipsyy** (`GIPSYY`) que tocam Portugal.
Ficaram de fora as ligações vendidas mas operadas por outras empresas (Rede Expressos, ALSA)
e as combinações Gipsyy + Rede Expressos (ex.: Braga/Coimbra/Guimarães/Ponte de Lima/Santarém
→ Madrid), que são ligações com troca de autocarro.

## Conteúdo do zip

`gipsyy.zip` — 13 viagens (12 serviços, um deles com 2 variantes), 4 rotas, **16 paragens**,
**89 `stop_times`**, 13 `calendar`, 12 `calendar_dates`, 10 `shapes` (72 793 pontos),
1 agência (`Gipsyy`, `Europe/Lisbon`), `feed_info` e `attributions`.

Paragens: Cascais, Lisboa (Sete Rios), Lisboa (Oriente), Lisboa (Aeroporto), Setúbal, Évora,
Porto (Aeroporto), Porto (Campanhã), Aveiro, Viseu, Vilar Formoso, Badajoz, Mérida, Salamanca,
Madrid (Estación Sur), Madrid (Aeropuerto T4).

Rotas:
- `GIP_LIS_MAD` (`Lis-Mad`) — Cascais / Lisboa → Setúbal / Évora / Badajoz / Mérida → Madrid;
- `GIP_MAD_LIS` (`Mad-Lis`) — Madrid → Badajoz / Mérida / Évora / Setúbal → Lisboa / Cascais;
- `GIP_POR_MAD` (`Por-Mad`) — Porto → Aveiro → Viseu → Vilar Formoso → Salamanca → Madrid;
- `GIP_MAD_POR` (`Mad-Por`) — Madrid → Salamanca → Vilar Formoso → Viseu → Aveiro → Porto.

Serviços (`control_number_dailyschedule` da API):
- Lisboa→Madrid: `131000915` (10:15, diário; via Mérida), `133001215` (13:15, diário excepto
  31 dez; via Setúbal, Évora, Badajoz e Mérida), `131002130` (22:30, diário excepto 31 dez),
  `131012115` (21:30, 10 datas, 29 dez–10 jan);
- Madrid→Lisboa: `131011000` (09:45, diário), `131012315` (23:45, diário excepto 31 dez e
  1 jan), `131112359` (00:30, 11 datas, 29 dez–11 jan), `133011915` (17:00; variante A
  29–31 dez com chegada a Oriente 23:27; variante B 2 jan–31 mar com chegada 23:59 e via
  Évora 22:14 / Setúbal 23:29; ausente 1 jan);
- Porto→Madrid: `130000910` (09:45, diário), `130002115` (22:00, diário excepto 31 dez);
- Madrid→Porto: `130010915` (10:00, diário), `130012300` (23:45, diário excepto 31 dez).

Datas observadas em `calendar.txt`/`calendar_dates.txt` batem exatamente com o raw (93 dias,
2026-12-29..2027-03-31; a partir de 2027-04-01 a Gipsyy já não tem inventário próprio nestes
pares — só ALSA).

## Horas e fusos

A API devolve horas **locais de cada paragem** (Portugal WET/WEST, Espanha CET/CEST, +1h).
O GTFS tem `agency_timezone = Europe/Lisbon` e todas as `stop_times` nesse fuso; por isso as
horas das paragens espanholas foram convertidas **−1h** (diferença constante entre
`Europe/Lisbon` e `Europe/Madrid`). As durações relativas conferem com o campo `duration` da API
(ex.: Porto 09:45 → Madrid 18:44 local = `duration 07:59` → GTFS 09:45 → 17:44).
Onde a API só vendia um sentido do troço (ex.: Salamanca→Madrid não é vendido pela Gipsyy), a
hora em falta (chegada ou partida nessa paragem) ficou igual à observada; não se inventaram
esperas. `api/stations` responde 500 para viagens `GIPSYY`, por isso as paragens intermédias
foram reconstruídas com pedidos par-a-par; só entram paragens efetivamente vendidas pela Gipsyy.

Nota de anomalia da API: no sentido Madrid→Lisboa da variante A (29–31 dez), a API devolve
Évora 21:58 e Setúbal 22:12 (14 min para 84 km, 337 km/h) — claramente inconsistente; esses
dois apeadeiros ficaram de fora só nessa variante (o serviço `133011915` A mantém Badajoz,
Oriente, Sete Rios e Cascais). Na variante B (2 jan–31 mar) e no sentido inverso (Lisboa→Madrid)
os horários de Évora/Setúbal são coerentes e estão incluídos.

## Validação

MobilityData GTFS Validator 9.0.1 (2026-12-29):

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i gipsyy.zip -o /tmp/gipsyy-val -c PT
```

Resultado: **0 erros, 0 avisos**. Relatório copiado para `validation_report.json`
(também em `/tmp/gipsyy-val/report.json`).

## Ficheiros

- `raw_gipsyy/trips_lis_por_madrid.json.gz` — respostas completas da API para os 4 pares
  `52592↔52641` (Lisboa Oriente↔Madrid Sur) e `52591↔52641` (Porto Campanhã↔Madrid Sur),
  por data, 93 dias (372 pedidos);
- `raw_gipsyy/summary_by_date.json` — resumo por data/serviço;
- `raw_gipsyy/locations.json`, `raw_gipsyy/routes_52686.json`, `raw_gipsyy/routes_52688.json` —
  catálogo de locais/rotas do GDS Gipsyy;
- `raw_gipsyy/pt_to_hubs_2026-12-30.json` e `raw_gipsyy/probe_extra_stops.json` — sondagem
  das 168 origens PT para os hubs espanhóis (descobrir Setúbal, Évora, Vilar Formoso e
  confirmar que outras origens PT só têm ligações com troca para Rede Expressos);
- `raw_gipsyy/probe_pairs_2026-12-30.json`, `raw_gipsyy/probe_pairs_2027-01-15.json`,
  `raw_gipsyy/probe_gipsyy_2026-12-30.json`, `raw_gipsyy/probe_matrix_2026-12-30.json` —
  sondagem de pares para descobrir paragens/horários;
- `raw_gipsyy/sample_lisboa_porto_2026-12-29.json` (40 viagens, todas REDE EXPRESSOS) e
  `raw_gipsyy/sample_lisboa_madrid_2026-12-29.json` (24 GIPSYY + 16 ALSA) — evidência do
  marketplace;
- `osrm_GIP_SHAPE_*.json` — geometria OSRM (`router.project-osrm.org`) para `shapes.txt`;
- `scrape.py` — volta a recolher os 4 pares e corre `build_gtfs.py`;
- `build_gtfs.py` — gera `gtfs_txt/` e `gipsyy.zip`;
- `fetch_shapes.py` — (re)descarrega os `osrm_*.json` em falta.

## Actualizar

```bash
cd /home/bquelhas/projetos/.wt/gipsyy
python3 scrape.py                 # completa datas em falta no raw e gera o zip
python3 fetch_shapes.py           # só se houver shapes/paragens novas
java -jar /tmp/opencode/gtfs-validator.jar -i gipsyy.zip -o /tmp/gipsyy-val -c PT
```

Para uma janela nova, actualizar `START`/`END` em `build_gtfs.py` e `DEFAULT_START`/`DEFAULT_END`
em `scrape.py` (e `--from/--to` no `scrape.py`). O `scrape.py` não usa browser nem Chrome:
a API responde diretamente a `curl`/`urllib` com `User-Agent` normal e `X-API-VERSION: 2`
(os endpoints testados: `api.gipsyy.com/api/trips`, `apigds.gipsyy.com/api/GipsyyWeb/ExternalSale/GetLocations`
e `ExternalSale/routes`; todos HTTP 200, sem desafio Cloudflare).

## Limitações

- Não inclui ALSA nem Rede Expressos (vendidos no site Gipsyy mas não operados pela Gipsyy),
  nem combinações com troca de autocarro (ex.: Braga/Coimbra/Guimarães/Ponte de Lima/Santarém
  → Madrid via Porto ou Lisboa em Rede Expressos + Gipsyy).
- Os serviços Gipsyy que continuam para além de Madrid (Barcelona, França, Paris, Bordéus) estão
  truncados em Madrid (Aeropuerto T4; o `133011915` começa em Madrid Estación Sur por chegar de
  Barcelona/França).
- O inventário Gipsyy só ia até 2027-03-31 na data da recolha; verão/2027-04 em diante ainda não
  estava carregado (só ALSA). Voltar a correr `scrape.py` mais tarde para estender.
- `api/stations` dá 500 para viagens GIPSYY; paragens intermédias vêm de pesquisas par-a-par.
  Paragens não vendidas pela Gipsyy (ex.: Badajoz no serviço das 10:15) não foram incluídas.
- Anomalia de horários da API em Évora/Setúbal na variante A do `133011915` (ver acima); esses
  apeadeiros foram omitidos apenas nessa variante.
- Sem preços, lugares disponíveis nem informação de perturbações.
