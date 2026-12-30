# Ribatejana — carreiras interurbanas e Magos Bus (recolha pessoal não oficial, 30/12/2026)

**Aviso:** feed **pessoal e não oficial**, construído por transcrição dos PDFs
atuais publicados pela Ribatejana — Transportes Rodoviários, Lda. (Grupo
Barraqueiro) em <https://ribatejana.pt/horarios-em-pdf/> (consulta e recolha em
30/12/2026). Não é produzido, validado nem endossado pela Ribatejana, pela CIMLT
ou pelas autoridades de transporte. **Nenhuma fonte declara licença aberta**:
os dados e PDFs são propriedade dos respetivos titulares. Use apenas em contexto
pessoal; **confirme autorização antes de redistribuir/publicar** (app, site, API
ou dados abertos).

- **Recolha/verificação:** 30/12/2026
- **Fuso:** `Europe/Lisbon`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (fim de modelação; os PDFs não indicam fim de vigência)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**
- **Fontes e hashes:** `raw/SOURCES.md`; PDFs em `raw/pdf/`
- **Build:** `scripts/ribatejana_pdf.py` + `scripts/build_ribatejana.py` + `scripts/gtfs_common.py`
- **Coordenadas:** `raw/geocode_cache.json` (Nominatim/OSM + aproximações assinaladas)

## 1. Resultado

- **26 rotas** (901–905, 908–915, 918, 919, 921, 922, 924, 926, 932–937, 942),
  **328 viagens**, **121 paragens**, **1 877 `stop_times`**.
- **13 serviços calendarizados** (dias úteis anuais/escolares/não escolares,
  sábados, domingos/feriados; 955 exceções em `calendar_dates.txt`).
- Sem `shapes.txt`, sem tarifários e sem geometria inventada; `trip_headsign` é o
  último destino servido. `route_short_name` = número da linha; `route_long_name`
  = título do PDF (sem repetir o número).

| Linhas (PDFs usados) | Viagens |
|---|---:|
| 901 Coruche–Lisboa (inclui 2 viagens 921 rápidas AE) | 57 + 2 |
| 902 Santarém–Vila Franca de Xira | 16 |
| 903 Granho–Vila Franca de Xira | 88 |
| 904 Cabeção–Coruche, 905 Santarém–Cortiçadas de Lavre | 11 + 12 |
| 908 Glória do Ribatejo–Santarém (escolas) | 12 |
| 909 Benavente–Coruche (via Biscaínho), 910 Canha–Coruche, 911 Brejoeira–Coruche, 912 Benavente–Biscaínho | 22 + 11 + 7 + 12 |
| 913/917 Ovelhas–Coruche, 914 Coruche–Fajarda, 915 Coruche–Retiro da Erra | 7 + 10 + 6 |
| 918 Coruche–Coruche (circular) | 10 |
| 919 Murteira–V. F. Xira, 922 Samora Correia–V. F. Xira | 2 + 3 |
| 924 Várzea Fresca–Salvaterra de Magos (Magos Bus Linha Vermelha) | 6 |
| 926 Coruche–Muge (escolar) | 2 |
| 932 Cancelas–Salvaterra de Magos, 933/934 Foros de Salvaterra–Salvaterra de Magos (Magos Bus) | 5 + 5 + 5 |
| 935/936/937 Marinhais (Magos Bus) | 3 + 4 + 3 |
| 942 Arados–Samora Correia–Arados | 7 |

**Excluídos / não usados:**
- `901_2_3.pdf` (tabela conjunta 901/902/903 de período escolar) e quadros
  `Geral-Agosto/FDS/PE/PNE.pdf`: resumos das linhas cujos PDFs individuais já
  foram transcritos (as viagens escolares `A/B/C` estão nos PDFs por linha).
- `rib_tabela_precos.pdf`: tabela de preços, não é horário.
- As 25 carreiras da antiga Rodoviária do Tejo (RT 4xxx/5xxx etc.) não estão
  neste feed; ver mapeamento documentado em `../rdo-oeste/`, `../rodoleziria/`,
  `../cimrl/`, `../rmtejo-ii/` e no pedido de dados da CIMLT.

## 2. Método e calendários

- `pdftotext -bbox` + agrupamento de linhas/colunas; códigos de serviço lidos da
  linha de códigos e das notas de cada PDF. Células `>` não contam como paragem
  servida; as paragens `(X)`/`(Cruz.)`/`(Escola)` são mantidas como no PDF.
- **Códigos e notas (conforme os PDFs):** prefixo `A` = anual / período escolar
  (consoante o PDF; nos PDFs com pasta “Período Escolar” o código `A` é escolar),
  `B` = escolar exceto 4.ª feira, `C` = escolar à 4.ª feira, `D` = período não
  escolar; letras de exceção: `K` = não se efetua a 13 de junho (feriado em
  Lisboa), `L` = não se efetua na 5.ª feira da Ascensão, `M` = não se efetua a
  17 de agosto (feriado em Coruche), `J` = não se efetua em agosto, `Z` = ligação
  com as concessões 909/912 (não altera o calendário), `R`/`X`/`H` = restrições
  de paragem/serviço já refletidas nas colunas do PDF.
