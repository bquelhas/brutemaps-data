# TUMG — Marinha Grande: sem feed novo (verificado a 30/12/2026)

A pasta Google Drive do NAP #10230 (`https://drive.google.com/drive/folders/1QH90GAg1X49uo4x3PLuG1_Bkd6xKHyjP`,
publisher CIMRL/TRENMO) continua a ter **apenas 4 ficheiros**: `cimrl.zip`
(16 nov 2026), `mobilis.zip` (9 dez 2026), `pombus.zip` (16 nov 2026) e
`tumg.zip` (16 nov 2026, 136 929 B, SHA-256
`baa3cd00c47f540b18d1797ea5df8825da120c8fce37a5761654905b681e3866`,
id Google Drive `1ttAzAvxnF5iE9zqU1uE7nmdMLkMUfykq`).

O `tumg.zip` é ainda o feed antigo de 2025, **caducado** e **inválido** no
MobilityData GTFS Validator 9.0.1 (`-c PT`):

- `ERROR invalid_character` (3)
- `ERROR missing_required_field` (2)
- `WARNING expired_calendar` (5), `missing_recommended_file` (1),
  `missing_recommended_field` (221), `route_color_contrast` (1),
  `stop_without_stop_time` (3), `stops_too_close` (3),
  `trip_coverage_not_active_for_next7_days` (1)

