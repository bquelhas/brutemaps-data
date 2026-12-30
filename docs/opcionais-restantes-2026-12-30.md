# Opcionais restantes — FlixBus/BlaBlaCar e GTFS-Flex (30/12/2026)

Trabalho de fecho dos pontos opcionais sem tocar na app nem nos packs. Downloads,
processamento e validação foram feitos na torre (`root@192.168.1.81`,
`/tmp/brutemaps/opcionais-restantes`); no PC só edição/leitura/commits no
`brutemaps-data` (worktree `~/projetos/.wt/opcionais-restantes`). Nada em
`gtfs-pt.json` foi alterado (evitar conflito com a publicação Carris).

## 1. FlixBus — decisão: **não é preciso mudar nada no URL**

### URL actual da app (esclarecimento)

Em `FontesGtfs.LONGO_CURSO` (ramo de integração da app), a lista tem:

| Operador | URL no app | Licença no app |
|---|---|---|
| **FlixBus** | `https://www.data.gouv.fr/api/1/datasets/r/30d94e83-48a4-4c44-8a96-c082377f5221` | ODbL 1.0 |
| **BlaBlaCar Bus** | `https://www.data.gouv.fr/api/1/datasets/r/fd54f81f-4389-4e73-be75-491133d011c3` | ODbL 1.0 |

O URL `fd54f81f-…` indicado no pedido como sendo da FlixBus é, na app e no
data.gouv.fr, o da **BlaBlaCar Bus**; o da FlixBus é `30d94e83-…`. Os dois foram
verificados.

### Verificação do feed actual da FlixBus (30/12/2026)

- **Download:** HTTP 200, **35 615 324 B** (35,6 MB; 34,0 MiB), SHA-256
  `1f66a647aa6542f33081190f6bc5b9cd31c20d2446b1ae1783733dee386cb9fd`.
- **É o espelho oficial:** o URL `30d94e83-…` do data.gouv.fr devolve o mesmo
  ficheiro, **byte a byte**, que o URL directo da FlixBus
  `https://gtfs.gis.flix.tech/gtfs_generic_eu.zip` (mesmo SHA-256). O recurso no
  data.gouv.fr (dataset `5c6ad5248b4c411c3d7ae435`, organização **Flixbus
  France**, badge company) foi modificado a 20/12/2026 e o seu URL de origem é
  `gtfs.gis.flix.tech/gtfs_generic_eu.zip`.
- **Conteúdo:** 10 ficheiros, **inclui `shapes.txt`** (171 165 928 B
  descomprimidos):
  - 1 300 rotas, **43 970 viagens**, 2 245 paragens, 303 485 `stop_times`;
  - **4 105 shapes**, **3 086 458 pontos**, mediana 607 pts/shape (média 751,9;
    mín. 7; máx. 4 316);
  - `feed_info`: 27/12/2026 – 27/06/2027; agências `FlixBus-eu` e `FlixTrain-eu`
    em **UTC** (a app já converte para hora de Lisboa).
- **Cobertura Portugal:** 107 paragens com `stop_timezone=Europe/Lisbon` (114 no
  bbox continental alargado, incluindo Badajoz/Cáceres/Huelva/Mérida/Verín/Vigo/
  Sevilha); **4 761 viagens** tocam Portugal em 111 rotas; **3 873 têm `shape_id`**
  (81,3 %), usando **271 shapes distintos** (mediana 604 pts, mín. 18, máx.
  4 316). Amostra de 200 shapes PT: desvio máximo à corda mediano 21,8 km
  (p90 106,6 km), portanto são **traçados rodoviários reais**, não retas entre
  paragens.
- **Limitação da fonte:** 888 viagens PT (18,7 %) não têm `shape_id`,
  sobretudo variantes da linha Porto–Lisboa (`FlixBus 1000/1000B/1100/1003/
  1000E/1100B`, …) e algumas noturnas Lisboa–Paris; é limitação do feed, não do
  URL.
