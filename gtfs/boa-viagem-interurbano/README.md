# Boa Viagem — carreiras interurbanas (recolha pessoal não oficial, 30/12/2026)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 202 sequências únicas de paragens e atribuído em `trips.txt`: 202 shapes, 47172 pontos, 746 viagens; Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `stops_too_close` (5)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
**Aviso:** feed **pessoal e não oficial**, construído por transcrição dos PDFs atuais
publicados pela Boa Viagem, Lda. em `https://boa-viagem.pt/horarios-em-pdf/` (consulta e
recolha em 30/12/2026). Não é produzido, validado nem endossado pela Boa Viagem, pela
OesteCIM ou pelas autoridades de transporte. **Nenhuma fonte declara licença aberta**: os
dados e PDFs são propriedade dos respetivos titulares. Use apenas em contexto pessoal;
**confirme autorização antes de redistribuir/publicar** (app, site, API ou dados abertos).

- **Recolha/verificação:** 30/12/2026
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (fim de modelação; os PDFs não indicam fim de vigência)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
- **Fontes e hashes:** `raw/SOURCES.md`; PDFs em `raw/pdf/`, OCR em `raw/ocr/`
- **Build:** `scripts/boa_viagem_pdf.py` + `scripts/build_boa_viagem.py` + `scripts/gtfs_common.py`
- **Coordenadas:** `raw/geocode_cache.json` (STePP 2024 op. 113 + OSM/Nominatim + curadoria)

## 1. Resultado

- **33 carreiras** (inclui as duas raster 8 e 87), **746 viagens**, **166 paragens**,
  **4 032 `stop_times`**, **10 serviços** calendarizados (735 exceções em `calendar_dates.txt`).
- Sem `shapes.txt`, sem tarifários; `route_short_name` = número da linha;
  `route_long_name` = título do PDF; `trip_headsign` = último destino servido.

| Linhas (PDFs usados) | Viagens |
|---|---:|
| 1 Alenquer–Vila Franca de Xira, 2 Alenquer–Lisboa (Campo Grande) via AE Povos, 21 Alenquer–Lisboa via AE Carregado | 209 + 78 + 12 |
| 5 Alenquer–V. F. Xira via ZI Carregado, 6 Paredes–Carregado, 7 Alenquer–Carregado (Estação) | 6 + 1 + 1 |
| 8 Alenquer–Paredes (Escolas) via Albarróis (**raster**) | 5 |
| 10 Alenquer (Qta. Barnabé)–Pacheca | 17 |
| 13 Arruda–Carregado (CE) via Casais da Marmeleira | 2 |
| 15 Alenquer–Santana da Carnota | 9 |
| 17 Carregado (Estação)–Sobral de Monte Agraço | 13 |
| 22 Alenquer–Arruda (Escola Eiffel) | 2 |
| 24 Paredes (Escolas)–Carregado (Escolas) via Campera | 12 |
| 25 Alenquer–Abrigada via Bairro, 26 Alenquer–Labrugeira via Ota, 28 Alenquer–Merceana via Olhalvo, 30 Alenquer–Lapaduços via Aldeia Gavinha | 22 + 30 + 28 + 22 |
| 33 Alenquer–Torres Vedras via Ribafria, 34 Alenquer–Casais Brancos | 5 + 4 |
| 50 Torres Vedras–Vila Franca de Xira via Cotovios | 107 |
| 55 Arruda–Tesoureira, 56 Arruda–Carregado via Antas/Qta. da Serra, 57 Alverca–Arruda | 4 + 4 + 16 |
| 60 Arruda–Bucelas via Santiago/Arranhó, 61 Arruda–Bucelas via Louriceira/Arranhó | 13 + 5 |
| 62 A do Mourão–Arruda via Adoseiros/Mata, 64 Tesoureira–Arranhó (Centro Escolar) | 3 + 5 |
| 67 Arruda–Sobral via Camondes/CS Quintino, 68 Serreira–Sobral via Feliteira, 69 Patameira–Sobral | 5 + 13 + 6 |
| 87 Sobral–Lisboa (Campo Grande) via A8 (**raster**) | 12 |
| 88 Sobral–Lisboa via A10, 97 Arruda–Lisboa via Póvoa de Santa Iria | 73 + 2 |

**Excluídos / não duplicados:**
- **9 — TUC (Carregado)** e **65 — Sobral de Monte Agraço**: já convertidos em
  `../oeste-urbanas/` (60 viagens/456 `stop_times` e 9 viagens/157 `stop_times`). PDFs
  arquivados em `raw/pdf/` mas fora do zip.
- **RDO/RodoLezíria** (`../rdo-oeste/`, `../rodoleziria/`) e **Barraqueiro Oeste**
  (`../barraqueiro-oeste-interurbano/`): operadores distintos, sem duplicação.
- **Linha 34, coluna E-4 (quartas)**: o PDF só publica uma hora fixa (`Merceana 14:30`) e
  depois apenas `*` (paragens a pedido, sem hora); a viagem não tem 2 paragens com hora e
  foi omitida (documentado; nenhuma hora inventada).

## 2. Método, OCR raster e calendários

- PDFs de texto extraídos com `pdftotext -bbox`: tabelas `route_schedules` com códigos de
  serviço por coluna; linhas de legenda filtradas; células `-`/`*` (paragens a pedido) não
  contam como hora publicada; horas depois da meia-noite convertidas para `>24:00`.
