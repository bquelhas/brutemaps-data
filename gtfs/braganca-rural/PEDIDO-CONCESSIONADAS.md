# Pedido de dados — 12 linhas concessionadas Rodonorte / Inter 2000 (concelho de Bragança)

Estado em **30/12/2026**: das concessões municipais de Bragança, **7 linhas da
Rodonorte** foram convertidas no feed pessoal não oficial
`../braganca-concessionadas/braganca-concessionadas.zip` (C_3003 Zoio, C_3004
Quintanilha, C_3005 Guadramil, C_3007 Calvelhe, C_3008 Izeda, C_3010 Veigas,
C_3030 Freixedelo; páginas atuais do myinfo/Rodonorte, obtidas em 30/12/2026;
0 erros MobilityData). **As 4 linhas da Inter 2000 continuam sem horário atual
(2026/2027) público e verificável** — não foi publicado feed para elas.

## 1. O que já se sabe das 4 linhas da Inter 2000

As atas da Câmara Municipal de Bragança de **23/01/2026** e **13/11/2026**
confirmam que a Inter 2000 explora **4 concessões/linhas** no concelho, com
autorização provisória do IMT e acordo de compensação válido até **30/06/2027**
(prorrogável):

| Alvará | Carreira (CM/STePP) | ID rota STePP | Observações |
|---|---|---|---|
| 6752 | Pereiros – S. C. Rossas (Rossas) | `23845` (`008900001B`) | Pereiros–Rebordaínhos–Quinta de Arufe/Vila Boa–Rossas |
| 7277 | Pinela – Izeda | `23843` (`008900003B`) | Pinela–Vila Boa–Carçãozinho–Freixeda–Salsas–Vale de Nogueira–(Salsas)–Serapicos–Calvelhe–Izeda |
| 6750 | Lanção – Sortes (cruzamento) | `23844` (`008900002B`) | Lanção–Viduedo–Sortes; a tabela tarifária de 2024 distingue também «Cruz. de Sortes», que não aparece como paragem própria na STePP |
| 7805 | Freixedelo – Izeda | `23842` (`008900004B`) | Freixedelo–Grijó de Parada–Carocedo–Faílde–Paredes–Parada–Coelhoso–Paradinha Nova–Paradinha Velha–Calvelhe–Izeda |

- **Relatório anual 2024 da CM Bragança** (informação mínima Reg. 1370/2007 /
  Reg. 430/2019, anexo da Inter 2000, PDF digitalizado de 28 páginas; OCR/leitura
  em 30/12/2026):
  `https://www.cm-braganca.pt/cmbraganca2020/uploads/writer_file/document/12071/anexo_informacao_minima_relatorio_anual_2024_mb.pdf`
  — indica **4 linhas / 97 km**, serviço de segunda a sexta (média diária nos
  fins de semana e feriados não aplicável) e contém as **tabelas tarifárias
  em vigor desde 01/01/2024 e 01/04/2024**, com as localidades/paragens de cada
  carreira, mas **não contém horários**.
- **Atas de 2026**:
  - `https://www.cm-braganca.pt/cmbraganca2020/uploads/document/file/5691/ata_da_ro_de_23_01_2026_anonimizado.pdf`
    (ponto 13: atualização tarifária 2026 da Inter 2000; ponto 14: renovação da
    autorização provisória/acordo, 01/07/2025–30/06/2026, com exceção dos
    circuitos em férias escolares assegurados por carreiras intermunicipais).
  - `https://www.cm-braganca.pt/cmbraganca2020/uploads/document/file/6120/ata_da_ro_de_13_11_2026_ocultado.pdf`
    (ponto 25: renovação 01/07/2026–30/06/2027; compensação de 158,43 €/dia
    escolar/concessão; gratuitidade para Cartão de Munícipe a partir de
    01/12/2026; mantêm-se as 4 carreiras com os alvarás 6752, 7277, 6750 e 7805).
  - Edital n.º 103/2026 (publicitação das deliberações de 23/01/2026):
    `https://www.cm-braganca.pt/cmbraganca2020/uploads/document/file/5679/edital_n_o_103_2025_publicidade_deliberacoes_minuta_rc23_01_2026.pdf`
