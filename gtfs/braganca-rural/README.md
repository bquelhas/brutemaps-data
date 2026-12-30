# GTFS pessoal (não oficial) — Bragança rural / industrial (STUB R1–R7, R9–R14, LI)

Recolha pessoal, factual e **não oficial**, feita em **30 de dezembro de 2026** a
partir da informação pública ao passageiro da plataforma municipal **Bragança Bus**
(GMV), <https://bus.cm-braganca.pt/>. Não é um feed oficial nem tem endosso da
Câmara Municipal de Bragança / STUB / GMV.

Este feed complementa `gtfs/braganca` (urbanas U1–U3) com as **13 linhas rurais
R1–R7 e R9–R14** e a linha **LI (Zona Industrial Baçal)** — 14 linhas no total,
cada uma com as duas sequências de plataforma (`line 11` ida e `line 12` volta).
A rede interurbana/regional da CIM Terras de Trás-os-Montes continua no feed
oficial `cim-terras-tras-os-montes`. As **12 linhas municipais concessionadas
Rodonorte / Inter 2000** não estão aqui: as 7 da Rodonorte estão em
`gtfs/braganca-concessionadas/`; as 4 da Inter 2000 não têm horário atual
público verificável (STePP/NAP só têm dados históricos de 2015/2023) — ver
`PEDIDO-CONCESSIONADAS.md` e limitações abaixo.

## Fontes e método

- Plataforma **Bragança Bus** (mesma do feed urbano):
  - `GET /routes/pagedroutelistpartialview?page=1` e `page=2` (linhas, paragens,
    sequências `line 11`/`line 12`);
  - `POST /map/stopdraw` (`iIdStop`) — coordenadas oficiais;
  - `POST /map/linedraw` (`iIdRoute`, `iIdLine`) — geometria oficial;
  - `GET /routes/stopsschedulespartialview` (`iIdStop`, `sDate`,
    `iIdActiveRoute`) — horários planeados por paragem/data.
- **Semana de referência:** 2027-01-04 (segunda) a 2027-01-10 (domingo), para
  apanhar os diferentes dias de serviço das linhas rurais (ex.: R1 só dias úteis
  com variação de viagens; R10 quarta/sexta; R12 sexta; etc.).
- **Ressalvas de acesso:** certificado TLS de `bus.cm-braganca.pt` expirado em
  2026-12-30 (recolha com verificação TLS desativada).
- Raw guardado em `raw/` (`routes.json`, `stops.json`, `shapes.json`,
  `schedules.json`, `metadata.json`, páginas HTML); origem em `raw/SOURCES.md`.

## O que foi convertido

| Linha | Nome | Dias (semana-ref.) | Paragens únicas | Viagens |
|---|---|---|---:|---:|
| R1 | Rural Bragança – Rebordãos | 2.ª–6.ª | 69 | 30 |
| R2 | Rural Bragança – Castrelos | 2.ª–6.ª | 52 | 15 |
| R3 | Rural Bragança – Alfaião | 2.ª–6.ª | 62 | 40 |
| R4 | Rural Bragança – Gondesende | 2.ª–6.ª | 47 | 20 |
| R5 | Rural Bragança – Rio de Onor | 2.ª–6.ª | 60 | 25 |
| R6 | Rural Bragança – Terroso | 2.ª–6.ª | 61 | 20 |
| R7 | Rural Bragança – Portelo | 2.ª–6.ª | 46 | 20 |
| R9 | Rural Bragança – Serapicos | 5.ª–6.ª | 10 | 4 |
| R10 | Rural Bragança – Sanceriz | 4.ª e 6.ª | 8 | 4 |
| R11 | Rural Bragança – Sendas | 3.ª e 6.ª | 8 | 4 |
| R12 | Rural Bragança – Laviados | 6.ª | 4 | 2 |
| R13 | Rural Bragança – Pombares | 2.ª | 2 | 2 |
| R14 | Rural Bragança – Refóios | 6.ª | 16 | 2 |
| LI | Zona Industrial Baçal | 2.ª–6.ª | 34 | 29 |
| **Total** | | | **321** | **217** |

**Contagens GTFS:** 1 agência, **321 paragens**, **14 rotas**, **217 viagens**,
**6 842 `stop_times`**, **28 shapes** (18 680 pontos), 5 serviços (`WD_MONDAY` a
`WD_FRIDAY`). `data/feed_summary.json` e `braganca-rural.zip`.

- **Calendário:** serviços por dia da semana (`WD_MON`…`WD_FRI`) na janela
  observada na plataforma **2026-12-29 a 2027-08-31**, com remoção dos feriados
  nacionais que caem em dias úteis (2027-01-01, 2027-03-26 e 2027-06-10), tal
  como no feed urbano `gtfs/braganca`. A consulta por data à plataforma não
  aplica exceções de feriados; o feed segue a regra oficial “dias úteis exceto
  feriados” e documenta a divergência.
