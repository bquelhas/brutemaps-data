# Barraqueiro Oeste — verificação 30/12/2026 (interurbano convertido em `../barraqueiro-oeste-interurbano/`)

**Estado atual:** as carreiras interurbanas (48 rotas, 578 viagens, 0 erros MobilityData)
foram convertidas a partir dos PDFs em **`../barraqueiro-oeste-interurbano/`** (recolha
pessoal não oficial, sem licença aberta declarada). O TUT já estava em `../oeste-urbanas/`.
A nota abaixo mantém a verificação original das fontes e o pedido de licença.

A **Barraqueiro Oeste, Lda.** (`https://barraqueiro-oeste.pt/`) opera as carreiras
interurbanas e escolares de Torres Vedras e o **TUT — Transportes Urbanos de Torres
Vedras** (concessão municipal). A 30/12/2026 foram verificadas as fontes oficiais:

- **Página de horários em PDF:** `https://barraqueiro-oeste.pt/horarios-em-pdf/`
  — 41 PDFs únicos (alguns com várias carreiras no mesmo PDF, ~50 carreiras
  listadas: 204/240, 221, 241–244, 700–703, 705/706/735, 708–711,
  713–717/733/734, 718, 720, 722–724, 728, 731, 732, 746/747, 750–754, 760, 763,
  765–770 e TUT 794–799), datados de out/nov/dez 2026 (ex.: 244.pdf de 16/12/2026,
  `Em vigor desde 05/01/2026` na 794).
- **TUT (urbano de Torres Vedras):** 5 linhas regulares — 794 Catefica (Linha
  Roxa), 796 Paúl (Verde), 797 Sarge (Vermelha), 798 Serra da Vila (Amarela) e
  799 Hilarião (Azul) — **já convertidas no feed `../oeste-urbanas/`** (5 rotas,
  29 paragens, 119 viagens, 959 `stop_times`, 0 erros MobilityData). A 795
  (TUT Praia 2026, Praia Azul–Vimeiro) só vigorou de 01/07 a 06/09/2026 e está
  expirada; não há PDF 2027. A página do município refere 5 percursos “azul,
  amarela, verde, vermelha e branca”, mas o PDF atual da 794 chama-lhe “Roxa”.
- **Pesquisa/API:** o antigo motor `barraqueiro-oeste.pt/barraqueirooeste/
  horarios_local.aspx?StopId=1720` (indicado na página da Câmara de Torres Vedras)
  devolve 404 no site novo; a nova página remete para PDFs e para a app MyBO. O
  endpoint `https://myinfo.4cloud.pt/IP/MotorBusca/BarraqueiroOeste/` responde
  **403 (Cloudflare)** a pedidos automatizados. Não foi encontrado GTFS nem API
  pública estável.
- **Servidor OesteCIM:** `https://transportes.oestecim.pt/` devolve a página
  padrão do IIS (sem índice nem ficheiros públicos); `api.oestecim.pt` tem os
  contratos interadministrativos da Autoridade de Transportes, não horários.

## Porque não há `barraqueiro-oeste.zip`

1. **Licença incerta:** nenhuma das fontes declara licença aberta (ao contrário do
   antigo GTFS CC0-1.0 da RDO). Os PDFs são informação pública ao passageiro, mas
   os direitos continuam dos titulares.
2. **Estrutura heterogénea:** os PDFs interurbanos misturam várias carreiras por
   página (ex.: 708.pdf tem 708/709/710/711 em duas tabelas laterais), com códigos
   de serviço (anual/escolar, dias úteis/sábado, “APECI”, “AEO”, etc.) e paragens
   apenas nas listas de bullets. Uma conversão automática sem curadoria caso a caso
   arrisca horários errados; foi decidido não publicar um feed incompleto ou
   aproximado.
3. **Rede RDO/Rocaldas não é duplicada:** `../rdo-oeste/` cobre a Rodoviária do
   Oeste; o TUT urbano está em `../oeste-urbanas/`.

## Pedido preparado (para enviar a OesteCIM / AMO / RDO / Barraqueiro Oeste)

> **Assunto: GTFS estático oficial e autorização de utilização — Barraqueiro Oeste / TUT**
>
> Bom dia,
>
> Encontrei os horários atuais da Barraqueiro Oeste e do TUT publicados em
> https://barraqueiro-oeste.pt/horarios-em-pdf/ (41 PDFs, out–dez 2026) e, no caso
> do TUT, no sítio da Câmara Municipal de Torres Vedras. Para integrar a rede em
> aplicações de mobilidade com dados abertos, venho pedir:
>
> 1. Um **GTFS estático oficial** (ou os ficheiros-fonte: linhas, paragens com
>    coordenadas, horários e calendários/validades) da rede interurbana e do TUT;
> 2. Confirmação da **licença de reutilização** (idealmente CC BY 4.0 ou ODbL) ou
>    autorização escrita para publicar um GTFS pessoal não oficial derivado dos
>    PDFs, com atribuição à Barraqueiro Oeste/OesteCIM;
> 3. A indicação da entidade responsável pela atualização (OesteCIM, Barraqueiro
>    Oeste ou RDO/TRENMO) e a periodicidade prevista.
>
> Com os melhores cumprimentos,
> [nome / contacto]

Contactos públicos: Barraqueiro Oeste — `barraqueiro.oeste@rodest.pt`
(contact center 261 910 380, indicado nos PDFs); Câmara Municipal de Torres Vedras
— `mobilidade@promotorres.pt`; OesteCIM — Autoridade de Transportes
(`https://www.oestecim.pt/372/autoridade-de-transportes`).

Ver também: `../oeste-urbanas/README.md` (TUT), `../boa-viagem/README.md`,
`../rocaldas/README.md`.
