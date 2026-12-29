# GTFS pessoal (não oficial) — CIM Alto Minho / Autoridade de Transportes do Alto Minho

Recolha pessoal, **não oficial e não publicada**, dos horários públicos ao passageiro
publicados pela CIM Alto Minho em
<https://www.cim-altominho.pt/pt/transportes-publicos/>.

- **Data de recolha:** 2026-12-29
- **Âmbito convertido:** rede inter-regional/intermunicipal da CIM (16 linhas únicas) +
  rede municipal de **Caminha** (3 linhas). Inclui-se um zip combinado (19 linhas).
- **Validação:** MobilityData GTFS Validator **9.0.1**, `-c PT`: **0 erros** nos três zips
  (avisos documentados abaixo).
- **Não foi publicado nada** (R2, Drive, PR, etc.).

> Nota de acesso: a partir desta máquina `cim-altominho.pt` não resolvia em DNS; a recolha
> usou o mesmo site em `https://www.cim-altominho.pt/...`. O HTML das 11 subpáginas e o
> manifesto com todos os URLs ficam em `raw/`.

## Ficheiros produzidos

| Caminho | Conteúdo |
|---|---|
| `pdf/` | 101 PDFs descarregados (18 inter-regionais/intermunicipais + 83 municipais) |
| `raw/transportes-publicos.html`, `raw/linhas-*.html` | Páginas-fonte (11 subpáginas, incluindo Melgaço sem PDFs) |
| `raw/manifest.json` | URLs, etiquetas, data de recolha, nº de páginas, camada de texto/OCR |
| `raw/classification.csv` / `.json` | Classificação dos 101 PDFs (concelho, linha, estado, notas) |
| `raw/text/` | Extração `pdftotext -layout` dos PDFs com camada de texto |
| `raw/ocr/`, `raw/ocr400/` | OCR Tesseract (`por`, 300/400 dpi) dos 12 PDFs inter-regionais que são imagem/scan |
| `raw/geocode_cache.json` | Cache Nominatim (OSM) usada na geocodificação |
| `data/stops_coords.json` | Coordenadas finais das 84 paragens (com origem/nota) |
| `scripts/` | Scripts reprodutíveis: `fetch_site.py`, `geocode.py`, `schedules.py`, `build_gtfs.py`, `classify.py` |
| `gtfs/cim-alto-minho-inter.zip` | GTFS só da rede inter-regional/intermunicipal |
| `gtfs/cim-alto-minho-caminha.zip` | GTFS só do município de Caminha |
| `gtfs/cim-alto-minho-inter-caminha.zip` | GTFS combinado (inter + Caminha), IDs prefixados (`INTER_*`, `CAMINHA_*`) |
| `validation/report-*.json` | Relatórios do validador MobilityData 9.0.1 |
| `gtfs/*/` | Conteúdo textual dos três feeds antes de zipar |

## Contagens e validação

| Feed | Linhas | Paragens | Viagens | `stop_times` | Agências | Erros | Avisos |
|---|---:|---:|---:|---:|---:|---:|---:|
| `cim-alto-minho-inter.zip` | 16 | 76 | 140 | 772 | 6 | **0** | 3 |
| `cim-alto-minho-caminha.zip` | 3 | 10 | 10 | 36 | 1 | **0** | 1 |
| `cim-alto-minho-inter-caminha.zip` | 19 | 84 | 150 | 808 | 6 | **0** | 3 |

Comando usado:

```bash
java -jar /tmp/opencode/gtfs-validator.jar \
  -i gtfs/cim-alto-minho-inter.zip -o /tmp/val_cim_alto_minho_inter -c PT
# idem para caminha e inter-caminha
```

Avisos (todos os zips têm 0 erros):

- `missing_recommended_file: shapes.txt` — não há `shapes.txt` (o GTFS não tem geometria
  das rotas; só paragens/horários). É um ficheiro recomendado, não obrigatório.
- `stops_too_close` (2 pares no feed inter/combined) — `S. Pedro da Torre` e
  `S. Pedro Torre - Cruzamento` partilham a mesma coordenada aproximada; `Valença C.C.T.`
  e `Valença Terminal` também foram assumidos como o mesmo Centro Coordenador de
  Transportes de Valença. Os rótulos originais dos PDFs foram preservados como paragens
  distintas.
- Info `big_gap_in_service` — serviços escolares têm lacuna em julho/agosto (modelação
  aproximada do período escolar; ver limitações).

## Cobertura por página / concelho

Total: **101 PDFs** (18 inter + 83 municipais), todos descarregados. **19 convertidos**
(16 inter + 3 Caminha), **2 arquivados como duplicados** (inter), **80 pendentes**.
**89 PDFs** têm camada de texto; **12** são imagem/scan e foram lidos por OCR.