Por isso **não há entrada `tumg`** no catálogo nem nos packs. A Marinha Grande
continua coberta regionalmente pelo `cimrl` (103 paragens no concelho). Pedir à
CIMRL/TRENMO/Município da Marinha Grande um feed TUMG 2026/2027 válido e com
licença declarada (o NAP #10230 é CC BY 4.0, herdado).

Rascunho de pedido (enviar a CIMRL `https://cimregiaodeleiria.pt/`,
TRENMO `geral@trenmo.com`/`info.gtfs@trenmo.com` e Município da Marinha Grande):

> **Assunto:** GTFS atualizado da TUMG (Marinha Grande) para 2026/2027
>
> Bom dia. A pasta do NAP #10230 só contém o `tumg.zip` de 2025, cujo calendário
> terminou a 15/09/2026 e que tem erros de validação (`missing_required_field`,
> `invalid_character`). Podem publicar uma versão TUMG 2026/2027 válida na mesma
> pasta (ou indicar URL)? Obrigado. — brute maps,
> `https://github.com/bquelhas/brutemaps-data/issues`

A recolha do feed CIMRL/Mobilis/POMBUS já é feita por `gtfs/gohub/build.py`
(modo `existing`); quando o `tumg.zip` for substituído por um ficheiro válido,
basta acrescentar `NETWORKS["tumg"]` e validar (0 erros) antes de publicar.

## Re-verificação alargada (30/12/2026)

- **NAP IMT #10230** (detalhe API 30/12/2026): `GTFS - Região de Leiria`, owner
  **CIM Região de Leiria** (`cimrl@cimregiaodeleiria.pt`), publisher IMT (Telmo
  Salgado, `tsalgado@imt-ip.pt`), licença **CC BY 4.0**, `accessURL`
  `https://drive.google.com/drive/folders/1QH90GAg1X49uo4x3PLuG1_Bkd6xKHyjP`.
  A descrição diz que o GTFS inclui a rede regional e as cidades de **Leiria,
  Marinha Grande e Pombal** — cobre a Marinha Grande regionalmente (CIMRL), mas
  **não** a rede urbana TUMG.
- **Pasta Google Drive do NAP #10230** (listagem 30/12/2026): continua com
  **exatamente 4 ficheiros** — `cimrl.zip` (16 nov), `mobilis.zip` (9 dez),
  `pombus.zip` (16 nov) e `tumg.zip` (16 nov; 136 929 B; SHA-256
  `baa3cd00c47f540b18d1797ea5df8825da120c8fce37a5761654905b681e3866`,
  inalterado). O `tumg.zip` continua a ser o feed de 2025, caducado a
  15/09/2026 e inválido (3 `invalid_character`, 2 `missing_required_field`).
- **Site oficial TUMG — `https://www.tumg.pt/`** (WordPress, ativo, atualizado
  a 14/09/2026): **não tem GTFS/zip** (pesquisa WordPress REST `media` por
  `gtfs`/`zip` = 0; páginas/notícias sem link GTFS). Tem sim **horários oficiais
  atuais em PDF por linha, atualizados a 14/09/2026** para as linhas
  1, 2, 3, 4, 5/6, 7/8, 9, 10, 11, 12, 13, 14, 14V, 15 e 16
  (`https://www.tumg.pt/wp-content/uploads/2026/09/...pdf`), mais `Linha N`
  (jul 2025), `14N` e `16N` (2024); post «Novos Horários» de 11/09/2026 só com
  imagem. Isto confirma que existe horário urbano atual (2026/2027) — só falta
  publicar/atualizar o GTFS. Site institucional: TUMG — Transportes Urbanos da
  Marinha Grande, E.M., Unipessoal, S.A. (acionista único Município da Marinha
  Grande), Rua Pereira Crespo S/N, 2430-243 Marinha Grande,
  **`geral@tumg.pt`**, **+351 244 570 260**.
- **CIMRL** (`cimregiaodeleiria.pt/mobilidade/mobilidade-regiao-de-leiria/`):
  página de mobilidade lista RDL, Mobilis, **TUMG (`www.tumg.pt`)** e POMBUS,
  sem link GTFS próprio nem feed urbano.
- **Mobility Database `feeds_v2.csv`** (30/12/2026): nenhum feed TUMG/Marinha
  Grande (só `tld-7876`/`tld-7877` RDL Rodoviária do Lis, Leiria); nenhum feed
  novo com licença. **Transitland Atlas / Transitous** (`feeds/pt.json`) e
  **GitHub** (`tumg.zip`, `tumg.pt`, `Marinha Grande` em GTFS) não têm feed
  TUMG; `dados.gov.pt` sem dataset do Município da Marinha Grande (0 datasets)
  nem da CIMRL.
- **Conclusão:** sem feed 2026/2027 válido; mantém-se fora do catálogo/packs.
  Os PDFs de setembro/2026 são uma fonte possível para uma conversão pessoal
  futura; o pedido a CIMRL/TRENMO/TUMG deve pedir o GTFS 2026/2027 válido e a
  confirmação da licença CC BY 4.0 herdada do NAP #10230.

### Pedido atualizado (enviar)

**Para:** CIM Região de Leiria — `cimrl@cimregiaodeleiria.pt`
(`https://cimregiaodeleiria.pt/`); **TUMG** — `geral@tumg.pt` (Tel. +351 244
570 260, Rua Pereira Crespo S/N, 2430-243 Marinha Grande); **TRENMO** —
`geral@trenmo.com` / `info.gtfs@trenmo.com`; em cópia **Município da Marinha
Grande** e IMT/NAP (`tsalgado@imt-ip.pt`, ficha #10230).

> **Assunto:** GTFS da TUMG (Marinha Grande) atualizado para 2026/2027 — NAP
> #10230
>
> Bom dia. A pasta do NAP #10230
> (`https://drive.google.com/drive/folders/1QH90GAg1X49uo4x3PLuG1_Bkd6xKHyjP`)
> continua só com o `tumg.zip` de 2025 (136 929 B, calendário terminado a
> 15/09/2026; erros `missing_required_field` e `invalid_character`). No site
> `www.tumg.pt` os horários PDF das linhas urbanas foram atualizados a
> 14/09/2026 (linhas 1–16, 14V), mas não há GTFS. Podem substituir o
> `tumg.zip` por uma versão 2026/2027 válida na mesma pasta (licença CC BY 4.0
> do NAP #10230) ou indicar URL? Obrigado. — brute maps,
> `https://github.com/bquelhas/brutemaps-data/issues`
