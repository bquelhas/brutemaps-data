# GTFS pessoal (não oficial) — Lamego (Verdinho + linhas municipais, Vale do Ave)

Recolha pessoal e **não oficial** feita em **30 de dezembro de 2026** a partir do
portal público **Vale do Ave Transportes — Lamego** (`valedoavelamego.pt`) e da API
pública da aplicação Eleven (`lam.elevensystems.pt/api`). Não é um feed oficial nem
tem endosso da Vale do Ave Transportes, Lda., do Município de Lamego ou da Eleven
Systems. Não foi publicado em nenhum catálogo.

## Fontes e data

- Portal: <https://valedoavelamego.pt/> (página de horários `/Schedule`).
- API: `https://lam.elevensystems.pt/api` — `routes`, `stops`, `routes/{id}/journeys?day=…`,
  `routes/{id}/journeys/{jid}` e índice de PDFs `/api/cms/Schedules/Career`.
- **17 PDFs oficiais** (5 linhas urbanas do «Verdinho» + 12 carreiras municipais),
  arquivados em `raw/pdf/` e listados em `raw/lam_career.json` / `raw/manifest.json`.
  Os PDFs foram descarregados como prova; paragens, horas, shapes e coordenadas vêm da
  API.
- `raw/api.tar.gz` contém as respostas da API usadas (catálogo, viagens de dias
  representativos e detalhes). Recolha: **2026-12-30**.

## O que foi convertido

**17 rotas (1–5 Verdinho + 101–112 municipais), 237 viagens, 463 paragens,
6 602 `stop_times`, 87 shapes, 19 `service_id`s.** `Europe/Lisbon`.

| Linhas | Nome | Viagens |
|---|---|---:|
| 1–5 | Verdinho (Linha Azul, Amarela, Rosa, Verde, Vermelha) | 16+18+16+16+15 (inclui sábados) |
| 101–112 | Carreiras municipais de Lamego (Rio Bom, Sobre Igreja, Régua, Perafita, Parada do Bispo, Lanhosa, Meijinhos, Macieira, Bigorne, Várzea, São Geão, Ferreirim) | 237 no total com as urbanas |

### Calendários

- `calendar_dates.txt` explícito de **2026-12-30 a 2027-12-31** (sem `calendar.txt`).
- Serviços retirados da API em dias representativos: semana letiva (jan/mar 2027) e
  semana de férias escolares (dez 2026), sábado e domingo/feriado. Cada viagem foi
  classificada como **A** (dias úteis todo o ano), **E** (escolar), **FE** (férias
  escolares), **SAT** ou **SUN_HOL**, com máscara de dias da semana quando a linha só
  opera em certos dias (ex.: 4ª feira, terça/quinta, etc.).
- Nos serviços **FE**, a sexta-feira de férias só foi acrescentada quando a viagem
  opera em todos os dias úteis Mon–Thu observados (não havia sexta-feira de férias
  não-feriado no período observável da API); documentado como aproximação.
- Calendário escolar aproximado (igual ao feed da Covilhã): 2027 letivo em 4 jan–30 jun
  (sem Carnaval 8–10 fev e Páscoa 29 mar–2 abr) e 13 set–31 dez (sem Natal a partir de
  20 dez); férias nos restantes dias úteis; feriados nacionais excluídos.
- A API tem o seu próprio calendário com lacunas (depois de março de 2027 devolve
  todas as viagens de semana), por isso as regras foram reconstruídas por padrões e
  não copiadas data-a-data.

### Paragens, horas e shapes

- Paragens/coordenadas e `stop_times` oficiais da API (`LAM_<id>`); horas pós-meia-noite
  em `24:xx`; shapes descodificados dos polylines oficiais (87 shapes).
- Cobertura: 17 linhas concelhias de Lamego; **não** inclui as restantes carreiras da
  CIM Douro nem as restantes operadoras (ver README do `transdev-douro`).

## Validação

MobilityData GTFS Validator **9.0.1**, `-c PT`, `lamego.zip`: **0 erros**
(`validation/report.json`). Contagens: 17 rotas, 237 viagens, 463 paragens, 1 agência,
87 shapes.

Avisos: `missing_feed_contact_email_and_url`, `missing_recommended_field` (agency_id),
`mixed_case_recommended_field` (nomes oficiais em maiúsculas); info
`trip_headsign_matches_intermediate_stop` (4) e `unknown_column`
(`attribution_description` em `attributions.txt`).

## Limitações

- **Não oficial**; validade assumida até 2027-12-31, sem garantia de alterações de
  horários. A classificação escolar/férias é aproximada e as viagens de mercado/feira
  em dias específicos podem estar sobre-representadas.
- Não há tarifários, acessibilidade nem tempo real.
- Só foram usados dados públicos da API; os PDFs não foram transcritos célula a célula.

## Licença / aviso

Recolha pessoal de dados públicos ao passageiro, **sem licença aberta declarada**.
Uso pessoal/experimental; para publicação oficial pedir GTFS e autorização à Vale do
Ave Transportes, Lda. / Município de Lamego.