- **STePP público (IMT, WebSIG/ArcGIS REST)** — consulta em 30/12/2026:
  `https://www.sig.stepp.pt/arcgis/rest/services/stepp_rodoviario_regular/websig/MapServer`
  (camadas `0 stops`, `1 segments`, `2 operators`, `3 routes`, `6 route_schedule`).
  O operador `id_opr=123` («Inter 2000 - Transportes de Passageiros, Ldª.») tem
  as 4 rotas `23842`–`23845` como **`Validado`**, autoridade `BRAGANÇA`, com
  **56 linhas de paragens** (ida/volta; 26 `idparagem` / 25 designações
  distintas, algumas partilhadas entre rotas) e **48 segmentos** com tempos
  médios/mínimos/máximos e geometria.
  É a única fonte oficial encontrada com coordenadas e sequência de paragens.
  **Limitação crítica:** a camada `route_schedule` tem 24 registos para estas
  4 rotas, todos com **`anofrequencia=2015`** (períodos de 2015; inclui
  «Dias Uteis - Periodo escolar» e «Periodo de férias»). A camada pública tem
  registos de 2026 e 2027 de outros operadores, pelo que os dados da Inter 2000
  estão manifestamente desatualizados no STePP; além disso, o modelo atual
  (atas de 2026) só prevê serviço em dias escolares e substitui-o por linhas
  intermunicipais nas férias escolares. **Os horários de 2015 não foram
  convertidos nem usados como se fossem atuais.**
- **NAP / IMT — ficha STePP da Inter 2000 (ID 69)**, consultada em 30/12/2026
  via catálogo multimodal `https://nap-portugal.imt-ip.pt/nap/multimodal`
  (API pública `https://nap-portugal.imt-ip.pt/API/api/MultimodalSupplies/69`):
  nome «STePP - Inter 2000 - Transportes de Passageiros, Ldª.», datado de
  **02/02/2023**, validade declarada **01/01/2023–30/06/2023**, formato
  OpenFileGDB, atualização «até cada 6 meses», com ligação de descarga
  `https://www.imt-ip.pt/sites/IMTT/Portugues/Planeamento/CooperacaoInternacional/ProgramasProjectosEuropeus/Documents/Dados%20multimodais/Ano%202023/Inter%202000.zip`
  (a descarga direta está protegida por Incapsula/bot protection a partir de
  scripts; não foi possível inspecionar o GDB). É também um snapshot antigo
  (2023), não 2026/2027.
