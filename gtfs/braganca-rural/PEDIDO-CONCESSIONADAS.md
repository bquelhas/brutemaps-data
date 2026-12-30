# Pedido de dados — 12 linhas concessionadas Rodonorte / Inter 2000 (concelho de Bragança)

Estado em **30/12/2026**: das 12 linhas municipais concessionadas do concelho de
Bragança, **7 da Rodonorte foram agora convertidas** no feed pessoal não oficial
`../braganca-concessionadas/braganca-concessionadas.zip` (C_3003 Zoio, C_3004
Quintanilha, C_3005 Guadramil, C_3007 Calvelhe, C_3008 Izeda, C_3010 Veigas,
C_3030 Freixedelo; páginas atuais do myinfo/Rodonorte, obtidas em 30/12/2026;
0 erros MobilityData). **As restantes 5 (incluindo as 4 da Inter 2000) continuam
sem fonte atual verificável**:

As restantes linhas (nomeadamente as 4 da Inter 2000) **não têm horários atuais
publicados em formato aberto** num canal oficial verificável:

- A notícia oficial da Câmara Municipal de Bragança de 13/11/2026
  (`cm-braganca.pt/transparencia/comunicacao/noticias/arquivo/noticia/braganca-alarga-transportes-publicos-gratuitos-e-garante-igualdade-de-acesso-ao-servico-entre-aldeias`)
  confirma que existem **12 linhas** asseguradas pela **Rodonorte** e pela
  **Inter 2000** (44/45 localidades, 19 freguesias), mas a tabela publicada só
  nomeia 9 designações de linha: Bragança–Guadramil, Bragança–Quintanilha,
  Bragança–Izeda, Bragança–Freixedelo, Bragança–Zoio, Pinela–Izeda,
  Freixedelo–Izeda, Lanção–Sortes e Pereiros–Rossas. **Falta o elenco completo
  das 12 carreiras** (prováveis variantes/linhas escolares de Rodonorte em
  Bragança–Calvelhe e Bragança–Veigas, ou outras).
- O PDF oficial da Câmara
  `https://www.cm-braganca.pt/cmbraganca2020/uploads/writer_file/document/8720/horarios_rodonorte.pdf`
  tem horários **de setembro de 2020** (linhas C_3003 Zoio, C_3004 Quintanilha,
  C_3005 Guadramil, C_3006 Dine, C_3007 Calvelhe, C_3008 Izeda, C_3009 Miranda
  do Douro, C_3010 Veigas, C_3013 Vinhais/Penso, C_3030 Freixedelo). É antigo e
  inclui linhas que hoje estão na CIM TTM; **não foi convertido** para GTFS por
  não ser possível confirmar vigência em 2026/2027. O PDF de 2020 da Inter 2000
  (`.../document/8719/horarios_inter2000.pdf`) já não existe no servidor (404).
- O relatório anual de 2023 da Câmara
  (`.../document/10691/anexo_informacao_minima_relatorio_anual_2023_mb.pdf`)
  inclui tabelas tarifárias de 01/01/2024 para: Freixedelo–Izeda,
  Pinela–Izeda, Pereiros–Santa Comba de Rossas (cruzamento) e Lanção–Sortes
  (cruzamento), mas não horários.
- O motor de horários da Rodonorte (`myinfo.4cloud.pt/IP/MotorBusca/rodonorte/`)
  está protegido por Cloudflare (HTTP 403 a partir desta máquina) e o site
  `rodonorte.pt` só publica a rede CIM TTM (Rodonorte Terras de Trás-os-Montes),
  não as carreiras municipais concessionadas de Bragança.
- Agregadores terceiros (Moovit/transitrun/transitrun.com) mostram C-3003,
  C-3004 e C-3005, mas não são fonte oficial nem cobrem as 12 linhas; não foram
  usados para GTFS.

## Pedido a enviar (Câmara Municipal de Bragança + Rodonorte + Inter 2000)

**Assunto:** Pedido de dados (GTFS ou PDFs atualizados) das 12 linhas
concessionadas do concelho de Bragança — Rodonorte e Inter 2000

**Texto:**

> Bom dia,
>
> No âmbito de um projeto pessoal de informação ao passageiro (mapas/GTFS não
> oficiais, sem fins comerciais), venho solicitar os dados atualizados das 12
> linhas de transporte público concessionadas no concelho de Bragança operadas
> pela Rodonorte e pela Inter 2000, mencionadas na notícia municipal de
> 13/11/2026.
>
> Em concreto, agradecíamos:
> 1. o elenco completo das 12 carreiras (código, designação, operador,
>    percurso ida/volta, paragens e horários atuais, incluindo serviços
>    escolares/não escolares e dias de funcionamento);
> 2. a data de entrada em vigor e a janela de validade dos horários;
> 3. se existirem, o ficheiro GTFS (mesmo que parcial) ou os PDFs oficiais
>    atualmente em vigor;
> 4. as coordenadas das paragens, se disponíveis;
> 5. as condições de licença/atribuição para reutilização dos horários.
>
> Contactos operadores: Rodonorte — geral@rodonorte.pt / 259 340 710
> (Bragança 273 300 183); Inter 2000 — inter2000@sapo.pt / 273 323 741.
> Câmara Municipal de Bragança — Mobilidade/STUB — 273 304 200.
>
> Com os melhores cumprimentos.

## O que já foi publicado (30/12/2026)

- **Rodonorte (7 linhas):** `gtfs/braganca-concessionadas/braganca-concessionadas.zip`
  (ver README e `raw/` dessa pasta). As 4 linhas da Inter 2000 (Pinela–Izeda,
  Freixedelo–Izeda, Lanção–Sortes, Pereiros–Rossas) continuam pendentes; o site
  `inter2000.pt` está em construção e não foi localizado PDF/horário atual.
- **Restantes linhas do lote de 2020:** C_3006 Dine, C_3009 Miranda do Douro e
  C_3013 Vinhais/Penso não constam da lista atual do myinfo/Rodonorte (dez 2026)
  e não foram incluídas; confirmar se ainda existem e quem as opera.

## Ficheiros a anexar/guardar quando a resposta chegar

- PDFs ou GTFS oficiais recebidos em `raw/concessionadas/`
- Atualizar `SOURCES.md` com data, remetente e SHA-256
- Só então completar `gtfs/braganca-concessionadas/` com as linhas da Inter 2000
  (e eventuais C_3006/C_3009/C_3013) com validação MobilityData `-c PT` 0 erros.