- **Raster 8 e 87**: renderizados a 300 dpi (`pdftoppm`) e lidos com Tesseract
  (`-l afr --psm 4/6`, único modelo latino instalado; sem `por`) e **verificados
  visualmente** nas imagens; transcrição final em `raw/ocr/bv_8.json` e
  `raw/ocr/bv_87.json`. Na 87, `Hospital Beatriz Ângelo` tem apenas `#` (marcação telefónica
  prévia) ou `*`/`^` (só desembarque) sem hora fixa: omitido das viagens (documentado).
- Códigos: `A-U` = anual dias úteis (Mon–Fri, exclui feriados nacionais); `E-U` = escolar
  dias úteis; `FE-U` = férias escolares dias úteis; `A-S` = sábados (exclui feriados);
  `A-DF` = domingos + feriados nacionais; `E-4`/`E-6`/`E-2345`/`E-2356`/`E-46` = escolar com
  máscara de dias (4.ª; 6.ª; 2.ª–5.ª; 2.ª,3.ª,5.ª,6.ª; 4.ª e 6.ª).
- Calendário escolar aproximado: 2026/27 oficial 04/01–19/03 e 05/04–30/06/2027
  (Carnaval 08–10/02/2027); 2027/28 aproximado 13/09–17/12/2027. Feriados municipais,
  greves e avisos à parte não modelados.

## 3. Paragens e coordenadas

- Coordenadas obtidas por alinhamento das sequências do PDF com as sequências da **STePP
  2024 (operador 113)**, com fallback OSM/Nominatim e curadoria manual. **74 de 166
  paragens** estão marcadas `APROXIMADA` em `stop_desc` (nome do PDF diferente do nome STePP,
  fallback de outro serviço do mesmo corredor, localidade aproximada ou interpolação).
- Correções manuais notáveis (fontes em `raw/geocode_cache.json`): `Arruda (Terminal)`,
  `Carregado (Pr. Manuel M. Abreu)`, `Carregado (EB23)`, `Paredes (Escolas)`,
  `Abrigada (Escolas)`, `Lisboa (Campo Grande) P26/P28`, `Sobral (Terminal/Secundária)`,
  `Val de Vez` (Valdevez), `Quinta do Paço`, `Casal das Figueiras`,
  `Sapataria (R. da Escola Primária)`, `Sapataria (X Sizandros)` (aproximada),
  `R. Pe. José Martins (Bombeiros)` (aprox.), `Torre (Balneários)`,
  `Arranhó (Centro Escolar / Lg. Irene Lisboa)`, `Catém` (interpolada entre Meca e Canados).
- `Rot. Encarnação` (linha 2) é a Rotunda da Encarnação, Olivais (Lisboa), no prolongamento
  especial de uma viagem até ao Aeroporto/Campo Grande; não confundir com Encarnação (Mafra).

## 4. Validação

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i boa-viagem-interurbano.zip -o validation -c PT
```

- **0 erros**. Avisos: `missing_recommended_file` (`shapes.txt`), `stops_too_close` (5
  pares). Infos: `big_gap_in_service` (17 — pausas escolares/verão) e
  `trip_headsign_matches_intermediate_stop` (1 — destino final também paragem intermédia num padrão circular).
  Relatório completo em `validation/report.json` / `validation/report.html`.

## 5. Limitações e pedido de licença

- **Sem licença aberta declarada** em `boa-viagem.pt`; uso pessoal apenas. Se a Boa Viagem/
  OesteCIM pedir, retirar o feed.
- Horários escolares/férias aproximados; códigos de serviço copiados das legendas; feriados
  municipais não modelados; validade dos PDFs (alguns de 2024–2025) assumida como atual em
  30/12/2026.
- **Pedido preparado (OesteCIM / Boa Viagem):** pedir o GTFS estático oficial (ou os
  ficheiros-fonte: linhas, paragens com coordenadas, horários, calendários/validades) da
  rede urbana, interurbana e escolar; confirmação da licença de reutilização (idealmente
  CC BY 4.0 ou ODbL) ou autorização escrita para publicar um GTFS pessoal não oficial
  derivado dos PDFs, com atribuição à Boa Viagem/OesteCIM; e a indicação da entidade
  responsável pela atualização. Contactos: Boa Viagem — `boa.viagem@rodest.pt` (263 730 500);
  OesteCIM — Autoridade de Transportes.

## 6. Ficheiros

| Caminho | Conteúdo |
|---|---|
| `boa-viagem-interurbano.zip` | GTFS pessoal (33 rotas, 166 paragens, 746 viagens, 4 032 stop_times) |
| `scripts/boa_viagem_pdf.py`, `scripts/build_boa_viagem.py`, `scripts/gtfs_common.py` | extração dos PDFs/OCR e build reproduzível |
| `raw/pdf/` | 35 PDFs originais (33 usados, inclui raster 8 e 87; 9 e 65 excluídos por já estarem em `../oeste-urbanas/`) |
| `raw/ocr/` | transcrição verificada dos PDFs raster 8 e 87 |
| `raw/SOURCES.md` | origem, “em vigor” e SHA-256 de cada PDF |
| `raw/geocode_cache.json` | coordenadas por `linha|paragem` (STePP/OSM/curadoria) |
| `raw/build_stats.json` | contagens do build |
| `validation/` | relatório MobilityData (`report.json`, `report.html`) |
