# Transporte público flexível / a pedido em Portugal — camada informativa (sem feeds GTFS)

Estado verificado a **30/12/2026**. Esta pasta **não tem zip nem feed**: reúne os serviços
de transporte público **flexível/a pedido** das autoridades de transporte portuguesas que
foram verificados (portais, regulamentos, PDFs, NAP/Mobility Database, plataformas) e que
**não têm horários regulares públicos em formato GTFS/GTFS-Flex** utilizável.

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
| **TPF-AC** | CIMAC — Alentejo Central (Borba, Estremoz, Évora, Montemor-o-Novo, Mourão, Vendas Novas, Vila Viçosa) | Táxi/veículo ligeiro; paragens e horários definidos na plataforma | 300 079 000 ou plataforma até às 12:00 do dia útil anterior | CIMAC 266 749 420 · geral@cimac.pt · transporte.flexivel@cimac.pt | Não (a rede **regular TPAC** está em `gtfs/tpac/`) |
| **USO** | CIMLT — Lezíria do Tejo (11 municípios: Almeirim, Alpiarça, Azambuja, Benavente, Cartaxo, Chamusca, Coruche, Golegã, Rio Maior, Salvaterra de Magos, Santarém) | Táxi; circuitos pré-definidos, só realizados com reserva | 800 104 200, dias úteis 09:00–12:30, até ao dia útil anterior | CIMLT · <https://cimlt.eu> | Não (Regulamento n.º 986/2025, Anexos IV/V em PDF) |
| **TAAPedido** | CIMAA — Alto Alentejo (Arronches, Avis, Campo Maior, Castelo de Vide, Elvas, Fronteira desde 4 jan 2027, Gavião, Marvão, Monforte, Sousel) | Táxi; circuitos municipais/intermunicipais pré-definidos, só com reserva | 800 500 506, dias úteis 09:00–13:00 / 14:00–17:00, até às 15:00 do dia útil anterior | CIMAA 245 301 440 · geral@cimaa.pt · <https://www.cimaa.pt/taa-pedido-transporte-flexivel-no-alto-alentejo/> | Não (horários/percursos na plataforma ArcGIS e PDFs municipais) |
| **LINIS** | CIMBAL — Baixo Alentejo (13 municípios) | Táxi com dístico; circuitos municipais, intermunicipais, inter-regionais e circuito Hospital de Beja | 300 079 000 (gratuito), dias úteis 09:00–12:30 / 14:00–18:00, até às 12:00 do dia útil anterior | CIMBAL · autoridade.transportes@cimbal.org.pt · <https://linis-transportes.pt/> | Não (PDFs de circuitos no site; regulamento/edital) |
| **MOBBI** | CIMBB — Beira Baixa (Castelo Branco, Idanha-a-Nova, Oleiros, Penamacor, Proença-a-Nova, Sertã, Vila de Rei, Vila Velha de Ródão) | Táxi/veículo flexível; eixos Idanha-a-Nova–Castelo Branco, Proença-a-Nova–Vila Velha de Ródão, Penamacor | 800 502 502, dias úteis 09:00–12:30 / 14:00–15:00; plataforma <https://flexivel.cimbeirabaixa.pt/> | CIMBB 272 342 540 | Não (ver `gtfs/beira-baixa-flexivel/README.md`) |
| **Mobiflex.BSE** | Município do Fundão / CIM Beiras e Serra da Estrela | Transporte a pedido; 2 circuitos piloto (Vale d'Urso, Quintas da Torre) | 800 222 800 até às 15:00 do dia útil anterior | Câmara Municipal do Fundão 275 779 060 / 275 779 079 · geral@cm-fundao.pt | Não (ver `gtfs/beira-interior-urbanos/README.md`) |
| **Trancoso-SIM** | Município de Trancoso (operador Transdev Interior) | Flexível/a pedido; percursos por dia da semana, parte só por marcação | 271 829 120 (CM) / 271 813 259 (Central de Camionagem) | Transdev Interior 232 319 100 · geral@cm-trancoso.pt | Não (PDF de horários 2023-2024) |
| **Siga o Falcão** | Município de Pinhel | 5 circuitos semanais + transporte a pedido (inclui ligação Vila Franca das Naves/Comboio) | Reservas até 12:00 de sexta (ou domingo, conforme o sentido) para a ligação a Vila Franca das Naves | cm-pinhel@cm-pinhel.pt · 271 410 000 / 271 410 115 | Não (PDFs/imagens) |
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
  `transporte.flexivel@cimac.pt`, geral `geral@cimac.pt`, tel. 266 749 420. **Sem GTFS/GTFS-Flex
  público** (a plataforma de reservas exige autenticação; o relatório de 2025 refere que a CIMAC
  transformou apenas a rede **regular TPAC** em GTFS para o Google Maps).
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
  Anexo IV as paragens e no Anexo V os horários por circuito (todos os dias úteis, alguns
  sábados/domingos e 3.º domingo do mês para o mercado de Marinhais). **Sem GTFS/GTFS-Flex
  público**; são PDFs/regulamento, não feed.

### CIMAA — TAAPedido (Alto Alentejo)
- **Página oficial:** <https://www.cimaa.pt/taa-pedido-transporte-flexivel-no-alto-alentejo/>
  e <https://www.cimaa.pt/areas-de-intervencao/mobilidade-e-transportes/>; horários,
  tarifas e percursos na plataforma ArcGIS Experience
  <https://experience.arcgis.com/experience/e5352c8b4cdd4d2e8269ddedc5f858f8> (a mesma página
  liga também a experiência `c1d2a736…`). PDFs por circuito em vários municípios (ex.:
  Arronches, Gavião, Castelo de Vide, Fronteira).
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
  circuito Hospital de Beja, com PDFs por circuito no site (ex.:
  `/uploads/Transportes/Linis/circuitoaljustrel_1.pdf?file=…`). O período experimental inicial
  de 6 meses (início 1 abr 2026) tinha viagens gratuitas; depois aplica-se tarifa social (ver
  `linis-transportes.pt`). **Sem GTFS/GTFS-Flex público** — os PDFs/horários são indicativos
  e dependem de reserva.

