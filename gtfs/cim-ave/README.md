# CIM do Ave / Ave Mobilidade — GTFS 2027 (derivado do oficial 2026, CC BY 4.0)

**Estado a 30/12/2026:** não foi encontrado GTFS oficial para 2027. Publicado
`gtfs/cim-ave/cim-ave.zip` como **feed de recurso 2027** derivado do último
GTFS oficial da CIM do Ave (versão 2026, CC BY 4.0), limpo e validado
(MobilityData GTFS Validator 9.0.1, `-c PT`: **0 erros**).

- **Rede:** CIM do Ave / Associação de Municípios Pentágono Urbano — Ave
  Mobilidade (Guimarães, Vila Nova de Famalicão, Fafe, Vizela, Póvoa de
  Lanhoso, Cabeceiras de Basto, Vieira do Minho, Mondim de Basto).
- **Fonte oficial usada:** `gtfs_ave_v9.13_20261103-2.zip`, Minho Access Point
  (`https://minhoaccesspoint.eu/dataset/d4d6e951-1fb5-45f7-a36f-5484cc79a95d/resource/6c0214b5-cd48-40dd-b62e-47fcacce2af9/download/gtfs_ave_v9.13_20261103-2.zip`)
  / NAP IMT #10226 (`https://nap-portugal.imt-ip.pt/nap/multimodalsupplydetail/10226`,
  `https://map.mobility.ubiwhere.com/dataset/transporte-publico-cim-ave`).
  SHA-256 `8e0f0db32fa3c04df9b17932c39c77462c114671030e947e97e4056f53fd80ba`
  (15 058 583 B; `feed_version` `V9.13_20261103`).
- **Licença:** **CC BY 4.0** (Minho Access Point, dataset `cc-by`; NAP #10226
  «Licença e grátis», «CC BY 4.0 (Creative Commons Attribution 4.0)», proprietário
  Associação de Municípios Pentágono Urbano). Este derivado mantém a atribuição
  CC BY 4.0; o calendário de 2027 é modelação nossa (ver limitações).
- **Janela do feed:** `2027-01-01` – `2027-12-31` (`feed_info` e calendários).
- **Conteúdo:** 1 agência (`Ave Mobilidade`), **96 rotas**, **1 999 viagens**,
  **3 792 paragens** (usadas), **77 954 `stop_times`**, **550 shapes**, 34
  serviços, 1 661 `calendar_dates`.
- **SHA-256 do zip publicado:** `37514b1aa3c2de5f385a3eb7e8b988facb73fcdf20f593afab14ff303ad9996f`
  (9 448 134 B).
- **Validação:** 0 erros; avisos sobretudo herdados do feed oficial
  (`fast_travel_between_consecutive_stops` 94, `fast_travel_between_far_stops` 9,
  `stops_too_close` 33, `stop_too_far_from_shape` 5,
  `stop_has_too_many_matches_for_shape` 1, `duplicate_trips` 1) e info
  (`big_gap_in_service` 47, `future_feed`, `future_calendar`,
  `platform_without_parent_station` 11, `trip_coverage_not_active_for_next7_days`).
- **Build:** `python3 gtfs/cim-ave/build.py` (descarrega o zip oficial se
  `raw/` estiver vazio; `--src` usa um zip local; `--out` escolhe a saída).
  A pasta `out/` e `validation/` ficam fora do git (`.gitignore`).

## Investigação de fontes alternativas (30/12/2026)

Procurado um GTFS 2027/2026-27 em:

| Fonte | Verificação a 30/12/2026 | Resultado |
|---|---|---|
| Minho Access Point (`package_show` + `package_activity_list` + `package_search` de todos os 17 datasets) | dataset `transporte-publico-cim-ave` (`d4d6e951-…`) com **2 recursos**: `GTFS da CIM Ave 2025` (`gtfs_ave.zip`, 17 866 537 B, mod. 2025-12-18) e `GTFS da CIM Ave 2026` (`gtfs_ave_v9.13_20261103-2.zip`, 15 058 583 B, mod. 2026-11-16); última alteração do dataset 2026-11-16; `license_id=cc-by` | só 2025/2026, sem 2027 |
| Ubiwhere MAP (mirror do Minho AP, `map.mobility.ubiwhere.com/dataset/transporte-publico-cim-ave`) | mesma página CKAN e os mesmos 2 ficheiros | só 2025/2026 |
| NAP IMT — pesquisa completa (`POST /API/api/MultimodalSupplies/Search`, 241 registos) e detalhe #10226 | #10226 «Rede de Transportes Públicos da CIM do Ave» (owner Associação de Municípios Pentágono Urbano; `nunocunha@pentagonourbano.eu`; CC BY 4.0; `accessURL` map.mobility.ubiwhere.com; data 2026-05-20). Não há registo posterior da CIM Ave/2027 (os últimos são #10230 CIMRL, #10231 CIM TTM e #10232–10235 testes do IMT) | sem registo 2027 |
| dados.gov.pt | pesquisa API por `GTFS Ave`, `CIM Ave`, `Ave Mobilidade`, `GTFS` e organizações dos 8 municípios/Guimarães/V. N. Famalicão/Fafe/Vizela | 0 datasets GTFS da CIM Ave; Guimarães/V. N. Famalicão com 0 datasets; nenhum município publica GTFS próprio |
| GitHub (`gh search code`) | `gtfs_ave_v9`, `cim ave gtfs`, `ave mobilidade gtfs`, `cim-ave` | só referências ao zip oficial 2026 (ex.: `solobxy/parou-dados`, `AlexandreDFA/PentaGo` testes) |
| `cim-ave.pt` (WordPress) | DNS `81.90.51.26`; inacessível (timeout/connection reset) a 30/12; último JSON de posts em cache (29/12): 13/11/2026 «TAXA DE ATUALIZAÇÃO TARIFÁRIA – 2027» (`/wp-content/uploads/2026/11/tat_2027.pdf`) e 10/11/2026 «AVISO \| 11 de novembro – Transporte público com horário de período não escolar»; sem post/GTFS 2027 | sem GTFS 2027 |
| `avemobilidade.pt` (operadora Ave Mobilidade / Transdev / Opt.MoveMe3) | app pública com API no mesmo domínio (`provider/lines/AVE MOBILIDADE`, `schedule/<lineId>`, `trip/<lineId>/<direção>/<schedules>`, `message/`); devolve os **mesmos horários de 2026** do zip oficial (ex.: linha 7893 com o trip 17:05 do P. Industrial Cruzeiro), sem ficheiro GTFS; avisos: #107 (23/12/2026) altera a linha 7893 a partir de **4 jan 2027** (17:05 → 17:10; Escola Virgínia Moura 17:15), #106 (15/12/2026) sem serviço a 25/12/2026 e 1/1/2027 | sem GTFS/2027; horários ainda de 2026 + avisos |
| Municípios da CIM Ave | sites/portais de dados — sem GTFS ou página de dados abertos com horários | sem fonte 2027 |
| Wayback Machine | tentativa de CDX limitada/429; sem indício de feed 2027 (o Minho AP live já tem apenas 2025/2026) | sem prova de versão 2027 |

**Feed oficial 2026 — erros originais** (validador 9.0.1, 29/12/2026):
46 444 `foreign_key_violation` (em `fare_rules.txt`), 20
`decreasing_or_equal_stop_time_distance`, 3
`trip_distance_exceeds_shape_distance`; avisos de validade/calendário (43
`expired_calendar`) e 4 674 paragens sem viagem.

## O que o build faz

1. Lê o zip oficial 2026 e mantém o essencial (`agency`, `routes`, `trips`,
   `stops`, `stop_times`, `shapes`), removendo ficheiros não standard
   (`fare_attributes.txt`, `fare_rules.txt`, `transfers_ami.txt`) e colunas
   que causavam os erros (`shape_dist_traveled` em `shapes`/`stop_times`,
   colunas proprietárias em `stop_times`). Remove paragens não usadas (de
   8 469 para 3 792; limpa `parent_station` órfão).
