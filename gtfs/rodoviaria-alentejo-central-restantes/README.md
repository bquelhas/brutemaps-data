# Rodoviária do Alentejo — Alentejo Central (linhas restantes) — recolha pessoal não oficial (29–30/12/2026)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`/`routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 105 sequências únicas de paragens e atribuído em `trips.txt`: 105 shapes, 22592 pontos, 402 viagens; 0 fallbacks OSRM. Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `duplicate_trips` (3), `stops_too_close` (5), `trip_coverage_not_active_for_next7_days` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
**Aviso:** feed **pessoal, não oficial**, construído por transcrição dos PDFs atuais
publicados em `rodalentejo.pt/XlsHtml/<Código>.pdf`. Não é produzido nem endossado
pela Rodoviária do Alentejo, CIMAC ou autoridades de transporte. Os PDFs e horários
continuam propriedade dos titulares e **não foi encontrada licença aberta
declarada**: confirme autorização antes de redistribuir/publicar.

- **Recolha/verificação:** 29–30/12/2026 (site RA indicava “Horários Actualizados em: 28/09/2026”; os 17 códigos respondiam no site em 30/12/2026)
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-29` a `2027-12-31`
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
- **Fontes e hashes:** `raw/SOURCES.md`; PDFs em `raw/pdf/`
- **Build:** `scripts/build_alentejo_central_restantes.py` (offline a partir de `raw/pdf/`, `raw/stepp_stops_rdo_ra.json` e `raw/geocode_cache.json`)

## 1. Resultado

17 linhas atuais do Alentejo Central / interior que ficaram de fora do feed
`rodoviaria-alentejo-central` (19 linhas) e dos restantes feeds já publicados
(`rodoviaria-alentejo` com 3, `rodoviaria-alentejo-restantes` com 7, `taa`,
`averomar`, `trimbal-aba`, `trevo-evora`, `smat-portalegre`):

| Linha | Percurso | PDF / em vigor | Viagens | `stop_times` |
|---|---|---|---:|---:|
| 8052 | Évora — Viana do Alentejo (por S. Manços/Monte Trigo/Portel) | E052 (18/12/2024) | 48 | 201 |
| 8102 | Évora — Reguengos de Monsaraz (por Montoito) | E102 (17/06/2024) | 14 | 94 |
| 8104 | Estremoz — Évora | E104 (01/09/2022) | 18 | 138 |
| 8136 | Évora — Torre de Coelheiros | E136 (16/11/2022) | 8 | 42 |
| 8145 | Foros da Afeiteira — Vendas Novas | E145 (10/10/2022) | 8 | 32 |
| 8164 | São Romão — Vila Viçosa | E164 (09/11/2015) | 9 | 27 |
| 8902 | Amareleja — Évora (interior; a 8902 Évora–Setúbal já está em `rodoviaria-alentejo`) | E902A (02/10/2023) | 44 | 175 |
| 8907 | Évora — Évora (circulação) | E907 (10/10/2022) | 32 | 130 |
| 8913 | Évora — Mora | E913 (17/09/2020) | 39 | 163 |
| 8916 | Évora — Montemor-o-Novo (por Santiago do Escoural) | E916 (25/03/2024) | 20 | 166 |
| 8917 | Alandroal — Évora | E917 (17/06/2024) | 13 | 139 |
| 8918 | Évora — Montes Juntos (por Reguengos de Monsaraz) | E918 (02/10/2023) | 4 | 28 |
| 8933 | Montemor-o-Novo — Viana do Alentejo | E933 (01/09/2024) | 60 | 164 |
| 8950 | Mora — Valongo | E950 (17/09/2020) | 55 | 311 |
| 8951 | Avis — Valongo (por Benavila) | E951 (25/09/2020) | 8 | 40 |
| 8958 | Aldeia de Pias — Vila Viçosa | E958 (14/09/2021) | 6 | 44 |
| 8976 | Elvas — Évora | E976 (17/10/2022) | 16 | 139 |
| **Total** | | | **402** | **2 033** |

**Contagens GTFS:** 1 agência, **99 paragens**, **17 rotas**, **402 viagens**,
**2 033 stop_times**, 28 `service_id`, 710 exceções em `calendar_dates.txt`.
`out/stats.json` (não versionado; `out/` está no `.gitignore`) e o zip `rodoviaria-alentejo-central-restantes.zip` na raiz da pasta.

### Verificações pedidas

- **Mourão:** confirmado que é servido pela linha atual **8902 Amareleja–Évora**
  (`E902A`), que para em Mourão (ida e volta); o PDF tem nota do feriado municipal
  de Mourão (2 de fevereiro) aplicada às colunas marcadas `b)`. Não existe linha
  regular com origem/destino principal em Mourão nos PDFs/concatenação RA; continua
  a faltar confirmação da RA/CIMAC sobre eventuais carreiras locais adicionais.
- **Urbanos de Vendas Novas:** o PDF de 2022 indicado na recolha anterior
  (`cm-vendasnovas.pt/wp-content/uploads/2022/10/Horarios-2.pdf`, “Linha A —
  Parque Industrial ↔ Afeiteira”) está **desatualizado** e não foi usado. A
  Câmara Municipal mantém atualmente o serviço **“Mais Perto”**, com **3 linhas
  (A Afeiteira/Parque Industrial, B Bombel/Estação Rodoviária, C Estação
  Rodoviária/Parque Industrial)** e horário oficial publicado em
  `https://www.cm-vendasnovas.pt/wp-content/uploads/2025/07/Mais-Perto-horarios-set24.pdf`
  (página municipal atualizada em 04/05/2026; tarifário novo em 01/04/2026). Não
  foi convertido neste feed por ser um serviço municipal autónomo (não uma linha
  interurbana da RA); fica como fonte identificada para eventual feed próprio
  `vendas-novas-mais-perto`.
