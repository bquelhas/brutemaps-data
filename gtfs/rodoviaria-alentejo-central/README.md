# Rodoviária do Alentejo — Alentejo Central / interior (linhas atuais em falta) — recolha pessoal não oficial (29–30/12/2026)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 50 sequências únicas de paragens e atribuído em `trips.txt`: 50 shapes, 7691 pontos, 108 viagens; 0 fallbacks OSRM. 2 paragens aproximadas a mais de 300 m do traçado não foram inseridas (daí `stop_too_far_from_shape`). Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `stop_too_far_from_shape` (2), `trip_coverage_not_active_for_next7_days` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.

**Aviso:** feed **pessoal, não oficial**, construído por transcrição dos PDFs atuais
publicados em `rodalentejo.pt/XlsHtml/<Código>.pdf`. Não é produzido nem endossado
pela Rodoviária do Alentejo, CIMAC ou autoridades de transporte. Os PDFs e horários
continuam propriedade dos titulares e **não foi encontrada licença aberta
declarada**: confirme autorização antes de redistribuir/publicar.

- **Recolha/verificação:** 29–30/12/2026 (site RA indicava “Horários Actualizados
  em: 28/09/2026”)
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-29` a `2027-12-31`
- **Validador:** MobilityData GTFS Validator (`-c PT`) — **0 erros**
- **Fontes e hashes:** `raw/SOURCES.md`; PDFs em `raw/pdf/`
- **Build:** `scripts/build_alentejo_central.py` + `scripts/gtfs_common.py`

## 1. Resultado

19 linhas atuais do Alentejo Central / interior que **não** estavam nos feeds já
publicados (`rodoviaria-alentejo` com 3, `rodoviaria-alentejo-restantes` com 7,
`taa`, `averomar`, `trimbal-aba`, `trevo-evora`, `smat-portalegre`):

| Linha | Percurso | PDF / em vigor | Viagens | `stop_times` |
|---|---|---|---:|---:|
| 8011 | Juromenha — Vila Viçosa | E011 (01/03/2020; escolar, set–jul) | 4 | 31 |
| 8026 | Redondo — Santa Susana | E026 (16/09/2022; escolar) | 4 | 28 |
| 8086 | Estremoz — Vila Viçosa | E086 (15/11/2021) | 6 | 56 |
| 8095 | Portel — Vera Cruz | E095 (23/04/2019; escolar) | 5 | 10 |
| 8155 | Aldeia da Serra — Foros | E155 (01/06/2026; escolar) | 6 | 13 |
| 8157 | Évora — Nossa Senhora de Machede | E157 (26/09/2024) | 9 | 18 |
| 8169 | Estremoz — Évoramonte | E169 (01/08/2024; não escolar) | 2 | 8 |
| 8174 | Monsaraz — Reguengos de Monsaraz | E174 (21/09/2022) | 9 | 70 |
| 8190 | Alcaçovas — Évora | E190 (01/09/2022) | 8 | 44 |
| 8201 | Freixo — Redondo | E201 (16/09/2022; escolar) | 2 | 10 |
| 8292 | Cortiçadas do Lavre — Montemor-o-Novo | E292 (01/09/2022) | 14 | 81 |
| 8317 | Perolivas — Reguengos de Monsaraz | E317 (01/09/2022) | 14 | 28 |
| 8553 | Évora — Portalegre (viagens rápidas) | P553 (01/09/2024) | 2 | 10 |
| 8791 | Vendas Novas — Vendas Novas (por Canha) | E791 (10/10/2022; escolar) | 3 | 24 |
| 8912 | Montemor-o-Novo — Évora (por N.ª Sr.ª de Guadalupe) | E912 (17/09/2020; todo o ano) | 1 | 6 |
| 8925 | Lavre — Vendas Novas | E925 (01/09/2022) | 8 | 24 |
| 8930 | Monsaraz — Reguengos de Monsaraz (por Baldio) | E930 (01/09/2022) | 5 | 65 |
| 8941 | Estremoz — Veiros | E941 (01/09/2022; escolar) | 4 | 20 |
| 8997 | Moinho Novo — Vendas Novas | E997 (01/09/2022; escolar) | 2 | 18 |
| **Total** | | | **108** | **564** |

**Contagens GTFS:** 1 agência, **90 paragens**, **19 rotas**, **108 viagens**,
**564 stop_times**, 17 `service_id`, 543 exceções em `calendar_dates.txt`.
`scripts/build_alentejo_central.py` gera o zip determinístico em
`out/rodoviaria-alentejo-central.zip`.

### Evitar duplicação com os feeds já existentes

Foram comparados os códigos, origens/destinos e paragens com os feeds já
publicados. Não foram incluídas (por já estarem cobertas):

- **TAA/Alto Alentejo:** 5035 Avis–Estremoz (PDF RA 8035/E035), 5940
  Elvas–Montemor (RA 8940/E940), 5948 Campo Maior–Portalegre (RA 8948/P948),
  5967 Estremoz–Monforte (RA 8967/E967 e P967), 5973 Avis–Montinho (RA
  8973/P973), 5015 Elvas–Terrugem, 5029 Fronteira–Ponte de Sor (P029), 5060
  Bairro das Pias–Elvas (P060), 5061 Elvas–Portalegre (P061), 5069
  Barbacena–Elvas (P069), 5083 Campo Maior–Elvas (P083), 5808 Elvas–Santo
  Aleixo (P808), 5903/5906/5935/5936/5945/5951/5952/5953/5968/5971 etc. (PDFs
  RA de Alto Alentejo/B868/P560 etc.).
- **TRIMBAL/Baixo Alentejo:** 8956 Beja–Évora (PDF B956) = linha 44 do TRIMBAL;
  8006 Cuba–Évora (B006), 8015/8016? (B011/B015/B026/B029) etc.
- **AVEROMAR/Alentejo Litoral:** 8100 Odemira–Zambujeira (S100), 8028, 8099,
  812? etc. (todos os PDFs S/E do Litoral já no feed `averomar`).
- **Rodoviária do Alentejo já publicados:** 8902, 8205, 8975, 8178, 8202, 8919,
  8937, 8076, 8146, 8931.
- **Linhas antigas/substituídas:** 8163 Arraiolos–Vale do Pereiro (2022) foi
  substituída pela 8937 (2025, já publicada); 8319/8923 (S319/S923) estão na
  AVEROMAR; não duplicadas.

## 2. Calendários (conforme fonte)

- **Feriados nacionais** de Portugal continental excluídos dos serviços `UTIL`:
  1/1, 26/3, 28/3, 25/4, 1/5, 27/5, 10/6, 15/8, 5/10, 1/11, 1/12, 8/12 e
  25/12/2027. **Carnaval** (`2027-02-09`) e **2.ª Feira de Páscoa**
  (`2027-03-29`) removidos onde o PDF o indica (`UTIL_PC`, `UTIL_PC_*`,
  `UTIL_NOAUG_PC`, `UTIL_EVORA`, etc.).
- **Calendário escolar aproximado** (`ESC`, `ESC_*`): ano letivo 2026/27 oficial
  (2.º período 04/01–19/03/2027, 3.º período 05/04–30/06/2027, interrupções de
  Carnaval 08–10/02 e Páscoa 22/03–02/04); set–dez/2027 aproximado a
  13/09–17/12/2027 (calendário 2027/28 ainda não publicado). As viagens
  escolares só começam a 04/01/2027 (daí o aviso do validador).
- **Feriados municipais aplicados quando a data está confirmada:**
  Montemor-o-Novo 08/03/2027 (8292), Estremoz 5.ª Feira da Ascensão = 06/05/2027
  (8941), Évora 29/06/2027 (8157, 8190, 8912), Vendas Novas 07/09/2027 (8925,
  não escolar), Reguengos de Monsaraz 13/06/2027 (domingo em 2027, sem efeito).
- **Feriados municipais não aplicados (data não indicada no PDF):** Alandroal
  (8011) e Portel (8095) — ficam como limitação; confirmar nos municípios.
- **Agosto:** `8086` (não escolar), `8925` (não escolar) e `8169` (coluna normal)
  excluem agosto; `8169` tem coluna própria “No mês de Agosto” (`AUG_UTIL_PC`).
- **8011:** “DE 1/SETEMBRO A 31/JULHO” e viagens escolares (a) — modelada em `ESC`
  (set–jul; agosto fora do calendário escolar).
- **8086:** escolar (`ESC`) + não escolar (`UTIL_NOAUG_PC`: exclui agosto,
  Carnaval e Páscoa, como no PDF).
- **8157:** escolar com colunas 2.ª/3.ª feira, 2.ª–6.ª feira, 2.ª/3.ª/5.ª feira;
  não escolar com Carnaval/Páscoa/feriado de Évora.
- **8174:** escolar (`ESC`) e não escolar (`UTIL_PC`, exclui Carnaval, Páscoa e
  feriado municipal de Reguengos — domingo em 2027).
- **8190:** escolar `ESC_EVORA`; não escolar `UTIL_PS` (apenas 2.ª feira de
  Páscoa, como no PDF).
- **8292:** escolar `ESC_MONTEMOR` (removido 08/03/2027); não escolar
  `UTIL_PC_MONTEMOR` (Carnaval, Páscoa e 08/03/2027).
- **8317 / 8930:** escolar `ESC`; não escolar `UTIL_PC` (Carnaval/Páscoa;
  Reguengos 13/06 é domingo).
- **8553:** `UTIL_CAR` (só remove 3.ª feira de Carnaval, como no PDF; “TODO O ANO”).
- **8791:** escolar com coluna 2.ª/4.ª/6.ª feira (`ESC_MWF`) e colunas 2.ª–6.ª
  (`ESC`), como no PDF.
- **8912:** `UTIL_EVORA` (Carnaval, Páscoa e 29/06/2027), uma única viagem
  Montemor→Évora (o PDF só publica essa direção).
- **8925:** escolar `ESC`; não escolar `UTIL_NOAUG_PC_VENDAS` (excepto agosto,
  Carnaval, Páscoa e feriado de Vendas Novas 07/09/2027).
- **8941 / 8997:** `ESC_ESTREMOZ` / `ESC`.

## 3. Limitações e ambiguidades (sem inventar horários)

- **8011:** a 2.ª viagem Juromenha→Vila Viçosa (17:30) não tem hora de chegada
  publicada em Vila Viçosa (célula `-`), pelo que termina modelada em Alandroal
  17:55. As viagens intermédias que não param em Mina Bugalho/Rosário são as que
  o PDF não lista nessas paragens.
- **8086:** há células em branco em paragens intermédias (ex.: Arcos na volta,
  Borba na 1.ª ida); foram omitidas nessa viagem, sem tempos inventados.
- **8155:** a coluna 4 imprime `Aldeia Serra` 18:18 e `Aldeia Serra X` 18:17
  (hora decrescente); a célula contraditória `Aldeia Serra X` 18:17 foi omitida.
- **8190:** as viagens parciais Évora–Valverde e Valverde–Évora estão modeladas
  com as paragens e horas publicadas; não se inventaram as horas em falta.
- **8292:** a viagem de regresso das 07:30 termina em Foros 07:45 (célula de
  Cortiçadas `-`), como no PDF.
- **8791:** na 2.ª viagem (18:25) as paragens intermédias de Piçarras não têm
  horas publicadas (células em branco); foram omitidas nessa viagem.
- **Coordenadas:** paragens com correspondência em STePP 2024 (Rodoviária do
  Alentejo, operador 112) usam essas coordenadas; 4 paragens sem correspondência
  exata (`Bairro Casinha`, `Aldeia da Serra X`, `Alto Mata`, `Frandina`) usam
  coordenadas aproximadas marcadas em `stop_desc`; a correspondência por ordem
  em 8026 (nomes STePP diferentes) está anotada em `stop_desc`.
- **Shapes OSRM aproximados** e sem preços.

## 4. Validação

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i out/rodoviaria-alentejo-central.zip -o validation/rodoviaria-alentejo-central -c PT
```