- **Outros canais verificados em 30/12/2026 (sem horários atuais das 4 linhas):**
  - Câmara Municipal: página «Autocarros»
    `https://www.cm-braganca.pt/servicos-e-informacoes/logistica-e-mobilidade/mobilidade/autocarros`
    (atualizada 24/07/2026) só lista contactos; a ficha «Inter 2000»
    `https://www.cm-braganca.pt/servicos/logistica-e-mobilidade/mobilidade/autocarros/poi/inter-2000`
    (atualizada 10/07/2014) dá telefone 273 333 702 e morada Rua Dr. Francisco
    Felgueiras, 6; a página STUB
    `https://www.cm-braganca.pt/servicos-e-informacoes/logistica-e-mobilidade/mobilidade/stub-servico-de-transportes-urbanos-de-braganca`
    (atualizada 24/11/2026) só publica horários STUB (`document/11945/a1_2.pdf`)
    e o relatório anual 2024; a página CIM TTM
    `https://www.cm-braganca.pt/servicos/logistica-e-mobilidade/mobilidade/terras-de-tras-os-montes-servico-publico-de-transporte`
    (atualizada 24/07/2026) publica os PDFs intermunicipais 2026/27
    (`document/11946`–`11950`), não as 4 carreiras Inter 2000.
  - **Documento 8719 da CM**: o arquivo.pt só tem
    `cmbraganca2020/uploads/writer_file/document/8719/r7_braganca_portelo.pdf`
    (horário STUB rural **R7** Bragança–Portelo, 2020-09-14, várias capturas
    2020–2025), **não** um PDF da Inter 2000. A URL
    `.../8719/horarios_inter2000.pdf` devolve 404; não há captura arquivada.
  - Site português `inter2000.pt`: `http://www.inter2000.pt/` responde «Site en
    construction» (parque OVH; HTTPS sem resposta); sem capturas no arquivo.pt
    nem no Common Crawl consultado. O site do parceiro francês
    `https://www.inter2000-autocar.fr/ligne-france-portugal` e a bilheteira
    `https://inter2000-tickets.ticketcloud.app/` só têm a linha internacional
    semanal Paris/Colombes–Portugal (com paragens em Bragança, Rossas, Izeda,
    Santa Comba de Rossas), não as carreiras municipais.
  - Agregadores: Moovit/Transitrun listam linhas C_3006–C_3030 da Rodonorte
    (p. ex. C_3008 Bragança–Izeda), mas não as 4 carreiras Inter 2000;
    CheckMyBus/Busbud/Bookaway/12Go/obilet/Wanderu só mostram rotas
    internacionais da Inter 2000. Não foram usados para GTFS.
  - `myinfo.4cloud.pt/IP/MotorBusca/` (onde está a Rodonorte, 403 Cloudflare):
    o arquivo.pt só tem inquilinos BarraqueiroOeste, BoaViagem, Mafrense, Mare,
    Ribatejana e RLisboa; não há inquilino Inter 2000 identificado.
  - Wayback Machine: o pedido CDX foi limitado por HTTP 429 em 30/12/2026; a
    ligação direta ao PDF 404 não tem captura.
  - PMUS de Bragança (2026-09-22, `document/12016/...fase_3_4.pdf`) não refere
    a Inter 2000; «Terras de Trás-os-Montes – Serviço Público de Transporte»
    (CIM TTM, desde 03/08/2026, horários escolares desde 14/09/2026) não inclui
    estas 4 carreiras municipais (só as intermunicipais que as substituem nas
    férias escolares).

## 2. O que falta para converter em GTFS

1. **Horário atual (2026/2027) das 4 linhas**: partidas/chegadas por paragem,
   por sentido (ida/volta), com dias de funcionamento e **calendário escolar
   2026/27 e 2027/28**; confirmar se são só dias letivos e que serviços são
   assegurados nas férias letivas pelas carreiras intermunicipais CIM TTM.
2. Confirmar as paragens atuais (incluindo «Cruz. de Sortes» e eventuais
   paragens escolares) e se a sequência da STePP (2015) ainda é a praticada.
3. Licença/atribuição para reutilização dos horários; se existir, GTFS ou PDF
   oficial em vigor.
4. Contactos atualizados: ver abaixo.

## 3. Pedido a enviar (Câmara Municipal de Bragança + Inter 2000)

**Assunto:** Pedido de dados (GTFS ou PDFs atualizados) das 12 linhas
concessionadas do concelho de Bragança — Rodonorte e Inter 2000

**Texto:**

