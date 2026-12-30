# Transporte público flexível / a pedido em Portugal — camada informativa (sem feeds GTFS)

Estado verificado a **30/12/2026** (reverificação final dos portais, NAP, MDB e Transitous).
Esta pasta **não tem zip nem feed**: reúne os serviços de transporte público **flexível/a
pedido** das autoridades de transporte portuguesas que foram verificados (portais,
regulamentos, PDFs, NAP/Mobility Database, plataformas) e que **não têm horários regulares
públicos em formato GTFS/GTFS-Flex** utilizável. A única exceção convertida é o **Pinhel —
Siga o Falcão**, cujos 5 circuitos regulares (PDF oficial) estão no feed pessoal
`gtfs/pinhel-siga-o-falcao/` (0 erros; paragens a pedido e circuito do comboio ficaram fora).

**Porque não há feeds regulares aqui:** nestes serviços os percursos, paragens e/ou horários
dependem de reserva prévia; as viagens só se realizam (e muitas vezes só param) se houver
pedido. Publicá-los como GTFS standard de carreira regular daria a entender que há autocarros
fixos sem reserva — não se inventam horários nem paragens. Onde existe oferta **regular**
com horários estruturados, ela está publicada em separado (ex.: **TPAC** regular da CIMAC
em `gtfs/tpac/`; TAA, AVEROMAR, TRIMBAL, Mobicab, etc. nos respectivos feeds).

Documentos relacionados já existentes: `gtfs/beira-baixa-flexivel/README.md` (MOBBI) e
`gtfs/beira-interior-urbanos/README.md` (Fundão/Mobiflex.BSE, Trancoso-SIM, Pinhel/Siga o
Falcão, Guarda flexível e pedidos preparados à CIM BSE/CIM Douro/Transdev).

## Resumo