- **0 erros**. Avisos/notas: `missing_recommended_file` (`shapes.txt`),
  `trip_coverage_not_active_for_next7_days` (serviços escolares só recomeçam a
  04/01/2027, semana de Natal), `big_gap_in_service` (info: pausa letiva de
  Páscoa). Relatórios em `validation/rodoviaria-alentejo-central/`.

## 5. Lacunas restantes (fontes identificadas a pedir/converter)

> **Atualização 30/12/2026:** as 17 linhas listadas abaixo foram entretanto
> convertidas no feed irmão `gtfs/rodoviaria-alentejo-central-restantes`
> (17 rotas, 99 paragens, 402 viagens, 2 033 stop_times, 0 erros MobilityData).
> Mourão é servido pela linha 8902 Amareleja–Évora (incluída nesse feed) e os
> urbanos de Vendas Novas passaram ao serviço municipal “Mais Perto” (3 linhas,
> PDF 2025), substituindo o PDF de 2022; detalhes no README desse feed.


PDFs atuais de linhas do Alentejo Central já descarregados e arquivados em
`raw/alentejo/pdf/`, mas **não convertidos** nesta passagem (tabelas com múltiplas
colunas por dia da semana/horas parciais ou menor prioridade):

- **8052** Évora–Viana do Alentejo (E052, 18/12/2024; via S. Manços/Monte
  Trigo/Portel — distinta da 8146 já publicada, que vai por Igrejinha);
