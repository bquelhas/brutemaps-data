# Peso da Régua — TUPR (Linha Verde e Linha Vermelha) — recolha pessoal não oficial

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 2 sequências únicas de paragens e atribuído em `trips.txt`: 2 shapes, 501 pontos, 44 viagens; 0 fallbacks OSRM. Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `mixed_case_recommended_field` (102), `same_name_and_description_for_stop` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.

**Aviso:** feed **pessoal, não oficial**, construído a partir do PDF e mapas oficiais
do Município de Peso da Régua e da API pública Eleven Systems do portal de
acompanhamento TUPR. Não é produzido nem endossado pelo Município do Peso da Régua,
pela TUPR, pela Auto Viação do Tâmega ou pela Eleven Systems. **Não foi encontrada
licença aberta declarada** — confirme autorização antes de redistribuir/publicar.

- **Recolha/verificação:** 30/12/2026
- **Fontes:** `https://cm-pesoregua.pt/municipio/transportes-urbanos` (horários 2025
  e mapas em `raw/pdf/`) e `https://tupr.elevensystems.pt/api` (paragens, viagens e
  detalhe em `raw/api/`); hashes em `raw/SOURCES.md`
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (o PDF não indica data de fim)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
  (`validation/regua-tupr/report.json`)
- **Build:** `scripts/build_regua.py` (offline a partir de `raw/api/`)

## Resultado

**2 rotas circulares, 44 viagens, 63 paragens, 1 584 `stop_times`**, 1 agência,
2 códigos de serviço (`WEEKDAY` e `SATURDAY`; sem exceções em `calendar_dates.txt`).
Shapes OSRM aproximados em `shapes.txt` (ver nota no início).

| Linha | Nome | Viagens |
|---|---|---:|
| 1 | Linha Verde (circular) | 12 seg–sex + 10 sábado = 22 |
| 2 | Linha Vermelha (circular) | 12 seg–sex + 10 sábado = 22 |

- **Segunda a sexta:** 12 viagens por linha, 08:00–19:00 (de hora a hora). A API
  mantém este horário nos feriados que caem de segunda a sexta (verificado em
  08/12/2026, 25/12/2026, 01/01/2027, 10/06/2027), pelo que não há exclusão de
  feriados neste serviço.
- **Sábado:** 10 viagens por linha, 08:00–17:00 (as partidas das 18:00 e 19:00 não
  se realizam ao sábado, como anota o PDF e confirma a API).
- **Domingo:** sem serviço (API devolve 0 viagens).

### Paragens, horas e avisos

- 63 paragens e 2 rotas da API Eleven; 33 a 39 paragens por viagem circular com
  coordenadas e nomes oficiais (incluindo a descrição da paragem). Horas e
  sequências vêm do detalhe de cada viagem.
- Avisos do validador (não bloqueantes): `missing_recommended_file` (sem shapes),
  `mixed_case_recommended_field` (102; nomes em maiúsculas) e
  `same_name_and_description_for_stop` (1).
- Shapes OSRM aproximados em `shapes.txt` (ver nota no início).

## Limitações

- Feed pessoal; o horário oficial publicado é a edição 2025 (a página municipal
  mantém-na ligada em 30/12/2026) e a API confirma o mesmo padrão em dezembro de
  2026.
- Nomes das paragens em maiúsculas (aviso de estilo, não erro).
- Fim de semana limitado ao sábado; domingos sem serviço.
