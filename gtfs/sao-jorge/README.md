# Rumo à Natureza — São Jorge (Açores) — GTFS pessoal não oficial

> **Shapes OSRM aproximados (30/12/2026):** `shapes.txt` gerado com OSRM (`router.project-osrm.org`, fallback `routing.openstreetmap.de`, cache em `raw/osrm_*.json`) para 10 sequências únicas de paragens e atribuído em `trips.txt`: 10 shapes, 4363 pontos, 14 viagens; 0 fallbacks OSRM. Script: `add_shapes_osrm.py`. Validação MobilityData 9.0.1 (`-c PT`): **0 erros** (avisos: nenhum). Limitações: shapes **aproximados** (snapping OSRM; paragens com coordenadas aproximadas podem originar desvios/espigões) e não oficiais.

Recolha pessoal e não oficial dos 5 horários em imagem publicados em
<https://rumoanatureza.pt/carreiras-2/> (verificados a **30/12/2026**; imagens
carregadas em abril/2025). Não é um feed oficial nem endossado pela Rumo à Natureza.
**Licença aberta não declarada** — confirmar autorização antes de redistribuir
oficialmente; se o operador pedir, o feed sai.

- **Fuso:** `Atlantic/Azores`
- **Janela GTFS:** `2026-12-30` a `2027-12-31` (fim de modelação; a fonte não indica validade)
- **Validador:** MobilityData GTFS Validator 9.0.1 (`-c PT`) — **0 erros**;
  único aviso: `missing_recommended_file` (`shapes.txt` em falta).
- **Build:** `scripts/build_sao_jorge.py` (Python padrão; gera `sao-jorge.zip` determinístico).
- **Fonte / hashes:** imagens em `raw/` (fora do repo; hashes abaixo).

## Resultado

| Rota | Carreira (fonte) | Dias | Viagens | Paragens usadas |
|---|---|---|---:|---:|
| `SJ_NORTE` | Carreira Norte — Velas ↔ Calheta | segunda a sexta | 4 | 9 |
| `SJ_ROSAIS` | Carreira Rosais — Velas ↔ Rosais | segunda a sexta | 4 | 3 |
| `SJ_SUL` | Carreira Sul — Topo ↔ Calheta ↔ Velas | segunda a sexta | 2 | 15 |
| `SJ_SABADO_SUL` | Carreira Sábado Sul — Manadas ↔ Rosais ↔ Velas | sábado | 2 | 10 |
| `SJ_SABADO_NORTE` | Carreira Sábado Norte — Topo ↔ Calheta ↔ Velas | sábado | 2 | 16 |
| **Total** | | | **14** | **23 distintas** |

- **5 rotas, 14 viagens, 23 paragens, 130 `stop_times`**, 0 shapes.
- Calendários `MF` (segunda–sexta) e `SAT` (sábado), conforme os cabeçalhos das imagens
  («SEGUNDA A SEXTA-FEIRA» / «SÁBADO»). **Feriados não modelados** (a fonte não indica
  excepções; confirmar no operador). Não há serviço publicado ao domingo.
- Horas transcritas tal como impressas (nenhuma interpolada). Nas tabelas, as colunas
  `VOLTA` lêem-se de baixo para cima (a ordem das paragens é a da `IDA`); nas viagens
  circulares (`SJ_SABADO_NORTE`, `SJ_SABADO_SUL`) `Relvinha`/`Rosais (Igreja)` aparecem
  duas vezes, como na fonte.

## Coordenadas e limitações

- Sem coordenadas oficiais; usam-se coordenadas **aproximadas** por localidade
  (Nominatim/OSM, pontos conhecidos: Igreja dos Rosais, Centro de Saúde da Calheta/Relvinha,
  Vila do Topo, Urzelina, etc.), indicadas em `stop_desc`.
- **`Rosais (Ponta)`**: o horário dá 5 min desde `Rosais (Igreja)`, enquanto a Ponta dos
  Rosais/Farol fica a ~7 km; assume-se uma paragem local em Rosais (coordenada aproximada
  na povoação), não o farol.
- **`Ribeira de Vimes (Serra)`**: coordenada aproximada na zona da Serra do Topo/Fajã dos
  Vimes; o nome sugere a parte alta da ribeira.
- **ATLANTICOLINE não incluída:** a imagem `ATLANTIQUE.png` diz expressamente «Este
  horário apenas se realiza nos meses de JULHO E AGOSTO de 2025» — serviço sazonal de
  2025, fora da janela do feed.

## Hashes das fontes (30/12/2026)

```
carreira_norte.png         6d2f9f5f6fcc191c9d89c873a9987a797e1f9ebb7207a98ba08cd859c733469f  26 515 B
carreira_rosais.png        4ae516729ac328c0717590900119b5cc4d06ab71e0e020aaef26d75f67a2cd25  12 421 B
carreira_sul.png           33df87499073fdfbc19a6115732dbf648d8be1cce220b2632f3fe1ad385abeac  33 723 B
carreirasabadosul.png      73533575cc970b74d43b9c540f8313d74fc975799de6b16e0fef8e01b74f97cd  24 535 B
carreira_sabado_norte.png  f35d0d257dda7d27377a9e475b8939c1022f58d0fd7d793b5cb4ed03edcd67ee  32 307 B
ATLANTIQUE.png             a4fb2314daace187c6754820f5db8ef1974ad52210fd080ebc0ebd20240155a2  218 469 B (não usada)
carreiras.html             5420ef7db14d3c26f32f18514f2b3b128f9b2f3efd74e08c3678d8240424604  71 866 B
```

## Actualizar

```sh
python3 scripts/build_sao_jorge.py
java -jar gtfs-validator.jar -i sao-jorge.zip -o validation -c PT
```

Validação completa em `validation/report.json` / `report.html`.
