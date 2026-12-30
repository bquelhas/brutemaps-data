# GTFS pessoal (não oficial) — Covilhã Mobilidade (Covilhã urbano)

Recolha pessoal e **não oficial** feita em **30 de dezembro de 2026** a partir da
informação pública ao passageiro da **Covilhã Mobilidade** (portal e aplicação
`covilhamobilidade.pt`, plataforma Eleven Systems). Não é um feed oficial nem tem
endosso da Covilhã Mobilidade, da Transdev, do Município da Covilhã ou da Eleven
Systems. O feed não foi publicado em nenhum catálogo.

## Fontes e data

- Portal: <https://covilhamobilidade.pt/> (página de horários
  <https://covilhamobilidade.pt/Schedule>).
- API pública do portal/aplicação: `https://cov.elevensystems.pt/api`:
  - catálogo de linhas: `/api/routes?active=true&passengerInfo=true`;
  - catálogo de paragens: `/api/stops`;
  - horários por linha e data: `/api/routes/{rid}/journeys?day=YYYY-MM-DD`;
  - detalhe de viagem (paragens, horas e shape codificado): `/api/routes/{rid}/journeys/{jid}`;
  - índice público de PDFs: `/api/cms/Schedules/Career` (guia `downloads.covilhamobilidade.pt/schedules/*.pdf`).
- **16 PDFs oficiais** de horários (linhas `UNI`, `10`, `11`, `12`, `20`, `21`, `21A`, `22`,
  `24`, `25`, `26`, `27`, `N1`, `N2`, `N3`, `SERRA`) arquivados em `raw/pdf/` com o
  índice da API em `raw/cov_career.json` e `raw/manifest.json`.
  - 3 PDFs têm texto extraível (`UNI`, `12`, `SerraShuttle`; o `11` só tem o título);
    os restantes são imagens/Ilustrador e foram verificados por OCR Tesseract
    (`por`, 300 dpi) — textos em `raw/ocr_txt/` e `raw/txt/`.
  - Os PDFs serviram para confirmar códigos de serviço e legendas (E / FE / A) e a
    nota «Mercado Municipal funciona apenas às 5ª e 6ª feira»; **as paragens, horas,
    shapes e coordenadas vêm da API oficial**, não do OCR.
- **Data de recolha:** 2026-12-30. `raw/api.tar.gz` contém as respostas da API usadas
  (catálogo, listas de viagens de dias representativos e detalhes de viagem).

## O que foi convertido

**16 rotas, 556 viagens (variantes de semana), 338 paragens, 20 466 `stop_times`,
148 shapes, 13 `service_id`s.** `Europe/Lisbon`.

| Linha | Nome | Variantes de viagem no feed |
|---|---|---:|
| UNI | Universidade | 31 (16 dias úteis + 6 sábados + 9 domingos/feriados) |
| 10 | Biquinha – Terminal Rodoviário | 39 |
| 11 | Polo IV – Hospital | 41 |
| 12 | Biquinha – Centro de Saúde | 63 |
| 20 | Covelo – Pouso | 95 |
| 21 | Bairro Cabeço – Bairro Belozêzere | 49 |
| 21A | Urb. Clarabóia – Esc. Palmeiras | 3 |
| 22 | Casal Serra – Terminal Rodoviário | 4 |
| 24 | Terminal 3 – Esc. S. Domingos | 3 |
| 25 | Portela – Esc. S. Domingos | 3 |
| 26 | Esc. S. Domingos – Canhoso | 2 |
| 27 | Hospital – Teixoso | 51 |
| N1 | Bairro Covelo – Praça Município (noturna) | 50 |
| N2 | Pouso – Bairro Cabeço (noturna) | 63 |
| N3 | Boidobra – Teixoso (noturna) | 49 |
| SERRA | Serra Shuttle | 10 (todos os dias) |

### Calendários

- Cada linha tem um ou mais `service_id` em `calendar_dates.txt` (datas explícitas de
  **2026-12-30 a 2027-12-31**), sem `calendar.txt`.
- As classes **E** (escolar), **FE** (férias escolares) e **A** (anual, dias úteis)
  foram inferidas a partir da própria API em dias representativos (semana de férias
  de Natal 2026 vs semanas letivas de jan/mar 2027), e os totais coincidem com os
  códigos dos PDFs (ex.: linha 12: 16 E, 17 FE, 11 A). As viagens que a API separa em
  variantes **Mon–Wed** e **Thu–Fri** (por causa da paragem Mercado Municipal só
  servir às 5ª/6ª feiras) foram mantidas como viagens distintas restringidas aos
  respetivos dias da semana; por isso o total de viagens (556) é maior que o número
  de colunas dos PDFs.
