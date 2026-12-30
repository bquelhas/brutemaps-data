# Mobicab — Castelo Branco (Rodonorte) — GTFS pessoal **não oficial** (recolha de 30/12/2026)

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 102 sequências únicas de paragens e atribuído em `trips.txt`: 102 shapes, 31847 pontos, 327 viagens; 0 fallbacks OSRM. Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `trip_coverage_not_active_for_next7_days` (1)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
**Aviso importante:** este feed é uma **recolha pessoal, não oficial e não afiliada** da
informação pública ao passageiro da Mobicab / Rodonorte Castelo Branco. Não é produzido,
validado nem endossado pela Mobicab, Rodonorte ou Município de Castelo Branco. A
informação horária pertence aos seus autores; foi recolhida para uso pessoal a partir dos
PDFs oficiais e da API pública da plataforma. **Confirme a autorização aplicável antes de
redistribuir oficialmente** (site, app, API ou dados abertos). Os PDFs originais estão em
`raw/pdfs/` e os seus direitos continuam dos respetivos titulares.

- **Data da recolha:** 30/12/2026
- **Fonte principal (horários):** `https://mobicab.pt/horarios/` — 21 PDFs em
  `https://mobicab.pt/wp-content/uploads/...` (linhas 1–6, 101–114 com versão
  `v.20250715` / "Horários válidos a partir de: 15-07-25"; linha 7 circulação noturna/fim
  de semana com versão `v.20261130`, válida a partir de 30/11/2026)
- **Fonte principal (paragens/coordenadas):** API pública da plataforma Mobicab
  `https://mcb.elevensystems.pt/api/stops` (358 paragens) e `.../api/routes` (21 rotas)
- **Validade modelada no feed:** `2026-12-30` a `2027-12-31` — decisão de modelação; os
  PDFs não indicam data de fim
- **Fuso:** `Europe/Lisbon`
- **Feed pronto a publicar:** `mobicab.zip`

## Resultado

- **21 rotas** (1–7 urbanas + 101–114 interurbanas; rede completa do índice oficial),
  **353 paragens**, **327 viagens**, **9 385 stop_times**.
- **22 serviços** (`calendar.txt` + 1 012 exceções em `calendar_dates.txt`).
- Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `shapes.txt` em falta e
  cobertura escolar só a partir de 04/01/2027; informação de intervalos de serviço e
  headsign de paragens intermédias).

| Linha | Nome | Viagens |
|---|---|---:|
| 1 | Azul | 129 |
| 2 | Circuito Especial | 6 |
| 3 | Laranja | 24 |
| 4 | Vermelha | 24 |
| 5 | Linha Escolar 1 | 8 |
| 6 | Linha Escolar 2 | 4 |
| 7 | Linha Circular (noturna e fim de semana) | 17 |
| 101 | Alcains – Castelo Branco | 16 |
| 102 | Casal da Serra – Alcains – Castelo Branco | 13 |
| 103 | Alcains – Lousa | 4 |
| 104 | Castelo Branco – Monforte da Beira (por Lentiscais) | 7 |
| 105 | Maxial do Campo – Sarzedas | 4 |
| 106 | Castelo Branco – Vale da Ramadas (por Ferrarias) | 5 |
| 107 | Castelo Branco – Tojeiras (por Monte Gordo) | 6 |
| 108 | Castelo Branco – Cebolais de Cima (Bairro da Rapoula) | 5 |
| 109 | Castelo Branco – Cebolais de Cima (Bairro da Rapoula) (por Represa X) | 8 |
| 110 | Castelo Branco – Mata | 11 |
| 111 | Louriçal do Campo – São Vicente da Beira | 2 |
| 112 | Castelo Branco – Ribeira de Eiras | 14 |
| 113 | Castelo Branco – Partida/Vale de Figueiras (por Juncal do Campo) | 10 |
| 114 | Almaceda – Castelo Branco (por S. Vicente da Beira e Caféde) | 10 |

