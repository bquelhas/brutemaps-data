# GTFS pessoal (não oficial) — Bragança urbano (STUB U1–U3)

Recolha pessoal, factual e **não oficial**, feita em **30 de dezembro de 2026** a partir
da informação pública ao passageiro do **STUB — Serviço de Transportes Urbanos de
Bragança**, no portal municipal e na plataforma própria do serviço. Não é um feed
oficial nem tem endosso da Câmara Municipal de Bragança / STUB.

O feed oficial da **CIM Terras de Trás-os-Montes** (`cim-terras-tras-os-montes`) cobre a
rede interurbana/regional e exclui a rede urbana de Bragança; este feed acrescenta as
**3 linhas urbanas circulares** (U1, U2 e U3). As linhas rurais do STUB (R1–R7, R9–R14) e a linha LI foram
convertidas no feed irmão `gtfs/braganca-rural`; R8 não existe na plataforma e a
restante rede interurbana da CIM TTM está no feed oficial `cim-terras-tras-os-montes`.

## Fontes

- Página municipal do STUB:
  <https://www.cm-braganca.pt/servicos-e-informacoes/logistica-e-mobilidade/mobilidade/stub-servico-de-transportes-urbanos-de-braganca>
  (indica a plataforma própria em <https://bus.cm-braganca.pt/> e o mapa/PDF
  `https://bus.cm-braganca.pt/PDF/Horarios_Linhas_Urbanas_Rurais.pdf`, datado de 2021).
- Plataforma **Bragança Bus** (GMV) do Município de Bragança:
  - catálogo de linhas e paragens: <https://bus.cm-braganca.pt/routes> (página 2 do
    partial view contém U1–U3);
  - coordenadas oficiais das paragens: endpoint público `/map/stopdraw` (POST `iIdStop`);
  - geometria oficial dos percursos: endpoint público `/map/linedraw` (POST
    `iIdRoute`, `iIdLine`);
  - horários regulares por paragem: endpoint público `/routes/stopsschedulespartialview`
    (`iIdStop`, `sDate=2027-01-12`, `iIdActiveRoute`), com a hora de cada paragem em
    cada viagem (as viagens circulares têm a paragem inicial repetida no fim da
    sequência, com horas de partida e chegada).
- **Ressalvas de acesso:** o certificado TLS de `bus.cm-braganca.pt` estava expirado em
  2026-12-30 (recolha com verificação TLS desativada) e `cm-braganca.pt` sem `www` não
  resolvia em DNS nesta máquina. Ficaram guardadas as respostas em `raw/`.

## O que foi convertido

| Linha | Nome | Tipo | Paragens na sequência | Viagens/dia | Shape |
|---|---|---|---:|---:|---|
| U1 | Linha Verde | Circular (Estação Rodoviária) | 35 (34 únicas; início/fim iguais) | 14 | 376 pts |
| U2 | Linha Amarela | Circular (Estação Rodoviária) | 34 (32 únicas; início/fim e Cruzamento Santiago repetidos) | 14 | 505 pts |
| U3 | Linha Vermelha | Circular (Estação Rodoviária) | 33 (32 únicas; início/fim iguais) | 14 | 447 pts |

- **3 rotas, 94 paragens únicas, 42 viagens, 1 428 `stop_times`, 3 shapes** (1 328
  pontos), 1 agência (`STUB`). Todos os horários são o horário planeado da plataforma
  para um dia útil regular (referência 2027-01-12; verificado que é igual nos restantes
  dias úteis do período).
- Partidas da Estação Rodoviária: 07:45, 08:15, 08:45, 09:15, 12:15, 12:45, 13:15,
  13:45, 14:15, 14:45, 17:15, 17:45, 18:15, 18:45 (14 viagens por linha, com regresso à
  Estação Rodoviária entre ~08:05 e ~19:05 conforme a linha). As três linhas têm a mesma
  grelha de partidas, como no mapa da Câmara («das 7h45m às 18h45»).
- Coordenadas e shapes vêm diretamente da plataforma oficial; não foi usada
  geocodificação Nominatim/OSRM. Só houve normalização de caixa em dois nomes oficiais
  em maiúsculas (`AVENIDA CIDADE DE ZAMORA` → `Avenida Cidade de Zamora`, `ROTUNDA DO
  PASTOR` → `Rotunda do Pastor`) para cumprir a recomendação GTFS de *mixed case*.