| Página / concelho | PDFs | Convertidos | Pendentes | Observações |
|---|---:|---:|---:|---|
| Inter-regional / Intermunicipal (CIM) | 18 | 16 | 0 | 12 scan/OCR + 6 texto; 1 duplicado antigo + 1 duplicado com título invertido arquivados |
| Caminha | 3 | 3 | 0 | Todos com texto; município completo |
| Arcos de Valdevez | 13 | 0 | 13 | Todos com texto |
| Melgaço | 0 | 0 | 0 | A página não tem PDFs: remete para o portal municipal `cm-melgaco.pt` |
| Monção | 9 | 0 | 9 | Todos com texto |
| Paredes de Coura | 5 | 0 | 5 | Todos com texto |
| Ponte da Barca | 7 | 0 | 7 | Todos com texto |
| Ponte de Lima | 23 | 0 | 23 | Todos com texto |
| Valença | 6 | 0 | 6 | Todos com texto |
| Viana do Castelo | 14 | 0 | 14 | Rede urbana TUViana não duplicada (já noutro feed); os 14 PDFs são serviços municipais/freguesias |
| Vila Nova de Cerveira | 3 | 0 | 3 | Todos com texto |

Não existe página de Esposende no site da CIM Alto Minho (não é município associado).
O site listou **11 subpáginas** de transporte (1 inter-regional + 10 municípios), não 15.

## Linhas convertidas

Todas as linhas são autocarro (`route_type=3`), `agency_timezone=Europe/Lisbon`.
Operadores e datas/versões vêm dos próprios PDFs.

| ID GTFS | Linha | Operador | PDF (versão/data) | Dias modelados |
|---|---|---|---|---|
| INTER_01 | Arcos de Valdevez – Ponte da Barca – Ponte de Lima | Salvador Alves Pereira & Filhos, Lda. | v03 2026-09-21 (texto) | Seg–Sex excepto feriados |
| INTER_02 | Braga – Viana do Castelo | António dos Prazeres da Silva & Filho, Lda | v01 2025-10-20 (texto) | Dias úteis (Seg–Sex) |
| INTER_03 | Caminha – Viana do Castelo | Empresa de Transportes Courense, Lda. | v03 2026-11-04 (texto) | a) dias úteis todo o ano; e) período escolar |
| INTER_04 | CCT Melgaço – Albergaria – CCT Monção | Auto Viação Melgaço, Lda. | v01 2025-10-20 (OCR) | Seg–Sex, período escolar |
| INTER_05 | Monção – Viana do Castelo | Empresa de Transportes Courense, Lda. | v01 2025-10-20 (OCR) | ida a) escolar; volta b) fora do escolar excepto agosto; volta a) escolar |
| INTER_06 | Paredes de Coura – Viana do Castelo | Empresa de Transportes Courense, Lda. | v01 2025-10-20 (texto) | Seg–Sex, período escolar |
| INTER_07 | Paredes de Coura – Monção / Melgaço | Empresa de Transportes Courense, Lda. | v01 2025-10-20 (OCR) | Seg–Sex, excepto agosto |
| INTER_08 | Valença – Paredes de Coura (S. Pedro da Torre) | Empresa de Transportes Courense, Lda. | v01 2025-10-20 (OCR) | Seg–Sex, período escolar |
| INTER_09 | Paredes de Coura – Valença – Monção (desdobramento) | Empresa de Transportes Courense, Lda. | v01 2025-10-20 (texto) | Seg–Sex, P.E. (período escolar) |
| INTER_10 | Ponte de Lima – Arcos de Valdevez por Refóios | Empresa de Transportes Courense, Lda. | v02 2026-03-17 (OCR) | Seg–Sex, período escolar |
| INTER_11 | Ponte de Lima – Paredes de Coura | Auto Viação do Minho, Lda. | v01 2025-10-20 (OCR) | a) Seg–Sex excepto feriados; b) 1 Set–30 Jun |
| INTER_12 | Ponte de Lima – Viana do Castelo (por Darque) | Transcunha - Transportes Rodoviários de Viana, Lda | v03 2025-03-30 (OCR) | “a) Anual”: assumido diário todo o ano |
| INTER_13 | Ponte de Lima – Viana do Castelo (por Lanheses) | Auto Viação do Minho, Lda. | v01 2025-10-20 (OCR) | a) Seg–Sex; b) Sábados; ambos excepto feriados e com nota de exclusões |
| INTER_14 | Sopo – Vila Nova de Cerveira – Valença | Empresa de Transportes Courense, Lda. | v01 2025-10-20 (texto) | a) Seg–Sex escolar; b) quarta-feira escolar |
| INTER_15 | Vila Nova de Cerveira (Lanhelas) – Caminha | Empresa de Transportes Courense, Lda. | v01 2025-10-20 (OCR) | Seg–Sex, período escolar |
| INTER_16 | Vila Nova de Cerveira – Monção | Empresa de Transportes Courense, Lda. | v01 2025-10-20 (OCR) | Seg–Sex, período escolar |
| CAMINHA_01 | Argela – Venade – Caminha | Empresa de Transportes Courense, Lda. | v02 2026-11-04 (texto) | Seg–Sex, período escolar |
| CAMINHA_02 | Riba de Âncora – Âncora | Empresa de Transportes Courense, Lda. | v01 2026-03-30 (texto) | Seg–Sex, período escolar |
| CAMINHA_03 | Vilar de Mouros – Caminha | Empresa de Transportes Courense, Lda. | v01 2025-10-20 (texto) | Seg–Sex, período escolar |

