# AzoresBus — São Miguel (Açores) — GTFS pessoal **não oficial**

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 189 sequências únicas de paragens e atribuído em `trips.txt`: 189 shapes, 108861 pontos, 975 viagens; 76 paragens aproximadas a mais de 300 m do traçado não foram inseridas (daí `stop_too_far_from_shape`). Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: `fast_travel_between_consecutive_stops` (1176), `fast_travel_between_far_stops` (222), `stop_too_far_from_shape` (439), `stops_too_close` (7518)). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.
Feed GTFS **pessoal e não oficial** da rede de autocarros de São Miguel operada pela
**AzoresBus**, compilado a partir dos 56 horários públicos em PDF publicados em
<https://azoresbus.pt> (índice consultado em **2026-12-29**).

Não há relação com a AzoresBus, com a Eleven Systems ou com entidades públicas. O feed não
foi publicado nem enviado a nenhum catálogo.

## Fontes

- Índice público JSON dos horários:
  `https://azb.elevensystems.pt/api/cms/Schedules/Career` — guardado em `raw/career.json`.
- 56 PDFs oficiais em `https://azoresbus.pt/downloads/schedules/LINHA_<linha>.pdf`
  (descarregados em `pdf/`; ~50 MB no total).
- Página do operador: <https://azoresbus.pt>.
- Coordenadas aproximadas: **Nominatim / OpenStreetMap** (consulta limitada a São Miguel),
  © OpenStreetMap contributors, ODbL 1.0. Cache em `data/geocode_cache.json` e resultados
  em `data/locality_geocode.json`.

Não foi encontrado GTFS oficial nem API de horários estruturados. O endpoint acima apenas
indexa os PDFs; os dados de paragens, horários e dias de serviço estão nos PDFs.

## Estrutura dos PDFs (classificação)

- **56 PDFs**, **91 páginas**: 29 ficheiros com 1 página, 23 com 2 páginas e 4 com 4 páginas
  (`102`, `103`, `315`, `316`).
- **Todos os 56 têm texto extraível** (gerados a partir de Excel com `Microsoft: Print To
  PDF`; títulos `route_schedules_saomiguel_*.xlsx`, datas de geração entre 2026-08-18 e
  2026-12-14). **Nenhum é imagem/scan**; foi usado `pdftotext -layout` e
  `pdftotext -bbox-layout`, sem OCR. Texto extraído: 1 175 a 54 317 caracteres por PDF.
- Estrutura típica:
  - título com número e nome da linha (ex.: `101 Ponta Delgada - Ribeirinha`);
  - uma ou duas tabelas por página, com cabeçalho `IDA`/`OUTBOUND` ou `VOLTA`/`INBOUND`
    (algumas linhas não têm estes rótulos) e, nalguns casos, `| DIAS ÚTEIS`,
    `| SÁBADOS` ou `| FINS DE SEMANA E FERIADOS`;
  - cabeçalho de serviço em duas linhas alinhadas sobre as colunas de horas: prefixo
    (`A`, `E`, `FE`, `JS`) numa linha e sufixo (`U`, `S`, `DF`, `SDF`, ou dias `2`–`6`)
    na outra; o código completo é `A-U`, `E-2345`, `JS-DF`, etc.;
  - paragens em linhas seguidas (nome + horas alinhadas por coluna; `-` = não serve
    nessa viagem);
  - 5 PDFs têm células de **chegada/partida (`C`/`P`)** para a mesma paragem:
    `102`, `105`, `110`, `E01`, `E02` (13 paragens no total; convertidas para
    `arrival_time`/`departure_time` distintos);
  - legenda no rodapé com o significado dos códigos de serviço;
  - **não há códigos de paragem**, coordenadas, datas de validade nem formas (shapes).
- Total extraído: **112 secções/tabelas**, **985 colunas/viagens**, **832 paragens únicas**
  (nomes exatamente como nos PDFs), **5 990** ocorrências paragem-linha.
- 49 secções `IDA/OUTBOUND`, 49 `VOLTA/INBOUND` e 14 secções sem rótulo de direção em 12
  PDFs (`203`, `221`, `222`, `301`, `303`, `305`, `306`, `323`, `328`, `335`, `N01`,
  `N03`). Estas foram tratadas como `direction_id=0` (circulares ou sentido único);
  `301` e `303` têm duas tabelas (dias úteis e fins de semana) ambas no mesmo sentido.

## O que foi convertido

Pipeline reprodutível em `scripts/`:

1. `pdftotext -bbox-layout` de cada PDF para `bbox/*.html` (intermédio; `txt/` tem o
   `pdftotext -layout` para inspeção).
