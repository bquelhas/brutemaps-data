# Vendas Novas — «Mais Perto» (linhas A/B/C) — recolha pessoal não oficial

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 6 sequências únicas de paragens e atribuído em `trips.txt`: 6 shapes, 686 pontos, 24 viagens; 0 fallbacks OSRM. Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `route_long_name_contains_short_name` (3), `stops_too_close` (13)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.

**Aviso:** feed **pessoal, não oficial**, construído por transcrição do PDF
municipal de horários. Não é produzido nem endossado pelo Município de Vendas Novas,
pela Rodoviária do Alentejo ou por autoridades de transporte. Os horários e o PDF
continuam propriedade dos seus titulares; **não foi encontrada licença aberta
declarada** — confirme autorização antes de redistribuir/publicar.

- **Recolha/verificação:** 30/12/2026
- **Fonte horária:** `https://www.cm-vendasnovas.pt/wp-content/uploads/2025/07/Mais-Perto-horarios-set24.pdf`
  (PDF atual ligado na página municipal em 30/12/2026; página «Mais Perto – Vendas
  Novas em Movimento» atualizada em 04/05/2026). Arquivo e hash em `raw/SOURCES.md`.
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (decisão de modelação; o PDF não indica
  data de fim)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
  (`validation/vendas-novas-mais-perto/report.json`)
- **Build:** `scripts/build_vendas_novas.py` (offline a partir de `raw/geocode_cache.json`)

## Resultado

3 linhas (A, B, C), 2 sentidos cada, 4 viagens por sentido e linha:

| Linha | Percurso | Viagens | `stop_times` |
|---|---|---:|---:|
| A | Parque Industrial (Rotunda Sul) ↔ Afeiteira | 8 | 188 |
| B | Estação Rodoviária ↔ Bombel | 8 | 124 |
| C | Estação Rodoviária ↔ Parque Industrial | 8 | 152 |
| **Total** | | **24** | **464** |

**Contagens GTFS:** 1 agência, **62 paragens**, **3 rotas**, **24 viagens**,
**464 stop_times**, 1 `service_id` (`WD`), 8 exceções em `calendar_dates.txt`.
Shapes OSRM aproximados em `shapes.txt` (ver nota no início).

### Calendário

- **Segunda a sexta-feira**, excluindo os feriados nacionais de Portugal continental:
  a página municipal afirma expressamente que o serviço funciona de segunda a
  sexta-feira e não se realiza aos sábados, domingos e feriados. Não há serviço de
  fim de semana.
- Feriados municipais de Vendas Novas (7 de setembro) não são tratados em separado
  por falta de indicação na fonte; se houver alteração no feriado municipal, confirmar.

### Horários e avisos

- Horas transcritas do PDF, sem alterações exceto a paragem **Bombel** (Linha B, ida):
  o PDF lista 8:51/11:16/16:16/18:51, um minuto antes da paragem anterior
  (R. 8 de Março, 8:52/11:17/16:17/18:52); para respeitar a ordem não decrescente
  do GTFS, Bombel ficou com a mesma hora da paragem anterior.
- Paragens das localidades rurais de **Afeiteira** e **Bombel** usam coordenadas
  aproximadas do aglomerado (OSM/Overpass); as restantes são ruas/equipamentos OSM
  ou pontos aproximados documentados em `raw/geocode_cache.json`.
- Avisos do validador (não bloqueantes): `missing_recommended_file` (sem shapes),
  `route_long_name_contains_short_name` (3) e `stops_too_close` (13, paragens
  aproximadas no mesmo aglomerado rural / pontos próximos).

## Limitações

- Feed pessoal de transcrição manual; não substitui um GTFS oficial.
- Coordenadas aproximadas (especialmente nas freguesias rurais) e sem geometria de
  percurso.
- A janela até 31/12/2027 é uma extensão de modelação; confirmar se o município
  publicar horários novos.