| Serviço | Autoridade / região | Meio / modelo | Reserva | Contacto principal | Feed GTFS/GTFS-Flex público |
| --- | --- | --- | --- | --- | --- |
| **TPF-AC** | CIMAC — Alentejo Central (Borba, Estremoz, Évora, Montemor-o-Novo, Mourão, Vendas Novas, Vila Viçosa) | Táxi/veículo ligeiro; paragens e horários definidos na plataforma | 300 079 000 ou plataforma até às 12:00 do dia útil anterior | CIMAC 266 749 420 / 266 749 425 · geral@cimac.pt · transporte.flexivel@cimac.pt | Não (a rede **regular TPAC** está em `gtfs/tpac/`) |
| **USO** | CIMLT — Lezíria do Tejo (11 municípios: Almeirim, Alpiarça, Azambuja, Benavente, Cartaxo, Chamusca, Coruche, Golegã, Rio Maior, Salvaterra de Magos, Santarém) | Táxi; circuitos pré-definidos, só realizados com reserva | 800 104 200, dias úteis 09:00–12:30, até ao dia útil anterior | CIMLT +351 243 303 240 · geral@cimlt.eu · <https://cimlt.eu> | Não (Regulamento n.º 986/2025, Anexos IV/V em PDF; só a pedido) |
| **TAAPedido** | CIMAA — Alto Alentejo (Arronches, Avis, Campo Maior, Castelo de Vide, Elvas, Fronteira desde 4 jan 2027, Gavião, Marvão, Monforte, Sousel) | Táxi; circuitos municipais/intermunicipais pré-definidos, só com reserva | 800 500 506, dias úteis 09:00–13:00 / 14:00–17:00, até às 15:00 do dia útil anterior | CIMAA 245 301 440 · geral@cimaa.pt · <https://www.cimaa.pt/taa-pedido-transporte-flexivel-no-alto-alentejo/> | Não (horários/percursos na plataforma ArcGIS e PDFs municipais) |
| **LINIS** | CIMBAL — Baixo Alentejo (13 municípios) | Táxi com dístico; circuitos municipais, intermunicipais, inter-regionais e circuito Hospital de Beja | 300 079 000 (gratuito), dias úteis 09:00–12:30 / 14:00–18:00, até às 12:00 do dia útil anterior | CIMBAL +351 284 310 160 · autoridade.transportes@cimbal.org.pt · <https://linis-transportes.pt/> | Não (PDFs de circuitos no site; regulamento/edital) |
| **MOBBI** | CIMBB — Beira Baixa (Castelo Branco, Idanha-a-Nova, Oleiros, Penamacor, Proença-a-Nova, Sertã, Vila de Rei, Vila Velha de Ródão) | Táxi/veículo flexível; eixos Idanha-a-Nova–Castelo Branco, Proença-a-Nova–Vila Velha de Ródão, Penamacor | 800 502 502, dias úteis 09:00–12:30 / 14:00–15:00; plataforma <https://flexivel.cimbeirabaixa.pt/> | CIMBB 272 342 540 | Não (ver `gtfs/beira-baixa-flexivel/README.md`) |
| **Mobiflex.BSE** | Município do Fundão / CIM Beiras e Serra da Estrela | Transporte a pedido; 2 circuitos piloto (Vale d'Urso, Quintas da Torre) | 800 222 800 até às 15:00 do dia útil anterior | Câmara Municipal do Fundão 275 779 060 / 275 779 079 · geral@cm-fundao.pt | Não (ver `gtfs/beira-interior-urbanos/README.md`) |
| **Trancoso-SIM** | Município de Trancoso (operador Transdev Interior) | Circuitos por dia da semana (parte regular, parte a pedido); PDF 2026 com horários regulares + paragens «a pedido» | 271 829 120 (CM) / 271 813 259 (Central de Camionagem) | Transdev Interior 232 319 100 · geral@cm-trancoso.pt | **Sim** para os 7 circuitos regulares em `gtfs/trancoso-sim/` (pessoal, 0 erros); paragens «(a pedido)» e circuito Vila Franca das Naves–Trancoso fora |
| **Siga o Falcão** | Município de Pinhel | 5 circuitos regulares semanais + paragens a pedido (e circuito Vila Franca das Naves/Comboio a pedido) | Reservas (paragens a pedido e comboio) 271 410 115 / 914 844 112; comboio até 12:00 de sexta (ou domingo, conforme o sentido) | cm-pinhel@cm-pinhel.pt · 271 410 000 / 271 410 115 / 914 844 112 | **Sim** para os 5 circuitos regulares em `gtfs/pinhel-siga-o-falcao/` (pessoal, 0 erros); paragens a pedido e comboio fora |
| **Guarda flexível** | Município da Guarda / ETUG | Circuitos a pedido (Aldeia do Bispo, Aldeia Viçosa, Amoreiras, Avelãs da Ribeira, Castanheira, Codeceiro, Vila Fernando) | Marcação prévia; ver portal municipal | <https://transportes.mun-guarda.pt/> | Não (fora do feed urbano `guarda-stug`) |
| **CIM VDL — IR e VIR** | CIM Viseu Dão Lafões (14 municípios) | Táxi; 4 modalidades (Municipal, Intermunicipal, Ligação ao Comboio, Ligação ao Aeródromo); paragens e horários fixos/indicativos | 800 10 20 30, dias úteis 09:00–13:00 / 14:00–17:00, até às 12:00 do dia útil anterior | CIM VDL 232 812 156 · secretariado@cimvdl.pt · <https://irevir.cimvdl.pt/> | Não (Regulamento n.º 889/2025; site sem GTFS) |

## Detalhe por serviço

### CIMAC — TPF-AC (Alentejo Central) e TPAC regular
- **TPF-AC:** <https://www.cimac.pt/tpfalentejocentral/> (municípios actualizados a
  18/09/2026: Borba, Estremoz, Évora, Montemor-o-Novo, Mourão, Vendas Novas e Vila Viçosa).
  Plataforma de reservas: <https://www.transporteflexivel.alentejocentral.pt/TransporteFlexivel>
  (registo prévio obrigatório). Reservas por telefone **300 079 000** (dias úteis, 09:00–12:00
  e 14:00–17:00; página do serviço indica reserva até às 12:00 do dia útil anterior) ou pela
  plataforma. O percurso só é realizado se houver reserva e só para paragens com reserva;
  confirmação por telefone/e-mail; cancelamentos até às 17:00 do dia útil anterior (manhã) ou
  até às 12:00 do próprio dia (tarde). Tarifa 1,10 €–4,75 € conforme distância, paga a bordo.
  Regulamento n.º 1256/2025 (DR) e regulamento n.º 213/2025; contacto do serviço
  `transporte.flexivel@cimac.pt`, geral `geral@cimac.pt`, tel. 266 749 420 / 266 749 425.
  Reverificado a 30/12/2026: página e plataforma de reservas continuam ativas (login), sem
  link ou exportação GTFS/GTFS-Flex. **Sem GTFS/GTFS-Flex público** (o relatório de 2025
  refere que a CIMAC transformou apenas a rede **regular TPAC** em GTFS para o Google Maps).