2. `python3 scripts/parse_pdfs.py bbox data/timetables.json` — parser por coordenadas
   X das palavras (`lxml`), deteta cabeçalhos de códigos, alinha colunas, associa
   paragens a horas e resolve pares `C`/`P`; **0 avisos** no conjunto dos 56 PDFs.
3. `python3 scripts/geocode.py` — geocodificação Nominatim/OSM (com cache; 1 pedido/s).
4. `python3 scripts/make_gtfs.py` — gera `out/gtfs/*.txt`, `out/azoresbus.zip` e
   `data/gtfs_stats.json`.

### Conteúdo do feed (`out/azoresbus.zip`, 272 KB)

| Ficheiro / entidade | Quantidade |
|---|---:|
| `routes.txt` | 56 linhas (`AB_101` … `AB_N05`) |
| `trips.txt` | 985 viagens (566 `direction_id=0`, 419 `direction_id=1`) |
| `stops.txt` | 832 paragens únicas |
| `stop_times.txt` | 42 930 registos |
| `calendar.txt` | 21 serviços (`service_id` = código do PDF) |
| `calendar_dates.txt` | 94 exceções (feriados nacionais de 2027) |
| `agency.txt` | AzoresBus, **`Atlantic/Azores`** |
| `feed_info.txt` | português, `2026-12-29` a `2027-12-31` |
| `attributions.txt` | atribuição a `https://azoresbus.pt` |

Cobertura: **todas as 56 linhas e todas as 985 colunas de horário dos PDFs** foram
convertidas (nenhuma coluna vazia). Serviços por tipo de código:

| Serviço | Dias no GTFS | Viagens |
|---|---|---:|
| `A-U` | seg–sex | 441 |
| `A-S` | sábado | 217 |
| `A-DF` | domingo (+ feriados) | 136 |
| `A-SDF` | sábado–domingo (+ feriados) | 2 |
| `A-2345`, `A-35`, `A-6` | seg–qui / ter,qui / sex | 2 + 2 + 2 |
| `E-U` | seg–sex (escolar) | 105 |
| `FE-U` | seg–sex (férias escolares) | 38 |
| `E-4`, `E-5`, `E-6`, `E-23`, `E-24`, `E-46`, `E-2345`, `E-2346`, `E-356`, `E-456` | máscara semanal escolar | 2+2+2+1+2+1+5+1+2+2 |
| `JS-S`, `JS-DF` | sáb / dom, apenas 2027-06-01 a 2027-09-30 | 10 + 10 |

### Calendário

- `calendar.txt` cobre **2026-12-29 a 2027-12-31** (os PDFs não indicam datas de início/fim;
  assume-se validade até ao fim de 2027; verificar alterações no site).
- Prefixos: `A` = anual; `E` = escolar; `FE` = férias escolares; `JS` = junho a setembro.
- Dias: `U` = seg–sex; `S` = sábado; `DF` = domingo/feriados; `SDF` = fim de semana/feriados;
  dígitos `2`–`6` = 2.ª–6.ª feira (segunda a sexta).
- `JS-*`: restrito a 2027-06-01..2027-09-30.
- **Feriados nacionais de 2027** (incluindo Sexta-feira Santa) foram acrescentados em
  `calendar_dates.txt`: os serviços `-DF`/`-SDF` passam a operar nesses dias e os restantes
  serviços desse dia são cancelados. **Não** estão incluídos feriados municipais nem o Dia
  da Região Autónoma dos Açores (Pentecostes), porque variam e não constam dos PDFs.

### Coordenadas das paragens

As paragens dos PDFs não têm coordenadas. Para satisfazer o GTFS (lat/lon obrigatórios em
`stops.txt`), foi feita geocodificação **aproximada e documentada**, sem inventar pontos
exatos:

- **802 paragens**: coordenadas do **centro da localidade** (prefixo antes de `(`, ex.:
  `P. Delgada`, `Ribeira Grande`) via Nominatim/OSM; `stop_desc` explica a aproximação.
- **22 paragens**: geocodificação pela pesquisa do nome (paragens sem prefixo/localidade
  entre parênteses, ex.: `Agriloja`, `Lomba da Cruz`, `Salga`, `Ponta Garça`, `Gramas de
  Baixo/Cima`; alguns nomes usam alias para a localidade correta, ex.: `EBI de Arrifes` → Arrifes).