- **8102** Évora–Reguengos de Monsaraz por Montoito (E102, 17/06/2024);
- **8104** Estremoz–Évora (E104, 01/09/2022);
- **8136** Évora–Torre de Coelheiros (E136, 16/11/2022);
- **8145** Foros da Afeiteira–Vendas Novas (E145, 10/10/2022);
- **8164** São Romão–Vila Viçosa (E164, 09/11/2015);
- **8902** Amareleja–Évora (E902A, 02/10/2023; a 8902 Évora–Setúbal já está no
  feed `rodoviaria-alentejo`; esta é a outra tabela da mesma linha, interior);
- **8907** Évora–Évora (circulação) (E907, 10/10/2022);
- **8913** Évora–Mora (E913, 17/09/2020);
- **8916** Évora–Montemor-o-Novo por Santiago do Escoural (E916, 25/03/2024);
- **8917** Alandroal–Évora (E917, 17/06/2024);
- **8918** Évora–Montes Juntos por Reguengos de Monsaraz (E918, 02/10/2023;
  contém uma paragem abreviada “P” ambígua e colunas de exceção);
- **8933** Montemor-o-Novo–Viana do Alentejo (E933, 01/09/2024);
- **8950** Mora–Valongo (E950, 17/09/2020);
- **8951** Avis–Valongo por Benavila (E951, 25/09/2020);
- **8958** Aldeia de Pias–Vila Viçosa (E958, 14/09/2021);
- **8976** Elvas–Évora (E976, 17/10/2022).