- **TPAC regular:** a rede regular do operador TAC tem horários públicos estruturados no
  front-end Opt.MoveMe3 (<https://tpac.pt/>) e foi convertida no feed pessoal **`gtfs/tpac/`**
  (55 rotas, 478 viagens, 669 paragens e 8 389 `stop_times`; ver `gtfs/tpac/README.md`). Está também no
  catálogo e nos boards.

### CIMLT — USO (Lezíria do Tejo)
- **Página oficial:** <https://cimlt.eu/areas-de-intervencao/autoridade-de-transportes/uso-transporte-a-pedido-da-leziria-do-tejo>
  (páginas por concelho em `/uso-almeirim`, `/uso-alpiarca`, `/uso-azambuja`, `/uso-benavente`,
  `/uso-cartaxo`, `/uso-chamusca`, `/uso-coruche`, `/uso-golega`, `/uso-rio-maior`,
  `/uso-salvaterra-de-magos`, `/uso-santarem`).
- **Condições:** táxis/veículos ligeiros; reserva até ao dia útil anterior (telefone
  **800 104 200**, dias úteis 09:00–12:30; alguns comunicados de 2026 imprimem 808 104 200 —
  confirmar no site). A CIMLT confirma a viagem e o horário até às 17:30 do dia útil anterior
  por SMS/e-mail/chamada; só os horários de chegada ao destino e regresso são garantidos; o
  percurso é optimizado e partilhado; pagamento ao motorista no embarque; tarifa por escalões:
  0,75 € (≤10 km), 1,25 € (11–20 km), 1,75 € (21–30 km), 2,25 € (31–40 km), 2,75 € (41–50 km),
  3,25 € (51–70 km), 3,75 € (71–100 km); crianças até 4 anos grátis. Circuitos de Verão
  reforçados de 15 jun a 15 set. O **Regulamento n.º 986/2025** (DR, 2.ª série, n.º 154,
  12/08/2025, <https://cimlt.eu/images/Uso/Regulamento_n_986_2025_12_08_2025.pdf>) tem no
  Anexo IV as paragens e no Anexo V os horários de chegada/regresso por circuito (todos os
  dias úteis, alguns sábados/domingos e 3.º domingo do mês para o mercado de Marinhais).
  Para **Alpiarça**, o Anexo IV/V lista os circuitos **Frade** (dias úteis, chegada 09:50 /
  regresso 12:30), **Frade/Santarém** (dias úteis, 10:10 / 12:40) e **Santarém (Sábados)**
  (14:00 / 19:00), com paragens em Frade de Baixo/Cima, Alpiarça (Cemitério, Centro Águias,
  Centro de Saúde, Câmara Municipal) e Santarém (Estação CP, Hospital Distrital, Terminal).
  O artigo 24.º/26.º do regulamento esclarece que o percurso é o mais eficiente para cada
  reserva (pode ser partilhado) e que só os horários de chegada/regresso são garantidos;
  **é serviço a pedido, não carreira regular** — não se publica como GTFS standard.
  Reverificado a 30/12/2026: página e regulamento acessíveis; contactos CIMLT
  (+351) 243 303 240, `geral@cimlt.eu`. **Sem GTFS/GTFS-Flex público**; são PDFs/regulamento,
  não feed.

### CIMAA — TAAPedido (Alto Alentejo)
- **Página oficial:** <https://www.cimaa.pt/taa-pedido-transporte-flexivel-no-alto-alentejo/>
  e <https://www.cimaa.pt/areas-de-intervencao/mobilidade-e-transportes/>; horários,
  tarifas e percursos na plataforma ArcGIS Experience
  <https://experience.arcgis.com/experience/e5352c8b4cdd4d2e8269ddedc5f858f8> (a mesma página
  liga também a experiência `c1d2a736…`). A página de Mobilidade tem ainda o «Regulamento
  do Sistema de Transporte Público Flexível da CIMAA» e a «Lista de Operadores Flexível do
  Alto Alentejo (TAAPedido)»; PDFs por circuito em vários municípios (ex.: Arronches,
  Gavião, Castelo de Vide, Fronteira). Em Campo Maior o serviço funciona em 5 circuitos
  alternativos, com horários e paragens pré-definidas mas só realizados com reserva.
  Reverificado a 30/12/2026.
- **Condições:** transporte flexível a pedido com circuitos municipais e intermunicipais
  pré-definidos; só se realiza com reserva. Reserva pelo **800 500 506** (gratuito), dias úteis
  09:00–13:00 e 14:00–17:00, até às **15:00 do dia útil anterior**; também nas juntas de
  freguesia/câmaras. Cancelamento até às 17:00 do dia útil anterior (manhã) ou 12:00 do próprio
  dia (tarde); confirmação por e-mail ou chamada. Tarifa 0,50 €–2,00 € conforme distância;
  isentos titulares de passe mensal TAA e crianças até 4 anos. Em 2026 estava disponível em
  Arronches, Avis, Campo Maior, Castelo de Vide, Elvas, Gavião, Marvão, Monforte e Sousel, e a
  partir de **4 jan 2027** em Fronteira (18A Súlfurea–Fronteira, 18B Vale de Maceiras–Fronteira,
  3H Vaiamonte–Portalegre, 3I Sousel–Portalegre). Estudo de 2024 previa 64 circuitos. Contacto
  CIMAA: geral@cimaa.pt, 245 301 440. **Sem GTFS/GTFS-Flex público**.

### CIMBAL — LINIS (Baixo Alentejo)
- **Páginas oficiais:** <https://linis-transportes.pt/> (horários/percursos, mapa de paragens,
  transporte regular e flexível) e <https://cimbal.pt/pt/21291/linis---transporte-flexivel-do-baixo-alentejo.aspx>;
  regras no Edital n.º 1102/2026 e Regulamento n.º 1613/2026 (ambos no DR/DGSL).
