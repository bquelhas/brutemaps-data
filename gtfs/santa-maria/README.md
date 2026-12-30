# GTFS pessoais — outras ilhas dos Açores (não oficial)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 9 sequências únicas de paragens e atribuído em `trips.txt`: 9 shapes, 6347 pontos, 52 viagens; 0 fallbacks OSRM. 5 paragens aproximadas a mais de 300 m do traçado não foram inseridas (daí `stop_too_far_from_shape`). Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `mixed_case_recommended_field` (59), `stop_too_far_from_shape` (8), `stops_match_shape_out_of_order` (2), `stops_too_close` (140)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.

Feeds GTFS **pessoais e não oficiais** para os transportes públicos regulares das ilhas dos
Açores **excepto São Miguel** (cuja rede AzoresBus já tem feed próprio e não foi duplicada):
**Terceira, Faial, Pico, Graciosa, Flores e Santa Maria**. O **Corvo** não tem autocarro
regular e não é incluído.

Recolha/verificação das fontes: **2026-12-29**. Validade assumida dos feeds:
**2026-12-29 a 2027-12-31** (os operadores não publicam datas de validade; confirmar sempre
no site do operador antes de viajar). Nada foi publicado, enviado a catálogos nem proposto
em PR. Estes feeds não têm qualquer relação oficial com os operadores ou entidades públicas.

## Ficheiros gerados

| Ilha | ZIP | Operador / agência | Rota | Viagens | Paragens | `stop_times` | `shapes` | Erros validador |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Terceira | `out/terceira.zip` | MobiAzores (Empresa de Viação Terceirense) | 21 | 585 | 850 | 22 197 | 78 | 0 |
| Faial | `out/faial.zip` | Farias, Lda | 9 | 68 | 312 | 2 212 | 30 | 0 |
| Pico | `out/pico.zip` | UTC Pico — União de Transportes dos Carvalhos, Lda | 2 | 27 | 35 | 352 | 0 | 0 |
| Graciosa | `out/graciosa.zip` | Empresa de Transportes Colectivos da Ilha Graciosa (ECTIG) | 2 | 22 | 23 | 159 | 0 | 0 |
| Flores | `out/flores.zip` | UTC — União de Transportes dos Carvalhos, Lda | 5 | 37 | 18 | 190 | 0 | 0 |
| Santa Maria | `out/santa-maria.zip` | TSM — Transportes de Santa Maria | 6 | 52 | 115 | 2 448 | 0 | 0 |

Todos os feeds usam `agency_timezone=Atlantic/Azores`, `feed_lang=pt`, `route_type=3`
(autocarro) e `feedstart/feedend = 20261229/20271231`.

## Fontes e método por ilha

### Terceira — MobiAzores (EVT)

- Site oficial actual: <https://www.mobiazores.pt/> (a marca MobiAzores sucedeu à EVT na
  operação da rede da Terceira; o site antigo `evt.pt` já não responde).
- O site é uma SPA que consome a API estruturada oficial da Ubirider:
  `POST https://external-website-bff.api.ubirider.com/network/getInfo` com
  `operatorID=MOBIAZORES`, `agencyID=250`, usando `network/getNetwork`,
  `network/getRouteDetails` e `network/getRouteSchedules` (por rota/padrão).
- Respostas guardadas em `raw/terceira/api/` (`network.json`, `route_details.json`,
  `schedules.json`). O JavaScript do site está em `raw/terceira/app.js`.
- A API fornece **rotas, padrões, sequências de paragens, coordenadas oficiais das paragens,
  `shape` (polyline codificada), calendários e horários com segundos**. Foram incluídos os
  calendários activos que intersectam 2026-12-29..2027-12-31 (`TER_C12`, `TER_C16`,
  `TER_C17`, `TER_C18`); 338 viagens de calendários escolares/antigos já terminados antes
  de 2026-12-29 foram ignoradas.
