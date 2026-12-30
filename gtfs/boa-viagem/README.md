# Boa Viagem — verificação 30/12/2026 (interurbano convertido em `../boa-viagem-interurbano/`)

**Estado atual:** as 33 carreiras interurbanas/raster (746 viagens, 0 erros MobilityData;
inclui OCR das linhas 8 e 87) foram convertidas em **`../boa-viagem-interurbano/`** (recolha
pessoal não oficial, sem licença aberta declarada). As linhas urbanas 9 e 65 já estavam em
`../oeste-urbanas/`. A nota abaixo mantém a verificação original das fontes e o pedido de licença.

A **Boa Viagem, Lda.** (`https://boa-viagem.pt/`, contactos `boa.viagem@rodest.pt`,
263 730 500/530) opera carreiras urbanas, interurbanas e escolares em Alenquer,
Arruda dos Vinhos, Sobral de Monte Agraço, Carregado e ligações a Vila Franca de
Xira, Torres Vedras e Lisboa. A 30/12/2026 foram verificadas as fontes oficiais:

- **Página de horários em PDF:** `https://boa-viagem.pt/horarios-em-pdf/` — 35
  carreiras com PDF próprio (datas de upload jul–set/2026; ex.: linha 1 “Em vigor
  desde 2 de novembro de 2026”, linha 65 “15 de setembro de 2026”, linha 9 “22 de
  setembro de 2025”, linha 68 “7 de dezembro de 2026”).
- **Urbanas já convertidas no feed `../oeste-urbanas/`:**
  - **9 — TUC, Transporte Urbano do Carregado** (Alenquer): 60 viagens, 7 paragens,
    456 `stop_times`; PDF de 22/09/2025.
  - **65 — Sobral de Monte Agraço (circular via Braçal):** 9 viagens, 15 paragens,
    157 `stop_times`; PDF de 15/09/2026.
  Ambas validadas com 0 erros MobilityData em `../oeste-urbanas/`.
- **Interurbanas/rurais (31 PDFs de texto + 2 PDFs raster):** 1, 2, 5, 6, 7, 8
  (raster, escolas), 10, 13, 15, 17, 21, 22, 24, 25, 26, 28, 30, 33, 34, 50, 55,
  56, 57, 60, 61, 62, 64, 67, 68, 69, 87 (raster, Sobral–Lisboa via A8), 88, 97.
  Os PDFs de texto seguem o modelo `route_schedules` (tabelas com códigos A-U,
  E-U, FE-U, A-S, A-DF, E-4, E-6, E-2345, E-2356, E-46, etc.) e foram testados
  como extraíveis; 33 carreiras têm texto e 2 (8 e 87) são imagens impressas.
- **Pesquisa/API:** o antigo `boa-viagem.pt/boaviagem/homepage.aspx` devolve 404; o
  site novo remete para os PDFs e para a app MyBV; o endpoint
  `https://myinfo.4cloud.pt/IP/MotorBusca/BoaViagem/` responde **403 (Cloudflare)**.
  Não foi encontrado GTFS nem API pública estável. O servidor OesteCIM
  `https://transportes.oestecim.pt/` devolve a página padrão do IIS.

## Porque não há `boa-viagem.zip` (interurbano)

1. **Licença incerta:** nenhuma fonte declara licença aberta; os PDFs e horários
   são propriedade da Boa Viagem. Só o antigo GTFS da RDO (Transitland
   `f-e-rdoeste`, CC0-1.0, expirado a 31/12/2025) tinha licença declarada.
2. **Geocodificação e calendários escolares:** são 177 paragens distintas em vários
   concelhos, muitas rurais e com homónimos (ex.: `Arruda`, `Pederneira`,
   `Sapataria`, `Fetais`); uma geocodificação automática produziu correspondências
   erradas em vários casos e exige curadoria. Os códigos escolares (E-4, E-6,
   E-2345, E-2356, E-46, FE-U) exigem o calendário escolar oficial e decisão sobre
   feriados. Optou-se por não publicar um feed interurbano com erros de paragens;
   as duas linhas urbanas (9 TUC e 65 Sobral) estão em `../oeste-urbanas/`.
3. **Sem duplicação com `rdo-oeste`:** `rdo-oeste` é Rodoviária do Oeste (RDO);
   não inclui a Boa Viagem.

## Pedido preparado (para enviar a OesteCIM / AMO / RDO / Boa Viagem)

> **Assunto: GTFS estático oficial e autorização de utilização — Boa Viagem**
>
> Bom dia,
>
> Consultei os horários atuais da Boa Viagem publicados em
> https://boa-viagem.pt/horarios-em-pdf/ (35 carreiras, PDFs de 2026) e já
> converterei, para uso pessoal, as linhas urbanas 9 (TUC) e 65 (Sobral de Monte
> Agraço). Venho pedir:
>
> 1. Um **GTFS estático oficial** (ou os ficheiros-fonte: linhas, paragens com
>    coordenadas, horários e calendários/validades) da rede urbana, interurbana e
>    escolar;
> 2. Confirmação da **licença de reutilização** (idealmente CC BY 4.0 ou ODbL) ou
>    autorização escrita para publicar um GTFS pessoal não oficial derivado dos
>    PDFs, com atribuição à Boa Viagem/OesteCIM;
> 3. A indicação da entidade responsável pela atualização (Boa Viagem, OesteCIM,
>    RDO/TRENMO) e da periodicidade prevista.
>
> Com os melhores cumprimentos,
> [nome / contacto]

Ver também: `../barraqueiro-oeste/README.md`, `../rocaldas/README.md`,
`../oeste-urbanas/README.md`.
