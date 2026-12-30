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
| 5301 / 955 / 530 Leiria–Nazaré (via Burinhosa) | `cimrl` 530 |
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
| 118 Benedita–Rio Maior | `rodoleziria` **521** (Rio Maior–Benedita, via Moita do Gavião/Venda das Raparigas/Freiria; 5 viagens) |
| 5 A dos Francos–Rio Maior (via Freiria) | `rodoleziria` **6891** (A dos Francos–Freiria–Rio Maior; 1 viagem) — corredor aproximado |
| 17 A dos Francos–Rio Maior (p/ Abuxanas) | `rodoleziria` **500** (Rio Maior–Landal via Abuxanas/A dos Francos) |
| 48 Alcoentre–Azambuja/Carregado | `rodoleziria` **6092** (Carregado–Rio Maior via Alcoentre/Azambuja) + `tejo-restantes` **Az-RM** (Azambuja–Alcoentre–Rio Maior, 2026) |
| 5551 Azambuja–Sancheira Grande (antiga) | `rodoleziria` **5551** tem a viagem Azambuja→Sancheira Grande + `tejo-restantes` **Az-RM** (2026) |
| 2641 Leiria–Alcobaça | `rdo-oeste` **264** (Leiria–Torres Vedras via Batalha/São Jorge/Alcobaça; 40 viagens) — corredor coberto |
| 226 Espinheiro–Santarém | `rodoleziria` **581** (Abrã–Santarém via Espinheiro/Advagar/Achete/Verdelho/Póvoa de Santarém; 12 viagens) |
| 6031 Leiria–Cova Iria via Reguengo | `cimrl` **603** (Leiria–Fátima via Alcaidaria/Reguengo do Fetal; aproximado, sem paragem de Torrinhas) |
| 7261 Rio Couros–Ourém via Marta | `rmtejo-ii` **7262** (Ourém–Rio de Couros (CE), via Caxarias/Marta/Soalheira; renumeração/cobertura) |
| 7301 Olivais–Cova Iria | `cimrl` **980** (Fátima–Leiria via Opeia/Olivais/Quinta da Sardinha/Magueigia/Santa Catarina da Serra) + `rmtejo-ii` **8866** (Fátima CEF–Cercal via Magueigia/Olivais) |
| 4221 Arneiro de Tremês–Santarém (via Azóia de Baixo) | corredor servido por `rodoleziria` **422** (Santos–Santarém), **195** e **46** (Arneiro de Tremês/Tremês/Azóia de Cima/Romeira/Outeiro de Alfazema/Gualdim); variante por **Azóia de Baixo** não confirmada |
| 4531 Casais Monizes–Valverde | corredor servido por `cimrl` **777** (Leiria–Valverde via Golpilheira) e **7771** (Corredoura–Portela do Pereiro: Valverde/Cabeça Veada/Arrimal/Casal de Vale de Ventos); paragem Casais Monizes não encontrada |
| 5021 Cardigos–Gavião | `rmtejo-ii` **622** (Mação–Vales (Cardigos), via Chão de Codes/Chão de Lopes/Amêndoa) cobre o troço Cardigos–Mação; troço até **Gavião (Cima Cadafaz/Bombas Gavião)** não encontrado |

## Linhas RT ainda sem equivalente atual confirmado (30/12/2026)

Algumas podem já não existir ou ser escolares/sazonais; não foram convertidas sem
horário atual:

| Linha RT (STePP 2024) | Situação |
|---|---|
| `0364` (Nazaré–Torres Novas) | sem linha atual nos feeds; a antiga linha longa (via Alcobaça/Porto de Mós/Mira de Aire/Alcanena) não aparece no motor nem nos PDFs atuais; cobertura parcial por `rmtejo-ii` 107/6032 e `rodoleziria` 641 |
| `5021` (Cardigos–Gavião) | só o troço Cardigos–Mação está em `rmtejo-ii` 622; Gavião não encontrado |
| `8859` (Fátima CEF–Gândara dos Olivais via Chainça) | troços em `cimrl` 199 (Fátima–Leiria via Chainça/Soutocico) e 534 (Barracão–Leiria via Gândara dos Olivais), sem linha única atual confirmada |
| `9593` (Pataias–Leiria via V. Gunha) | `cimrl` 598 (Pataias–Nazaré/Leiria via Maceira/Azoia) e 927/9271/959/9592 (Maceira–Parceiros) cobrem parte do corredor; sem linha única atual confirmada |
| `992` (Casal Duro–Fátima via Moita do Martinho) | sem equivalente atual; `cimrl` 669 (Fátima–Mira de Aire via São Mamede) não serve Moita do Martinho/Casal Duro |
| `4221` variante Azóia de Baixo; `4531` Casais Monizes | corredores/paragens não confirmados nos feeds atuais; provavelmente escolares/descontinuadas |

## Lacunas atuais convertidas no feed `tejo-restantes` (30/12/2026)

Publicado em `../tejo-restantes/tejo-restantes.zip` (3 agências, 6 rotas, 69 paragens,
166 viagens, 1 644 `stop_times`, 55 shapes OSRM; MobilityData 9.0.1 `-c PT` 0 erros):

- **Scalabus — urbanos de Santarém (4 linhas, SC1–SC4, 65+26+33+22 viagens):**
  PDF oficial jan/2026 (`scalabus_rede.pdf`, em vigor desde 24/04/2023) ligado
  em `scalabus.pt` e `rodotejo.pt/urbanas/`; inclui dias úteis PE/PNE, noite,
  sábados/domingos/feriados e escolas. Cobre as autorizações CIMLT 1071–1074 e
  1077 (Quinta da Besteira–CNEMA/Retail Park, Estação CP–Terminal,
  Estação CP–Politécnico, via ESA/Enfermagem); a 1075 (Alfange–Terminal) não
  consta do mapa de rede atual.
- **TUC Cartaxo (1 circuito urbano, 16 viagens):** página atual da Câmara
  Municipal do Cartaxo + mapa «Itinerário Atual» (Outubro 2025, 39 paragens)
  + Relatório Anual 2024 (1 linha, 20,5 km, 11 circuitos/dia útil, 5 sábado).
  Só a partida de hora certa da Praça 15 de Dezembro é oficial; as horas
  intermédias são estimadas (ver limitações no README do feed). O PDF
  `Urbana_CARTAXO.pdf` alojado em rodotejo.pt é só uma folha tarifária antiga
  (não contém horários) — a afirmação anterior de que confirmava urbanas em
  `rmtejo-ii` estava errada: `rmtejo-ii` tem TUA de Abrantes (1001–1004), não
  o TUC do Cartaxo.
- **RodoLezíria Azambuja–Rio Maior (4 viagens, dias úteis todo o ano):** aviso
  oficial de 22/04/2026 em rodotejo.pt, em vigor desde 27/04/2026 (ida
  07:25/19:25; volta 06:45/18:45 sem Alcoentre).

## Outras fontes verificadas na Lezíria do Tejo (30/12/2026)

- **Ribatejana Verde / Barraqueiro (901–942)**: cobre Benavente, Salvaterra de
  Magos, Coruche, Alpiarça/Marinhais e Samora Correia com PDFs oficiais atuais
  (Nov 2026) — publicado em `../ribatejana-verde/ribatejana-verde.zip` (26
  rotas, 328 viagens, 121 paragens, 0 erros). Confirmado que não há duplicação
  com `tejo-restantes`. As linhas 919/922/913/917 são desdobradas dos PDFs
  conjuntos 919–922/913–917.
- **TUA / RMTEJO II**: PDF atual `Urbana_ABRANTES.pdf` (out/2026) confirma as
  urbanas TUA1–3 (1001–1003) em `rmtejo-ii` (e 1004 Azul).