- 21 linhas (CA1, CA2, CA3, CA5, CA6, CA7, CA8, CA9, CA11, CA141–CA148, CA151–CA153),
  585 viagens, 850 paragens usadas (1 paragem da rede não é usada pelas viagens activas),
  78 `shapes` decodificadas (40 056 pontos). Não há `calendar_dates` (a API não devolve
  excepções para a Terceira).

### Faial — Farias, Lda

- Site oficial: <https://www.farias.pt/> (rede e horários em
  <https://www.farias.pt/network-and-schedules>).
- Mesma plataforma/API oficial Ubirider (`operatorID=FARIAS`, `agencyID=252`), respostas em
  `raw/faial/api/`.
- 9 linhas: 1 (Castelo Branco circulação), 2 e 3 (Horta–Ribeira Funda Norte/Sul), 4 (Horta–
  Praia do Almoxarife), 5 (Atlânticoline, autocarro Farias), e as urbanas da Horta Azul,
  Vermelha, Amarela e Verde. 68 viagens, 312 paragens, 30 `shapes` (13 764 pontos).
- Calendários activos: `FAI_C1` (A-U seg–sex), `FAI_C2` (A-S sábado), `FAI_C4` (FE-U),
  `FAI_C5` (JA-S sábado Jul/Ago), `FAI_C7` (A-346 ter/qua/sex), `FAI_C8` (A-25 seg/qui).
  Os calendários marcados pelo operador como `isActive=false` (E-U e JA-U) foram excluídos,
  tal como o site faz.
- **Excepção de 2026-12-31**: a API indica que nesse dia só corre o serviço de sábado
  (`calendar 2`), conforme aviso do operador («nos próximos dias 24 e 31 de dezembro será
  realizado o horário de sábado»). Em `calendar_dates.txt` os serviços activos nesse dia são
  removidos e `FAI_C2` é adicionado.

### Pico — UTC Pico

- Site oficial: <https://utcpico.pt/>; index de horários em
  `https://pico.elevensystems.pt/api/cms/Schedules/Career`.
- PDFs oficiais descarregados em 2026-12-29:
  `https://downloads.utcpico.pt/schedules/Linha_1.pdf` e `Linha_2.pdf`
  (criados em **2026-09-02**, Microsoft Print to PDF; guardados em `raw/pico/pdf/`).
  Os PDFs são imagens (sem texto extraível); foram renderizados a 300 dpi e transcritos com
  Tesseract (`por+eng`) + verificação visual (`raw/pico/img/`, `raw/pico/linha*.ocr.txt`).
- 2 linhas (1 Madalena–São Roque–Piedade; 2 Madalena–Lajes–Ribeirinha), 27 viagens, 35
  paragens. Todas as paragens têm hora publicada (não foi feita interpolação de horários).
  Viagens parciais (escolares/serviços curtos) estão modeladas só com o troço publicado.
- Serviços: `MS` seg–sáb, `MF` seg–sex, `DOM` domingos+feriados nacionais 2027,
  `ESC_MF` seg–sex escolares, `ESC_2346` seg/ter/qua/sex escolares, `ESC_235` seg/ter/qui
  escolares. Os serviços escolares são removidos em Julho–Agosto de 2027 (nota dos PDFs:
  «nos meses de julho e agosto consultar horários extraordinários»).
- **Correcção documentada**: na Linha 2 (Ribeirinha→Madalena, 13:10) o PDF imprime
  `Candelária 15:50` entre Mirateca 14:50 e Monte 15:05; foi corrigido para `15:00` (erro
  tipográfico evidente) e anotado em `stop_desc`. O PDF também tem `São Mateus 14:45` e
  `Ramal das Relvas 14:45` no mesmo percurso, o que gera um aviso de velocidade aparente.
- Coordenadas: Nominatim/OSM com cache; 2 paragens (`Rossio`, `Ramal das Relvas`) não
  resolveram e usam média das vizinhas; todas as outras usam resultado Nominatim.

