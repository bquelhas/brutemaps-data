# GTFS pessoais (não oficiais) — TUViana e Urbanas de Beja

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 66 sequências únicas de paragens e atribuído em `trips.txt`: 66 shapes, 16250 pontos, 422 viagens; 0 fallbacks OSRM. Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `stops_too_close` (4)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.

Recolha pessoal, factual e **não oficial**, feita em **29 de dezembro de 2026** a partir da
informação pública ao passageiro das duas redes. Não é um feed oficial nem tem endosso das
entidades. Ver secção **Licença e uso** no fim.

## Conteúdo

| Caminho | Descrição |
|---|---|
| `tuviana.zip` | Feed GTFS de TUViana (Viana do Castelo) |
| `beja.zip` | Feed GTFS de Urbanas de Beja |
| `out/tuviana/`, `out/beja/` | Ficheiros CSV antes de compactar |
| `raw/tuviana/` | Página da CM Viana, 12 PDFs regulares (`*_horario_260302.pdf`), 12 PDFs especiais `linha_*___24_e_31_de_dezembro.pdf`, página e bundle JS de `transportesviana.pt` |
| `raw/beja/` | Página da CM Beja, 3 PDFs, página/bundle JS de `urbanasbeja.pt`, respostas do BFF Ubirider (`network.json`, `route_*.json`, `sched_route*.json`) |
| `data/` | Dados intermédios: `tuviana_js_raw.json` e sondagens diárias dos calendários Beja (`beja_calendar_daily*.json`) |
| `scripts/` | Scripts reprodutíveis de recolha, extração/construção e validação |
| `validation/` | Relatórios JSON do MobilityData GTFS Validator 9.0.1 |

Reproduzir (offline a partir de `raw/` e `data/`):

```sh
python3 scripts/build_tuviana_gtfs.py
python3 scripts/build_beja_gtfs.py
sh scripts/validate.sh
```

Recolher de novo (online): `scripts/fetch_tuviana_sources.py`,
`scripts/fetch_beja_sources.py` e `scripts/probe_beja_calendar.py`.

---

## 1. TUViana (Viana do Castelo)

### Fontes
- `https://www.cm-viana-castelo.pt/areas-de-atividade/ordenamento-do-territorio-e-mobilidade/mobilidade/transportes/tuviana`
  — PDFs regulares com **efeitos a partir de 2 de março de 2026** (produzidos fev. 2026) e
  PDFs especiais de **24 e 31 de dezembro de 2026** na secção «ALTERAÇÕES TEMPORÁRIAS À
  CIRCULAÇÃO NAS LINHAS» (o texto da página diz «Linha N - 31 de dezembro», mas o nome do
  ficheiro é `linha_N___24_e_31_de_dezembro.pdf`).
- `https://transportesviana.pt/` (bundle `assets/index-Cx_Oe99X.js`) — paragens com
  coordenadas, sequência e horários regulares, e a lógica de calendário (dias úteis,
  sábados, domingos/feriados).
- **Ressalva importante:** a página da CM e o site atual têm **12 linhas** em serviço
  (1, 2, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14). As linhas 3 e 5 não constam de nenhuma das
  duas fontes atuais (numeração antiga); o relatório de partida falava em 14 linhas.

### Extração e cruzamento
- Horários regulares extraídos do JS estruturado e **validados célula a célula contra os 12
  PDFs regulares** (nome/ordem das paragens e todos os tempos): 0 diferenças de tempo/ordem.
  Únicas diferenças de texto: sufixos de sentido nos PDFs (`São Gil 1/2`,
  `Igreja de Perre 1/2`, `Urze 1/2`, `Jardim D. Fernando`) fundidos no JS no mesmo ID/nome.
- Horários especiais de 24 e 31 de dezembro extraídos dos PDFs por coordenadas de palavras
  (`pdftotext -bbox`), com a mesma sequência de paragens da linha; células vazias/`-`
  omitidas como no PDF. Ex.: na Linha 4 o último percurso (18:50) termina em
  «Interface - Chegada» sem segunda volta; na Linha 13 há duas partidas às 12:25; na Linha 7
  o percurso das 08:07 começa em «Escola Pintor José de Brito». Aplicados a **2026-12-24 e
  2026-12-31** (ambos quintas-feiras), substituindo o serviço de dia útil.