- **Feriados municipais de Alandroal e Portel:** datas confirmadas em fontes
  públicas para 2027: **Alandroal = 5 de abril** (Segunda-feira de Pascoela /
  Nossa Senhora da Boa Nova) e **Portel = 29 de março** (Segunda-feira de Páscoa).
  A 8958 exclui o feriado de Alandroal (`ESC_ALANDROAL` no script). Na 8052 (que
  serve Portel) o PDF só indica “excepto Páscoa e Carnaval”; o feriado de Portel
  coincide com a 2.ª feira de Páscoa já excluída. As notas de Alandroal/Portel
  foram também tidas em conta na leitura dos calendários.

## 2. Calendários (conforme fonte)

- **Feriados nacionais** de Portugal continental excluídos dos serviços `UTIL`:
  1/1, 26/3, 28/3, 25/4, 1/5, 27/5, 10/6, 15/8, 5/10, 1/11, 1/12, 8/12 e
  25/12/2027.
- **Carnaval** (`2027-02-09`) e **2.ª Feira de Páscoa** (`2027-03-29`) removidos
  onde o PDF o indica (`UTIL_PC`, variantes `ESC`/`UTIL` com `C`/`P`).
- **Calendário escolar aproximado** (`ESC`): ano letivo 2026/27 oficial
  (2.º período 04/01–19/03/2027, interrupções de Carnaval 08–10/02 e Páscoa
  22/03–02/04, 3.º período 05/04–30/06/2027); set–dez/2027 aproximado a
  13/09–17/12/2027 (calendário 2027/28 ainda não publicado).
- **Serviços por dia da semana:** 8052 (2.ª/3.ª/5.ª, 4.ª, 6.ª), 8136 (4.ª),
  8164 (4.ª e 2.ª/3.ª/5.ª/6.ª), 8902 (2.ª/3.ª, 4.ª, 5.ª/6.ª), 8907 (segunda a
  sexta, com coluna extra à 4.ª), 8913 (segunda a sexta), 8916 (4.ª e
  2.ª/3.ª/5.ª/6.ª), 8933 (segunda a sexta, com feriados municipais de Montemor
  e Viana), 8950 (segunda a sexta), 8951 (4.ª/6.ª e 2.ª/3.ª/5.ª), 8958 (segunda
  a sexta) e 8976 (6.ª feira).
- **Feriados municipais aplicados:** Montemor-o-Novo 08/03/2027 (8933),
  Viana do Alentejo 13/01/2027 (8933), Évora 29/06/2027 (8136, 8907, 8916),
  Mourão 02/02/2027 (8902, colunas marcadas `b)`), Alandroal 05/04/2027 (8958),
  Vendas Novas 07/09/2027 (8145), Reguengos de Monsaraz 13/06/2027 (domingo,
  sem efeito em dias úteis).