### Graciosa — ECTIG

- Site oficial: <https://www.etcigraciosa.com/servi%C3%A7os-services> (também acessível em
  `etcigraciosa.com`). O horário é publicado apenas como **duas imagens** (Zona 1
  `Praia - Luz - Guadalupe` e Zona 2 `Almas - Ribeirinha e Vitória`), guardadas em
  `raw/graciosa/img/zona1_big.jpg` e `zona2_big.jpg` (originais Wix; OCR em
  `raw/graciosa/ocr.txt`). Transcrição verificada visualmente.
- 2 zonas/rotas (`GRA_R1`, `GRA_R2`), 22 viagens, 23 paragens. As imagens só publicam
  **partida e chegada a Santa Cruz** (e `Praia 09:00` numa viagem de quinta-feira); os
  horários intermédios são **interpolados por distância** entre paragens, com
  `timepoint=0` — são estimativas, não horas oficiais.
- Serviços modelados: `MF` seg–sex; `THU` quintas; `MF_NOTHU` seg–sex excepto quinta;
  `MF_NS` seg–sex excepto Jul–Set (substituído pelas variantes de verão); `SUMMER_MF`
  seg–sex de 2027-07-01 a 2027-09-30 com passagem pelo Carapacho; `SAT` sábados;
  `TUE_THU_FRI` (ter/qui/sex), `MON_WED` (seg/qua), `TUE_FRI` (ter/sex) para as variantes
  «vai às Almas» / «vai à Brasileira» às 12:30.
- Ambiguidades: a nota da viagem das 15:45 «(Só às Quintas Feiras) Lagoa-Fenais» foi
  interpretada como incluindo todas as paragens listadas em todos os dias úteis (assumido);
  não há serviço publicado aos domingos. `Caldeiras` não foi localizada no OSM e usa a média
  das paragens vizinhas.

### Flores — UTC

- Página oficial: <https://utc.pt/horario-flores/> (ligada à imagem/PDF de 2021; o portal
  interactivo antigo `iputc.beware.pt` não respondeu em 2026-12-29).
- PDF oficial usado: `https://utc.pt/wp-content/uploads/2021/10/Horário-Ilha-das-Flores.pdf`
  (criado 2021-10-22; presente na biblioteca de media do site `utc.pt`; guardado em
  `raw/flores/pdf/Flores_UTC_oficial.pdf`). O site e fontes secundárias (byacores,
  verificado em 2026-12-25/29) indicam que este horário de Nov/2021 continua a ser o
  publicado. Também foram guardados como referência o PDF de turismo de 2023
  (`Flores_Turismo.pdf`) e o espelho `horarios.visitazores.de/Flores.pdf` (útil para
  comparação; não usado como fonte principal).
- 5 linhas, 37 viagens, 18 paragens: 1 Santa Cruz–Ponta Delgada, 2 Santa Cruz–Lajes,
  3 Lajes–Fajã Grande, 4 Fajã Grande–Santa Cruz (via Mato, período escolar), 5 Santa Cruz–
  Fajã Grande (Julho/Agosto). Só dias úteis; sem sábados/domingos.
- Serviços: `A` todo o ano seg–sex; `B` seg/qua/sex; `C` ter/qui; `E` período escolar
  seg–sex (assumido seg–sex excluindo Julho–Agosto); `A1` férias escolares Julho–Agosto;
  `V` Julho–Agosto (linha 5). Feriados nacionais de 2027 removidos (o PDF diz «só existem
  carreiras em dias úteis»).