- Calendário de feriados replicado do JS (`ZS(t)`): feriados nacionais + municipal de Viana
  (20 ago.) + Carnaval (Páscoa-47), Sexta-feira Santa (Páscoa-2), Páscoa e Corpo de Deus
  (Páscoa+60) usam horário de domingo. No intervalo do feed: 2026-04-03, 04-25, 05-01,
  06-04, 06-10, 08-15, 08-20, 10-05, 12-01, 12-08, 12-25, 2027-01-01 e 2027-02-09. As
  linhas 1 e 10 não têm horário de sábado/domingo (logo não circulam nesses dias/feriados).
- O evento temporário de 2026-11-07 (inauguração Iluminação de Natal, supressão de 5 paragens
  em 2 viagens das linhas 4 e 11 no JS) é anterior à data de recolha e **não** foi modelado.

### Validade e dimensão
- **Validade:** 2026-03-02 a 2027-03-01 (início oficial dos PDFs; fim assumido em +1 ano,
  pois os PDFs não indicam fim de validade; repetição semanal).
- **12 rotas, 315 paragens** (coordenadas oficiais do JS; não foi necessário geocodificar),
  **422 viagens** (305 regulares + 117 especiais de 24/31 dez), **16 861 stop_times**,
  44 serviços de calendário, 306 `calendar_dates`.
- Viagens por linha (regular + especial): L1 11+11; L2 9+6+6+9; L4 9+10+5+8;
  L6 11+7+7+11; L7 14+12+6+11; L8 12+14+7+8; L9 14+16+8+10; L10 8+7;
  L11 10+10+5+7; L12 13+8+7+10; L13 18+7+7+14; L14 14+7+7+11.

### Validação (MobilityData 9.0.1, país PT)
- **0 erros**; relatório em `validation/tuviana_report.json`.
- Avisos: `missing_recommended_file` (`shapes.txt`; não há shapes oficiais e OSRM não foi
  usado); `stops_too_close` (4 pares com coordenadas iguais na fonte: as 3 variantes
  `escola_pintor_jose_de_brito*` e `interface_chegada`/`interface_saida`).
- Info: `trip_headsign_matches_intermediate_stop` (59 viagens circulares cujo destino
  «Interface - Chegada» aparece também a meio do percurso).

### Limitações
- Sem `shapes.txt` (apesar de opcional, o validador recomenda-o).
- IDs repetidos na mesma viagem em paragens de ida/volta (ex.: `gigante_1`, `sao_gil`,
  `urze`) tal como na fonte oficial; tempos/horas anómalos da fonte foram preservados (ex.:
  Linha 8 dias úteis repete `Gigante 1` às 06:46 na volta).
- Horários de 24 e 31 de dezembro assumidos para ambos os dias como no nome do ficheiro;
  a página da CM só rotula «31 de dezembro». Não há dados para 24/31 de dezembro de 2027.
- Sem tempo real, tarifas ou acessibilidade; a ligação `agency_phone` fica vazia por não
  constar nas fontes consultadas.

---

## 2. Urbanas de Beja

### Fontes
- `https://cm-beja.pt/pt/menu/521/transportes-urbanos-e-transportes-a-pedido--taxis-coletivos.aspx`
  — PDFs `urbanas 1234.pdf` e `urbanas 5A_5B.pdf` (julho de 2025) e `Mapa urbanas 2025.pdf`.
- `https://www.urbanasbeja.pt/` — frontend da plataforma **Ubirider**; dados obtidos do BFF
  público `https://external-website-bff.api.ubirider.com/network/getInfo` com
  `operatorID=BEJA`, `agencyID=140` (`network/getNetwork`, `network/getRouteDetails`,
  `network/getRouteSchedules`): rotas, paragens, polylines oficiais, padrões, calendários e
  horários. Cruzados com os PDFs (frequências, primeiras/últimas partidas e número de
  viagens por tipo de dia coincidem).
- Sondagem diária do BFF (`scripts/probe_beja_calendar.py`) para todas as datas de
  2025-12-15 a 2027-12-31, usando a rota 6 (Linha 1: calendários E-U, A-S, FE-U, E-DF) e a
  rota 4 (Linha 3: A-U, E-U, A-S), para reproduzir exatamente os calendários ativos.

