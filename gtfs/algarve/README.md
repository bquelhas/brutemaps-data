# Algarve — verificação dos GTFS (VAMUS + 7 urbanos) e licença (30/12/2026)

Verificação feita a 30/12/2026 dos 8 feeds públicos da TRENMO para o Algarve
(VAMUS regional + 7 redes urbanas), também referenciados na Mobility Database
(`tld-4315`…`tld-4322`) e no Transitland Atlas (`algarve.pt.dmfr.json`).

## Resultado

Só **Apanha-me! (Loulé)** tem licença aberta confirmada (CC BY 4.0 no NAP #10216) e é
publicado em `gtfs/loule/loule.zip`. Os outros 7 feeds estão ativos e válidos
(0 erros MobilityData 9.0.1), mas **não têm licença aberta declarada**. Por decisão do
autor a 30/12/2026 foram **integrados experimentalmente** como feeds pessoais/não
oficiais, com aviso de licença no `feed_info.txt`/`attributions.txt`, `licenca: ""` no
catálogo e README próprio em `gtfs/<id>/` (`vamus`, `algarve-a-onda`,
`algarve-vai-e-vem`, `algarve-circuito-olhao`, `algarve-giro-albufeira`,
`algarve-proximo-faro`, `algarve-sobe-e-desce`); continuam fora dos packs e o pedido
de licença/registo NAP à AMAL/TRENMO/municípios (em baixo, CIM Algarve/AMAL, TRENMO e
municípios) mantém-se. Se o operador pedir, retirar; quando confirmarem licença aberta
compatível (sem NC/ND), actualizar licença/atribuição.

| Feed MDB | Rede | URL actual (Google Drive, TRENMO) | Versão / janela | Rotas | Viagens | Paragens | `stop_times` | Licença | Estado |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `tld-4315` | VAMUS Algarve (regional, 16 concelhos) | `1CM8O4ndsfSJhka42SxFUZ9eB-wE10NqX` | 20261028; 2026-10-31–2027-12-31 | 72 | 1 308 | 2 852 | 42 549 | desconhecida (sem licença no feed/TRENMO/NAP/MDB; Transitland diz CC-BY-ND-4.0, não confirmado) | **experimental** (`gtfs/vamus/`) |
| `tld-4316` | A Onda — Lagos | `1aPfsxHqopxxcjV8HlRzImzxh_a6zRxGp` | 20261211; 2026-12-15–2027-12-31 | 10 | 614 | 306 | 16 913 | desconhecida (idem) | **experimental** (`gtfs/algarve-a-onda/`) |
| `tld-4317` | Vai e Vem — Portimão | `1Ii02y25MCOilAaQixsZNs1rcgdvNoYCs` | 20261218; 2027-01-01–2027-12-31 | 16 | 887 | 477 | 21 602 | desconhecida (idem) | **experimental** (`gtfs/algarve-vai-e-vem/`) |
| `tld-4318` | Apanha-me! — Loulé | `1w92h129CWNSoImBRZQOWT6KRPzSFwJ42` | 20261125; 2026-11-30–2027-12-31 | 7 | 239 | 141 | 5 963 | **CC BY 4.0** (NAP #10216, Município de Loulé) | **publicado** (`gtfs/loule/`) |
| `tld-4319` | Circuito Olhão | `1X5uXAYJ5ItxMhrnDZSz3v9-U3kgL6QbJ` | 20260821; 2026-08-25–2027-12-31 | 4 | 129 | 87 | 3 206 | desconhecida (idem) | **experimental** (`gtfs/algarve-circuito-olhao/`) |
| `tld-4320` | GIRO — Albufeira | `1tkKV40lQlFcLiJhq8SwZQdxNVjFclRCA` | 20261218; 2027-01-01–2027-12-31 | 11 | 611 | 230 | 17 117 | desconhecida (idem) | **experimental** (`gtfs/algarve-giro-albufeira/`) |
| `tld-4321` | Próximo — Faro | `1xNHjM7yl-SS1jCkGrvIBBlOhUkFfNBjY` | 20261218; 2027-01-01–2027-12-31 | 14 | 745 | 189 | 18 846 | desconhecida (idem) | **experimental** (`gtfs/algarve-proximo-faro/`) |
| `tld-4322` | Sobe e Desce — Tavira | `1C2KBOVsbm__ymWDgU1bXGbP0Gv3D2yo5` | 20261113; 2026-11-16–2027-12-31 | 2 | 28 | 51 | 1 008 | desconhecida (idem) | **experimental** (`gtfs/algarve-sobe-e-desce/`) |

URL completo de cada feed: `https://drive.google.com/uc?export=download&id=<id>`.
Os zips normalizados publicados a 30/12/2026 (todos com 0 erros MobilityData 9.0.1
`-c PT`, `Europe/Lisbon` e aviso experimental no `feed_info.txt`/`attributions.txt`)
estão em `gtfs/<id>/<id>.zip`; hashes, contagens e limitações nos READMEs de cada
feed. Os zips originais acima foram reconfirmados a 30/12/2026 (mesmos tamanhos e
hashes abaixo).

### Hashes dos zips verificados (30/12/2026)

```
vamus.zip           41dcf2ed7b7d59167e10dd9c894a1c5f6fffae11eb58cac1a639f830c8a141ce  2 717 188 B
aonda.zip           3abcc8e378c300794a5e6089cee05f2616938a384c1b6f3f244a450d8a156923  571 038 B
vaivem.zip          e1000bb6e35d3fdb063b6384e89a618f983b97a409d91746a4e4f181dfa82c0a  577 677 B
apanhame.zip        c2e07d251ae3ebe274a7fa8f4843daa2b3b43333f71117fa945bb43c0f218d4e  96 861 B
circuito-olhao.zip  6de752c48182aeafa184e99b00105e180d5d14f0ef523b5dc3c7c4411af0ee3b  50 554 B
giro.zip            ea253173907c1098fd5e58f7ccf403084145ef0d90f0124c9b155e069c2b6799  282 527 B
proximo.zip         34e761bda29b2b72d7f3fa1766d15289b0825285d023252ca6aa694a134b6944  233 664 B
sobeedesce.zip      eaa3109ee8d46fe7b3521b44cf6b6cfadb25cac986aa281f8ed7022bf6c1ffb1  79 882 B
```

Zips normalizados publicados experimentalmente (30/12/2026; 0 erros MobilityData
9.0.1 `-c PT`):

```
vamus.zip                     1537df02eae675f673f9ad7a05fdcd7c21232a68453d4655f6797de0a06867bb  1 809 836 B
algarve-a-onda.zip            119927007b05c725e4bf2e5b8c1e49473089ada8117182df747255567c9607a6  376 047 B
algarve-vai-e-vem.zip         acfaee454189bead3b120ecd0ce5c93a3b8315f10fad942ca038ff3e26cfd2f2  415 030 B
algarve-circuito-olhao.zip    e91c0095ea80841771d8a165c020341c38d108c07e17ccd6a0c5d49d115565f6  39 929 B
algarve-giro-albufeira.zip    382a6e94dbe579aed684cdc542e58cd5a93c5379f2b52cf7fc87398e567524c6  214 582 B
algarve-proximo-faro.zip      8315b917b677ab0965a67e8e064c1c1c156cd3cbe8ad162c0a220ff3d426a6ed  188 316 B
algarve-sobe-e-desce.zip      9f6ad9c75ebf1c26528d6e2d14d534eab56df40e4af108cd69a030f2cfe9159a  49 406 B
```

Todos os 8 zips originais passam o MobilityData GTFS Validator 9.0.1 com **0 erros**
(avisos sobretudo `missing_recommended_field` / `equal_shape_distance_same_coordinates`;
os feeds com início a 1 jan 2027 dão `future_feed` na data de validação 30 dez 2026).
Nenhum contém `license.txt` ou coluna de licença; `feed_info.txt` só indica
`TRENMO` / `info.gtfs@trenmo.com` / `https://gtfs.trenmo.com`.

## Evidência de licença

- **Loulé:** NAP Portugal #10216 (`MultimodalSupplies/10216`) — proprietário
  **Município de Loulé**, `contractOrLicence` = «Licença e grátis»,
  `contractOrLicenceDescription` = «CC BY 4.0 (Creative Commons Attribution 4.0)»,
  URL de acesso igual ao ficheiro Google Drive acima. Também confirmado pelo Trilho
  (verificado a 10/10/2026) em `api.trilhoapp.com/attributions`.
- **VAMUS e os 6 urbanos restantes:** sem registo próprio no NAP (pesquisa de 29–30/12/2026),
  sem licença em `feeds_v2.csv` da Mobility Database (`urls.license` vazio,
  `license.spdx_id` nulo), sem declaração no site `gtfs.trenmo.com` nem no feed.
  O Transitland Atlas (`algarve.pt.dmfr.json`) tem a **mesma** etiqueta «CC BY-ND 4.0»
  (`create_derived_product: no`) para os 8 feeds — incluindo Loulé —, pelo que é um
  indício não verificado e está contradito pelo NAP para Loulé. O Trilho classifica-os
  como `UNKNOWN` e diz explicitamente que a etiqueta do Transitland «is a hint, not a source».
  A regra do projecto é não publicar como oficial sem licença compatível (sem NC/ND);
  por decisão do autor a 30/12/2026 estes 7 feeds foram integrados **experimentalmente
  como feeds pessoais/não oficiais**, com aviso explícito de licença desconhecida e o
  pedido de confirmação/registo NAP em baixo (continuam fora dos packs).

## Pedido de licença preparado (para enviar)

**Para:** AMAL / CIM do Algarve — `geral@amal.pt` (Tel. +351 289 880 800,
R. General Humberto Delgado, 8000-355 Faro) e TRENMO — `geral@trenmo.com`,
`info.gtfs@trenmo.com` (Tel. +351 225 028 579); em cópia, municípios de Faro, Portimão,
Albufeira, Lagos, Olhão e Tavira (operadores Próximo, Vai e Vem, GIRO, A Onda,
Circuito Olhão e Sobe e Desce).

> **Assunto:** Licença aberta e URL estável para os GTFS do Algarve (VAMUS e redes
> urbanas) — projecto brute maps
>
> Exmos. Senhores,
>
> Estamos a integrar horários de transportes públicos em Portugal na aplicação de mapas
> open-source **brute maps** (`https://brute.fm` / repositório
> `https://github.com/bquelhas/brutemaps-data`), com atribuição visível aos operadores e
> sem fins comerciais.
>
> Já publicamos o feed **Apanha-me! (Loulé)** por ter licença **CC BY 4.0** confirmada
> no registo NAP Portugal #10216 (`contractOrLicence` «Licença e grátis»; descrição
> «CC BY 4.0 (Creative Commons Attribution 4.0)»).
>
> Os restantes feeds GTFS públicos que encontrámos para o Algarve — VAMUS regional e as
> redes urbanas de Faro (Próximo), Albufeira (GIRO), Portimão (Vai e Vem), Lagos
> (A Onda), Olhão (Circuito Olhão) e Tavira (Sobe e Desce) — estão publicados pela TRENMO
> (Google Drive / `https://gtfs.trenmo.com`) mas não declaram licença no ficheiro, no
> site, na Mobility Database nem no NAP Portugal. O Transitland indica «CC BY-ND 4.0»,
> que não permite obras derivadas e por isso não podemos usar.
>
> **Pedimos que confirmem, por escrito:**
> 1. que a reutilização, transformação (normalização para GTFS standard) e redistribuição
>    destes feeds é autorizada sob **CC BY 4.0** (ou CC0 / equivalente aberta sem restrição
>    NC/ND), com atribuição à entidade/operador e à TRENMO;
> 2. uma **URL estável** (ou pasta pública) para cada feed, para actualização automática;
> 3. o registo da mesma licença nas fichas do **NAP Portugal** / Mobility Database.
>
> Feeds em causa (versões verificadas a 30/12/2026):
> - VAMUS regional — `https://drive.google.com/uc?export=download&id=1CM8O4ndsfSJhka42SxFUZ9eB-wE10NqX`
> - A Onda (Lagos) — `https://drive.google.com/uc?export=download&id=1aPfsxHqopxxcjV8HlRzImzxh_a6zRxGp`
> - Vai e Vem (Portimão) — `https://drive.google.com/uc?export=download&id=1Ii02y25MCOilAaQixsZNs1rcgdvNoYCs`
> - Circuito Olhão — `https://drive.google.com/uc?export=download&id=1X5uXAYJ5ItxMhrnDZSz3v9-U3kgL6QbJ`
> - GIRO (Albufeira) — `https://drive.google.com/uc?export=download&id=1tkKV40lQlFcLiJhq8SwZQdxNVjFclRCA`
> - Próximo (Faro) — `https://drive.google.com/uc?export=download&id=1xNHjM7yl-SS1jCkGrvIBBlOhUkFfNBjY`
> - Sobe e Desce (Tavira) — `https://drive.google.com/uc?export=download&id=1C2KBOVsbm__ymWDgU1bXGbP0Gv3D2yo5`
>
> Integrámos estes 7 feeds experimentalmente na aplicação, como feeds pessoais/não
> oficiais e com aviso de licença desconhecida, e retiraremos se pedirem; agradecemos a
> confirmação por escrito e o registo no NAP. Obrigado pela disponibilidade; ficamos ao
> dispor para esclarecer qualquer ponto.
>
> Com os melhores cumprimentos,
> brute maps — `https://github.com/bquelhas/brutemaps-data/issues`

## Investigação complementar de licença (30/12/2026)

Segunda volta, alargada a fontes alternativas (não só os sites oficiais). **Conclusão
mantém-se: continua sem licença aberta declarada nos 7 feeds (VAMUS + 6 urbanos); só
Loulé tem CC BY 4.0. Nada destes 7 foi publicado.**

| Fonte verificada a 30/12/2026 | Resultado |
|---|---|
| **NAP Portugal — pesquisa completa** (`POST https://nap-portugal.imt-ip.pt/API/api/MultimodalSupplies/Search`, 241 registos, + detalhe de todos os candidatos) | Só há registo do Algarve com licença aberta: **#10216 Apanha-me (Loulé)** — `contractOrLicence` «Licença e grátis», `CC BY 4.0`, proprietário Município de Loulé, `accessURL` Google Drive `1w92h129CWNSoImBRZQOWT6KRPzSFwJ42`. **Não existe registo NAP para VAMUS, Próximo, GIRO, Vai e Vem, A Onda, Circuito Olhão nem Sobe e Desce.** Registos antigos do Algarve no NAP: **#79 STePP — PXM (Faro)** e **#67 STePP — Frota Azul (Algarve)** (ZIPs de 2023 em `imt-ip.pt/.../Ano 2023/`), ambos `contractOrLicence` «Sem licença - Sem contrato»; **#178/#180 STePP** (serviços rodoviários regulares/calendários, Google Drive `1bt9YnaUGTywuBSu-SLyAvrus8u2-iy3-`), também «Sem licença - Sem contrato». Nenhum é reutilizável sob licença aberta. |
| **Mobility Database `feeds_v2.csv`** (`https://files.mobilitydatabase.org/feeds_v2.csv`, extraído 30/12/2026) | `tld-4315` (Vamus), `tld-4316` (A Onda), `tld-4317` (Vai e Vem), `tld-4318` (Apanha-me/Loulé), `tld-4319` (Circuito Olhão; `is_official=false`), `tld-4320` (GIRO), `tld-4321` (Próximo), `tld-4322` (Sobe e Desce; `is_official=false`): **`urls.license` vazio em todos os 8**, incluindo Loulé (que tem CC BY 4.0 no NAP — a MDB não foi atualizada). Nenhum feed novo do Algarve na MDB. |
| **Transitland Atlas** (`transitland/transitland-atlas` `feeds/algarve.pt.dmfr.json`, revisto 30/12/2026) | Os 8 feeds com a mesma etiqueta genérica `license.url = https://creativecommons.org/licenses/by-nd/4.0/` e `create_derived_product=no` — incluindo `f-eyd-apanhame` (Loulé), cuja ficha NAP diz CC BY 4.0. É um indício não verificado/não fiável, não uma licença; CC BY-ND não permite obras derivadas. |
| **Transitous** (`public-transport/transitous` `feeds/pt.json`, revisto 30/12/2026) | `Algarve-Vamus` entra por `transitland-atlas-id: f-ey-vizur`, **sem licença própria** (herda o vazio/indício do Transitland); não há override de licença para o Algarve. |
| **Trilho** (`api.trilhoapp.com/attributions`, lido 30/12/2026) | VAMUS, Próximo, GIRO, Sobe e Desce, A Onda, Vai e Vem e Circuito Olhão: `licenseStatus: "UNKNOWN"`, `licenseCheckedOn: 2026-10-10`, nota «Publisher TRENMO states no licence on its site, in the feed or on NAP Portugal. Transitland's CC BY-ND 4.0 entry is a hint, not a source.» Loulé: `VERIFIED`, `CC-BY-4.0`, fonte NAP #10216. |
| **TRENMO** (`gtfs.trenmo.com`, páginas Home/About/Contact/Google Maps/Human Readable Displays e site institucional) | Não há página de termos/licença de dados; só descrição do serviço GTFS (VAMUS 72 linhas + 28 circuitos flexíveis; Loulé; etc.) e contacto. `robots.txt`/`sitemap.xml` devolvem 404. Sem `license.txt` nos zips. |
| **AMAL / CIM do Algarve** (`amal.pt`, notas de imprensa, página do contrato de concessão VAMUS, termos do site) | Página «Contrato de Concessão – VAMUS» descreve concurso de 2018/contrato de abril de 2020 com a VIZUR (início 1 dez 2021, 5 anos) e liga ao BASE.gov (`id=8448289`) e a `vamus.pt`; não tem portal de dados abertos nem licença. `dadosabertos.amal.pt`, `opendata.amal.pt`, `geoportal.amal.pt` e `transparencia.amal.pt` não resolvem. Apresentação da AMAL sobre a concessão (PDF `amal.pt/images/Apresentação_VAMUS__Assembleia_Lagos.pdf`) confirma que a rede VAMUS foi convertida para GTFS e integrada em Google Maps, site/app VAMUS, terminais e STePP — mas não declara licença aberta. `vamus.pt/termos-de-utilizacao-e-politica-de-privacidade/` só tem política de privacidade RGPD, sem licença de conteúdos. |
| **Portais de dados abertos / municípios** | `dados.gov.pt`: organizações «Comunidade Intermunicipal do Algarve» (AMAL), Município de Faro, Câmara Municipal de Lagos, Câmara Municipal de Olhão, Município de Tavira, São Brás de Alportel e Aljezur existem mas **0 datasets GTFS** (Tavira só tem «Limites Administrativos», Aljezur só «Balanço Social 2024»); pesquisa por `GTFS Algarve`, `VAMUS`, `GTFS Faro/Portimão/Albufeira/Lagos/Olhão/Tavira` = 0. Páginas iniciais de Faro, Portimão, Albufeira, Lagos, Olhão e Tavira sem ligação a GTFS/dados abertos; subdomínios usuais `dadosabertos/opendata/dados.cm-<município>.pt` não resolvem. |
| **Operadores urbanos / sites** | `vamusalgarve.pt` hoje é só página de bilheteira Distribusion (sem GTFS/termos); `proximo.pt`, `aonda.pt`, `cm-portimao.pt` (Vai e Vem), `cm-albufeira.pt` (GIRO), `cm-tavira.pt` (Sobe e Desce), `cm-olhao.pt` (Circuito Olhão) não publicam GTFS nem licença de dados. |
| **NT/Reddit/fóruns/GitHub/Wayback** | `gh search code` por `1CM8O4ndsfSJhka42SxFUZ9eB-wE10NqX`, `tld-4315`, `vamus-transportes-do-algarve` só devolve o feed oficial, o Transitland Atlas, cópias consumidoras (`solobxy/parou`, `jqueguiner/gtfs`, `study-c-java/City-pulse`, `U-Shift/GTFShift`) e o README do **brutemaps-data**; nenhuma licença nova. Wayback CDX de `gtfs.trenmo.com` só tem as 5 páginas do site (sem termos/licença). Fóruns/Reddit sem anúncio de abertura de dados do Algarve. |

**Contactos atualizados para o pedido:**
- **AMAL / CIM do Algarve** — `geral@amal.pt`, Tel. **+351 289 880 800**, R. General
  Humberto Delgado, **n.º 20**, 8000-355 Faro, `https://amal.pt`.
- **TRENMO** — `geral@trenmo.com`, `info.gtfs@trenmo.com`, Tel. **+351 225 028 579**,
  `https://gtfs.trenmo.com`; contacto de dados: `info.gtfs@trenmo.com`.
- **Operadores/municípios** (em cópia): Município de Faro (Próximo), Câmara Municipal
  de Portimão (Vai e Vem), Câmara Municipal de Albufeira (GIRO), Câmara Municipal de
  Lagos (A Onda), Câmara Municipal de Olhão (Circuito Olhão), Câmara Municipal de
  Tavira (Sobe e Desce); VIZUR / Grupo Barraqueiro (concessionária VAMUS, via AMAL).
- **Sugestão para o pedido:** pedir à AMAL que registe a VAMUS e os 6 urbanos no NAP
  com o mesmo modelo de **Loulé #10216** (proprietário município/AMAL, «Licença e
  grátis», «CC BY 4.0»), além de URL estável e da licença na Mobility Database;
  anexar/indicar as fichas NAP #10216 (Loulé) e #10226 (CIM do Ave, CC BY 4.0) como
  precedentes na mesma região/pais.

Estes 7 feeds já estão em `gtfs/gohub/build.py` (`NETWORKS`), no catálogo
`gtfs-pt.json` e nos boards (`boards/<id>/`), com a janela real do `feed_info` de
origem (`feed_window="source"`). Quando algum passar a ter licença aberta confirmada,
actualizar `licence`/`attribution` em `gtfs/gohub/build.py` (e `licenca`/`nome` no
catálogo e `licence` no `build_boards.py`), reconstruir o zip e o board, e retirar o
aviso experimental do README/feed. Se o operador pedir a remoção, retirar do catálogo,
boards e `gtfs/<id>/`.
