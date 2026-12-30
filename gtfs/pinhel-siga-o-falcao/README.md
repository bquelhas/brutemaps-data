# Pinhel — «Siga o Falcão» (circuitos regulares de 2.ª a 6.ª feira) — recolha pessoal não oficial

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM
> (`router.project-osrm.org`) para as 10 viagens (10 shapes, 3 822 pontos; 0
> fallbacks; 0 paragens longe do traçado não inseridas). Script:
> `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros**
> (avisos: `stops_too_close` (25), `big_gap_in_service` (info, 1),
> `trip_headsign_matches_intermediate_stop` (info, 1)). Limitações: shapes
> **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem
> originar desvios/espigões) e não oficiais.

**Aviso:** feed **pessoal, não oficial**, construído por transcrição dos cinco
desdobráveis oficiais de horário do Município de Pinhel (PDF de 2019 ainda
ligado na página municipal a 30/12/2026). Não é produzido nem endossado pelo
Município de Pinhel. **Não foi encontrada licença aberta declarada** — confirme
autorização antes de redistribuir/publicar.

- **Recolha/verificação:** 30/12/2026
- **Fonte:** <https://www.cm-pinhel.pt/wp-content/uploads/2019/09/Circuitos-Semanais.pdf>
  (SHA-256 `2e9787ae86e8afc0b89fa8f6e42c5be6298965af6623f61cf79c1669aba054e1`),
  ligado em <https://www.cm-pinhel.pt/viver-pinhel/siga-falcao/>
- **Contactos oficiais (30/12/2026):** C.M. de Pinhel, 271 410 115 / **914 844 112**
  (reservas) e 271 410 000 (geral), `cm-pinhel@cm-pinhel.pt`; `siga-falcao` a
  pedido só para as localidades com símbolo «olho» e para a ligação a Vila Franca
  das Naves/Comboio (fora deste feed).
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (o PDF não indica data de fim;
  confirmar actualidade — é de 2019, mas continua a ser o PDF ligado pelo
  município)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
- **Build:** `scripts/build_pinhel.py` (offline, com coordenadas embutidas; usa
  `scripts/gtfs_common.py`)

## Resultado

**5 rotas (2.ª a 6.ª feira), 10 viagens, 62 paragens, 134 `stop_times`**,
1 agência, 5 `service_id` (um por dia útil, com feriados nacionais removidos).
Shapes OSRM aproximados em `shapes.txt`.

| Rota | Dia | Viagem ida | Viagem volta | Paragens regulares |
|---|---|---|---|---:|
| `PIN_MON` (2ª) | segunda | Juízo 08:00 → Pinhel 08:45 | Pinhel 12:30 → Juízo 13:10 | 8 |
| `PIN_TUE` (3ª) | terça | S. Eufémia 08:00 → Pinhel 08:45 → Pinhel 09:35 (ida + circuito local) | Pinhel 12:30 → Pinhel 13:00 → S. Eufémia 13:40 (circuito local + volta) | 23 |
| `PIN_WED` (4ª) | quarta | Prados 08:00 → Pinhel 09:00 | Pinhel 12:30 → Cerejo 13:15 | 10 |
| `PIN_THU` (5ª) | quinta | Penhaforte 08:00 → Pinhel 08:50 | Pinhel 12:30 → Penhaforte 13:14 | 12 |
| `PIN_FRI` (6ª) | sexta | Pínzio 08:00 → Pinhel 09:00 | Pinhel 12:30 → Pínzio 13:10 | 14 |

### Paragens «a pedido» excluídas do feed

O PDF marca com o símbolo «olho» as localidades servidas **apenas mediante
reserva** (ver secção «A PEDIDO»). Não foram modeladas como paragens regulares
para não fazer crer que o autocarro passa sem reserva; os horários regulares
mantêm-se os restantes:

- **2.ª feira:** Cidadelhe (07:50 / 13:20)
- **3.ª feira:** Quinta Nova (09:28 / 12:38)
- **4.ª feira:** João Durão (08:05 / 12:56) e Espedrada (08:07 / 12:53)
- **5.ª feira:** Argomil, Carvalhal (de Gouveias), Arco, Roque, Vendada e Freixinho
- **6.ª feira:** Granja (08:07 / 13:03) e Salgueiral (08:15 / 12:58)

Além destes circuitos, a página municipal mantém um **circuito Pinhel ↔ Vila
Franca das Naves/Comboio** (PDF `Pinhel-Vila-Franca-Comboio.pdf`, out/2026, SHA-256
`051cb409b3aad40508446f714bf4a85b3a787cd8696320dd1e090cc25a359bbb`), sexta e
domingo, **inteiramente a pedido** (reserva até às 12:00 de sexta/domingo); não
entrou no feed. O PDF avisa que os horários podem atrasar até 15 min quando o
serviço a pedido é activado.

### Paragens, coordenadas e avisos

- Nomes e ordem das cinco folhas oficiais; «Pinhel - Centro» é a mesma paragem em
  todos os dias.
- Coordenadas OSM/Nominatim da localidade; quando há várias paragens na mesma
  localidade (ex.: S. Eufémia, Pala, Valbom, Reigadinha, Lameiras, Freixedas,
  Manigoto, Vascoveiro) usou-se a coordenada da localidade (aproximada), o que
  gera avisos `stops_too_close` (25, não bloqueantes). Duas localidades sem
  resultado OSM/Nominatim foram aproximadas a partir dos pontos vizinhos:
  **Moinhos de Aveia** e **Abadia** (marcadas no `build_pinhel.py`).
- O PDF não refere explicitamente exclusão de feriados; o feed remove os
  feriados nacionais de Portugal continental (assunção habitual dos feeds
  pessoais vizinhos). A janela termina a 31/12/2027 por decisão de modelação.

## Limitações

- Feed pessoal de transcrição manual; não substitui um GTFS oficial.
- O PDF é de 2019 (embora continue ligado como oficial em 30/12/2026); confirmar
  com o Município se as horas se mantêm. As paragens a pedido e o circuito de
  Vila Franca das Naves/Comboio não fazem parte do feed.
- Várias coordenadas são a localidade (não a paragem exacta); shapes são
  aproximados (OSRM).
- Sem licença aberta declarada.