**Sem fonte pública fiável encontrada / a pedir:**

- **Mourão:** não foi encontrada qualquer linha regular atual da Rodoviária do
  Alentejo (nem PDF em `rodalentejo.pt`, nem serviço no STePP 2024) com origem ou
  destino Mourão. Pedir à RA/CIMAC a lista de carreiras atuais que servem Mourão.
- **Portel / Viana do Alentejo / Alandroal:** além das linhas convertidas (8095,
  8157, 8912, etc.), faltam as linhas 8052, 8933, 8917 acima; pedir PDFs/GTFS à
  RA/CIMAC para confirmar se existem outras carreiras atuais.
- **CIM Alentejo Central (CIMAC):** a rede **regular TPAC** (TAC) foi convertida a
  partir da API pública Opt.MoveMe3 em `gtfs/tpac/` (55 linhas, 478 viagens; ver
  `gtfs/tpac/README.md`); o **TPF-AC** (transporte público flexível, a pedido) não
  tem horário fixo/GTFS público — contactos e condições em
  `gtfs/transporte-flexivel/README.md`.
- **Transportes urbanos de Vendas Novas:** a Câmara tem um PDF antigo
  (`cm-vendasnovas.pt/wp-content/uploads/2022/10/Horarios-2.pdf`, “Linha A —
  Parque Industrial ↔ Afeiteira”, 4 viagens por sentido, data de 28/10/2022); não
  foi convertido por não ser possível confirmar se continua em vigor. Pedir
  horários atuais à Câmara Municipal de Vendas Novas.
- **Linhas de outras regiões** (Alto Alentejo/TAA, Litoral/AVEROMAR, Baixo
  Alentejo/TRIMBAL, Évora/Trevo) estão nos feeds já publicados e não foram
  duplicadas aqui.
- **Licença:** nenhuma fonte declara licença aberta; uso pessoal apenas.

## 6. Ficheiros

| Caminho | Conteúdo |
|---|---|
| `rodoviaria-alentejo-central.zip` | GTFS pessoal (19 rotas, 90 paragens, 108 viagens, 564 stop_times) |
| `scripts/build_alentejo_central.py`, `scripts/gtfs_common.py` | construção reproduzível (lê `raw/pdf/` na workspace) |
| `raw/pdf/` | 70 PDFs candidatos arquivados (19 usados + evidência das restantes linhas/regiões) |
| `raw/SOURCES.md` | origem, data e SHA-256 dos PDFs usados; lista dos códigos arquivados |
| `validation/rodoviaria-alentejo-central/` | relatório MobilityData (`report.json`, `report.html`) |
