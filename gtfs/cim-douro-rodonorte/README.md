# CIM Douro — linhas restantes do grupo Rodonorte (recolha pessoal não oficial, 30/12/2026)

**Aviso:** feed **pessoal e não oficial**, construído a partir das páginas públicas
de horários do myinfo/Rodonorte (páginas `Horario.aspx` de
`myinfo.4cloud.pt/IP/MotorBusca/rodonorte/`), obtidas em 30/12/2026 (Wayback Save
Page Now, porque o site responde 403/Cloudflare a pedidos diretos; fallback para
snapshots do arquivo.pt de 16/12/2025 nas páginas não capturadas). Não é produzido,
validado nem endossado pela CIM Douro, Rodonorte, António Augusto Santos,
Alfandeguense, STCVF ou autoridades de transporte. **Nenhuma fonte declara licença
aberta**: use apenas em contexto pessoal e confirme autorização antes de
redistribuir/publicar.

- **Recolha/verificação:** 30/12/2026 (lista de linhas ativas de dez 2026)
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (fim de modelação; o site indica “Em
  vigor desde” em cada página, entre 2020 e 2025)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
- **Build:** `scripts/myinfo.py` + `scripts/build_rodonorte.py` +
  `scripts/resolve_stops_ctx.py` + `scripts/gtfs_common.py`
- **Coordenadas:** OSM (extrato Douro/Trás-os-Montes), paragens de feeds GTFS
  existentes e Nominatim, escolhidas pelo contexto da rota; `raw/geocode_cache_v2.json`

## 1. Resultado

- **28 rotas**, **135 viagens**, **221 paragens**, **1 507 `stop_times`**, **4
  agências** (Rodonorte, António Augusto Santos, Empresa Alfandeguense, Sociedade
  de Transportes Carrazeda–Vila Flor), **15 serviços** (702 exceções em
  `calendar_dates.txt`).
- Cobre as **28 linhas do grupo Rodonorte** ativas na lista myinfo de dez/2026:
  Alijó/Pópulo/Pinhão/Tua (C_106, C_126, C_1028, C_1055, C_1085, C_1088),
  Murça/Vila Real/São Cosmado (C_1000, C_1030, C_1034, C_1036), Moncorvo/Adeganha/
  Lousa (C_Moncorvo2, C_Moncorvo7, C_4017, C_5000, C_5019), Sabrosa/Pinhão/Vila Real
  (C_4019, C_4022, C_4023, C_4024), Freixo/Lagoaça/Ligares (C_5003, C_5005),
  Carrazeda/Vila Flor/Tua (C_6002, C_6003, C_6004, C_6005, C_6006, C_6009, C_6016).
- Sem `shapes.txt`, sem tarifários e sem geometria inventada; `trip_headsign` é o
  último destino servido; `route_short_name` = código myinfo (`C_xxxx`), `route_long_name`
  = designação da página (em maiúsculas).

**Operadores (Relatório Anual 2024 da CIM Douro):** Rodonorte C_106/C_126/C_1000/
C_1028/C_1030/C_1034/C_1036/C_1055/C_1085/C_1088; António Augusto Santos
C_Moncorvo2/C_Moncorvo7/C_4017/C_5000/C_5003/C_5005/C_5019; Empresa Alfandeguense
C_4019/C_4022/C_4023/C_4024; Sociedade Transportes Carrazeda–Vila Flor
C_6002/C_6003/C_6004/C_6005/C_6006/C_6009/C_6016. O relatório de 2024 não lista
C_6005; foi atribuída à STCVF por ser Carrazeda–Samorinha (mesma concessão
municipal de Carrazeda de Ansiães).

**Não incluído / lacunas da CIM Douro:**
- **Transdev Interior (Sa):** as 44 carreiras atuais estão no feed irmão
  `../transdev-douro/transdev-douro.zip` (PDFs oficiais, 0 erros); não são
  duplicadas aqui.
- **Auto Viação do Tâmega (AVT):** site `avtamega.com` tem página de horários
  mas o script chama `api/Schedules/Career`, que devolve `[]`; não há horários
  atuais estruturados em PDF/GTFS localizados (linhas 009600035/37/54/62/65 e
  municipais 009600012B/32B/63B/69B/71B no relatório 2024). Fica pedido de dados.
- **Sabrosa (município):** apenas transporte escolar/porteado, não serviço
  público regular com horários abertos; as carreiras Alfandeguense de Sabrosa
  estão neste feed.
- **União de Sátão & Aguiar da Beira:** as linhas 11, 12, 15 e 27A do relatório
  2024 correspondem hoje às carreiras Penedono–Viseu 900–903 do feed
  `../mobi-viseu-dl/` (167 linhas, recolha pessoal); não são duplicadas.

## 2. Método e calendários

- `scripts/myinfo.py` lê as tabelas `tableWeekDays` e `tableWeekendAndHolidays`
  (as linhas duplicadas `[CÓDIGO]`/ocultas com `imparAlt`/`display:none` são
  ignoradas), a legenda (`Tipo de dia`/`Época`) e as direções IDA (base, `direction_id=0`)
  e VOLTA (`&dir=RETURN`, `direction_id=1`).
- **Códigos myinfo modelados:** `A` = anual; `PE_C` = período escolar (dias úteis
  letivos); `FPE_C` = fora do período escolar (dias úteis não letivos); `FC` =
  dia de feira em Carrazeda de Ansiães (página de fim de semana/feriado); `D` =
  segunda–sexta exceto feriados; dígitos `2–6` = 2.ª–6.ª (ex.: `4` quarta, `6`
  sexta, `25` segundas/quintas, `36` terças/sextas, `2356` segundas/terças/
  quintas/sextas). Viagens idênticas repetidas nas tabelas de dias úteis e fim de
  semana (p. ex. `FC`) são deduplicadas por sequência+calendário.
