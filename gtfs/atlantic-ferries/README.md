# Atlantic Ferries — Setúbal ↔ Tróia (Ferry e Catamarã) — recolha pessoal não oficial

**Aviso:** feed **pessoal, não oficial**, transcrito dos PDFs sazonais oficiais de 2026
em <https://www.atlanticferries.pt/horarios-e-tarifas>. Não é produzido nem endossado
pela Atlantic Ferries, não usa logótipos e não sugere parceria. **Não foi encontrada
licença aberta nem termos de reutilização declarados** no site em 30/12/2026 — confirme
autorização antes de redistribuir/publicar; se o operador pedir a remoção, o feed é
retirado.

- **Recolha/verificação:** 30/12/2026
- **Fontes oficiais (PDFs 2026):**
  - Ferries: `Ferries_EpocaBaixa_2026.pdf` (1 jan–29 mai e 14 set–31 dez),
    `Ferries_EpocaIntermedia_2026.pdf` (30 mai–18 jun) e
    `Ferries_EpocaAlta_2026.pdf` (19 jun–13 set)
  - Catamarãs: `Catamaran_EpocaBaixa_2026.pdf` (1 jan–3 jul e 7 set–31 dez) e
    `Catamaran_EpocaAlta_2026.pdf` (4 jul–6 set)
  - Todos ligados em <https://www.atlanticferries.pt/horarios-e-tarifas>; tempos médios
    oficiais indicados na mesma página: **25 min** (ferries) e **15 min** (catamarãs).
  - **Limitação de calendário:** em 30/12/2026 só estavam publicados os PDFs de 2026
    (válidos até 31 dez 2026); não há horários oficiais de 2027 no site. O feed cobre
    apenas **2026-01-01 a 2026-12-31** — não foram inventados horários para 2027.
- **Contactos oficiais:** `geral@atlanticferries.pt`, +351 265 235 101;
  <https://www.atlanticferries.pt/horarios-e-tarifas>
- **Fuso:** `Europe/Lisbon`
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
  (`validation_report.json`)
  - Avisos: `expired_calendar` 6 (serviços sazonais de 2026 já terminados — o feed
    cobre o ano completo de 2026), `feed_expiration_date7_days` 1 (termina a 31 dez
    2026), `trip_coverage_not_active_for_next7_days` 1 (idem), `missing_bike_allowance`
    398.
  - Info: `big_gap_in_service` 2.
- **Build:** `scripts/build_atlantic_ferries.py` (offline, horários dos PDFs embutidos;
  usa `scripts/gtfs_common.py`) + `add_shapes_osrm.py build` (linha reta entre cais,
  `route_type=4`)
- **Zip determinístico:** `atlantic-ferries.zip` (8 755 B, SHA-256
  `bb15da340155bff5738cd970dbee0a7b80dd3408f2629e343ed3c0470a1a4a8a`)

## Resultado

**4 rotas** (Ferry e Catamarã em cada sentido), **398 viagens GTFS** (padrões horários
de cada época/sentido; **30 894 travessias datadas** em 365 dias), **4 paragens**,
**796 `stop_times`**, 8 serviços e 176 exceções em `calendar_dates.txt`; shapes em linha
reta (4 shapes, 8 pontos). No dia 30 e 31 de dezembro de 2026 o feed tem **76
travessias/dia** (ferry 15+15, catamarã 23+23).

| Rota | Sentido | Época | Partidas |
|---|---|---|---|
| `AF_FERRY_SET_TRO` | Setúbal → Tróia | baixa / intermédia M–5.ª / intermédia 6.ª–dom., feriados / alta M–5.ª / alta 6.ª–dom., feriados | 15 / 15 / 30 / 27 / 30 |
| `AF_FERRY_TRO_SET` | Tróia → Setúbal | idem | 15 / 15 / 30 / 27 / 30 |
| `AF_CAT_SET_TRO` | Setúbal → Tróia | baixa / alta dias úteis / alta 6.ª–dom., feriados | 23 / 26 / 33 |
| `AF_CAT_TRO_SET` | Tróia → Setúbal | idem | 23 / 26 / 33 |

- **Horários:** transcritos dos PDFs (validados pela posição dos caracteres no PDF, não
  por OCR): ferries de baixa das 07:30 às 22:00 (Setúbal) e 08:00 às 22:40 (Tróia);
  catamarãs 24 h (06:20–04:00 / 06:45–04:30, com partidas de hora em hora durante a
  noite). As partidas depois da meia-noite são modeladas como `24:xx`–`28:xx` do mesmo
  dia de serviço, conforme as colunas dos PDFs.
- **Feriados:** nos períodos intermédio/alto, os feriados nacionais de Portugal
  continental de 2026 (1 jan, 3 e 5 abr, 25 abr, 1 mai, 4 e 10 jun, 15 ago, 5 out,
  1 nov, 1 e 8 dez, 25 dez) usam a coluna «6.ª feira, fins de semana e feriados».
- **Chegadas:** os PDFs só publicam partidas; a chegada é partida + tempo médio oficial
  (25 min ferry, 15 min catamarã), documentado como aproximação. Não há invenção de
  partidas.
- **Paragens (OSM, 30/12/2026):** `AF_SET_FERRY` Setúbal — Terminal Ferries (Doca do
  Comércio) 38.521419, -8.885183 (node/196097292); `AF_TRO_FERRY` Tróia — Cais Sul
  (Ferries) 38.467326, -8.863070 (node/4379292994); `AF_SET_CAT` Setúbal — Terminal
  Catamarãs (Cais 3) 38.520357, -8.889280 (node/3808916844); `AF_TRO_CAT` Tróia —
  Marina de Tróia (Catamarãs) 38.494816, -8.900965 (node/196102709). Os terminais de
  ferries e catamarãs são distintos, como indica a FAQ oficial.
- **Nota:** a Atlantic Ferries opera 365 dias/ano e os PDFs de 2026 terminam a 31 dez;
  quando o operador publicar os horários de 2027, este feed deve ser refeito.