- **Comparação com o espelho francês ODbL 1.0 (4 105 shapes / 35,6 MB):** é
  exactamente o mesmo ficheiro (mesmas contagens e tamanho).
- **Comparação com o Transitous:** `feeds/eu.json` usa a fonte `flixbus` do tipo
  `transitland-atlas` (`f-u-flixbus`) com **`drop-shapes: true`** e `fix: true`,
  e o script `eu-flixbus.lua` só muda `route_type` 3→200 (autocarro para
  coach). O Transitous **descarta os shapes de propósito**; o URL directo do
  data.gouv.fr (que a app já usa) é melhor para geometria.

### Licença e marca

- Dataset no data.gouv.fr: licença **`odc-odbl` (ODbL 1.0)**; no
  transport.data.gouv.fr aparece «Licence ODbL et Conditions Particulières
  d'utilisation» (ligação para as condições particulares do PAN francês em
  `doc.transport.data.gouv.fr/.../licence-odbl`, que são condições genéricas de
  partilha — não há termos específicos de marca FlixBus nos metadados).
- O ZIP só tem ficheiros de texto GTFS (nenhum logótipo/imagem).
- O ODbL não concede direitos de marca: usar «FlixBus» como nome factual do
  operador/atribuição («© FlixBus · ODbL 1.0») é uso nominativo; **não** usar o
  logótipo nem sugerir endorse/parceria. Não é parecer jurídico.

### Decisão / recomendação

- **FlixBus: manter o URL actual `30d94e83-…`; nenhuma alteração à app é
  necessária** (já tem shapes bons e cobertura PT).
- Se a app mostrar traçados em falta nas viagens de longo curso, a causa não é
  o URL: o construtor do pacote de longo curso (`tools/raptor/longo_curso.py`)
  **não inclui `shapes.txt`** no pacote RPTR2 (o `CityGtfs.java` genérico lê
  shapes, mas o pacote pré-construído de longo curso não os leva). Levar shapes
  para esse pacote seria trabalho separado de ferramenta/pacote (estimativa
  ~1–2 dias: acrescentar shapes ao script e ao formato RPTR2/prep2, com custo
  de tamanho; risco de formato/versão), não uma mudança de URL. Fica para
  decisão do autor/Claude; a app já desenha fallback rodoviário.
- Atribuição recomendada nos créditos: «FlixBus — ODbL 1.0».

## 2. BlaBlaCar Bus — decisão: **sem geometria na fonte; não derivar por OSRM**

- **URL actual:** `https://www.data.gouv.fr/api/1/datasets/r/fd54f81f-4389-4e73-be75-491133d011c3`
  (dataset `5cdef3698b4c416d21fd76b9`, organização **BlaBlaCar Bus**, badge
  company; licença **ODbL 1.0**; recurso modificado a 28/12/2026; fonte original
  Google Drive `1VXd01yQl2Mb67C9bkrx0P8sqNIL532_o`).
- **Download (30/12/2026):** HTTP 200, **122 084 B**, SHA-256
  `68c66132523bc438a4e8a0440ab2e82d2cc6ad034f27cbf71f51d592d621b73b`.
- **Conteúdo:** 9 ficheiros, **sem `shapes.txt`**; `trips.txt` não tem coluna
  `shape_id` (colunas: `route_id, service_id, trip_id, trip_short_name,
  trip_headsign, wheelchair_accessible, bikes_allowed`). 1 046 rotas/viagens,
  661 paragens, 5 629 `stop_times`; `Europe/Paris`; `feed_info` começa a
  29/12/2026 (sem data de fim).
- **Portugal:** 63 paragens com `stop_timezone=Europe/Lisbon` (74 no bbox
  continental, incluindo 11 de Espanha), **40 viagens** em 40 rotas.
- **Transitous:** `url-override` para o mesmo `fd54f81f-…`; só aplica
  `generic-bus-to-coach.lua` (route_type 3→200), também **sem shapes**.
