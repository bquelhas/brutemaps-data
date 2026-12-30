# Rodoviária do Tejo — sem feed próprio (0 viagens `RT` no motor em 30/12/2026)

A recolha pessoal não oficial do motor Bitcliq em 30/12/2026 **não devolve nenhuma
viagem com `OperatorCode` `RT`**. As 46 linhas `RT` da referência STePP 2024 estão
hoje, em parte, noutros operadores do mesmo grupo/motor ou noutros feeds atuais:
16 em `RDL` (Rodoviária do Lis — coberta pelo feed oficial `cimrl`), 5 em `M2`
(Meio/RMTejo — feed oficial `rmtejo-ii`), 1 em `RZ` e 2 em `RDO` (incluídas em
`rodoleziria`/`rdo-oeste`). As restantes **~25 não são devolvidas pelo motor**;
muitas correspondem hoje a linhas de outros feeds com outro número ou são
antigas/escolares descontinuadas.

## Correspondências verificadas (30/12/2026)

| Linha RT (STePP 2024) | Onde está hoje |
|---|---|
| 0510 / 107 Abrantes–Nazaré (rápida) | `rmtejo-ii` 107 (Nazaré–Abrantes, via IC9) |
| 502 Abrantes–Belver | `rmtejo-ii` 502 |
| TUA1/TUA2/TUA3 (Abrantes) | `rmtejo-ii` 1001 (Linha Verde), 1002 (Vermelha), 1003 (Amarela) — a 1004 Azul também existe; PDF Urbana_ABRANTES out/2026 |
| 300 Fátima–Leiria (rápida) | `cimrl` 300 |
| 1991 / 4199 Fátima–Leiria (via Chainça; 1991 também Cortes) | `cimrl` 199 |
| 4201 Fátima–Leiria (via Santa Catarina da Serra) | `cimrl` 201 |
| 569_ Fátima–Leiria (via Chainça e Famalicão) | `cimrl` 569 |
| 5301 / 955 Leiria–Nazaré (via Burinhosa) | `cimrl` 530 |
| 979 Cova Iria–Leiria (via Cercal) | `cimrl` 979 |
| 8858 Fátima (CEF)–Leiria (via Opeia/Marrazes) | `cimrl` 980 (via Opeia) |
| 669 Fátima–Mira de Aire | `cimrl` 669 |
| 9381 Fátima–Várzea (via Vale Santa Margarida) | `cimrl` 938 (Leiria–Várzea; aproximado) |
| 661 Cova Iria–Porto de Mós (via Bouceiros) | `cimrl` 661 (Fátima–Porto de Mós) |
| 720 Cabaços–Freixianda | `cimrl` 720 |
| 731 Cova Iria–Cova Iria (via Cova Alta) | `cimrl` 731 (Fátima circular) |
| 908 Fátima–Leiria (via Quinta da Sardinha) | `cimrl` 908 |
| 909 Espite–Leiria (via Opeia) | `cimrl` 909 |
| 603 Leiria–Cova Iria (via Alcaidaria) | `cimrl` 603 (Leiria–Fátima) |
| 598 / 5981 Leiria–Nazaré (via Maceira / Cabeças da Azóia) | `cimrl` 598 / 5981 |
| 555 Alcoentre–Caldas da Rainha | `rodoleziria`/`oeste-tejo` **5551** (Alcoentre–Caldas da Rainha) |
| 6061 Tomar–Vila Nova (via Junceira) | `rmtejo-ii` 6061 |

## Linhas RT não localizadas com segurança nos feeds atuais (30/12/2026)

Indicadas como lacuna; algumas podem já não existir ou ser escolares/sazonais:
`0364` (Nazaré–Torres Novas), `5`/`17` (A dos Francos–Rio Maior via Freiria/Abuxanas),
`48` (Alcoentre–Carregado), `118` (Benedita–Rio Maior), `226` (Espinheiro–Santarém),
`2641` (Leiria–Alcobaça), `4221` (Arneiro de Tremês–Santarém via Azóia de Baixo),
`4531` (Casais Monizes–Valverde), `5021` (Cardigos–Gavião),
`5551` (Azambuja–Sancheira Grande — não confundir com a atual 5551 Alcoentre–Caldas),
`6031` (Leiria–Cova Iria via Reguengo), `7261` (Rio Couros–Ourém via Marta),
`7301` (Olivais–Cova Iria), `8859` (Fátima CEF–Gândara dos Olivais via Chainça),
`9593` (Pataias–Leiria via V. Gunha), `992` (Casal Duro–Fátima via Moita do Martinho),
e eventuais variantes escolares sem equivalente direto.

## Outras fontes verificadas na Lezíria do Tejo (30/12/2026)

- **Ribatejana Verde / Barraqueiro (901–942)**: cobre Benavente, Salvaterra de
  Magos, Coruche, Alpiarça/Marinhais e Samora Correia com PDFs oficiais atuais
  (Nov 2026) — publicado em `../ribatejana-verde/ribatejana-verde.zip` (26
  rotas, 328 viagens, 121 paragens, 0 erros). As linhas 919/922/913/917 são
  desdobradas dos PDFs conjuntos 919–922/913–917.
- **TUA / RMTEJO II**: PDFs atuais `Urbana_ABRANTES.pdf` e `Urbana_CARTAXO.pdf`
  (out/2026) confirmam as urbanas TUA1–3 (1001–1003) em `rmtejo-ii`.
- **Transporte a pedido (USO/CIMLT)**: Benavente, Salvaterra de Magos, Coruche,
  Alpiarça e restantes concelhos têm “transporte a pedido” por táxi; **não é
  transporte público regular** e não entra em GTFS. Páginas oficiais CIMLT/USO
  consultadas em 30/12/2026 (cópia em `raw/tejo/` do trabalho de investigação).
- **Alpiarça (circuito urbano)**: notícia municipal “Novo Circuito de Transporte
  Urbano de Alpiarça” consultada; sem horário estruturado publicado (serviço
  municipal / a confirmar com a Câmara).

## Por que não há zip próprio

Não foi criado um zip vazio `rodoviaria-do-tejo`. Usa:
- `../rdo-oeste/rdo-oeste.zip` — Rodoviária do Oeste (RDO + Rápida Verde/Azul/Rosa)
- `../rodoleziria/rodoleziria.zip` — RodoLezíria (Lezíria do Tejo)
- `../oeste-tejo/oeste-tejo.zip` — combinado dos dois
- `../ribatejana-verde/ribatejana-verde.zip` — Ribatejana Verde (Magos Bus e carreiras 901–942)
- `../cimrl/cimrl.zip` e `../rmtejo-ii/rmtejo-ii.zip` — feeds oficiais (CC-BY-4.0)
  que já cobrem RDL e M2 (e as linhas RT entretanto renumeradas acima).

## Pedido de dados (CIMLT / grupo Rodoviária do Tejo / Ribatejana)

Pedir à CIMLT e ao Grupo Rodoviária do Tejo (e Ribatejana) o GTFS estático
oficial — ou ficheiros-fonte (linhas, paragens com coordenadas, horários,
calendários/validades) — incluindo as 25 linhas `RT` antigas não devolvidas pelo
motor e as carreiras 901–942/Magos Bus; confirmação de licença de reutilização
(idealmente CC BY 4.0 ou ODbL) ou autorização escrita para publicar GTFS pessoais
não oficiais derivados dos PDFs/horários públicos. Ver detalhes de fontes,
método e validação em `../rdo-oeste/README.md` e `../ribatejana-verde/README.md`.