- **Colunas sem código** (ex.: 903, 908 em parte, e as linhas escolares 926,
  935–937, 942 marcadas no rodapé “Efetua-se no período escolar”) recebem o
  serviço do cabeçalho de dias; nos quadros escolares com nota global aplica-se
  `A+L` (dias úteis escolares, excluindo Ascensão).
- **Calendário escolar** (aproximado, o mesmo dos feeds irmãos): 2026/27 oficial
  04/01–19/03 e 05/04–30/06/2027 (interrupção de Carnaval 08–10/02/2027); 2027/28
  aproximado a 13/09–17/12/2027. “Período não escolar” = dias úteis fora do
  calendário escolar.
- **Dias úteis** excluem os feriados nacionais de Portugal continental em 2027;
  **sábados, domingos e feriados** seguem o cabeçalho de cada PDF (sábados de
  serviços só “Sábados” excluem feriados; os de “Sábados, Domingos e Feriados”
  incluem-nos). Feriados municipais (além do 17 de agosto em Coruche onde
  indicado), greves e avisos sazonais **não** são modelados.

## 3. Paragens e coordenadas

- As 121 paragens foram geocodificadas com Nominatim/OSM (103 etiquetas com
  correspondência) e mantidas por etiqueta do PDF; **18 paragens** têm coordenadas
  aproximadas (`stop_desc` indica a limitação), sobretudo casais/montes e
  localidades pequenas sem resultado exato (ex.: Foros Valverde, Foros da Branca,
  Monte da Areia, Cancelas (Intexta), Aldeia do Peixe, Figueira do Lavre).
- Não há `shapes.txt`; os avisos `fast_travel_*`/`stops_too_close` vêm sobretudo
  de paragens rurais próximas e coordenadas aproximadas.
- `926` e `913-917`/`919-922`: as viagens são separadas por linha/coluna conforme
  os marcadores impressos; `908` tem células sem hora em Benfica/Almeirim/Santarém
  (não foram inventadas).

## 4. Validação

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i ribatejana-verde.zip \
  -o validation -c PT
```

- **0 erros**. Avisos: `missing_recommended_file` (`shapes.txt`),
  `stops_too_close` (paragens `(X)`/variantes na mesma localidade),
  `fast_travel_between_consecutive_stops`/`fast_travel_between_far_stops`
  (coordenadas aproximadas), `route_long_name_contains_short_name` (linhas cujo
  título contém o número) e `trip_coverage_not_active_for_next7_days` (viagens
  escolares fora da semana corrente). Infos: `big_gap_in_service`.
  Relatório em `validation/report.json` / `validation/report.html`.

## 5. Limitações e pedido de licença

- **Sem licença aberta declarada** em `ribatejana.pt`; uso pessoal apenas. Se a
  Ribatejana/Barraqueiro/CIMLT pedir, retirar o feed.
- Horários escolares/férias aproximados; feriados municipais e avisos sazonais
  não modelados; alguns PDFs ainda publicados têm data de 2020–2025 e assumem-se
  em vigor por continuarem na página oficial em 30/12/2026.
- `919`/`922` e `913`/`917` partilham PDF: o número de viagens por sub-linha foi
  atribuído pelos marcadores de coluna. A linha 917 não é publicada como rota
  separada (as viagens com marcador 913/917 ficam na rota 913, nome
  “Ovelhas – Coruche”).
- **Pedido preparado (CIMLT / Ribatejana / Grupo Barraqueiro):** pedir o GTFS
  estático oficial (ou ficheiros-fonte: linhas, paragens com coordenadas,
  horários, calendários/validades) das carreiras 901–942 e Magos Bus,
  confirmação de licença de reutilização (idealmente CC BY 4.0 ou ODbL) ou
  autorização escrita para publicar um GTFS pessoal não oficial derivado dos
  PDFs, e a indicação da entidade responsável pela atualização. Contactos:
  Ribatejana — `geral@ribatejana.pt` (atendimento publicado em ribatejana.pt);
  CIMLT — Autoridade de Transportes da Lezíria do Tejo.
- **Transporte a pedido (USO) na Lezíria do Tejo:** os concelhos de Benavente,
  Salvaterra de Magos, Coruche e Alpiarça têm “transporte a pedido” por táxi
  (páginas CIMLT/USO), que **não é transporte público regular** e não entra neste
  feed; as carreiras regulares que servem esses concelhos são as da Ribatejana.

## 6. Ficheiros

| Caminho | Conteúdo |
|---|---|
| `ribatejana-verde.zip` | GTFS pessoal (26 rotas, 121 paragens, 328 viagens, 1 877 stop_times) |
| `scripts/ribatejana_pdf.py`, `scripts/build_ribatejana.py`, `scripts/gtfs_common.py` | extração dos PDFs e build reproduzível |
| `raw/pdf/` | 30 PDFs originais (24 horários usados + 5 quadros gerais + tabela de preços) |
| `raw/SOURCES.md` | origem, “em vigor”, usado/não usado e SHA-256 de cada PDF |
| `raw/geocode_cache.json` | coordenadas por etiqueta de paragem (Nominatim/OSM + aproximações) |
| `raw/build_stats.json` | contagens do build |
| `validation/` | relatório MobilityData (`report.json`, `report.html`) |