## Fontes e proveniência

- `raw/horarios.html` — página oficial dos horários (21 linhas e URLs).
- `raw/mobicab_lines.json` — códigos/nomes/URLs dos PDFs.
- `raw/pdfs/` — os 21 PDFs originais.
- `raw/mcb_stops.json` (358 paragens, coordenadas oficiais da plataforma),
  `raw/mcb_routes.json` (21 rotas, cores).
- `raw/parsed_schedules.json` — tabelas extraídas por `scripts/parse_pdfs.py`.

### Nota sobre o "GTFS oficial" referido pela PAROU

A PAROU afirma que os horários da Mobicab vêm de "dados abertos (GTFS), atualizados todos
os dias". Em 30/12/2026 **não foi possível localizar um URL público de GTFS**: o site
`mobicab.pt` (horários, mapa, FAQ, novidades) só publica PDFs, mapas e ligações ao Google
Maps; o NAP do IMT (241 fichas) não tem registo da Mobicab; o Transitous
(`feeds/pt.json`) e a Mobility Database/Transitland também não. A API
`mcb.elevensystems.pt/api/*` (mesma plataforma Eleven da VDL) só expõe paragens, rotas e
viagens do dia (`/routes/<id>/journeys`), sem calendário completo e vazia nas linhas
escolares fora do período letivo — por isso os horários foram extraídos dos 21 PDFs
oficiais.

## Extração e método

1. **PDFs** (`scripts/parse_pdfs.py`, `pdftotext -bbox-layout`):
   - Os PDFs (Excel/Vector, Eleven Systems) têm tabelas `Ida`/`Volta` com códigos de
     serviço no cabeçalho (`A`, `PE`, `FPE`, `I`, `V`, `V1`, `V2`, `V1/V2`) e blocos
     horizontais separados por um intervalo maior, cada um com uma etiqueta vertical
     (`Dias úteis`, `Sábados`, `Domingos ou feriados`, `Dias Mercado (expeto feriados)`,
     `Terças, Quartas, Quintas, Sextas (expeto feriados)`).
   - As colunas são obtidas pelos centros X das horas; os blocos são separados por
     intervalos >1,55× o espaçamento típico; a etiqueta de cada bloco é lida no texto
     rodado à esquerda da sua primeira coluna (ordenado de baixo para cima).
   - Validação interna: 21/21 documentos, 43 secções, 0 colunas sem código e 0 linhas
     sem paragem; a única viagem depois da meia-noite (linha 2, 23:50→00:xx) foi
     normalizada para horas 24:xx+ (ex.: `24:00`).
2. **Paragens:** 364 dos 370 nomes dos PDFs correspondem directamente à API; os outros
   6 são tratados por 3 coordenadas OSM, 2 aliases e 1 estimativa:
   - `C.C. Transportes A/B/C` = Terminal Rodoviário de Castelo Branco, cais A/B/C — nós
     OSM `9883565757`, `9883565758`, `4229967281` (rede `MOBICAB`, `local_ref` A/B/C),
     ausentes da API;
   - `R. Eugenia Martins A/B` = `R. EUGENIA LIMA A/B` (paragens 277/278 da API; alias
     documentado no `stop_desc`);
   - `ZI - Rua R` (linha 1) não existe na API nem no OSM: coordenada **estimada** a meio
     entre `ZI - Rua D` e `ZI - Rua I` (`39.8066555, -7.531082`, marcada no `stop_desc`).
   - Nomes repetidos na API (4 casos, todos a <65 m) usam a paragem de menor `id`;
     as restantes coordenadas são exactamente as da API.