- **Agosto:** 8104 (`UTIL_NOAUG_PC` excepto agosto + serviço próprio de agosto),
  8136 (`UTIL_NOAUG_PC_EVORA` + serviço de agosto), 8916 (`UTIL_NOAUG_PS` +
  agosto), 8917 (colunas `a)` não em agosto, `b)` só em agosto, restantes todo o
  ano).
- **Datas de exceção em falta:** as viagens sem horário publicado em algumas
  paragens são omitidas nessa viagem (sem inventar horas). Exemplos: 8902 tem
  viagens parciais que começam/terminam em Granja/Mourão/Reguengos; 8933 tem
  viagens parciais (Alcaçovas/Escoural/Casa Branca); 8950 tem viagens parciais
  entre Avis/Cabeção/Pavia e Mora; 8958 tem viagens parciais Orvalhos/Alandroal/
  Terena; 8052 tem viagens parciais Portel/Oriola/Viana.

## 3. Limitações e ambiguidades (sem inventar horários)

- **Coordenadas:** obtidas de STePP 2024 (serviço 112, Rodoviária do Alentejo) por
  correspondência de nome/serviço; paragens sem correspondência exata usam
  coordenadas STePP da mesma linha ou, quando não existem, aproximações marcadas
  em `stop_desc` (`Bairro Casinha` em Évora; não houve geocodificação Nominatim
  final porque o serviço público estava limitado em 30/12/2026).
- **8164 (2015), 8145/8913/8950/8951/8907 (2020/2022):** PDFs antigos mas ainda
  publicados pelo site RA em 30/12/2026; podem ter sofrido alterações não
  refletidas no PDF. Confirmar com a RA antes de uso intensivo.
- **8976:** a coluna da manhã (Redondo 07:50) tem na fonte duas células
  contraditórias para Vila Viçosa (`P 08:19` e `C 09:00`); foi modelada a
  sequência coerente Redondo 07:50 → Alto Cabeças 08:04 → Bencatel 08:12 →
  Vila Viçosa 08:19 → Borba 09:08 → … → Elvas 09:49, omitindo a célula
  contraditória (documentado aqui).
- **8052:** as colunas de dia da semana têm viagens parciais e algumas colunas
  repetem o mesmo percurso em dias diferentes; isso gera 1 aviso
  `duplicate_trips` (não é erro). **8933** tem 2 pares de colunas com horários
  idênticos em dias diferentes, também sinalizados como `duplicate_trips`.
- **Shapes OSRM aproximados** e sem preços.

## 4. Validação

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i rodoviaria-alentejo-central-restantes.zip \
  -o validation/rodoviaria-alentejo-central-restantes -c PT
```

- **0 erros**. Avisos: `missing_recommended_file` (`shapes.txt`),
  `duplicate_trips` (3 pares: 8052 e 8933, colunas/dias com horários iguais),
  `stops_too_close` (5 pares de paragens com o mesmo local e nomes diferentes,
  ex.: `Nª. Senhora Guadalupe`/`Nª. Sra. Guadalupe`,
  `S. José`/`S. José Peramanca`, `Valongo (Cruztª)`/`Valongo (Cruztº.)`),
  `big_gap_in_service` (pausas letivas de verão/Páscoa) e
  `trip_coverage_not_active_for_next7_days` (serviços escolares só recomeçam a
  04/01/2027). Relatório em `validation/rodoviaria-alentejo-central-restantes/`.

## 5. Ficheiros

| Caminho | Conteúdo |
|---|---|
| `rodoviaria-alentejo-central-restantes.zip` | GTFS pessoal (17 rotas, 99 paragens, 402 viagens, 2 033 stop_times) |
| `out/stats.json` | contagens e notas do build |
| `scripts/build_alentejo_central_restantes.py`, `scripts/gtfs_common.py` | construção reproduzível |
| `raw/pdf/` | 17 PDFs oficiais usados |
| `raw/SOURCES.md` | origem, data e SHA-256 dos PDFs |
| `raw/stepp_stops_rdo_ra.json`, `raw/geocode_cache.json` | paragens STePP e cache de coordenadas |
| `validation/rodoviaria-alentejo-central-restantes/` | relatório MobilityData (`report.json`, `report.html`) |