- **Calendário escolar aproximado** (o mesmo dos feeds irmãos): 2026/27 oficial
  04/01–19/03 e 05/04–30/06/2027 (Carnaval 08–10/02/2027); 2027/28 aproximado a
  13/09–17/12/2027.
- **Feriados:** nacionais de Portugal continental excluídos em dias úteis; não são
  modelados feriados municipais.
- **Feira de Carrazeda (`FC`):** aproximada aos dias 10, 20 e último dia de cada
  mês, com deslocação para o dia útil anterior/seguinte quando caem em fim de
  semana ou feriado (último dia → dia útil anterior; sábado/domingo → dia útil
  anterior/seguinte; feriado → anterior adjacente ou seguinte). O regulamento
  municipal prevê ajustes e regras próprias em agosto, que **não** foram
  confirmados; `FC` é, por isso, uma aproximação documentada.
- Não há serviço regular sábado/domingo nestas linhas; as únicas viagens de
  fim de semana são as `FC` de feira.

## 3. Paragens e coordenadas

- 221 paragens únicas (nomes da página, incluindo sufixos `X`/`EST` e
  qualificadores como `(MURÇA)`, `(BRAGANÇA)`); não foram fundidos homónimos.
- Geocodificação com contexto de rota (`scripts/resolve_stops_ctx.py`): partidas
  OSM (50 673 lugares do Douro/Trás-os-Montes), paragens de feeds GTFS existentes
  e pesquisa pontual OSM/Nominatim; escolhe-se o candidato compatível com o
  corredor da rota em vez da primeira correspondência de nomes ambíguos.
- **8 paragens** com coordenadas aproximadas por interpolação/contexto
  (`stop_desc` indica “Coordenadas aproximadas”): CUMIREEIRA (CEMITERIO),
  CASARIA, ARUFE, LOMBO CARVALHAO, RIBEIRA MOS, JARDIM, ALTO JARDIM, CAMPO JOGOS.
  Outras (ex.: PORTELA (MARTIM), CALEIRA X, ALTO SAMIL, CRUZES) estão no feed
  irmão de Bragança nas mesmas condições.
- Sem `shapes.txt`; os avisos `stops_too_close` e `mixed_case_recommended_field`
  vêm de paragens coincidentes/variantes e nomes em maiúsculas da fonte.

## 4. Validação

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i cim-douro-rodonorte.zip \
  -o validation -c PT
```

- **0 erros**. Avisos: `missing_recommended_file` (`shapes.txt`),
  `mixed_case_recommended_field` (nomes em maiúsculas), `stops_too_close`
  (variantes `(X)`/`(ESCOLAS)` na mesma localidade) e
  `trip_coverage_not_active_for_next7_days` (viagens escolares/fora do período);
  info `big_gap_in_service`. Relatório em `validation/report.json`/`report.html`.

## 5. Limitações e pedido de dados

- **Sem licença aberta declarada**; uso pessoal apenas. Se a CIM Douro/Rodonorte
  pedir, retirar o feed.
- 1 das 56 páginas (base/volta) do grupo Rodonorte ainda não tinha captura atual em
  30/12/2026 (C_1088_ret) e usa o snapshot arquivo.pt de 16/12/2025 como fallback
  (documentado em `raw/pages_manifest.json`); as restantes 55 são capturas atuais. Os calendários escolares e a
  feira de Carrazeda são aproximações; horários especiais de Natal/Ano Novo e
  feriados municipais não são modelados.
- Páginas que só têm 2 paragens (ex.: C_1088 Alijó–Tua) são reproduzidas tal como
  o operador as publica; não foram acrescentadas paragens intermédias.
- **Pedido preparado (CIM Douro / Rodonorte / AVT):** pedir GTFS estático oficial
  ou ficheiros-fonte (linhas, paragens com coordenadas, horários, calendários e
  validades) das 28 linhas do grupo, das linhas da Auto Viação do Tâmega e das
  carreiras de Sabrosa/Sátão, confirmação de licença (CC BY 4.0/ODbL) ou
  autorização escrita para publicar GTFS pessoal não oficial, e datas de
  validade/regulamento da feira de Carrazeda. Contactos: Rodonorte
  `geral@rodonorte.pt` (259 340 710); CIM Douro — Autoridade de Transportes
  Intermunicipal do Douro; Auto Viação do Tâmega — `avtamega.com`; município de
  Carrazeda de Ansiães.

## 6. Ficheiros

| Caminho | Conteúdo |
|---|---|
| `cim-douro-rodonorte.zip` | GTFS pessoal (28 rotas, 221 paragens, 135 viagens, 1 507 stop_times) |
| `scripts/myinfo.py`, `scripts/build_rodonorte.py`, `scripts/resolve_stops_ctx.py`, `scripts/gtfs_common.py` | parser myinfo, resolução de paragens e build reproduzível |
| `raw/pages_manifest.json` | origem de cada página (live 30/12/2026 ou arquivo.pt 16/12/2025) |
| `raw/geocode_cache_v2.json` | coordenadas e fonte por paragem |
| `raw/build_stats.json` | contagens do build |
| `validation/` | relatório MobilityData (`report.json`, `report.html`) |