- **Calendário:** Segunda a Sexta (`WD`), de **2026-12-29 a 2027-08-31** — janela em que
  a plataforma tem horários planeados (2026-12-28 e 2027-09-01 aparecem como sem
  serviço/não planeados; sábados/domingos não têm serviço). Removidos os feriados
  nacionais que caem em dias úteis nessa janela: 2027-01-01, 2027-03-26 (Sexta-feira
  Santa) e 2027-06-10 — o mapa oficial do STUB diz «As linhas urbanas funcionam de 2.ª a
  6.ª excepto feriados». **Nota:** a consulta por data à plataforma devolveu serviço
  também nesses três feriados (a plataforma não parece aplicar exceções de feriados);
  o feed segue a regra escrita oficial e documenta a divergência.

## Validação

```sh
java -jar /tmp/opencode/gtfs-validator.jar -i braganca.zip -o /tmp/val_braganca -c PT
```

**MobilityData GTFS Validator 9.0.1, `-c PT`: 0 erros, 0 avisos, 0 info** (relatório em
`validation/report.json`). Contagens do relatório: 3 rotas, 94 paragens, 3 shapes,
42 viagens, 1 agência.

## Ficheiros

| Caminho | Descrição |
|---|---|
| `braganca.zip` | feed GTFS (U1–U3) |
| `out/braganca/` | CSV antes de compactar |
| `raw/routes_page2.html`, `raw/routes.json` | páginas/extração das linhas U1–U3 (paragens e ordem) |
| `raw/stops.json` | coordenadas oficiais das 94 paragens (`/map/stopdraw`) |
| `raw/shapes.json` | polylines oficiais (`/map/linedraw`) |
| `raw/schedules.json` | horários por paragem/viagem em 2027-01-12 (`/routes/stopsschedulespartialview`) |
| `raw/metadata.json` | URLs, data de recolha, sondagens de calendário e notas de acesso |
| `raw/stub_page.html`, `raw/stub_page_alt.html`, `raw/platform_terms.html` | página municipal do STUB e termos da plataforma |
| `scripts/fetch_sources.py` | recolha online e gravação de `raw/` |
| `scripts/build_gtfs.py` | construção offline do GTFS a partir de `raw/` |
| `scripts/validate.sh` | validação MobilityData 9.0.1 e cópia do relatório |
| `data/feed_summary.json` | resumo de contagens/validade |

Reproduzir offline a partir de `raw/`:

```sh
python3 scripts/build_gtfs.py
./scripts/validate.sh
```

Recolher de novo (online, a partir de 2026-12-30): `python3 scripts/fetch_sources.py`
(requer acesso a `bus.cm-braganca.pt`; na altura o certificado estava expirado).

## Limitações

1. **Recolha pessoal não oficial**, sem validação da Câmara Municipal de Bragança, do
   STUB ou da GMV; a plataforma pode alterar horários/períodos sem aviso. Validade
   limitada a 2026-12-29 – 2027-08-31 (janela planeada observada na plataforma).
2. **Só as 3 linhas urbanas U1–U3**; as rurais R1–R14, a LI e a zona industrial ficam de
   fora (a CIM TTM já cobre a rede interurbana, mas não estas urbanas nem
   necessariamente as rurais do STUB).
3. O PDF/mapa de 2021 (`Horarios_Linhas_Urbanas_Rurais.pdf`) foi usado apenas como
   contexto/confirmação da regra de funcionamento em dias úteis; os horários e shapes
   atuais vêm da plataforma de 2026.
4. **Feriados:** o feed exclui os feriados nacionais em dias úteis segundo o texto do
   mapa oficial, embora a consulta por data à plataforma os apresente como dia de
   serviço; feriados municipais e alterações especiais (ex.: Natal, 24/31 de dezembro)
   não estão modelados exaustivamente.
5. Sem tempo real, tarifas, acessibilidade, `block_id` ou dados de bilhética; a
   plataforma tem informação em tempo real que não faz parte de um GTFS estático.
6. Paragens repetidas na mesma viagem circular (Estação Rodoviária no início/fim e
   Cruzamento Santiago na U2) aparecem como sequências distintas, tal como na fonte.
7. Sem endereço, telefone ou email de agência (não constam de forma estável/verificável
   nas fontes recolhidas).

## Licença e uso

- A informação é pública ao passageiro no site da Câmara Municipal de Bragança e na
  plataforma `bus.cm-braganca.pt` (GMV). **Não foi identificada uma licença aberta
  explícita** para os dados/horários; consultaram-se os termos da plataforma em
  `raw/platform_terms.html`. Os dados mantêm os direitos do Município de Bragança/STUB
  e da GMV.
- Esta compilação GTFS é **pessoal e não oficial**, sem garantia; deve ser usada com
  atribuição ao Município de Bragança / STUB (`https://bus.cm-braganca.pt/`).
  `feed_info.txt` e `attributions.txt` identificam a fonte e a autoria.
- Coordenadas e geometrias: fornecidas pela plataforma oficial do STUB; não foram
  usados dados do OpenStreetMap neste feed.