PDFs arquivados e não convertidos:

- `linhas-inter-regionais-e-intermunicipais__arcos_de_valdevez_y_ponte_da_barca_ponte_de_lima.pdf`
  — versão antiga (v02, 2026-03-17) da linha INTER_01; existe um v03 mais recente
  (`arcos_barca_ponte_de_lima_v2.pdf`, 2026-09-21) que foi o usado.
- `linhas-inter-regionais-e-intermunicipais__paredes_de_coura_y_s._pedro_torre_valenca.pdf`
  — mesmo horário de `valenca_y_paredes_de_coura.pdf`, apenas com o título invertido.

### Correcções de gralhas evidentes nos PDFs

Os horários foram transcritos como impressos, exceto gralhas que quebravam a ordem
cronológica (registadas em `route_desc` e em `scripts/schedules.py`):

- INTER_01, ida 16:05: S. Martinho `13:35` → `16:35` (entre 16:30 e 16:50).
- INTER_03, ida e) 16:00: Âncora `16:02` → `16:12` (entre 16:10 e 16:20).
- INTER_05, volta a) 17:30: Lanhelas `18:55` → `18:10` (entre Seixas 18:05 e VNC 18:15).
- INTER_11, ida b) 14:15: Bárrio `14:04` → `14:40` (entre Pereiro 14:25 e Arcozelo 14:45;
  padrão das outras viagens).
- INTER_12, volta 13:40: S. M. Geraz do Lima `14:00` → `14:05` (impresso igual a Dedo;
  evita velocidade impossível).
- INTER_07: subtítulo do PDF diz “PARADES DE COURA - MELGAÇO”, mas o título é
  “PAREDES DE COURA - MONÇÃO”; a volta começa em Melgaço.
- Caminha/Vilar de Mouros: existe um marcador `b)` solto no cabeçalho de uma viagem de
  volta sem legenda; assumida como `a)` (período escolar).
- INTER_13: a nota do PDF (“não se realiza na 3.ª feira de Carnaval, 24 e 31 de dezembro”)
  foi aplicada aos serviços a) e b); em 2027 remove 2027-02-09, 2027-12-24 e 2027-12-31.
- `Caminha` usa `Vilarelho` como terminal nas linhas municipais e na INTER_15 (o PDF diz
  Caminha no título mas a paragem é Vilarelho).

## Calendários e validade

- `feed_start_date=20261229`, `feed_end_date=20271231` — **validade assumida** para a
  compilação, não declarada oficialmente pela CIM. Os PDFs têm datas de versão entre
  2025-03-30 e 2026-11-04; assume-se que são os horários em vigor na data de recolha.
- `calendar.txt` + `calendar_dates.txt` (exception_type=2) removem feriados nacionais
  portugueses no intervalo (Ano Novo, Sexta-feira Santa, Páscoa, 25 de Abril, 1 de Maio,
  10 de Junho, 15 de Agosto, 5 de Outubro, 1 de Novembro, 1 e 8 de Dezembro, Natal).
- **Período escolar:** modelado aproximadamente como Seg–Sex em setembro–junho
  (removidos julho e agosto de 2027), sem conhecer o calendário escolar oficial nem as
  férias escolares do Natal/Páscoa. Viagens “período escolar” só existem nesses dias
  aproximados.
- “Fora do período escolar, exceto agosto” (INTER_05 b) foi modelado como Seg–Sex todo o
  ano exceto agosto; é uma aproximação.
- “Anual” (INTER_12, por Darque) não indica dias no PDF; foi assumido **diário todo o
  ano**.
