# AveiroBus — GTFS pessoal **não oficial** (recolha de 29/12/2026)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 49 sequências únicas de paragens e atribuído em `trips.txt`: 49 shapes, 8237 pontos, 507 viagens; 0 fallbacks OSRM. A Linha 13 fluvial (route_type=4) usa linha recta entre paragens. Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `missing_bike_allowance` (52), `stops_too_close` (59)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.

**Aviso importante:** este feed é uma **recolha pessoal, não oficial e não afiliada** da
informação pública ao passageiro publicada em [aveirobus.pt](https://aveirobus.pt). Não é
produzido, validado nem endossado pela AveiroBus, Transdev ou Câmara Municipal de Aveiro.
A informação horária pertence aos seus autores; trata-se de informação pública ao passageiro
recolhida para uso pessoal. **Confirme a autorização aplicável antes de redistribuir
oficialmente** (site, app, API ou dados abertos). Os PDFs originais estão em `pdf/` e os seus
direitos continuam dos respetivos titulares.

- **Data da recolha:** 29/12/2026
- **Fonte principal:** <https://aveirobus.pt/circuito-urbano> (e <https://aveirobus.pt/transporte-fluvial>)
- **Validade modelada no feed:** `2026-12-29` a `2027-12-31` (os PDFs não publicam data de fim;
  esta janela é uma decisão de modelação, não uma validade oficial)
- **Fuso:** `Europe/Lisbon`
- **Zip pronto a publicar (ficheiro local):** `out/aveirobus-gtfs-2026-12-29.zip`

## Resultado

- **14 rotas / 14 PDFs de horário:** 13 linhas de autocarro (1–8, 10–12, Azul, Verde) +
  Linha 13 (transporte fluvial). O site apresenta 13 linhas em autocarro e a linha 13 fluvial;
  todos os 14 PDFs de horário do site foram extraídos.
- **507 viagens**, **170 paragens únicas** (paragens com horário publicado nas tabelas/PDFs),
  **6 821 stop_times**.
- Validação MobilityData 9.0.1 (`-c PT`): **0 erros**, 3 tipos de aviso + 1 informação
  (ver secção Validação).

| Rota | Nome | Viagens | Paragens | Serviços |
|---|---|---:|---:|---|
| 1 | Cacia (EB23 Rio Novo Príncipe) \| Sarrazola \| Aveiro | 36 | 26 | util, fim_semana, util_escolar |
| 2 | Monte Cacia (por JF Cacia) \| Aveiro \| Aradas | 41 | 28 | util, fim_semana |
| 3 | Cacia - EB23 Rio Novo do Príncipe \| Taboeira \| Aveiro | 33 | 29 | util, fim_semana, util_escolar |
| 4 | Carregal \| Eixo \| Aveiro | 53 | 32 | util, fim_semana, util_escolar |
| 5 | Colégio D. José I \| Aveiro (via Solposto) | 32 | 23 | util, fim_semana, util_escolar |
| 6 | Escolas Velhas Oliveirinha \| Aveiro | 28 | 24 | util, fim_semana |
| 7 | Colégio D. José I \| Aveiro (via Quinta do Torto) | 25 | 28 | util, fim_semana |
| 8 | São Bento \| Mamodeiro \| Aveiro | 45 | 30 | util, fim_semana, util_escolar |
| 10 | Verba \| Nariz \| Aveiro | 41 | 26 | util, fim_semana, util_escolar |
| 11 | Terminal Rodoviário \| Universidade Crasto | 48 | 10 | util_excepto_agosto, domingo_feriado_escolar |
| 12 | Verba \| Nariz \| EB23 Castro Matoso | 5 | 11 | util_escolar, util_escolar_4_6, util_escolar_2_3_5 |
| AZ | Linha Centro Azul | 34 | 21 | util, fim_semana |
| VD | Linha Centro Verde | 34 | 23 | util, fim_semana |
| 13 | Aveiro \| Forte da Barra (Ferry) \| São Jacinto (route_type=4, ferry) | 52 | 2 | util, fim_semana |

Notas de contagem: a Linha 13 tem 13 travessias por sentido em dias úteis e 13 por sentido
aos sábados/domingos/feriados. As linhas Azul/Verde são circuitos de um só sentido cada
(Azul via Esgueira; Verde via Santiago). A Linha 12 tem 1 viagem de ida (escolar, todos os
dias letivos) e 4 de volta com dias letivos específicos.

## Fontes descarregadas (originais em `pdf/`)

Página: <https://aveirobus.pt/circuito-urbano> (consultada em 29/12/2026). Mapa de rede:
<https://aveirobus.pt/media/21/download> → `pdf/mapa_rede.pdf`.

| Ficheiro | Linha | URL |
|---|---|---|
| `pdf/media_6.pdf` | 1 | <https://aveirobus.pt/media/6/download> |
| `pdf/media_7.pdf` | 2 | <https://aveirobus.pt/media/7/download> |
| `pdf/media_8.pdf` | 3 | <https://aveirobus.pt/media/8/download> |
| `pdf/media_9.pdf` | 4 | <https://aveirobus.pt/media/9/download> |
| `pdf/media_10.pdf` | 5 | <https://aveirobus.pt/media/10/download> |
| `pdf/media_11.pdf` | 6 | <https://aveirobus.pt/media/11/download> |
| `pdf/media_12.pdf` | 7 | <https://aveirobus.pt/media/12/download> |
| `pdf/media_13.pdf` | 8 | <https://aveirobus.pt/media/13/download> |
| `pdf/media_14.pdf` | 10 | <https://aveirobus.pt/media/14/download> |
| `pdf/media_15.pdf` | 11 | <https://aveirobus.pt/media/15/download> |
| `pdf/media_16.pdf` | 12 | <https://aveirobus.pt/media/16/download> |
| `pdf/media_17.pdf` | Azul | <https://aveirobus.pt/media/17/download> |
| `pdf/media_18.pdf` | Verde | <https://aveirobus.pt/media/18/download> |
| `pdf/media_19.pdf` | 13 (fluvial) | <https://aveirobus.pt/media/19/download> |

Edições legíveis nos rodapés: Linha 11 — 2.ª edição de setembro de 2026, em vigor desde
13/09/2026; Azul e Verde — 1.ª edição de outubro de 2026, em vigor desde 01/10/2026;
Linha 13 — 1.ª edição de março de 2025, em vigor desde 01/05/2024 (texto do PDF); linhas
2, 6 e 8 — 1.ª edição de fevereiro de 2026, em vigor desde 01/06/2025. Os restantes
PDFs são imagens de 300–430 ppi com metadados 2025/2026; foram usados como publicados à
data de recolha.

## Extração e rigor

- **PDFs vetoriais** (linhas 11, Azul, Verde, 13): texto extraído com `pdftotext -layout`.
- **PDFs raster** (linhas 1–8, 10, 12): renderizados a 300 dpi e OCR com Tesseract (`-l por --psm 6`,
  TSV com coordenadas). As grades foram reconstruídas por coordenadas X/Y (cabeçalhos coloridos
  detetados na imagem para separar dias úteis / fim de semana e feriados).
- **Verificação de células:** todas as células de horário foram verificadas contra a imagem
  (pixels escuros vs. traço/`-`); células suspeitas (baixa confiança, em falta, horas inválidas,
  durações anómalas) foram recortadas e re-OCRizadas individualmente e as 45 ambíguas foram
  revistas visualmente em `out/review/`. Correções manuais verificadas aplicadas por
  `scripts/apply_cell_corrections.py` (22 células; ver `out/raster_fixed.json`).
- **Linha 12:** tabela pequena em raster com fundos coloridos que confundiram o OCR de página
  inteira; foi transcrita manualmente da imagem de 300 dpi (`out/manual_l12.json`) e as cores
  das colunas foram amostradas nos pixéis para mapear os dias letivos (ver abaixo).
- **Diagramas de paragens:** OCR dos rótulos verticais rodados 90° guardado em `out/diagram/`
  e consolidado em `out/diagram_stops_ocr.txt`. Os diagramas incluem paragens intermédias
  **sem horário publicado** nas tabelas; essas não foram incluídas no `stop_times` para não
  inventar horários (ver Limitações).

## Calendário e pressupostos

Serviços em `calendar.txt` + `calendar_dates.txt`:

- `util` — segunda a sexta; feriados removidos (passam a `fim_semana`).
- `fim_semana` — sábados e domingos + feriados nacionais e municipal de Aveiro (12 de maio).
  Feriados considerados em 2027: 01/01, 26/03 (Sexta-feira Santa), 25/04, 01/05, 12/05
  (feriado municipal de Aveiro), 27/05 (Corpo de Deus), 10/06, 15/08, 05/10, 01/11, 01/12,
  08/12, 25/12. (A Páscoa 28/03 é domingo.)
- `util_escolar` — dias úteis em período escolar aproximado: 29/12/2026–30/06/2027 e
  01/09/2027–31/12/2027, excluindo feriados. Usado para as colunas assinaladas a laranja
  ("Escolar — período coincidente com o calendário escolar em vigor") e roxo ("Realiza-se
  apenas do início da época escolar até 30 de junho") nas linhas 1, 3, 4, 5, 8, 10 e para a
  viagem escolar da linha 12. **O calendário escolar oficial não é publicado nos PDFs**; as
  datas de início de setembro e fim a 30 de junho são uma aproximação documentada.
- `util_escolar_4_6` — 4.ª e 6.ª feira (quarta e sexta) em período escolar (Linha 12, coluna
  ocre/oliva: "Escolar 4.ª e 6.ª feira").
- `util_escolar_2_3_5` — 2.ª, 3.ª e 5.ª feira (segunda, terça e quinta) em período escolar
  (Linha 12, coluna azul-clara: "Escolar 2.ª, 3.ª e 5.ª feira").
- `util_excepto_agosto` — Linha 11, dias úteis exceto agosto e feriados.
- `domingo_feriado_escolar` — Linha 11, "Domingos ou 2.ª feira se feriado*", com a nota
  "*Realiza-se no período entre o 2.º domingo de setembro e até 30 de junho". Modelado como
  domingos nesse período (2.º domingo de setembro = 12/09/2027) e segundas-feiras que sejam
  feriado dentro do período escolar. É uma interpretação literal da nota oficial.

Horários depois da meia-noite (ex.: Linha 4 e 10) foram convertidos para `24:xx`/`25:xx`
no `stop_times.txt`, conforme GTFS.

## Paragens e geocodificação

- 170 nomes canónicos; nomes A/B mantidos como nos PDFs; nomes iguais entre linhas partilham
  o mesmo `stop_id` (`S_...`).
- Coordenadas: 940 nós `highway=bus_stop` OSM na região de Aveiro (873 com nome) obtidos uma
  vez via Overpass (cache em `cache/osm_bus_stops.json`) + Nominatim com cache e User-Agent
  (`cache/nominatim.json`, 1 pedido/s). Fontes por paragem em `out/stop_coords.json`:
  62 alias OSM, 18 correspondências exatas OSM, 18 exatas sem sufixo A/B, 37 fuzzy OSM,
  17 Nominatim, 18 coordenadas manuais/Nominatim aproximadas (as mesmas em
  `scripts/geocode_stops.py`, `MANUAL_COORDS`). Total 170/170 geocodificadas.
- **Paragens aproximadas / sem nó OSM exato** (documentadas): `R. Direita do Carregal A/B`
  (via, Carregal), `Mamodeiro Centro` (localidade), `Sra. das Febres A/B` (Largo N. Sra. das
  Febres), `São Bento - Póvoa do Valado A/B` (localidade Póvoa do Valado), `EB1 de Eixo`
  (Escola Básica de Eixo), `Igreja Póvoa do Valado` (Rua da Igreja), `Parque da Cidade A/B`
  (Parque/Buga), `Centro de Saúde A/B` (Centro de Saúde de Aveiro), `Escola nº1 - A/B`
  (EB1 da Glória, aproximação), `Forca - Hospital A/B` (Forca), `São Jacinto` (centro da
  localidade; cais não devolvido pelo Nominatim).
- Pares A/B sem nó OSM distinto partilham coordenadas (origem dos 59 avisos
  `stops_too_close`).

## Validação

Comando executado:

```bash
java -jar /tmp/opencode/gtfs-validator.jar \
  -i out/aveirobus-gtfs-2026-12-29.zip -o /tmp/val_aveirobus -c PT
```

Resultado (relatório em `out/validation_report.json` / `.html`): **0 erros**.

- `stops_too_close` (aviso, 59): paragens A/B ou repetidas partilham o mesmo nó OSM/coordenadas.
- `missing_bike_allowance` (aviso, 52): viagens da Linha 13 (ferry) sem `bikes_allowed` porque o
  PDF não indica a regra de bicicletas; não foi inventado.
- `missing_recommended_file` (aviso, 1): `shapes.txt` não incluído (shapes opcional; não foi
  gerado via OSRM para não introduzir geometria não verificada).
- `big_gap_in_service` (informação, 5): interrupção letiva de verão (julho/agosto) nos serviços
  escolares; esperado.

## Limitações

1. **Só paragens com horário publicado** (linhas das tabelas/PDFs) entram em `stop_times.txt`.
   Os diagramas de rede têm paragens intermédias adicionais sem horário; o OCR desses rótulos
   está em `out/diagram_stops_ocr.txt`/`out/diagram/`, mas não foi usado para inventar
   horários nem coordenadas. Assim, o número de paragens do feed (170) é menor que o número
   total de paragens físicas dos diagramas.
2. **Shapes OSRM aproximados** (opcional).
3. **Calendário escolar aproximado** (ver acima); feriados municipais além de Aveiro (12/05) podem
   variar, nomeadamente Ílhavo/Forte da Barra na Linha 13.
4. **Sem data de fim oficial** nos PDFs; a validade até 31/12/2027 é uma decisão de modelação.
5. **Coordenadas aproximadas** para as paragens listadas acima e para pares A/B sem nó OSM
   distinto; alguns intervalos horários oficiais implicam velocidades altas em paragens rurais
   (ex.: Linha 12 Verba B → Estação Quintãs em 2 min, Linha 8 São Bento/Mamodeiro) — os
   horários foram mantidos exatamente como publicados, sem correção.
6. O feed não tem dados em tempo real, tarifários ou acessibilidade (não publicados nos PDFs).
7. Linha 9 não existe na rede atual; não há PDF para ela.

## Reprodutibilidade

```bash
cd /home/bquelhas/projetos/.wt/aveirobus
# 1. descarregar PDFs para pdf/ (URLs na tabela acima)
# 2. OCR raster 300 dpi: scripts/ocr_all.sh
# 3. parse vetoriais/raster: scripts/parse_vector.py scripts/parse_raster.py
# 4. correções verificadas: scripts/apply_cell_corrections.py
# 5. coordenadas: scripts/geocode_stops.py (cache em cache/)
# 6. diagramas (informativo): scripts/ocr_diagrams.py && scripts/ocr_diagrams.sh
# 7. construir feed: scripts/build_gtfs.py
# 8. validar: java -jar /tmp/opencode/gtfs-validator.jar -i out/aveirobus-gtfs-2026-12-29.zip -o /tmp/val_aveirobus -c PT
```

Scripts/intermédios relevantes: `scripts/`, `out/ocr/`, `out/txt/`, `out/diagram/`,
`out/review/`, `out/cell_flags*.json`, `out/stop_coords.json`, `out/stats.json`,
`out/validation_report.*`.

## Licença / atribuição

- **Informação de horários e nomes de paragens:** informação pública ao passageiro publicada
  pela AveiroBus/Transdev; recolha pessoal não oficial. **Confirmar autorização antes de
  redistribuir oficialmente.**
- **Coordenadas OSM:** © contribuidores do OpenStreetMap, dados disponibilizados sob
  Open Database License (ODbL) — <https://www.openstreetmap.org/copyright>.
- Este repositório de trabalho é uma recolha independente e não representa a AveiroBus,
  Transdev ou C.M. Aveiro.