- **Condições:** serviço em táxi com dístico «Transporte Público Flexível», paragens
  identificadas com o símbolo Linis; reservas pelo **300 079 000** (chamada gratuita), dias
  úteis 09:00–12:30 e 14:00–18:00, até às **12:00 do dia útil anterior**; confirmação do
  horário/paragem até às 17:00 do dia anterior; email `autoridade.transportes@cimbal.org.pt`
  (não aceita reservas); só há viagem com reserva (ou lugares vagos). Circuitos municipais em
  12 concelhos (Aljustrel, Almodôvar, Alvito, Barrancos, Beja, Castro Verde, Cuba, Ferreira do
  Alentejo, Moura, Ourique, Serpa, Vidigueira), circuitos intermunicipais, inter-regionais e
  circuito Hospital de Beja, com PDFs por circuito no site (ex.: `cms.cimbal.pt/.../
  Abrigos-linis/circuito-aljustrel.pdf`, `circuito-beja.pdf`, `circuito-intermunicipais.pdf`,
  `hospital-beja.pdf`; condições em `.../Autoridade de Transportes/2026/
  Condicoes_transp_flexivel.pdf`). A plataforma `linis-transportes.pt` tem páginas próprias
  do flexível (`/linis-transporte-flexivel/horarios`, `/circuitos-municipais`,
  `/circuitos-intermunicipais`, `/circuitos-inter-regionais`, `/circuitos-hospitais-beja`,
  `/documentos-publicos`, `/perguntas-frequentes`, `/tarifas`), mas só HTML/PDFs, sem
  GTFS/JSON. Contactos CIMBAL: (+351) 284 310 160 (opção 1) e `autoridade.transportes@
  cimbal.org.pt`. O período experimental inicial de 6 meses (início 1 abr 2026) tinha viagens
  gratuitas; depois aplica-se tarifa social (ver `linis-transportes.pt`). A rede **regular**
  do Baixo Alentejo (TRIMBAL/ABA) está separada em `gtfs/trimbal-aba/`; **o LINIS flexível
  não tem GTFS/GTFS-Flex público** — os PDFs/horários são indicativos e dependem de reserva.
  Reverificado a 30/12/2026.

