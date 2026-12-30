# Porto Santo Line — Funchal ↔ Porto Santo (Lobo Marinho) — recolha pessoal não oficial

**Aviso:** feed **pessoal, não oficial**, construído a partir dos horários mensais
publicados pela Porto Santo Line em <https://reservasc.portosantoline.pt/pt/horarios/>.
Não é produzido nem endossado pela Porto Santo Line, não usa logótipos e não sugere
parceria. **Não foi encontrada licença aberta declarada** — confirme autorização antes de
redistribuir/publicar; se o operador pedir a remoção, o feed é retirado.

- **Recolha/verificação:** 30/12/2026
- **Fontes oficiais:** páginas mensais ligadas em
  <https://reservasc.portosantoline.pt/pt/horarios/> (tabelas com uma linha por dia e
  partidas `FNC/PXO` e `PXO/FNC`):
  - <https://reservasc.portosantoline.pt/pt/horarios-dezembro-2026/>
  - <https://reservasc.portosantoline.pt/pt/horarios-janeiro-2027/>
  - <https://reservasc.portosantoline.pt/pt/horarios-marco-2027/> (fevereiro de 2027
    não está publicado: manutenção anual do navio; última viagem 3 jan 2027)
  - <https://reservasc.portosantoline.pt/pt/horarios-abril-2027/>,
    `maio-2027`, `junho-2027`, `julho-2027`, `agosto-2027`, `setembro-2027`,
    `outubro-2027`, `novembro-2027` e `dezembro-2027`.
  - Duração oficial da travessia: «cerca de 2h15» em <https://portosantoline.pt/pt/faqs>
    (as tabelas mensais só publicam partidas; a chegada é calculada como partida + 2h15,
    aproximação documentada, incluindo 24:45 para a partida das 22:30).
- **Contactos oficiais:** <https://www.portosantoline.pt/pt/contactos/>
- **Fuso:** `Atlantic/Madeira` (Madeira/Porto Santo)
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (datas de serviço efetivas: **291 dias**;
  fevereiro de 2027 e 4–31 de janeiro de 2027 sem serviço)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
  (`validation_report.json`)
  - Avisos: `missing_bike_allowance` 11 (o operador não indica transporte de bicicletas
    por viagem), `mixed_case_recommended_field` 2 (nomes próprios nos nomes das paragens);
  - Info: `big_gap_in_service` 14 (intervalo de manutenção de fevereiro de 2027 e dias
    sem travessia, tal como nas tabelas oficiais).
- **Build:** `scripts/build_porto_santo.py` (offline; lê `data/schedule.json`, extraído das
  tabelas oficiais; usa `scripts/gtfs_common.py`) + `add_shapes_osrm.py build` (linha
  reta entre os dois cais, `route_type=4`)
- **Zip determinístico:** `porto-santo-line.zip` (5 921 B, SHA-256
  `c4140309bc8cfce9c77adbbde58105b6f6f1a3db5100268817a22105ad5d5ce6`)

## Resultado

**2 rotas** (`PSL_FNC_PXO` e `PSL_PXO_FNC`), **11 viagens GTFS** (padrões horários;
cada viagem repete-se nas datas oficiais), **2 paragens**, **22 `stop_times`**, 11
serviços e 1 167 exceções em `calendar_dates.txt`; shapes em linha reta (2 shapes,
4 pontos). No conjunto das datas, correspondem a **640 travessias datadas** (320 em
cada sentido) em 291 dias, incluindo as partidas duplas (08:00–16:00 e 08:00–19:00 /
12:00–20:00 e 12:00–22:30) e as partidas das 19:00–22:30.

| Rota | Sentido | Partidas (tabelas oficiais) |
|---|---|---|
| `PSL_FNC_PXO` | Funchal → Porto Santo | 08:00, 16:00, 19:00 |
| `PSL_PXO_FNC` | Porto Santo → Funchal | 11:30, 12:00, 16:00, 18:00, 19:00, 20:00, 21:00, 22:30 |

- **Paragens:** `PSL_FNC` Funchal — Cais Sul do Porto do Funchal
  (32.641388, -16.916663; OSM node/1194667341) e `PSL_PXO` Porto Santo — Porto de
  Porto Santo (33.058950, -16.311419; OSM node/1571568721).
- **Datas:** dezembro de 2026 (30–31), janeiro de 2027 (1–3), março a dezembro de 2027.
  Fevereiro de 2027 não foi inventado (manutenção do navio; página mensal ausente no
  site em 30/12/2026). A alteração de horários nos feriados e fins de semana está nas
  próprias tabelas (por exemplo 25 dez e 1 jan sem serviço).
- **`feed_info.txt`:** publicado como «Recolha pessoal não oficial — Porto Santo Line
  (horários públicos mensais)», `pt`, versão
  `2026-12-30-recolha-pessoal-nao-oficial`; atribuição à Porto Santo Line em
  `attributions.txt` como operadora/produtora dos horários.
- **Sem dados inventados:** as partidas são transcrição direta das tabelas; a única
  aproximação é a hora de chegada (+2h15, duração média oficial da FAQ). As tabelas
  oficiais avisam «Este horário pode ser alterado»; confirmar sempre no site.