- **Rota 21A** foi forçada a **E** (escolar) segundo o PDF (`E-U`), porque a API a
  dava como ativa também em período de férias. A **11** é toda `A-U` como no PDF.
- **UNI**: `WEEKDAY` (A-U), `SAT` (A-S) e `SUN_HOL` (A-DF). **SERRA SHUTTLE**:
  `DAILY` (o PDF diz «todos os dias»; a API devolve ids diferentes por tipo de dia,
  foi usado o conjunto de dias úteis com calendário diário). **N1/N2/N3**: conjuntos
  `WEEKDAY`, `SAT` e `SUN_HOL` da API.
- Calendário escolar **aproximado** para 2027: dias letivos em dias úteis de
  4 jan–30 jun (excluindo Carnaval 8–10 fev e Páscoa 29 mar–2 abr) e de 13 set–31 dez
  (excluindo Natal a partir de 20 dez); férias escolares nos restantes dias úteis
  (inclui 30–31 dez 2026, julho/agosto e pausas). Feriados nacionais excluídos dos
  serviços de dias úteis. A API tem o seu próprio calendário incompleto (p. ex.
  devolve todas as viagens de semana depois de março de 2027 e serviço em alguns
  feriados), pelo que não foi copiada a data-a-data.

### Paragens, horas e shapes

- Paragens e coordenadas oficiais da API (`stage.id`, `name`, `position`), 338
  paragens com o mesmo id do sistema Covilhã Mobilidade (`COV_<id>`).
- `stop_times` retirados das `circulations` oficiais; horas depois da meia-noite
  passam para `24:xx`/`25:xx`. Uma única hora oficial não monótona (viagem
  `COV_1003_3171`, paragem 28–29: `24:16` seguido de `24:06`) foi limitada à hora
  anterior para cumprir GTFS — ver aviso `too_many_consecutive_stop_times_with_same_time`.
- 148 shapes descodificados dos polylines oficiais da API (um por polyline único);
  a orientação foi verificada contra a primeira/última paragem.

## Validação

MobilityData GTFS Validator **9.0.1**, `-c PT`, ficheiro `covilha-mobilidade.zip`:
**0 erros** (`validation/report.json`). Contagens do validador: 16 rotas, 556 viagens,
338 paragens, 1 agência, 148 shapes.

Avisos (não bloqueantes): `missing_feed_contact_email_and_url`,
`missing_recommended_field` (agency_id em `routes.txt`), `mixed_case_recommended_field`
(nomes oficiais em maiúsculas), `route_long_name_contains_short_name` (`SERRA` /
`SERRA SHUTTLE`), `stop_too_far_from_shape` (32), `stops_match_shape_out_of_order` (3,
shapes oficiais em algumas paragens de curva), e info
`trip_headsign_matches_intermediate_stop` (82, viagens circulares/terminam no mesmo
local) e `unknown_column` (`attribution_description` não é coluna GTFS; mantida como
texto de atribuição na app/README).

## Limitações e o que ficou de fora

- **Não é oficial**; a API pode mudar sem aviso e os horários de 2027 são uma
  extrapolação do calendário escolar e dos padrões observados em dez 2026–mar 2027.
- O `attributions.txt` usa uma coluna extra `attribution_description` (o validador
  assinala `unknown_column`); não afecta a leitura do feed.
- Não há tarifários nem informação de acessibilidade; não há GTFS-RT.
- O OCR não foi usado como fonte de horas (só verificação), pelo que os PDFs raster não
  foram transcritos célula a célula.
- A paragem Mercado Municipal só é servida nas viagens marcadas nas variantes
  Quinta/Sexta-feira (segundo a nota do PDF e a API); não foi possível modelar
  exceções de paragem para dias isolados.

## Licença / aviso

Recolha pessoal de dados públicos ao passageiro, **sem licença aberta declarada**
pelo operador ou pela plataforma. Não há autorização escrita para redistribuição;
uso pessoal/experimental. Para publicar oficialmente na app ou noutro catálogo, pedir
GTFS oficial e autorização à Covilhã Mobilidade / Município da Covilhã / Transdev
(ou à Eleven Systems).
