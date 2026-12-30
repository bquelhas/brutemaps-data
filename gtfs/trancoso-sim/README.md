# Trancoso — «Trancoso-SIM» (7 circuitos regulares, 2.ª a 6.ª feira) — recolha pessoal não oficial

**Aviso:** feed **pessoal, não oficial**, construído por transcrição visual do PDF
municipal «Horários Trancoso-SIM 2026» (15 páginas digitalizadas, sem camada de
texto; OCR usado apenas como apoio e cada página revista visualmente). Não é
produzido nem endossado pelo Município de Trancoso nem pela Transdev Interior.
**Não foi encontrada licença aberta declarada** — confirme autorização antes de
redistribuir/publicar.

- **Recolha/verificação:** 30/12/2026
- **Fonte:** «Horários Trancoso-SIM 2026»
  <https://www.cm-trancoso.pt/wp-content/uploads/2026/06/horarios-transp-Trancoso-Sim-2026.pdf>
  (SHA-256 `9b61c4455a62f5ca41c37ef38b8369c93b6569dd7aa11ea03cb5bd49b337a973`,
  15 páginas, `Página 1 de 14` a `Página 14 de 14` + repetição da última),
  ligado em <https://www.cm-trancoso.pt/municipio/transportes-trancoso-sim>
- **Contactos oficiais (30/12/2026):** Câmara Municipal de Trancoso,
  **271 829 120**; Central de Camionagem **271 813 259**; Transdev Interior
  **232 319 100**; `geral@cm-trancoso.pt`; Praça do Município, 6420-107 Trancoso.
  O agendamento aplica-se apenas aos percursos/paragens «a pedido».
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (o PDF não indica data de início/fim)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
- **Build:** `scripts/build_trancoso.py` (offline, coordenadas embutidas; usa
  `scripts/gtfs_common.py`) + `add_shapes_osrm.py` (shapes aproximados)
- **Zip determinístico:** `trancoso-sim.zip` (48 160 B, SHA-256
  `d98aec79f5707ee18f6605521c91d02904da2e696072f4e2741d93e0750f996c`)

## Resultado

**7 rotas, 14 viagens (ida + volta por circuito), 80 paragens, 295 `stop_times`**,
1 agência, 7 serviços (`SEB`, `GUI`, `ALN`, `POV`, `RIB`, `VIL`, `CAV`) e 8
exceções em `calendar_dates.txt`. `shapes.txt` com 14 shapes OSRM aproximados
(5 443 pontos; 0 fallbacks, 0 paragens longe do traçado não inseridas).

| Rota | Circuito | Dia (PDF) | Ida (ida + volta) | Paragens servidas |
|---|---|---|---|---:|
| `TS_SEB` | Sebadelhe | 2.ª feira, exceto feriados | 09:05 → 10:50 / 12:20 → 13:00 | 39 / 11 |
| `TS_GUI` | Guilheiro | 3.ª feira, exceto feriados | 09:12 → 10:50 / 12:20 → 12:53 | 34 / 7 |
| `TS_ALN` | Aldeia Nova | 3.ª feira, exceto feriados | 09:19 → 10:50 / 12:20 → 12:46 | 32 / 5 |
| `TS_POV` | Póvoa do Concelho / Vila Franca das Naves | 4.ª feira, exceto feriados | 08:58 → 10:15 / 12:20 → 13:07 | 39 / 12 |
| `TS_RIB` | Ribeira do Freixo | 5.ª feira, exceto feriados | 08:56 → 10:50 / 12:20 → 13:09 | 44 / 17 |
| `TS_VIL` | Vilares | 6.ª feira, exceto feriados | 09:03 → 10:50 / 12:20 → 12:46 | 34 / 7 |
| `TS_CAV` | A do Cavalo (Mercado em Trancoso) | 6.ª feira (o PDF não diz «exceto feriados») | 09:01 → 09:25 / 12:20 → 12:41 | 7 / 7 |

- Os horários de todas as paragens são copiados do PDF, incluindo a pausa
  **10:06 → 10:37** (São Marcos → Intermarché) nas viagens de ida de Sebadelhe,
  Guilheiro, Aldeia Nova, Ribeira do Freixo e Vilares, e o **circuito urbano
  curto da Póvoa do Concelho** (09:41 → 10:15, sem a pausa de 30 min). Não foram
  «corrigidos» nem inventados horários.
- **Calendário:** dias úteis indicados no PDF, removendo os feriados nacionais de
  Portugal continental (a janela não inclui 2026; feriados de 2027 em
  `calendar_dates.txt`). O circuito `TS_CAV` (Mercado em Trancoso) corre em todas
  as sextas-feiras, incluindo feriados, porque as páginas 13–14 não dizem
  «exceto feriados». Feriados municipais não são modelados (lacuna documentada).
- **`TS_CAV`:** paragens Meda, Vale Flor, Pai Penela e Casteição aparecem nas
  tabelas com `-` (não servidas) e ficaram fora do feed; «Trancoso Esc.» e
  «Trancoso» ficam como paragens próprias (coordenadas aproximadas).