### CIMBB — MOBBI (Beira Baixa)
- Ver detalhe em `gtfs/beira-baixa-flexivel/README.md`: reserva `800 502 502` (dias úteis
  09:00–12:30 / 14:00–15:00) ou <https://flexivel.cimbeirabaixa.pt/> até ao dia útil anterior;
  confirmação até às 17:30; eixos Idanha-a-Nova–Castelo Branco, Proença-a-Nova–Vila Velha de
  Ródão e Penamacor (folhetos `eixo-penamacor.pdf`, `folheto-idn.pdf`, `folheto-pnv.pdf` no
  site da CIMBB); tarifa igual ao transporte regular; CIMBB 272 342 540 (+351, rede fixa
  nacional). Reverificado a 30/12/2026. **Sem GTFS/GTFS-Flex público**.

### Fundão — Mobiflex.BSE
- Ver `gtfs/beira-interior-urbanos/README.md`: circuitos **Vale d'Urso** (segundas e quartas) e
  **Quintas da Torre** (terças e quintas), reserva **800 222 800** até às **15:00 do dia útil
  anterior**; 3,60 € por viagem (ida ou volta), bilhete a bordo; apeadeiros nas paragens de
  autocarro; município do Fundão/CIM BSE (`geral@cm-fundao.pt`, 275 779 060/275 779 079).
  Reverificado a 30/12/2026: página oficial mantém os dois circuitos e o telefone 800 222 800.
  **Sem GTFS/GTFS-Flex público**.