- **Tempo real:** SIRI-Lite em `open-data.bus.blablacar.com/api/siri-lite/
  estimated-timetable` (previsões, não geometria).
- **Confirmação da proposta anterior:** a fonte ODbL 1.0 **não tem
  `shapes.txt`**. A descrição data.gouv diz «parcours», mas o GTFS só tem
  paragens/horários.
- **Opções:**
  1. **Pedir à BlaBlaCar** que publique `shapes.txt` (ou geometria por viagem)
     no portal open data / data.gouv; é a única forma limpa de ter traçado
     oficial. Contacto: página do dataset no transport.data.gouv.fr / BlaBlaCar
     Bus open data.
  2. **Derivar por OSRM/OSM:** não recomendado. Mesmo só para Portugal seriam
     25 sequências / 218 pares de paragens; para toda a rede são 424 sequências
     / 981 pares. Exigiria OSRM público com rate-limit ou grafo rodoviário
     europeu (~30 GB) e validação manual; o resultado é aproximado, não oficial
     e cria obrigações ODbL (atribuição OSM); custo alto para benefício
     sobretudo visual. A app já desenha fallback rodoviário para troços de
     autocarro em linha reta.
- **Decisão:** não alterar URL nem derivar shapes; documentar e, se o autor
  quiser, enviar pedido à BlaBlaCar.

## 3. GTFS-Flex / transporte a pedido — última verificação (30/12/2026)

### O que foi verificado

- **NAP Portugal (IMT):** pesquisa completa `POST https://nap-portugal.imt-ip.pt/API/api/
  MultimodalSupplies/Search` (`pageindex=0`, `rowsNumber=300`) — **241 registos**;
  nenhum GTFS-Flex nem feed dos serviços flexíveis pedidos (só GTFS regulares
  habituais + registos STePP antigos; os IDs 10232–10235 são registos de teste
  do IMT, não serviços).
- **Mobility Database:** `feeds_v2.csv` fresco descarregado a 30/12/2026
  (3 214 904 B, 8 206 linhas); nenhum feed GTFS/GTFS-Flex destes serviços; só
  redes regulares/algarvias/STePP e os feeds portugueses conhecidos.
- **Transitous:** `feeds/pt.json` (29 fontes) sem nenhum destes serviços
  flexíveis (só Barreiro, Braga, Autna, Metro Sul do Tejo, etc.).
- **Portais oficiais:** 20 URLs dos serviços listados responderam 200; nenhum
  publica GTFS, GTFS-Flex, GeoJSON/JSON de rede ou API pública destes serviços.
  Há PDFs/imagens de horários, plataformas de reserva autenticadas (CIMAC,
  MOBBI) e ArcGIS Experience (CIMAA).
- **dados.gov.pt:** o endpoint CKAN testado devolveu 404; não foi usado como
  prova de ausência.

### Resultado por serviço