- **Transporte a pedido (USO/CIMLT)**: Benavente, Salvaterra de Magos, Coruche,
  Alpiarça e restantes concelhos têm “transporte a pedido” por táxi (regulamento
  n.º 986/2025, circuitos e horários de chegada/regresso no Anexo IV/V); **não
  é transporte público regular** e não entra em GTFS. Em **Alpiarça**, circuitos
  Frade, Frade–Santarém e Santarém (sábados). Detalhes em
  `../transporte-flexivel/README.md`.
- **Alpiarça (circuito urbano)**: a notícia municipal de 2013 descreve carreiras
  regulares Casalinho/Frade de Cima/Frade de Baixo/Gouxaria (ligadas à linha
  RodoLezíria 454 Alpiarça–Gouxaria via Frade de Cima, autorização CIMLT
  93/CIMLT/M/2019, ainda na prorrogação de 02/12/2025), mas não há horário
  atual estruturado publicado; o PDF de 2013 não foi assumido como atual.
- **RodoLezíria — outras linhas não devolvidas pelo motor:** das 93 autorizações
  provisórias da CIMLT (prorrogação dez/2025) 56 estão em `rodoleziria`;
  continuam sem horário atual estruturado, entre outras, 417 (Cartaxo–Rio Maior),
  453 (Rio Maior–Valverde), 454 (Alpiarça–Gouxaria), 456, 517, 523, 529, 650,
  657/6571/6572, 708, 793/794, 811–813, 988 e 1392. Os PDFs de 2021 ainda
  alojados em `rodotejo.pt/wp-content/uploads/` (ex.: `Serviços-interurbanos_*`,
  `ESPINHEIRO_SANTARÉM.pdf`) são edições antigas (2020/2021, algumas COVID-19)
  e não foram convertidos como se fossem atuais.

## Por que não há zip próprio

Não foi criado um zip vazio `rodoviaria-do-tejo`. Usa:
- `../rdo-oeste/rdo-oeste.zip` — Rodoviária do Oeste (RDO + Rápida Verde/Azul/Rosa)
- `../rodoleziria/rodoleziria.zip` — RodoLezíria (Lezíria do Tejo)
- `../oeste-tejo/oeste-tejo.zip` — combinado dos dois
- `../ribatejana-verde/ribatejana-verde.zip` — Ribatejana Verde (Magos Bus e carreiras 901–942)
- `../tejo-restantes/tejo-restantes.zip` — Scalabus (Santarém), TUC (Cartaxo) e RodoLezíria Azambuja–Rio Maior
- `../cimrl/cimrl.zip` e `../rmtejo-ii/rmtejo-ii.zip` — feeds oficiais (CC-BY-4.0)
  que já cobrem RDL e M2 (e as linhas RT entretanto renumeradas acima).

## Pedido de dados (CIMLT / grupo Rodoviária do Tejo / Ribatejana)

Pedir à CIMLT e ao Grupo Rodoviária do Tejo (e Ribatejana) o GTFS estático
oficial — ou ficheiros-fonte (linhas, paragens com coordenadas, horários,
calendários/validades) — incluindo as 25 linhas `RT` antigas não devolvidas pelo
motor, as carreiras 901–942/Magos Bus, o Scalabus, o TUC do Cartaxo e as linhas
RodoLezíria ainda sem horário atual (417/453/454/517/523/529/657 etc);
confirmação de licença de reutilização (idealmente CC BY 4.0 ou ODbL) ou
autorização escrita para publicar GTFS pessoais não oficiais derivados dos
PDFs/horários públicos. Ver detalhes de fontes, método e validação em
`../rdo-oeste/README.md`, `../ribatejana-verde/README.md` e
`../tejo-restantes/README.md`. Contactos: CIMLT +351 243 303 240,
`geral@cimlt.eu`; RodoLezíria `rodoleziria@rodoleziria.pt`; linha de apoio RT
249 78 78 78, `rodotejo@rodotejo.pt`; Câmara Municipal do Cartaxo 243 700 250,
`correio@cm-cartaxo.pt` (TUC).