### Rede e calendários
- **6 circuitos urbanos:** Urbana 1, 2, 3, 4, 5A, 5B. O «Mapa urbanas 2025» lista ainda 7
  circuitos rurais «a pedido» (transporte a pedido), que **não** fazem parte deste feed.
- Coordenadas das 162 paragens e as 6 shapes (polylines) vêm do BFF oficial; não foi
  necessário geocodificar.
- Calendários do BFF: **A-U** (anual, dias úteis; linhas 3, 5A, 5B), **E-U** (escolar,
  dias úteis), **FE-U** (férias escolares, dias úteis), **A-S** (sábados), **E-DF**
  (domingos/feriados; só Linha 1, 3 viagens 19:40/20:20/21:00). O horário de cada dia foi
  reconstruído do BFF (flag `isActive` + dia da semana + `isExceptionDate`).
- Datas de exceção devolvidas pelo BFF em que só a Linha 1 tem E-DF (nas restantes rotas o
  BFF devolve calendário 7 vazio): 2026-04-25, 05-01, 05-14, 06-10, 10-05, 12-01, 12-08;
  2027-05-01, 05-27, 06-10, 10-05, 11-01, 12-01, 12-08.
- Em 2025-12-17 o BFF marcou E-U e FE-U simultaneamente ativos; como E-U é superconjunto de
  FE-U, prevaleceu E-U (sem viagens duplicadas).

### Validade e dimensão
- **Validade:** 2025-12-15 a 2027-12-31 (limites dos calendários do BFF).
- **6 rotas, 162 paragens, 197 viagens, 9 868 stop_times, 6 shapes (2 145 pontos),
  16 serviços de calendário, 2 596 calendar_dates**.
- Viagens por rota/serviço: B1 (1) A-S 9, E-DF 3, E-U 38, FE-U 18; B2 (2) A-S 9, E-U 37,
  FE-U 18; B3 (3) A-S 3, A-U 12, E-U 1; B4 (4) A-S 2, E-U 24, FE-U 12;
  B5A (5A) A-S 3, A-U 3; B5B (5B) A-U 5.
- Horários do BFF mantidos com segundos (`HH:MM:SS`).

### Validação (MobilityData 9.0.1, país PT)
- **0 erros, 0 avisos**; relatório em `validation/beja_report.json`.
- Info: `big_gap_in_service` (50) — esperado, porque E-DF só tem domingos em período
  escolar (dias úteis) e E-U/FE-U alternam entre período escolar e férias, ficando alguns
  serviços sem datas ativas em certos intervalos.

### Limitações e peculiaridades do BFF
- Os calendários reproduzem o que o site oficial/BFF devolve, incluindo comportamentos
  aparentemente estranhos: E-DF (`Dom/Fer`) só está ativo aos domingos em período escolar
  (falso em férias escolares, ex.: 20/27 dez., 3 jan., 21 mar.–4 abr., 13 jun.–12 set.);
  em feriados fora da lista de exceções (ex.: 25 dez., 1 jan., Sexta-feira Santa,
  Carnaval) o BFF desativa E-U/FE-U/A-U e não há serviço; aos sábados 2026-08-15 e
  2027-12-25 A-S está inativo (sem serviço). Em 2026-01-01 A-U está inativo na Linha 3 mas
  FE-U ativo na Linha 4; foi reproduzido tal como no BFF.
- Datas de exceção de 2027-05-01 (sábado) fazem o BFF usar E-DF na Linha 1, substituindo o
  horário de sábado; outras rotas ficam sem serviço.
- Sem tempo real, tarifas, bilhética ou transporte a pedido; paragens e nomes vêm do BFF.

---

## Licença e uso

- **Feed pessoal e não oficial**, sem qualquer garantia de exatidão ou continuidade. Não é
  publicado, distribuído nem endossado por TUViana, Câmara Municipal de Viana do Castelo,
  Urbanas de Beja, Rodoviária do Alentejo, Câmara Municipal de Beja ou Ubirider.
- Os dados de origem são informação pública ao passageiro da responsabilidade das
  respetivas entidades; não há licença aberta explícita conhecida para os mesmos. Esta
  compilação é uma recolha factual para uso pessoal/estudo, devendo confirmar-se sempre o
  horário junto do operador antes de viajar. Se reutilizada, citar as fontes oficiais
  acima (`attributions.txt` e `feed_info.txt` no feed apontam para elas).