- **Correcções/ambiguidades documentadas**: (a) Linha 2 volta, `Lomba 18:16` impresso na
  coluna das 08:00 → corrigido para `08:16`; (b) Linha 3 volta, `Fajãzinha 18:08` →
  corrigido para `15:08`; (c) Linha 4 (tarde) imprime `Fajãzinha 17:55` e `Fajã Grande
  17:45` (ordem impossível) → modelado como `Fajãzinha 17:45` e `Fajã Grande 17:55`;
  (d) as viagens escolares «Sai da Fajãzinha» (Linha 3 e 4) começam em Fajãzinha, passam em
  Fajã Grande e seguem para Lajes/Santa Cruz; (e) a anotação `M.C.` (Mini Circuito) não é
  modelada como paragem/rota separada. `Ribeira da Aresta` não resolveu no Nominatim e usa a
  média das vizinhas.

### Santa Maria — TSM

- Site oficial: <https://transportesdesantamaria.com/Schedule> (consórcio Auto Viação
  Micaelense, Caetano Raposo e Pereiras e Varela & Cª). Index de PDFs:
  `https://tsm.elevensystems.pt/publicapi/cms/Schedules/Career`.
- PDFs oficiais descarregados em 2026-12-29 (em `raw/santamaria/pdf/`):
  `1.pdf` (Malbusca–Vila do Porto, 2021), `2.pdf` (Santa Bárbara–Vila do Porto, 2021),
  `3.pdf` (Cais de Vila do Porto–Paul 03/03A, 2022), `4.pdf` (Cais–Hotéis, 2021),
  `5.pdf` (Praia–Anjos / Paul–Praia / Anjos–Quatro Canadas, 2021) e
  `mapa_de_rede.pdf` (mapa oficial da rede, 2023). O byacores indicava horários de
  2018/2022; os PDFs actualmente servidos pelo site são de 2021–2022 (o `3.pdf` é de
  Janeiro de 2022).
- **Linha 4 omitida**: o `4.pdf` não tem horário e diz explicitamente «NÃO SE IRÁ REALIZAR
  EM 2021»; o site actual lista 4 linhas (1, 2, 3, 5), sem a 4. Fica documentada como não
  convertida.
- 6 entradas de rota (`SMA_R1` linha 1/01A; `SMA_R2` linha 2; `SMA_R3` linha 3/03A;
  `SMA_R5`, `SMA_R5A`, `SMA_R5B` variantes 5/5A/5B), 52 viagens, 115 paragens.
- Sequências de paragens extraídas do `mapa_de_rede.pdf` (`pdftotext -bbox-layout`,
  `raw/santamaria/mapa_bbox.html`): a linha 1 e a linha 2 partilham o mesmo corredor
  (a linha 2 é o sufixo Santa Bárbara Centro→Farmácia); a linha 3 é dividida em ida
  Cais→Paul e volta Paul→Cais; as linhas 5/5A/5B usam a sequência comum Praia→…→Anjos
  (05A Paul→Praia e 05B Anjos→Quatro Canadas derivadas por inversão do troço).
- **Horários**: os PDFs só publicam partida/chegada nos extremos (e não horas intermédias).
  As horas intermédias são **interpoladas por distância** entre paragens e marcadas
  `timepoint=0` — são estimativas. A linha 1 tem 2 horários (escolar/normal), a linha 2 só
  funciona em período escolar (07:30 todos os dias úteis; 13:40 quarta-feira; 16:10 excepto
  quarta-feira), a linha 3 funciona dias úteis e sábados, e as linhas 5/5A/5B funcionam
  todos os dias de 1 de Julho a 15 de Setembro.
- Serviços: `ESC` (seg–sex escolar, excluindo Jul–Ago), `ESC_WED` (quarta escolar),
  `ESC_NOTWED` (seg/ter/qui/sex escolar), `NORM` (seg–sex Jul–Ago), `SAT` (sábados),
  `SUMMER` (todos os dias 2027-07-01..2027-09-15). Feriados nacionais de 2027 removidos
  (excepto `SUMMER`), conforme «não há serviço aos domingos e feriados».