### CIMBB — MOBBI (Beira Baixa)
- Ver detalhe em `gtfs/beira-baixa-flexivel/README.md`: reserva `800 502 502` (dias úteis
  09:00–12:30 / 14:00–15:00) ou <https://flexivel.cimbeirabaixa.pt/> até ao dia útil anterior;
  confirmação até às 17:30; eixos Idanha-a-Nova–Castelo Branco, Proença-a-Nova–Vila Velha de
  Ródão e Penamacor; tarifa igual ao transporte regular; CIMBB 272 342 540. **Sem GTFS/GTFS-Flex
  público**.

### Fundão — Mobiflex.BSE
- Ver `gtfs/beira-interior-urbanos/README.md`: circuitos **Vale d'Urso** (segundas e quartas) e
  **Quintas da Torre** (terças e quintas), reserva **800 222 800** até às **15:00 do dia útil
  anterior**; 3,60 € por viagem (ida ou volta), bilhete a bordo; apeadeiros nas paragens de
  autocarro; município do Fundão/CIM BSE (`geral@cm-fundao.pt`, 275 779 060/275 779 079).
  **Sem GTFS/GTFS-Flex público**.

### Trancoso — Trancoso-SIM
- Ver `gtfs/beira-interior-urbanos/README.md`: serviço municipal flexível, operador **Transdev
  Interior** (232 319 100); tarifa 0,50 € (centro urbano) / 1 € (restantes); a pedido através de
  271 829 120 (CM) ou 271 813 259 (Central de Camionagem); horários PDF 2023-2024; as carreiras
  regionais Trancoso estão em `transdev-bse`. **Sem GTFS/GTFS-Flex público**.

### Pinhel — Siga o Falcão
- Ver `gtfs/beira-interior-urbanos/README.md`: cinco circuitos semanais + transporte a pedido;
  0,50 € por viagem; ligação a Vila Franca das Naves/Comboio (PDF de 2026) com reserva até às
  12:00 de sexta-feira (ou domingo, conforme o sentido); sem reservas o transporte não é
  efectuado; `cm-pinhel@cm-pinhel.pt`, 271 410 000 / 271 410 115. **Sem GTFS/GTFS-Flex público**.

### Guarda — transporte flexível
- Referido em `gtfs/beira-interior-urbanos/README.md`; circuitos a pedido (Aldeia do Bispo,
  Aldeia Viçosa, Amoreiras, Avelãs da Ribeira, Castanheira, Codeceiro e Vila Fernando) com
  documentos em <https://transportes.mun-guarda.pt/Documentos>, fora do feed urbano
  `guarda-stug`. **Sem GTFS/GTFS-Flex público**.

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
  CIM VDL: secretariado@cimvdl.pt, +351 232 812 156. **Sem GTFS/GTFS-Flex público** — o site
  descreve horários fixos/indicativos por modalidade, mas não publica paragens/horários em
  ficheiro aberto.

## Verificações feitas / resultado
- **NAP Portugal / Mobility Database (`feeds_v2.csv`, 30/12/2026) / Transitland:** não foi
  encontrado nenhum feed GTFS ou GTFS-Flex destes serviços flexíveis; no MDB só existem os
  feeds regulares (TAA, AVEROMAR, TRIMBAL, etc.) e os antigos/actuais da Transtejo.
- Portais das autoridades: só PDFs/regulamentos/páginas dinâmicas ou plataformas de reserva
  autenticadas; não há exportação GTFS/GTFS-Flex pública.
- **Pedidos a fazer:** às autoridades (CIMAC, CIMLT, CIMAA, CIMBAL, CIMBB, CIM VDL,
  municípios do Fundão/Trancoso/Pinhel/Guarda) para disponibilizar GTFS-Flex (zonas, paragens,
  horários indicativos e regras de reserva) com licença aberta, ou pelo menos uma lista
  estruturada de paragens/horários; ver rascunho em `gtfs/beira-interior-urbanos/README.md`
  (adaptar por autoridade).