- **8 paragens**: média das coordenadas das paragens vizinhas resolvidas na mesma rota
  (`neighbour_average`), por não terem resultado no OSM:
  `Amâncio Rocha (Estr. Regional)`, `Amâncio Rocha (Qta. N. Sra. Lurdes)`,
  `Calços de Maia`, `Casa de Galo`, `Gaiteira (Redondo de São João)`,
  `Provise/Serviel`, `Redondo da Ribeira Quente`, `Tecnovia`.
- **0 paragens** ficaram com coordenada de recurso no centro da ilha.

Todas as linhas de `stops.txt` têm `stop_desc` a indicar a origem da coordenada. Várias
paragens da mesma localidade partilham o mesmo ponto — **não usar este feed para navegação
pedonal nem para localização exata de paragens**.

## Validação (MobilityData GTFS Validator 9.0.1)

Comando:

```bash
java -jar /tmp/opencode/gtfs-validator.jar -i out/azoresbus.zip -o /tmp/val_azoresbus -c PT
```

Resultado: **0 erros**. Relatório guardado em `validation/report.json`. Avisos
(documentados, resultantes sobretudo das coordenadas aproximadas e da ausência de shapes):

| Aviso | Ocorrências | Motivo |
|---|---:|---|
| `fast_travel_between_consecutive_stops` | 1 176 | paragens com coordenada de localidade aproximada (velocidades aparentes altas entre localidades) |
| `fast_travel_between_far_stops` | 222 | idem |
| `stops_too_close` | 7 518 | paragens da mesma localidade partilham o mesmo ponto aproximado |
| `missing_recommended_file` (`shapes.txt`) | 1 | não há formas nos PDFs; não foram inventadas |

Avisos informativos: `big_gap_in_service` (1, serviço escolar `E-4` só às quartas) e
`too_many_consecutive_stop_times_with_same_time` (2, paragens circulares repetidas).

## Limitações e o que falta

- **Serviços escolares (`E-*`) e de férias escolares (`FE-*`)**: o GTFS `calendar.txt`
  não modela calendário escolar. Foram codificados com a máscara semanal indicada nos PDFs;
  por isso `E-*` aparece em todos os dias úteis (mesmo em férias/feriados escolares) e
  `FE-*` em todos os dias úteis. Para uso real, é necessário filtrar pelo calendário
  escolar oficial de 2026/2027 e 2027/2028 (ou gerar `calendar_dates.txt` com as datas
  letivas oficiais).
- **Shapes OSRM aproximados**: os PDFs não têm geometria; as viagens são sequências de paragens.
- **Coordenadas aproximadas**: só 22/832 paragens têm geocodificação pelo próprio nome;
  as restantes usam o centro da localidade ou média de vizinhas. Idealmente, obter
  coordenadas oficiais das paragens ou geocodificar cada paragem individualmente com
  validação manual.
- **Feriados**: só nacionais de 2027; faltam feriados municipais (por concelho) e regionais
  (Dia da Região Autónoma dos Açores).
- **Validade**: assume-se 2026-12-29 a 2027-12-31; os PDFs não trazem datas de validade.
  Confirmar sempre em <https://azoresbus.pt> antes de viajar.
- **Direções sem rótulo**: 12 PDFs não indicam IDA/VOLTA; foram tratados como sentido 0.
  Verificar se alguma dessas linhas tem sentido inverso em falta no PDF.
- **Paragens duplicadas/sinónimos**: não foram fundidas paragens com nomes diferentes
  para o mesmo local; cada nome distinto dos PDFs é uma paragem.
- **Sem dados de tarifas, acessibilidade, horários em tempo real nem traduções**.
- **Licença**: não foi encontrada licença explícita para os dados no site do operador.
  Este feed é uma compilação pessoal para uso informativo, com atribuição a
  `azoresbus.pt`; não é oficial e não deve ser redistribuído como se fosse oficial.
  Dados do OpenStreetMap/Nominatim © contribuidores OSM, ODbL 1.0.

## Regerar

```bash
cd /home/bquelhas/projetos/.wt/azoresbus
python3 scripts/parse_pdfs.py bbox data/timetables.json
python3 scripts/geocode.py                  # usa cache; respeita 1 pedido/s no Nominatim
python3 scripts/make_gtfs.py
java -jar /tmp/opencode/gtfs-validator.jar -i out/azoresbus.zip -o /tmp/val_azoresbus -c PT
```

Para voltar a gerar `bbox/*.html` e `txt/*.txt` a partir de `pdf/`:

```bash
for f in pdf/*.pdf; do b=$(basename "$f" .pdf); pdftotext -bbox-layout "$f" "bbox/$b.html"; pdftotext -layout "$f" "txt/$b.txt"; done
```