> Bom dia,
>
> No âmbito de um projeto pessoal de informação ao passageiro (mapas/GTFS não
> oficiais, sem fins comerciais), venho solicitar os dados atualizados das 12
> linhas de transporte público concessionadas no concelho de Bragança operadas
> pela Rodonorte e pela Inter 2000, mencionadas na notícia municipal de
> 13/11/2026 e nas atas de 23/01/2026 e 13/11/2026.
>
> Em concreto, para as **4 carreiras da Inter 2000** (Pereiros–S. C. Rossas,
> alvará 6752; Pinela–Izeda, alvará 7277; Lanção–Sortes, alvará 6750;
> Freixedelo–Izeda, alvará 7805), agradecíamos:
> 1. o horário atualmente em vigor (2026/2027), com partidas/chegadas por
>    paragem e sentido, dias de funcionamento e calendário escolar;
> 2. o elenco completo das 12 carreiras (código, designação, operador,
>    percurso ida/volta, paragens);
> 3. a data de entrada em vigor e a janela de validade dos horários;
> 4. se existirem, o ficheiro GTFS (mesmo que parcial) ou os PDFs oficiais
>    atualmente em vigor, incluindo o anexo da autorização de exploração
>    provisória;
> 5. as coordenadas das paragens, se disponíveis;
> 6. as condições de licença/atribuição para reutilização dos horários.
>
> Nota: no STePP público apenas encontrámos registos de **2015** para estas
> 4 carreiras (e uma ficha NAP de 2023), pelo que não refletem o serviço atual.
>
> Contactos operadores: Rodonorte — geral@rodonorte.pt / 259 340 710
> (Bragança 273 300 183); Inter 2000 — inter2000@sapo.pt / 273 323 741 /
> 273 333 702 (Av. João da Cruz 158, Loja 3, 5300-178 Bragança).
> Câmara Municipal de Bragança — Mobilidade/STUB — 273 304 200 /
> cmb@cm-braganca.pt.
>
> Com os melhores cumprimentos.

## 4. Pedido ao IMT / STePP / AMT (atualização da fonte pública)

**Assunto:** STePP público — horários da Inter 2000 (Bragança) desatualizados
(2015) e ausência de dados 2026/2027

> Bom dia,
>
> Ao consultar o WebSIG público do STePP
> (`https://www.sig.stepp.pt/arcgis/rest/services/stepp_rodoviario_regular/websig/MapServer`),
> as 4 carreiras da Inter 2000 em Bragança (operador 123; rotas 23842–23845;
> alvarás 6752, 7277, 6750 e 7805) estão validadas, mas a camada
> `route_schedule` só tem registos com `anofrequencia=2015`. A ficha NAP ID 69
> tem um snapshot de 2023. Como a Câmara Municipal e a Inter 2000 mantêm estas
> carreiras em exploração provisória até 30/06/2027 (atas de 23/01/2026 e
> 13/11/2026), solicitamos que seja confirmado/atualizado o registo no STePP
> e, se possível, indicada a ligação aos dados públicos em vigor.
>
> Contactos: `stepp@imt-ip.pt` (IMT/STePP), `tsalgado@imt-ip.pt` (contacto NAP
> na ficha ID 69), Delegação Distrital de Viação de Bragança
> `ddv_braganca@imt-ip.pt` / `transportes-informacoes@imt-ip.pt`.
>
> Com os melhores cumprimentos.

## 5. O que já foi publicado (30/12/2026)

- **Rodonorte (7 linhas):** `gtfs/braganca-concessionadas/braganca-concessionadas.zip`
  (ver README e `raw/` dessa pasta). As 4 linhas da Inter 2000 continuam
  pendentes; não foi criado feed `braganca-inter2000` porque só existem
  horários históricos (STePP 2015 / snapshot NAP 2023), não atuais.
- **Restantes linhas do lote de 2020:** C_3006 Dine, C_3009 Miranda do Douro e
  C_3013 Vinhais/Penso não constam da lista atual do myinfo/Rodonorte (dez 2026)
  e não foram incluídas; confirmar se ainda existem e quem as opera.
- `gtfs-pt.json`, `build_boards.py` e boards não foram alterados (não há feed
  novo).

## 6. Ficheiros a anexar/guardar quando a resposta chegar

- PDFs ou GTFS oficiais recebidos em `raw/concessionadas/` (ou
  `raw/inter2000_stepp/` para a evidência pública recolhida)
- Atualizar `SOURCES.md` com data, remetente e SHA-256
- Só então completar `gtfs/braganca-concessionadas/` com as linhas da Inter 2000
  (e eventuais C_3006/C_3009/C_3013) com validação MobilityData `-c PT` 0 erros,
  ou publicar feed próprio `gtfs/braganca-inter2000/` com `gtfs-pt.json`,
  `build_boards.py`, board em `boards/` e `gtfs/README.md` atualizados.