- Coordenadas: Nominatim/OSM com consultas `«<paragem>, Vila do Porto, Portugal»` (a
  pesquisa com «Santa Maria, Açores» devolvia resultados errados no OSM). Paragens genéricas
  de Vila do Porto (Farmácia, Polícia, Mascote, Terreiro, Igreja Matriz, etc.) e paragens
  numeradas (SANTANA 1/2, CALHETA 1/2, FETEIRAS 1/2, etc.) usam, em grande parte, a média
  de paragens vizinhas resolvidas; `data/coords_santamaria.json` guarda a origem de cada uma.
  O validador reporta 140 pares de paragens demasiado próximas por esta aproximação.

## Validação (MobilityData GTFS Validator 9.0.1)

Comando (repetido por ilha):

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i out/<ilha>.zip -o /tmp/val_acores_<ilha> -c PT
./scripts/validate_all.sh      # corre todas e guarda validation/report_<ilha>.json
```

Resultado final: **0 erros em todas as 6 ilhas**. Relatórios em
`validation/report_<ilha>.json` e logs em `validation/validator_<ilha>.log`.

Avisos/notas (todos documentados):

| Ilha | Avisos | Notas |
|---|---|---|
| Terceira | nenhum | 12 avisos informativos `trip_headsign_matches_intermediate_stop` (o `trip_headsign` oficial coincide com nome de paragem intermédia) |
| Faial | nenhum | 2 avisos informativos idem |
| Pico | `missing_recommended_file` (shapes, 1); `fast_travel_between_consecutive_stops` (1) | 3 `big_gap_in_service` (serviços escolares sem Jul–Ago); velocidade aparente alta entre São Mateus e Ramal das Relvas porque o PDF imprime 14:45 em ambas |
| Graciosa | `missing_recommended_file` (shapes, 1) | 1 `big_gap_in_service` (`MF_NS` sem Jul–Set) |
| Flores | `missing_recommended_file` (shapes, 1) | 1 `big_gap_in_service` (`E` sem Jul–Ago) |
| Santa Maria | `missing_recommended_file` (shapes, 1); `mixed_case_recommended_field` (59); `stops_too_close` (140) | 4 `big_gap_in_service`; 54 `too_many_consecutive_stop_times_with_same_time` (paragens muito próximas com horas arredondadas ao minuto e coordenadas aproximadas) |

## Limitações gerais

- **Coordenadas**: Terceira e Faial têm coordenadas oficiais das paragens; nas restantes
  ilhas as coordenadas são aproximadas (Nominatim/OSM ou média de vizinhas). Não usar para
  navegação pedonal nem como localização exacta de paragens.
- **Shapes**: só Terceira e Faial têm `shapes.txt` (polylines oficiais da API). Pico,
  Graciosa, Flores e Santa Maria não têm geometria; não foi inventada.
- **Horários intermédios**: Graciosa e Santa Maria só publicam horas de extremos; as
  intermédias são interpoladas por distância (`timepoint=0`). Pico e Flores têm horas
  publicadas em todas as paragens servidas.
- **Calendário escolar**: os PDFs não definem o calendário escolar oficial. Na Pico,
  Graciosa, Flores e Santa Maria, os serviços «escolares» (`E`/`ESC`/`A1`/`V`) foram
  aproximados: `E`/`ESC` de Setembro a Junho (removidos em Julho–Agosto), `A1`/`NORM` em
  Julho–Agosto, `V`/`SUMMER` nas datas publicadas (Jul–Ago/Set). Não estão modeladas as
  férias do Natal, Páscoa, Carnaval nem feriados escolares municipais. Na Terceira e Faial
  usaram-se exactamente os calendários fornecidos pelo operador (que incluem períodos
  escolares/não escolares).
- **Feriados**: só foram adicionados/removidos feriados nacionais de 2027 (incluindo
  Sexta-feira Santa) nos feeds cujas fontes indicam serviço de domingos/feriados (Pico) ou
  ausência de serviço em feriados (Flores, Santa Maria). Não estão incluídos feriados
  municipais nem o Dia da Região Autónoma dos Açores (Pentecostes). Terceira, Faial e
  Graciosa não têm tratamento de feriados (a API da Terceira/Faial não devolve excepções
  além de 2026-12-31 no Faial; a Graciosa não publica).
- **Validade**: assume-se 2026-12-29 a 2027-12-31; não há datas de validade nas fontes.
  Verificar sempre no site do operador.
- **Sem dados de tarifas, acessibilidade detalhada, horários em tempo real, traduções ou
  informação de desvios**.
- **Pico**: a linha 1/2 tem viagens parciais escolares/serviços curtos modeladas apenas no
  troço publicado; a Linha 2 tem o typo `Candelária 15:50` corrigido para `15:00`.
- **Graciosa**: as imagens oficiais são de baixa resolução; a leitura foi verificada
  visualmente. A viagem das 15:45 tem nota ambígua «Lagoa-Fenais» (assumido que serve todas
  as paragens listadas em todos os dias úteis). O desvio de verão ao Carapacho (1 Jul–30 Set)
  é modelado para as viagens das 10:30 e 15:45.
- **Flores**: o PDF oficial de 2021 tem três erros tipográficos evidentes corrigidos e
  documentados; a linha 4 só existe em período escolar e a linha 5 só em Julho/Agosto.
  O horário de turismo de 2023 e um espelho de 2023 diferem ligeiramente em alguns minutos;
  foi usada a fonte oficial de `utc.pt` (2021).
- **Santa Maria**: a linha 4 não funciona (PDF de 2021) e não foi convertida; a linha 2 só
  existe em período escolar; a linha 3/03A é combinada (a variante 03A «via Valverde» não
  é diferenciada por viagem porque o PDF/tabela não a distingue); as linhas 5/5A/5B só têm
  o sentido publicado no PDF; não há serviço aos domingos/feriados nem fora das datas
  indicadas.
- **Corvo**: sem autocarro regular; não incluído.

## Licença e atribuição

Compilação **pessoal, não oficial e sem fins comerciais**, feita a partir de horários
públicos ao passageiro publicados pelos operadores. Não foi encontrada licença explícita de
reutilização nos sites dos operadores; os dados continuam a pertencer aos respectivos
operadores e devem ser confirmados junto deles antes de qualquer uso real ou redistribuição.
Este feed **não é oficial** e não deve ser apresentado como tal. Dados geográficos do
OpenStreetMap/Nominatim © contribuidores do OpenStreetMap, ODbL 1.0. Guardar/atribuir as
fontes originais (listadas acima) e este aviso em qualquer cópia.

## Reprodutibilidade

Requisitos: Python 3 (só biblioteca padrão), `pdftotext` (poppler-utils), `tesseract` com
`por`/`eng` e `pdftoppm`/`pdfimages` para os passos de OCR/inspecção; Java + GTFS Validator
para validação.

```bash
cd /home/bquelhas/projetos/.wt/acores-ilhas

# Terceira + Faial (API oficial Ubirider; já cacheada em raw/*/api)
python3 scripts/fetch_ubirider.py     # opcional; re-descobre a rede/horários actuais
python3 scripts/build_ubirider.py

# Ilhas com PDFs/imagens oficiais; usam cache Nominatim em data/geocode_cache.json
python3 scripts/build_pico.py
python3 scripts/build_graciosa.py
python3 scripts/build_flores.py
python3 scripts/build_santamaria.py

# Validação de todos os zips
./scripts/validate_all.sh
```

Estrutura: `raw/` guarda fontes originais (PDFs, imagens, JSON da API, HTML, JS, OCR e
imagens renderizadas); `data/` guarda cache de geocodificação, coordenadas resultantes e
estatísticas; `out/` tem os ZIPs finais e `out/<ilha>/gtfs/` os CSV; `validation/` tem
relatórios/logs do validador.