| Serviço | Resultado (30/12/2026) |
|---|---|
| **CIMAC — TPF-AC** | Só reserva (plataforma autenticada + 300 079 000); TPAC **regular** já em `gtfs/tpac/`. Contactos confirmados: 266 749 420 / 266 749 425, `geral@cimac.pt`, `transporte.flexivel@cimac.pt`. |
| **CIMLT — USO (inclui Alpiarça)** | Só reserva (800 104 200, dias úteis 09:00–12:30; +351 243 303 240, `geral@cimlt.eu`). Regulamento n.º 986/2025 (PDF) tem Anexo IV (paragens) e Anexo V (horários de chegada/regresso), incluindo Alpiarça: Frade, Frade/Santarém e Santarém (Sábado); mas o art. 24.º/26.º diz que o percurso é optimizado por reserva e só os horários de chegada/regresso são garantidos — **não é carreira regular**, não se publica GTFS standard. |
| **CIMAA — TAAPedido** | Só reserva (800 500 506, até 15:00 do dia útil anterior); página tem «Regulamento do Sistema de Transporte Público Flexível da CIMAA» e «Lista de Operadores Flexível»; Campo Maior com 5 circuitos alternativos; Fronteira a partir de 4 jan 2027. Sem GTFS/GTFS-Flex. |
| **CIMBAL — LINIS** | Só reserva (300 079 000; +351 284 310 160 opção 1; `autoridade.transportes@cimbal.org.pt`). Site tem páginas próprias do flexível (horários, circuitos municipais/intermunicipais/inter-regionais, Hospital de Beja, documentos, tarifas, FAQ) e PDFs (`cms.cimbal.pt/.../Abrigos-linis/circuito-*.pdf`, `Condicoes_transp_flexivel.pdf`), mas só HTML/PDF, sem GTFS/JSON. A rede regular do Baixo Alentejo está em `gtfs/trimbal-aba/`. |
| **CIMBB — MOBBI** | Só reserva (800 502 502; `flexivel.cimbeirabaixa.pt`); eixos Idanha-a-Nova–Castelo Branco, Proença-a-Nova–Vila Velha de Ródão e Penamacor; folhetos `eixo-penamacor.pdf`, `folheto-idn.pdf`, `folheto-pnv.pdf`. Sem GTFS/GTFS-Flex. |
| **Fundão — Mobiflex.BSE** | Só reserva (800 222 800 até 15:00 do dia útil anterior); 2 circuitos piloto (Vale d'Urso, segundas/quartas; Quintas da Torre, terças/quintas), sem horários fixos por paragem. Sem GTFS/GTFS-Flex. |
| **Trancoso — Trancoso-SIM** | **Fonte nova:** página municipal passou a ligar o PDF **«Horários Trancoso-SIM 2026»** (`https://www.cm-trancoso.pt/wp-content/uploads/2026/06/horarios-transp-Trancoso-Sim-2026.pdf`, 15 páginas em imagem, SHA-256 `9b61c445…337a973`), substituindo o de 2023-2024. Tem **horários regulares por circuito/dia** (7 circuitos: Sebadelhe 2ª, Guilheiro 3ª, Aldeia Nova 3ª, Póvoa do Concelho 4ª, Ribeira do Freixo 5ª, Vilares 6ª, Vale do Cavalo 6ª «Mercado em Trancoso»), com paragens regulares e algumas «(a pedido)» (Barrocal, Montes, Benvende, Dominga Chã, Vale Mouro, Avelal, São Martinho, Falachos). A página diz que o agendamento só se aplica aos percursos a pedido. **Convertido (30/12/2026):** feed pessoal não oficial em `gtfs/trancoso-sim/` — 7 rotas, 14 viagens, 80 paragens, 295 `stop_times`, 14 shapes OSRM aproximados, MobilityData 9.0.1 (`-c PT`) 0 erros; paragens «(a pedido)» e circuito Vila Franca das Naves ↔ Trancoso fora (listados no README). Contactos: 271 829 120 (CM), 271 813 259 (Central de Camionagem), Transdev Interior 232 319 100, `geral@cm-trancoso.pt`; 271 812 189 é fax. |
| **Pinhel — Siga o Falcão** | **Feed pessoal publicado:** `gtfs/pinhel-siga-o-falcao/`. 5 circuitos **regulares** de 2.ª a 6.ª feira do PDF oficial de 2019 (ainda ligado na página em 30/12/2026; 0,50 €/viagem): 5 rotas, 10 viagens, 62 paragens, 134 `stop_times`, 10 shapes OSRM aproximados, MobilityData 9.0.1 (`-c PT`) **0 erros** (avisos `stops_too_close` 25 + 2 info). As paragens «A PEDIDO» (Cidadelhe, Quinta Nova, João Durão, Espedrada, Argomil, Carvalhal de Gouveias, Arco, Roque, Vendada, Freixinho, Granja, Salgueiral) e o circuito Pinhel–Vila Franca das Naves/Comboio ficaram fora. Contactos actualizados: reservas **271 410 115 / 914 844 112**, geral 271 410 000, `cm-pinhel@cm-pinhel.pt`. PDF de 2019: confirmar actualidade; sem licença aberta declarada. |
| **Guarda — flexível** | Só reserva; `/Documentos` do portal municipal tem os PDFs «Transporte Publico Flexivel — Circuito …» (Aldeia do Bispo, Aldeia Viçosa, Amoreiras, Avelãs da Ribeira, Castanheira, Codeceiro, Vila Fernando; data 15/10/2025), fora do feed urbano `guarda-stug`. Sem GTFS/GTFS-Flex. |
| **CIM VDL — IR/VIR** | Só reserva (800 10 20 30, até 12:00 do dia útil anterior; site + `/regulamento/` acessíveis, Regulamento n.º 889/2025); sem GTFS/GTFS-Flex. |

**Resumo:** entre os serviços pedidos, só **Pinhel (5 circuitos regulares)** e
**Trancoso-SIM (PDF 2026 com horários regulares + paragens a pedido)** têm
horários regulares verificáveis; ambos foram convertidos e validados
(`gtfs/pinhel-siga-o-falcao/` e `gtfs/trancoso-sim/`), ficando fora as paragens
e circuitos a pedido. Os restantes são só reserva/a pedido.
A camada informativa `gtfs/transporte-flexivel/README.md` (e os READMEs da
Beira Baixa/Beira Interior) foi actualizada com fontes/contactos.

## 4. Alterações neste repositório

- `gtfs/pinhel-siga-o-falcao/` — novo feed pessoal não oficial (README,
  `pinhel-siga-o-falcao.zip`, `scripts/build_pinhel.py`,
  `scripts/gtfs_common.py`, `add_shapes_osrm.py`). 0 erros MobilityData 9.0.1;
  zip 35 801 B, SHA-256 `1a940dd91a53d31d47fbb4ba473c54bf14594134a62ba7c70ee5af00b6d4b83e`.
- `gtfs/README.md` — entrada do feed Pinhel; actualização do parágrafo dos
  flexíveis.
- `gtfs/transporte-flexivel/README.md` — reverificação final 30/12/2026,
  contactos/fontes actualizados (CIMAC, CIMLT/Alpiarça, CIMAA, CIMBAL, CIMBB,
  Trancoso 2026, Pinhel/914 844 112, Guarda, CIM VDL), resultados NAP/MDB/
  Transitous e feeds Pinhel e Trancoso-SIM.
- `gtfs/beira-interior-urbanos/README.md` — Pinhel e Trancoso-SIM publicados;
  paragens/circuito a pedido e pedido actualizado.
- `docs/opcionais-restantes-2026-12-30.md` — este documento.

Não foram alterados a app, os packs, `gtfs-pt.json`, nem foram commitados
`raw/`/`validation/`/`pdf/`.

## 5. Recomendações para o autor / Claude

1. **FlixBus:** não mudar o URL (`30d94e83-…`). Se quiserem shapes no
   planeador de longo curso, é uma alteração ao construtor do pacote
   (`tools/raptor/longo_curso.py`/RPTR2), não ao URL; custo/risco médio
   (~1–2 dias, formato e tamanho do pacote). Manter atribuição ODbL e uso
   nominativo da marca.
2. **BlaBlaCar Bus:** não derivar geometria por OSRM; opcionalmente pedir
   `shapes.txt` à BlaBlaCar. O fallback rodoviário da app chega para já.
3. **GTFS-Flex:** manter a camada informativa; pedir GTFS-Flex/GTFS aberto às
   CIMs/municípios com licença aberta (incluindo as paragens/circuito a pedido
   do Trancoso-SIM e de Pinhel, já com os circuitos regulares em feeds pessoais).
4. **Pinhel:** feed pronto a usar; se for para o catálogo/boards da app, o
   Claude pode adicionar a entrada em `gtfs-pt.json`/boards quando não houver
   conflito com a publicação Carris (não foi tocado aqui de propósito).
   Confirmar com o Município se o PDF de 2019 continua actual e pedir licença
   aberta.
