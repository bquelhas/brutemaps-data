# Atlânticoline — Açores (ferries inter-ilhas) — recolha pessoal experimental não oficial

**Aviso:** feed **pessoal, experimental e não oficial**, construído a partir da consulta
pública de horários do site de reservas da Atlânticoline. Não é produzido nem endossado
pela Atlânticoline, não usa logótipos e não sugere parceria.

**Termos restritivos (importante):** os Termos de Utilização da Atlânticoline
(<https://www.atlanticoline.pt/termos-e-condicoes/>) dizem que os materiais/informação
do site estão sujeitos a direitos de autor e que **não é concedida licença para
reprodução, cópia, distribuição ou modificação sem autorização prévia por escrito**.
Por decisão do autor, este feed foi integrado como **recolha pessoal/experimental**;
não há licença aberta declarada e não deve ser tratado como dados oficiais nem como
autorização de reutilização. Se a Atlânticoline pedir a remoção, o feed é retirado.
Para uso oficial/app deve pedir-se o GTFS oficial e/ou autorização escrita:
+351 292 242 000, <https://www.atlanticoline.pt/contactos/>.

- **Recolha/verificação:** 30/12/2026
- **Fonte:** consulta pública de horários em
  <https://booking.atlanticoline.pt/pt/horarios/> (`cw_ajax=cw_timetable`), por rota e
  dia, para todas as 50 ligações dirigidas do selector do site e todos os dias de
  **2026-12-30 a 2027-05-31** (período publicado pela operadora nessa data; junho de
  2027 ainda não estava publicado). Os resultados foram guardados em cache local
  (não versionada) e reduzidos a `data/schedule.json` por
  `scripts/extract_schedule.py` (52 padrões diários em 12 ligações dirigidas).
- **Horários oficiais de referência:** <https://www.atlanticoline.pt/horarios/>
- **Contactos oficiais:** +351 292 242 000,
  <https://www.atlanticoline.pt/contactos/>
- **Fuso:** `Atlantic/Azores`
- **Janela GTFS:** `2026-12-30` a `2027-05-31` (153 dias)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
  (`validation_report.json`)
  - Avisos: `missing_bike_allowance` 44 (a consulta pública não indica bicicletas),
    `mixed_case_recommended_field` 6 (`route_short_name` em maiúsculas, códigos de
    porto `CPD–HOR`, etc.), `trip_coverage_not_active_for_next7_days` 1 (alguns
    serviços só começam a 14/15 jan 2027); sem `big_gap_in_service`.
- **Build:** `scripts/build_atlanticoline.py` (offline; lê `data/schedule.json`; usa
  `scripts/gtfs_common.py`) + `add_shapes_osrm.py build` (linha reta entre portos,
  `route_type=4`)
- **Zip determinístico:** `atlanticoline.zip` (4 479 B, SHA-256
  `f01d3a174fd9a033f0f263042316e935497bd3c05ed5b3c45c397770d9fd9963`)

## Resultado

**6 rotas** (pares de ilhas, dois sentidos), **44 viagens GTFS** (padrões horários),
**6 paragens**, **88 `stop_times`**, 14 serviços e 90 exceções em
`calendar_dates.txt`; shapes em linha reta (12 shapes, 24 pontos). No conjunto das
datas, correspondem a **2 690 travessias datadas** em 153 dias.

| Rota | Sentido | Partidas (hora local dos Açores) |
|---|---|---|
| `AC_CPD_HOR` | Cais do Pico/São Roque ↔ Horta | Pico→Horta 12:35, 22:20; Horta→Pico 09:00, 18:45 |
| `AC_CPD_VEL` | Cais do Pico/São Roque ↔ Velas | Pico→Velas 10:25, 20:10; Velas→Pico 11:30, 21:15 |
| `AC_HOR_MAD` | Horta ↔ Madalena | Horta→Madalena 07:30, 09:00, 09:00, 10:45, 14:15, 17:15, 18:45, 18:45; Madalena→Horta 08:15, 11:30, 12:50×3, 15:00, 18:00, 22:35×2 |
| `AC_HOR_VEL` | Horta ↔ Velas | Horta→Velas 09:00×2, 18:45×2; Velas→Horta 11:15×3, 11:30, 21:00×2, 21:15 |
| `AC_MAD_VEL` | Madalena ↔ Velas | Madalena→Velas 09:40, 19:25; Velas→Madalena 11:15, 21:00 |
| `AC_SCF_VNC` | Santa Cruz das Flores ↔ Vila Nova do Corvo (Linha Rosa) | Flores→Corvo 10:00, 17:00; Corvo→Flores 09:00, 16:00 |

- **Rotas ativas no período:** apenas as 6 ligações de inverno/primavera acima
  (Triângulo Horta–Pico–Velas–São Jorge/São Roque e Linha Rosa Flores–Corvo). As
  restantes 38 ligações do selector (Graciosa/Terceira e ligações sazonais de verão)
  não tinham partidas publicadas até 31 mai 2027 e não entraram no feed; junho de
  2027 em diante não foi publicado e não foi inventado.
- **Paragens (OSM, 30/12/2026):** `AC_HOR` Horta (Faial) 38.540772, -28.620894
  (node/4369800182, Terminal Marítimo relation/7409574); `AC_MAD` Madalena (Pico)
  38.535211, -28.530077 (node/5302098555 / way/373906543); `AC_CPD` Cais do
  Pico/São Roque (Pico) 38.531311, -28.321026 (node/3279265326 / way/658670073);
  `AC_VEL` Velas (São Jorge) 38.678963, -28.203602 (node/7840729214 /
  way/688487531); `AC_SCF` Santa Cruz das Flores (Flores) 39.451413, -31.125946
  (node/5673782969); `AC_VNC` Vila Nova do Corvo (Corvo) 39.671909, -31.109928
  (node/2614552611).
- **Modelo:** a consulta pública apresenta pares origem→destino com partida e
  chegada; cada par foi modelado como viagem direta entre os dois portos (a consulta
  não mostra paragens intermédias). As horas de partida/chegada são as devolvidas
  pelo site, sem invenção. Viagens com a mesma partida e chegadas diferentes (por
  exemplo Horta–Madalena 09:00→09:25 e 09:00→09:30) correspondem a padrões
  publicados em datas diferentes e ficaram como viagens separadas.
- **`feed_info.txt`:** «Recolha pessoal experimental não oficial — Atlânticoline
  (horários públicos do site)», `pt`, versão
  `2026-12-30-2027-05-31-recolha-pessoal-experimental`; atribuição à Atlânticoline
  em `attributions.txt` como operadora/produtora dos horários. Sem logótipos nem
  sugestão de parceria.
- **Limitações:** cancelamentos por meteorologia e alterações de última hora não
  estão no feed; confirmar sempre no site/comunicados da operadora. Feed experimental
  sujeito a remoção a pedido do operador.