### Trancoso — Trancoso-SIM
- **Publicado 30/12/2026:** os 7 circuitos **regulares** do PDF oficial «Horários
  Trancoso-SIM 2026» (<https://www.cm-trancoso.pt/wp-content/uploads/2026/06/horarios-transp-Trancoso-Sim-2026.pdf>,
  15 páginas em imagem, SHA-256 `9b61c4455a62f5ca41c37ef38b8369c93b6569dd7aa11ea03cb5bd49b337a973`,
  ligado em <https://www.cm-trancoso.pt/municipio/transportes-trancoso-sim>) foram
  convertidos no feed pessoal não oficial **`gtfs/trancoso-sim/`**: Sebadelhe (2.ª),
  Guilheiro e Aldeia Nova (3.ª), Póvoa do Concelho / Vila Franca das Naves (4.ª), Ribeira
  do Freixo (5.ª), Vilares (6.ª) e A do Cavalo «Mercado em Trancoso» (6.ª); **7 rotas, 14
  viagens, 80 paragens, 295 `stop_times`, 14 shapes OSRM aproximados**, 0 erros MobilityData
  9.0.1 (`-c PT`), sem licença aberta declarada.
- **A pedido (fora do feed):** paragens assinaladas «(a pedido)» no PDF (Montes, Benvende
  na volta, Barrocal, Dominga Chã, Vale Mouro, Falachos, São Martinho, Avelal, Freixial) e
  o circuito inteiramente a pedido **Vila Franca das Naves ↔ Trancoso** (ida 6ª/5ª véspera
  de feriado e domingos/feriados; volta domingos/2ªs se feriado), com horários listados no
  README do feed. A página confirma que «o modo de agendamento apenas está disponível para
  os percursos a pedido». As carreiras regionais Trancoso estão em `transdev-bse`.
  Contactos: Transdev Interior 232 319 100; 271 829 120 (CM) e 271 813 259 (Central de
  Camionagem); `geral@cm-trancoso.pt` (271 812 189 é fax, não contacto de reservas).
  **Sem GTFS/GTFS-Flex oficial** — falta GTFS-Flex/booking rules para o serviço a pedido.

### Pinhel — Siga o Falcão
- **Reverificação 30/12/2026:** página oficial <https://www.cm-pinhel.pt/viver-pinhel/siga-falcao/>
  com os cinco circuitos regulares (2.ª a 6.ª feira, 0,50 € por viagem; PDF «Circuitos
  Semanais» de 2019, ainda o ligado) e o circuito a pedido Pinhel ↔ Vila Franca das
  Naves/Comboio (PDF out/2026). Só as paragens marcadas com «olho» no PDF e o circuito do
  comboio exigem reserva; contacto de reservas **271 410 115 / 914 844 112** (C.M. de
  Pinhel, 09:00–12:30 / 14:00–17:00; número geral 271 410 000, `cm-pinhel@cm-pinhel.pt`).
  Os **5 circuitos regulares** foram convertidos no feed pessoal não oficial
  **`gtfs/pinhel-siga-o-falcao/`** (62 paragens regulares, 10 viagens, 0 erros MobilityData
  9.0.1; paragens a pedido e circuito do comboio excluídos e listados no README). Sem licença
  aberta declarada.

### Guarda — transporte flexível
- Referido em `gtfs/beira-interior-urbanos/README.md`; circuitos a pedido (Aldeia do Bispo,
  Aldeia Viçosa, Amoreiras, Avelãs da Ribeira, Castanheira, Codeceiro e Vila Fernando) com
  documentos em <https://transportes.mun-guarda.pt/Documentos> (PDFs «Transporte Publico
  Flexivel — Circuito …», com data 15/10/2025), fora do feed urbano `guarda-stug`.
  Reverificado a 30/12/2026. **Sem GTFS/GTFS-Flex público**.

### CIM Viseu Dão Lafões — IR e VIR
- **Site oficial:** <https://irevir.cimvdl.pt/> (modalidades, municípios, operadores, tarifas,
  perguntas frequentes, Regulamento n.º 889/2025 em `/regulamento`). Municípios: Aguiar da
  Beira, Carregal do Sal, Castro Daire, Mangualde, Nelas, Oliveira de Frades, Penalva do
  Castelo, Santa Comba Dão, São Pedro do Sul, Sátão, Tondela, Vila Nova de Paiva, Viseu e
  Vouzela (14).