- **Direções:** `line 11` modelada como `direction_id=0` e `line 12` como
  `direction_id=1`, com `shapes.txt` oficial por linha/sequência e paragens com
  coordenadas oficiais (sem Nominatim/OSM).
- **Nota nominal:** R8 não aparece na plataforma pública em 30/12/2026 (a oferta
  atual listada é R1–R7, R9–R14, LI e U1–U3); fica documentada a ausência.

## Validação

```sh
java -jar /tmp/opencode/gtfs-validator.jar -i braganca-rural.zip -o validation/braganca-rural -c PT
```

**MobilityData GTFS Validator 9.0.1, `-c PT`: 0 erros** (relatório em
`validation/braganca-rural/report.json`). Avisos/infos: `future_calendar` e
`future_feed` (o feed começa a 2027-01-04, depois da data de validação
2026-12-30) e `trip_coverage_not_active_for_next7_days` (idem: a primeira semana
de serviço modelada começa a 4 jan 2027). Contagens: 14 rotas, 321 paragens,
28 shapes, 217 viagens, 1 agência.

## Limitações

1. **Recolha pessoal não oficial**, sem validação da Câmara Municipal de
   Bragança, STUB ou GMV; a plataforma pode alterar horários/períodos sem aviso.
   Validade limitada a 2027-01-04 – 2027-08-31 (janela planeada observada; 30–31/12/2026 tinham horários especiais de época festiva não modelados).
2. **Horários por dia da semana:** usa uma semana-referência (4–10 jan 2027);
   alterações pontuais em feriados, férias escolares, dias de feira locais ou
   épocas festivas (Natal, 24/31 de dezembro) não estão modeladas exaustivamente
   (o PDF municipal de 2021 refere dias de feira para algumas rurais, mas os
   horários atuais vêm da plataforma de 2026).
3. **Feriados:** feriados nacionais excluídos por regra oficial; feriados
   municipais de Bragança e alterações especiais não confirmados na plataforma.
4. **R8** ausente da plataforma. As **12 linhas concessionadas Rodonorte/Inter
   2000**: as **7 da Rodonorte** (C_3003/3004/3005/3007/3008/3010/3030) estão
   agora no feed irmão `gtfs/braganca-concessionadas/` (páginas atuais do
   myinfo/Rodonorte, 30/12/2026, 0 erros); as **4 da Inter 2000**
   (Pereiros–Rossas, Pinela–Izeda, Lanção–Sortes, Freixedelo–Izeda) e as
   linhas de 2020 não confirmadas continuam sem **horário atual** — ver
   `PEDIDO-CONCESSIONADAS.md`. O STePP público (IMT) tem as 4 rotas e paragens
   oficiais, mas só horários de **2015** (`anofrequencia=2015`) e o NAP só tem
   um snapshot de 2023; as atas da CM de 2026 só preveem serviço em dias
   escolares. O PDF oficial Rodonorte de 2020 está desatualizado; o documento
   8719 da CM é o horário STUB R7 (não há PDF Inter 2000 arquivado).
5. Sem tempo real, tarifas, acessibilidade, `block_id` ou bilhética.
6. Paragens repetidas na mesma sequência (quando existem na fonte) são mantidas
   como sequências distintas, tal como na plataforma.

## Licença e uso

- A informação é pública ao passageiro no portal `bus.cm-braganca.pt` (GMV).
  **Não foi identificada licença aberta explícita** para os dados/horários; os
  dados mantêm os direitos do Município de Bragança / STUB e da GMV.
- Esta compilação GTFS é **pessoal e não oficial**, sem garantia; deve ser usada
  com atribuição ao Município de Bragança / STUB (`https://bus.cm-braganca.pt/`).
  `feed_info.txt` e `attributions.txt` identificam a fonte e a autoria.

## Ficheiros

| Caminho | Descrição |
|---|---|
| `braganca-rural.zip` | feed GTFS (14 linhas: R1–R7, R9–R14, LI) |
| `out/braganca-rural/` | CSV antes de compactar (ignorado pelo `.gitignore`) |
| `raw/routes.json`, `raw/stops.json`, `raw/shapes.json`, `raw/schedules.json` | extração estruturada da plataforma |
| `raw/routes_page1.html`, `raw/routes_page2.html` | páginas das linhas/paragens |
| `raw/metadata.json`, `raw/SOURCES.md` | URLs, data, notas de acesso e fontes |
| `scripts/fetch_rural.py` | recolha online para `raw/` |
| `scripts/build_gtfs.py` | construção offline do GTFS |
| `scripts/validate.sh` | validação MobilityData 9.0.1 e cópia do relatório |
| `data/feed_summary.json` | resumo de contagens/validade |
| `PEDIDO-CONCESSIONADAS.md` | estado das 12 linhas Rodonorte/Inter 2000 e pedido a enviar |