2. Reescreve `calendar.txt`/`calendar_dates.txt` para **2027-01-01–2027-12-31**
   preservando os padrões de serviço do feed oficial:
   - `A-*` anuais (dias úteis/sábados/domingos; feriados nacionais de 2027
     removidos; `A-D`/`A-DF` com serviço de domingo nos feriados);
   - `E-*` (e `EUI-U`, `NUM-U`, `UTAD-6`, `UTAD-DF`) em dias letivos;
   - `FE-*` em dias úteis de férias escolares;
   - `V-*`, `VIE-U`, `XAGO1-U` e `EXI-U` nos mesmos períodos sazonais de 2026
     transferidos para 2027;
   - `SB-1107`/`SB-D` nos mesmos eventos anuais (2.º sábado/domingo de julho).
3. Aplica a única alteração oficial para 2027 encontrada (aviso #107 da
   operadora): a viagem `7893_V3_0_8_1705` passa a sair às **17:10** (em vez
   de 17:05) e a Escola Virgínia Moura às **17:15** (+5 min em toda a viagem).
4. Gera `feed_info.txt` e `attributions.txt` com atribuição à CIM do Ave /
   Ave Mobilidade / Minho Access Point (CC BY 4.0) e aviso de derivado.

**Limitações importantes:** é um **fallback datado**; os horários são os de
2026 (v9.13, 3 nov 2026) com o calendário estendido a 2027 e a alteração
conhecida da 7893. O calendário escolar de 2027 é aproximado (2.º período
4 jan–19 mar, Carnaval 8–10 fev, Páscoa 20 mar–4 abr, 3.º período 5 abr–30 jun;
set.–dez. 2027 aproximado a 13 set–17 dez). Feriados municipais e alterações de
horário que a CIM/operadora venham a publicar depois de 30 dez 2026 não estão
incluídos. Substituir pelo GTFS oficial 2027 assim que existir.

## Pedido de GTFS oficial 2027 (para enviar)

**Para:** CIM do Ave — `geral@cim-ave.pt` (Rua Capitão Alfredo Guimarães n.º 1,
4800-019 Guimarães); Associação de Municípios Pentágono Urbano — contacto no
NAP #10226 `nunocunha@pentagonourbano.eu`; Ave Mobilidade / Transdev
(`https://avemobilidade.pt`); Minho Access Point; em cópia os 8 municípios
(Guimarães, Vila Nova de Famalicão, Fafe, Vizela, Póvoa de Lanhoso, Cabeceiras
de Basto, Vieira do Minho, Mondim de Basto).

> **Assunto:** GTFS oficial da rede CIM do Ave / Ave Mobilidade para 2027
>
> Bom dia. O GTFS oficial mais recente que encontramos no Minho Access Point /
> NAP IMT #10226 é a versão `gtfs_ave_v9.13_20261103-2` (fim 31/12/2026) e não
> há versão 2027 em `cim-ave.pt`, `avemobilidade.pt`, dados.gov.pt nem no NAP.
> Podem publicar a versão 2027 no Minho Access Point/NAP com a mesma licença
> CC BY 4.0 (ou indicar URL)? Publicámos entretanto um feed de recurso 2027
> derivado do oficial 2026, com calendário 2027 modelado e a alteração da 7893
> de 4 jan 2027, no repositório `github.com/bquelhas/brutemaps-data`
> (`gtfs/cim-ave`); assim que houver GTFS oficial 2027 substituímos.
> Obrigado. — brute maps, https://github.com/bquelhas/brutemaps-data/issues

## Actualizar

```sh
python3 gtfs/cim-ave/build.py
# validar (na torre, validador MobilityData 9.0.1)
java -jar /root/gtfs-validator.jar -i gtfs/cim-ave/cim-ave.zip -o gtfs/cim-ave/validation -c PT
```

Quando a CIM Ave/Ave Mobilidade publicar o GTFS 2027 oficial no Minho Access
Point/NAP, actualizar o URL em `gtfs/cim-ave/build.py` (ou voltar a incluir
`cim-ave` em `gtfs/gohub/build.py` e em `build_boards.py`/`build_packs.py` com
o recurso oficial), reconstruir e confirmar 0 erros antes de publicar.
