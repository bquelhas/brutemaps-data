# Guarda — STUG / ETUG (linhas urbanas U01–U06) — recolha pessoal não oficial

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 43 sequências únicas de paragens e atribuído em `trips.txt`: 43 shapes, 6049 pontos, 150 viagens; 0 fallbacks OSRM. Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `mixed_case_recommended_field` (153), `stops_too_close` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.

**Aviso:** feed **pessoal, não oficial**, construído a partir das tabelas públicas do
portal municipal `transportes.mun-guarda.pt` (que indica importar dados de operação
da ETUG, «dados abertos GTFS») e da API pública Eleven Systems do portal de
acompanhamento. Não é produzido nem endossado pela ETUG, pelo Município da Guarda ou
pela Eleven Systems. **Não foi encontrado URL público de um GTFS oficial nem
licença aberta declarada** — confirme autorização antes de redistribuir/publicar.

- **Recolha/verificação:** 30/12/2026
- **Fontes:** `https://transportes.mun-guarda.pt/Horarios` e
  `https://etug.elevensystems.pt/api` (detalhes, hashes e respostas em
  `raw/SOURCES.md`, HTML em `raw/site_html.tar.gz`, API em `raw/api/`)
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (o portal municipal declara validade
  de 07/09/2026 a 31/12/2026; a repetição em 2027 é decisão de modelação)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
  (`validation/guarda-stug/report.json`)
- **Build:** `scripts/build_guarda.py` (offline a partir de `raw/api/`)

## Resultado

**6 rotas, 150 viagens, 140 paragens, 3 247 `stop_times`**, 1 agência, 4 códigos de
serviço (`calendar.txt` + 15 exceções em `calendar_dates.txt`). Shapes OSRM aproximados em `shapes.txt` (ver nota no início).

| Linha | Nome oficial (portal municipal) | Viagens únicas no feed |
|---|---|---:|
| U01 | Linha Verde — CBA / Lameirinhas (ida e volta) | 57 (51 dias úteis + 6 fim de semana) |
| U02 | Linha Azul — Sequeira / Liceu (ida e volta) | 29 (25 dias úteis + 4 fim de semana) |
| U03 | Linha Vermelha — PLIE/RP / IPG (ida e volta) | 15 (11 só dias úteis + 4 que também circulam fim de semana e feriados) |
| U04 | Linha Amarela — Jardim José Lemos / Bombeiros | 9 (só dias úteis; não circula fim de semana/feriados) |
| U05 | Linha Rosa — Jardim José Lemos / Hospital | 17 (15 dias úteis, dos quais 1 também circula fim de semana/feriado + 2 só fim de semana) |
| U06 | Linha Laranja — B. Pinheiro / B. Luz / Jardim José Lemos (circular) | 23 (16 dias úteis + 3 «Só à quarta» + 4 fim de semana) |

Em cada dia útil circulam 131 viagens (134 às quartas-feiras, por causa das 3 viagens
extra da U06); ao fim de semana 21 viagens; nos feriados nacionais 5 viagens (U03 4 +
U05 1).

### Calendários e dias especiais (verificados na fonte)

- **Dias úteis** (segunda a sexta, excluindo feriados nacionais): U01 51, U02 25,
  U03 15, U04 9, U05 15, U06 16 viagens/dia; na U06 acrescem às quartas-feiras as
  3 viagens «Só à quarta» (2 ida + 1 volta; total oficial 19).
- **Fim de semana** (sábado e domingo, excluindo feriados nacionais): U01 6, U02 4,
  U03 4, U05 3, U06 4; U04 não circula.
- **Feriados nacionais**: U03 mantém o serviço de fim de semana (4 viagens) e U05
  apenas a viagem das 21:00 (1); as restantes linhas não circulam — reproduz o
  observado na API em 08/12/2026 e 25/12/2026 e a nota do portal «Nos feriados há
  menos viagens». Feriados municipais não foram modelados em separado.
- A API só devolve viagens para datas de 2026 (consultas de 2027 devolvem vazio);
  o padrão observado em dezembro de 2026 foi aplicado a 2027. A tabela oficial diz
  validade até 31/12/2026 — confirmar/atualizar quando o portal publicar 2027.

### Paragens, horas e avisos

- Paragens e coordenadas vêm da API (140 paragens físicas; nomes em maiúsculas como
  na fonte); sequências e horas vêm do detalhe de cada viagem (`circulations`),
  reproduzindo as variantes A–F do HTML (paragens saltadas não entram na viagem).
- Avisos do validador (não bloqueantes): `missing_recommended_file` (sem shapes),
  `mixed_case_recommended_field` (153; nomes oficiais em maiúsculas) e
  `stops_too_close` (1); INFO `big_gap_in_service` e
  `trip_headsign_matches_intermediate_stop` (14).
- Sem `shapes.txt` (o detalhe da API inclui polyline, não usado neste feed).

## Limitações

- Feed pessoal; horários oficiais só declarados até 31/12/2026, calendário de 2027
  modelado por repetição.
- Sem shapes e sem modelação de feriados municipais.
- Nomes de paragens em maiúsculas (produzem aviso de estilo, não erro).