- Feriados municipais não são tratados (só feriados nacionais).
- Sem `shapes.txt`: não há geometria de viagem.

## Paragens e geocodificação

- **84 paragens** no total (76 inter + 8 adicionais de Caminha); nomes e ordem conforme os
  PDFs, com normalização de variantes (`S. Pedro da Torre (x)` → `S. Pedro da Torre`,
  `CCT Monção` → `C.C.T. Monção`, `Terminal Vila Nova de Cerveira` → `Vila Nova de Cerveira`,
  etc., em `scripts/schedules.py:STOP_ALIASES`).
- Coordenadas obtidas por **Nominatim/OSM** com cache (`raw/geocode_cache.json`) e
  intervalo ≥1,1 s; havendo resultado de assentamento preferiu-se o centro da localidade
  ao centroide do concelho.
- **Sem coordenadas oficiais de paragem.** Muitas coordenadas são o centro da freguesia/
  vila, não a paragem exacta. Coordenadas explicitamente aproximadas (e marcadas em
  `stop_desc`):
  - `Corvos`, `Freixo` (Braga–Viana, entre Prado/Balugães — ausentes do OSM/Nominatim);
  - `Dedo` (entre Geraz do Lima e Darque — ausente do OSM/Nominatim);
  - `Pereiro` (entre Paredes de Coura e Bárrio — ausente do OSM/Nominatim);
  - `S. Martinho` (Rua Foral de São Martinho, Santa Cruz do Lima — aproximado);
  - `Sr.ª da Lapa` (entre Vilar de Mouros e Cruzeiro — sem ponto OSM inequívoco);
  - `Coura Seixas` (aprox. junto ao nó OSM “Coura”, Seixas/Caminha);
  - `S. Bento da Lagoa` (Lagoa, S. Pedro da Torre, Valença);
  - `Vilar` (Vilar, Cerdal, Valença);
  - `Agrup. Esc. Muralhas do Minho` (assumido Escola Básica Deu-la-Deu Martins, Monção);
  - `Valença Terminal` = `Valença C.C.T.` (Centro Coordenador de Transportes de Valença).
- `S. Bento da Porta Aberta` foi geocodificado para a Igreja de São Bento da Porta Aberta
  em Linhares (Paredes de Coura), **não** para o santuário homónimo de Terras de Bouro
  (o contexto da linha é Paredes de Coura/Valença).

## Limitações e o que falta

1. **80 PDFs municipais por converter** (todos com camada de texto): Arcos de Valdevez
   (13), Monção (9), Paredes de Coura (5), Ponte da Barca (7), Ponte de Lima (23),
   Valença (6), Viana do Castelo (14, excluindo a rede urbana TUViana já noutro feed),
   Vila Nova de Cerveira (3). A classificação está em `raw/classification.csv`.
2. **Melgaço:** a página da CIM não publica PDFs, remete para o portal municipal
   <https://www.cm-melgaco.pt/viver/areas-de-atividade/centro-coord-de-transportes/>,
   que não foi recolhido.
3. **Horários escolares:** datas escolares aproximadas; podem existir dias sem serviço em
   férias escolares ou dias de serviço em setembro que o modelo não distingue.
4. **Coordenadas:** sem pontos oficiais de paragem; algumas aproximadas (lista acima).
   Não há `shapes.txt`, nem dados em tempo real, tarifas ou acessibilidade.
5. **Gralhas/correcções:** as correcções acima são interpretações documentadas; os PDFs
   originais ficam em `pdf/` para auditoria.
6. **Viana do Castelo urbano (TUViana)** não foi duplicado por indicação do pedido; os 14
   PDFs municipais de Viana são serviços de freguesia/escolares e ficam pendentes.
7. **Estado:** compilação pessoal não oficial, não validada pela CIM, municípios ou
   operadores.

## Licença e atribuição

- Os horários PDF são informação pública ao passageiro publicada pela **CIM Alto Minho**
  e pelos municípios/operadores indicados em cada PDF; os PDFs originais mantêm os
  direitos dos respectivos autores. Não foi identificada uma licença aberta explícita
  para os PDFs.
- Esta compilação GTFS é **pessoal e não oficial**, sem garantia; deve ser redistribuída
  com atribuição a `cim-altominho.pt` e aos operadores/municípios. `feed_info.txt` e
  `attributions.txt` apontam para
  <https://www.cim-altominho.pt/pt/transportes-publicos/> e listam os operadores e o
  Município de Caminha.
- Coordenadas: © OpenStreetMap contributors, dados ODbL (Nominatim); cache em
  `raw/geocode_cache.json`.