### Paragens «a pedido» excluídas do feed

Tal como no feed de Pinhel, as paragens assinaladas no PDF como **«(a pedido)»**
não foram modeladas como paragens regulares (para não fazer crer que o autocarro
para sem marcação). Os horários impressos são os seguintes:

- **Sebadelhe (2.ª):** Montes 09:37 (ida); Benvende 12:49 (volta). *Nota:* Benvende
  é paragem **regular** na ida (09:17, incluída no feed) e «a pedido» na volta
  (12:49, omitida nessa viagem).
- **Aldeia Nova (3.ª):** Barrocal 09:23 (ida) e 12:42 (volta).
- **Póvoa do Concelho (4.ª):** ida — Dominga Chã 09:13, Vale Mouro 09:27,
  Falachos 09:28, São Martinho 09:33, Avelal 09:35; volta — Avelal 12:23,
  São Martinho 12:25, Falachos 12:32, Vale Mouro 12:33, Dominga Chã 12:51.
- **Ribeira do Freixo (5.ª):** Freixial 09:10 (ida) e 12:52 (volta).

### Circuito excluído: Vila Franca das Naves ↔ Trancoso (todo «a pedido»)

O PDF inclui na página 14 (e na repetição da página 15) um circuito inteiramente
a pedido, que **não entrou no feed**:

- **Ida — 6.ª ou 5.ª se véspera de feriado:** Vila Franca Naves *(a pedido)*
  16:37 → Trancoso 17:07 (**dias úteis**); Vila Franca Naves *(a pedido)* 22:37 →
  Trancoso 23:07 (**domingos e feriados**).
- **Volta — domingos ou 2.ªs se feriado:** Trancoso *(a pedido)* 12:10 → Vila
  Franca Naves 13:40 e Trancoso *(a pedido)* 17:30 → Vila Franca Naves 18:00.

## Paragens, coordenadas e avisos

- Nomes e ordem das 14 páginas do PDF; paragens repetidas no mesmo percurso (ex.:
  Praça D. Dinis, Centro de Saúde, Zona Verde, Habitação Social, Rua Professor
  Aleu Saldanha) usam o mesmo `stop_id`. «R Dr Castro Lopes 2» e «Mini Preço 1»
  são paragens distintas do PDF, com coordenadas próximas das suas homónimas.
- Coordenadas OSM/Overpass (localidades e equipamentos de Trancoso), Nominatim,
  `codigo-postal.pt`/CTT e paragens da Transdev BSE (feed `transdev-bse`). Sem
  resultado adequado em OSM/Nominatim, foram usadas posições **aproximadas**
  marcadas `APROX` em `scripts/build_trancoso.py`: Cemitério - Lar 3ª Idade,
  Serração, R Dr Castro Lopes 2, Mini Preço, Mini Preço 1, Zona Verde, Trancoso
  Esc., Vila Franca das Naves - Centro de Saúde, Garcia Joanes e Casas. Também
  são aproximadas/por localidade várias paragens rurais.
- **Shapes OSRM aproximados:** gerados com `add_shapes_osrm.py`
  (`router.project-osrm.org`; 14 padrões, 0 fallbacks) e inseridos no zip. Não
  substituem traçados oficiais; paragens com coordenadas aproximadas podem gerar
  pequenos desvios.
- **Avisos MobilityData 9.0.1 (`-c PT`), não bloqueantes:**
  - `fast_travel_between_consecutive_stops` (1): `TS_RIB_R_001`, A dos Ferreiros
    12:48 → Cótimos 12:48 (2,96 km). **O PDF imprime 12:48 nas duas paragens**;
    não se inventou um minuto intermédio.
  - `trip_coverage_not_active_for_next7_days` (1): o serviço de 3.ª feira só
    começa a 5 jan 2027 (fora dos próximos 7 dias a partir de 30 dez 2026).
  - `big_gap_in_service` (info, 1): `POV` sem quartas-feiras entre 24 nov e 15
    dez 2027 (feriados nacionais de 1 e 8 dez, ambos quartas).
  - `trip_headsign_matches_intermediate_stop` (info, 6): o destino «Trancoso -
    Câmara Municipal» também é paragem intermédia do circuito urbano.
- **Determinismo:** `build_trancoso.py` e `add_shapes_osrm.py` fixam a data dos
  membros do zip (`2026-12-29` / `2026-12-30`) e a ordem das entradas; rebuilds
  produzem o mesmo SHA-256.

## Limitações

- Feed pessoal de transcrição manual de um scan; não substitui um GTFS oficial.
- Sem licença aberta declarada; não é oficial nem endossado pelo município/Transdev.
- Paragens «a pedido», o circuito de Vila Franca das Naves e as paragens com `-`
  do circuito A do Cavalo ficaram fora; as paragens a pedido só serão
  representáveis em GTFS-Flex/booking rules se o município as publicar.
- Várias coordenadas são aproximadas (centroide/localidade ou posição estimada na
  rua); shapes OSRM aproximados.
- Feriados municipais não modelados; janela termina a 31/12/2027 por decisão de
  modelação (o PDF não indica validade).
