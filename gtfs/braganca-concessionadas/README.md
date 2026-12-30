# Bragança — linhas concessionadas Rodonorte (recolha pessoal não oficial, 30/12/2026)

**Aviso:** feed **pessoal e não oficial**, construído a partir das páginas públicas
de horários do myinfo/Rodonorte (`myinfo.4cloud.pt/IP/MotorBusca/rodonorte/`,
páginas `Horario.aspx` das linhas C_3003–C_3030), obtidas em 30/12/2026 (Wayback
Save Page Now; fallback arquivo.pt de 16/12/2025 nas páginas não capturadas). Não
é produzido, validado nem endossado pela Câmara Municipal de Bragança, STUB,
Rodonorte, Inter 2000 ou autoridades de transporte. **Nenhuma fonte declara
licença aberta**: uso pessoal apenas; confirme autorização antes de redistribuir.

- **Recolha/verificação:** 30/12/2026
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (fim de modelação)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
- **Build:** `scripts/myinfo.py` + `scripts/build_rodonorte.py` +
  `scripts/gtfs_common.py`
- **Coordenadas:** OSM/GTFS existentes + Nominatim com contexto de rota
  (`raw/geocode_cache_v2.json`)

## 1. Resultado

- **7 rotas** (Rodonorte): **C_3003** Bragança–Zoio (6 viagens), **C_3004**
  Bragança–Quintanilha (4), **C_3005** Bragança–Guadramil (7), **C_3007**
  Bragança–Calvelhe (10), **C_3008** Bragança–Izeda (9), **C_3010**
  Bragança–Veigas (8), **C_3030** Bragança–Freixedelo (2).
- **46 viagens**, **53 paragens**, **669 `stop_times`**, **1 agência** (Rodonorte),
  **2 serviços** (período escolar/não escolar, 258 exceções em `calendar_dates.txt`).
- O feed complementa `../braganca-rural/` (STUB rural R1–R7, R9–R14, LI),
  `../braganca/` (STUB urbano U1–U3) e `../cim-terras-tras-os-montes/` (rede
  interurbana CIM TTM); não duplica essas redes.
- **Inter 2000 — 4 linhas ainda em falta:** Pinela–Izeda (alv. 7277),
  Freixedelo–Izeda (alv. 7805), Lanção–Sortes (alv. 6750) e Pereiros–Rossas
  (alv. 6752). A CM Bragança (atas de 23/01/2026 e 13/11/2026) e o STePP
  público confirmam as 4 carreiras, mas **não há horário atual (2026/2027)
  público**: a camada pública do STePP só tem `route_schedule` de **2015**
  (24 registos, `anofrequencia=2015`) e a ficha NAP ID 69 é um snapshot de
  2023; o modelo atual (atas de 2026) só prevê serviço em dias escolares, com
  as férias escolares asseguradas por carreiras intermunicipais CIM TTM. O
  site `inter2000.pt` está em construção e o site francês só publica a linha
  internacional Paris–Portugal. **Os horários de 2015 não foram convertidos
  nem usados como atuais.** A notícia da CM Bragança de 13/11/2026 confirma as
  12 linhas concessionadas (Rodonorte + Inter 2000), mas só designa 9; as 3
  restantes (eventuais C_3006 Dine, C_3009 Miranda do Douro, C_3013 Vinhais/Penso
  do lote de 2020) não constam da lista myinfo de dez/2026 e não foram incluídas.
  Detalhe, fontes, contactos e pedido em
  `../braganca-rural/PEDIDO-CONCESSIONADAS.md`. A STePP/NAP pública tem as
  paragens, coordenadas e geometria oficiais das 4 rotas (operador STePP 123;
  rotas 23845 Pereiros–Rossas, 23843 Pinela–Izeda, 23844 Lanção–Sortes,
  23842 Freixedelo–Izeda), que poderão ser reutilizadas quando chegarem os
  horários atuais.

## 2. Método e calendários

- Mesmo parser/build do feed irmão `../cim-douro-rodonorte/` (`scripts/myinfo.py`,
  `scripts/build_rodonorte.py`): direções IDA/VOLTA (`direction_id` 0/1), tabelas
  `tableWeekDays`/`tableWeekendAndHolidays`, linhas ocultas ignoradas,
  deduplicação de viagens.
- **Códigos:** `PE_C` = período escolar, `FPE_C` = fora do período escolar, `A` =
  anual, `D` = segunda–sexta exceto feriados, dígitos `2–6` = 2.ª–6.ª; feriados
  nacionais excluídos. Calendário escolar aproximado (2026/27 oficial
  04/01–19/03 e 05/04–30/06/2027, Carnaval 08–10/02; 2027/28 aproximado
  13/09–17/12/2027). Feriados municipais de Bragança e horários especiais de
  Natal/Ano Novo não são modelados.
- **Paragens/coordenadas:** 53 paragens únicas; resolução com contexto de rota
  (OSM/GTFS existentes/Nominatim). **5 paragens aproximadas** em `stop_desc`:
  ALTO SAMIL, CALEIRA X, CRUZES (BR), QUINTA DA GAITEIRA e PORTELA (MARTIM);
  PENACAL usa a Ponte Velha do Penacal como aproximação OSM.
- Sem `shapes.txt`, tarifas ou geometria inventada.

## 3. Validação

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i braganca-concessionadas.zip \
  -o validation -c PT
```

- **0 erros**. Avisos: `missing_recommended_file` (`shapes.txt`),
  `mixed_case_recommended_field` (nomes em maiúsculas), `stops_too_close`
  (paragens `(ESCOLAS)`/variantes na mesma localidade) e
  `trip_coverage_not_active_for_next7_days`; info `big_gap_in_service`.
  Relatório em `validation/report.json`/`report.html`.

## 4. Limitações e pedido de dados

- **Sem licença aberta declarada**; uso pessoal apenas. Se a Câmara/Rodonorte
  pedir, retirar o feed.
- Todas as 14 páginas (base/volta) são capturas atuais de 30/12/2026 (sem
  fallback de arquivo). A Inter 2000 continua sem fonte atual: STePP público
  apenas com horários de 2015 e NAP apenas com snapshot de 2023 (ver
  `../braganca-rural/PEDIDO-CONCESSIONADAS.md`, com fontes, contactos e pedido
  à CM Bragança / Inter 2000 / IMT-STePP). Contactos atuais: Inter 2000 —
  `inter2000@sapo.pt`, 273 323 741 / 273 333 702 (Av. João da Cruz 158, Loja 3,
  5300-178 Bragança); CM Bragança — 273 304 200 / `cmb@cm-braganca.pt`.
- Calendário escolar aproximado; `FC`/feiras e serviços especiais de Bragança não
  modelados; horários locais/municipais fora do myinfo podem existir.

## 5. Ficheiros

| Caminho | Conteúdo |
|---|---|
| `braganca-concessionadas.zip` | GTFS pessoal (7 rotas, 53 paragens, 46 viagens, 669 stop_times) |
| `scripts/myinfo.py`, `scripts/build_rodonorte.py`, `scripts/gtfs_common.py` | parser e build reproduzível |
| `raw/pages_manifest.json` | origem de cada página (live 30/12/2026 ou arquivo.pt 16/12/2025) |
| `raw/geocode_cache_v2.json` | coordenadas e fonte por paragem |
| `raw/build_stats.json` | contagens do build |
| `validation/` | relatório MobilityData (`report.json`, `report.html`) |