3. **Calendários:**
   - Códigos: `A` anual; `PE` período escolar; `FPE` fora do período escolar (férias
     letivas e fins de semana); `I` inverno (set–jun); `V` verão (jul–ago); `V1` julho;
     `V2` agosto; `V1/V2` julho+agosto.
   - Etiquetas de dia: `Dias úteis` = seg–sex exceto feriados; `Sábados` = sábados não
     feriados; `Domingos ou feriados` = domingos + feriados nacionais; `Domingos ou 2ª se
     feriado` = domingos + segundas-feiras que sejam feriado (linha 104);
     `Terças, Quartas, Quintas, Sextas (expeto feriados)` = ter–sex exceto feriados.
   - **Dias de Mercado (`Dias Mercado (expeto feriados)`)**: assume-se a **feira semanal
     de Castelo Branco (todas as segundas-feiras)** nas linhas 106, 107, 112, 113 e 114
     (`cm-castelobranco.pt/.../mercados-e-feiras`); na linha 105 (Maxial do Campo –
     Sarzedas) assume-se o **mercado mensal de Sarzedas, 2.º sábado de cada mês**
     (fonte: `cancioneirocastelobranco.pt/freguesias/sarzedas`). É uma interpretação da
     etiqueta genérica do PDF — documentada e fácil de corrigir no `build_gtfs.py`.
   - Calendário escolar oficial do continente (Despacho n.º 8368/2024, alterado pelo
     Despacho n.º 10430/2026); 2.º período 04/01–19/03/2027, 3.º período até 11/06/2027
     (último dia de 5.º–8.º/10.º; 1.º ciclo até 30/06 não modelado), 1.º período de
     2027/28 13/09–17/12/2027. Feriados nacionais listados no script (`HOLIDAYS`).
4. **Não modelado:** `shapes.txt`, tarifários, tempo real (`mcb.elevensystems.pt`),
   transporte flexível da CIM Beira Baixa.

## Limitações e pressupostos

- Os PDFs das linhas 1–6 e 101–114 são de julho de 2025 (`v.20250715`), ainda
  publicados como os horários oficiais em `mocab.pt/horarios/` a 30/12/2026; a linha 7
  foi actualizada em 30/11/2026. Se o operador publicar novos PDFs, repetir a recolha.
- Os PDFs não têm data de fim nem distinguem feriados locais (só nacionais).
- A etiqueta "Dias Mercado" é ambígua no PDF (não indica o mercado); ver pressupostos
  acima. As linhas 105 e 112–114 só têm serviço de mercado em dias específicos.
- Sem `shapes.txt`; o `direction_id` é 0 (Ida) / 1 (Volta) e 0 na linha circular 7.
- O serviço escolar PE só existe em dias letivos; nas férias escolares (ex.: 30/12/2026)
  não há viagens das linhas 5/6/103/111 — o validador assinala
  `trip_coverage_not_active_for_next7_days`.

## Validação

```bash
java -jar /root/gtfs-validator.jar -i mobicab.zip -o validation -c PT
```

Relatório em `validation/report.json` (cópia em `validation_report.json`); MobilityData
`gtfs-validator` **9.0.1**, `-c PT`, **0 erros**. Avisos: `missing_recommended_file`
(`shapes.txt`) e `trip_coverage_not_active_for_next7_days`; informações:
`big_gap_in_service` (41) e `trip_headsign_matches_intermediate_stop` (18).

## Como actualizar

```bash
cd gtfs/mobicab
python3 scripts/parse_pdfs.py raw/pdfs raw/parsed_schedules.json
python3 scripts/build_gtfs.py
java -jar /root/gtfs-validator.jar -i mobicab.zip -o validation -c PT
```

## Licença

Recolha pessoal não oficial de informação pública ao passageiro (PDFs de `mobicab.pt` e
paragens da API `mcb.elevensystems.pt`). **Sem licença aberta declarada**; não afiliada à
Mobicab, Rodonorte Castelo Branco ou Município de Castelo Branco. Se o operador
disponibilizar um GTFS oficial ou pedir a remoção, este feed deve ser substituído/retirado.