- **Condições:** serviço em táxi (cerca de 120 táxis em 2026), preço equivalente a bilhete de
  autocarro; **4 modalidades**: Municipal (ligação localidade–sede de concelho; ida para
  chegada às 08:30/13:30, volta da sede às 12:30/17:30), Intermunicipal (entre sedes de
  concelho; ida 08:35/13:35, volta com chegada às 12:20/17:20), Ligação ao Comboio (06:00–22:00
  dias úteis, horário combinado com o comboio) e Ligação ao Aeródromo de Viseu (06:00–22:00
  dias úteis). Reserva gratuita **800 10 20 30**, dias úteis 09:00–13:00 e 14:00–17:00, até às
  **12:00 do dia útil anterior**; só há serviço se reservado e nas paragens com reserva.
  CIM VDL: secretariado@cimvdl.pt, +351 232 812 156; Regulamento n.º 889/2025 em
  <https://irevir.cimvdl.pt/regulamento/>. Reverificado a 30/12/2026: site e regulamento
  continuam acessíveis, reservas 800 10 20 30. **Sem GTFS/GTFS-Flex público** — o site
  descreve horários fixos/indicativos por modalidade, mas não publica paragens/horários em
  ficheiro aberto.

## Verificações feitas / resultado
- **Reverificação final de 30/12/2026 (todos os portais oficiais, 20 URLs):** todos
  responderam 200; nenhum publica GTFS, GTFS-Flex, JSON ou API de rede para estes serviços
  (só HTML, PDFs/imagens, plataformas de reserva autenticadas ou ArcGIS Experience).
  - **NAP Portugal (IMT):** pesquisa completa `POST MultimodalSupplies/Search` — **241
    registos**; não há nenhum GTFS-Flex nem feed destes serviços flexíveis (só os GTFS
    regulares habituais e registos STePP antigos).
  - **Mobility Database (`feeds_v2.csv` actualizado a 30/12/2026):** 8 206 linhas; nenhum
    feed GTFS/GTFS-Flex destes serviços (os únicos PT ligados a Portugal são Carris, CP,
    Metro, Carris Metropolitana, TUB, TCB, Fertagus, MTS, Transtejo, Cascais, Funchal, SIGA,
    RMTEJO II, RDL, AUTNA, VAMUS/urbanos algarvios, etc.).
  - **Transitous (`feeds/pt.json`, 29 fontes):** nenhum serviço flexível destes; só redes
    regulares/atlas (Barreiro, Braga, Autna, Metro Sul do Tejo, etc.).
  - **dados.gov.pt:** o endpoint CKAN testado devolveu 404; não foi usado como prova de
    ausência (o NAP e o MDB acima são a verificação canónica).
- **Fontes novas/actualizadas nesta reverificação:** Trancoso (PDF 2026 com horários
  regulares + paragens a pedido), Pinhel (contacto de reservas 914 844 112 + feed pessoal
  dos 5 circuitos regulares), CIMLT (email/telefone e Anexo IV/V de Alpiarça), CIMAC (tel.
  266 749 425), CIMBAL (páginas/PDFs de circuitos e tel. 284 310 160), CIMBB (folhetos do
  eixo Penamacor), Guarda (PDFs dos 7 circuitos em `/Documentos`) e CIM VDL (`/regulamento`).
- **Conclusão:** destes serviços, os únicos com horários regulares públicos verificáveis são
  **Pinhel (5 circuitos regulares — publicado em `gtfs/pinhel-siga-o-falcao/`)** e
  **Trancoso-SIM (7 circuitos regulares do PDF 2026 — publicado em `gtfs/trancoso-sim/`;
  paragens «(a pedido)» e circuito Vila Franca das Naves fora)**. Todos os restantes são só
  reserva/a pedido (incluindo o USO/Alpiarça, LINIS, MOBBI, Mobiflex.BSE, Guarda,
  CIM VDL IR/VIR e o TPF-AC/TAAPedido) e ficam documentados aqui sem feed.
- **Pedidos a fazer:** às autoridades (CIMAC, CIMLT, CIMAA, CIMBAL, CIMBB, CIM VDL,
  municípios do Fundão/Trancoso/Pinhel/Guarda) para disponibilizar GTFS-Flex (zonas, paragens,
  horários indicativos e regras de reserva) com licença aberta, ou pelo menos uma lista
  estruturada de paragens/horários; ver rascunho em `gtfs/beira-interior-urbanos/README.md`
  (adaptar por autoridade).
