# Renovação 2027 dos feeds regionais/urbanos — estado verificado a 30/12/2026

Verificação dos 9 feeds que caducavam a 30/31 dez 2026 (SMTUC, Barcelos, CIM Cávado L1/L2,
Famalicão, Flaviamobil, Guimabus, Metro do Porto, STCP), nos portais oficiais, Minho Access
Point, TML GO Hub, dados.gov.pt, NAP/Mobility Database e páginas dos operadores.

| Feed | Fonte oficial | Versão / serviço em vigor | Estado a 30/12/2026 | Acção / contacto |
| --- | --- | --- | --- | --- |
| **SMTUC** | Portal oficial <https://gtfs.smtuc.pt/> → API estática <https://gtfs-api.smtuc.pt/api/static/> (o dataset dados.gov.pt ficou pela versão de 17 nov 2026, válida só até 30 dez) | `Ep230_Prg2@202612161032`, 16 dez 2026 – 30 jan 2027 | **Actualizado** (zip, board e catálogo) | `smtuc.pt`, atendimento@smtuc.pt / geral@smtuc.pt, +351 239 801 100. Licença continua não especificada (`confirmar=true`). |
| **Flaviamobil** | TML GO Hub (`Y4FLB`/`QCY2N`, operador 59): plano `E7QUK` (o plano `1XTTM` ainda está `is_active=true` no GO mas o calendário só vai até 31 dez 2026) | `E7QUK`, calendário 1 jan 2027 – 31 dez 2027 no `calendar_dates` (metadados GO: `active_from` 1 mar 2027; `feed_info` fica 1 mar–31 dez 2027) | **Actualizado** (zip, board e catálogo; 0 erros MobilityData; aviso informativo `service_window_outside_feed_period` por o `feed_info` do GO começar a 1 mar) | <https://www.flaviamobil.pt>, +351 276 096 660, contacto no feed `conlacto@flaviamobil.pt` (sic); GO `go@tmlmobilidade.pt`. Quando o GO substituir `E7QUK`, actualizar `plan_ids` em `gtfs/gohub/build.py`. |
| **Barcelos (TUBA)** | Minho Access Point, dataset «Rede de Transporte Público de Barcelos» (`1842a15c-…`) | `gtfs_bcl_v4.4.1_20251120-tuba` («GTFS 2026»), 1 jan 2023 – 31 dez 2026 | **Sem 2027 publicado** (dataset actualizado 19 mai 2026; ainda só recursos 2024/2025/2026) | <https://tuba.barcelos.pt> / <https://www.cm-barcelos.pt>; pedir actualização via Minho Access Point (<https://minhoaccesspoint.eu>). Mantém-se o feed de 2026. |
| **CIM do Cávado L1** | Minho Access Point, dataset «Rede de Transporte Público CIM Cávado» (`332cc43a-…`), recurso «GTFS da CIM Cávado 2026 L1» | `gtfs_cav_9.4.2_20251120_l1.zip`, 2023 – 31 dez 2026 | **Sem 2027 publicado** (dataset actualizado 19 mai 2026) | CIM do Cávado, geral@cimcavado.pt, +351 253 201 360; <https://cimcavado.pt>. Mantém-se o feed de 2026. |
| **CIM do Cávado L2** | Minho Access Point, mesmo dataset, recurso «GTFS da CIM Cávado 2026 L2» | `gtfs_cav_v9.4.1_20251120_l2.zip`, 2023 – 31 dez 2026 | **Sem 2027 publicado** (dataset actualizado 19 mai 2026) | CIM do Cávado / Transdev & Avic Cávado (geral@cimcavado.pt, +351 253 201 360). Mantém-se o feed de 2026. |
| **Famalicão (MobiAve)** | Minho Access Point, dataset «Rede de Transporte Público de VN de Famalicão» (`fe6015e4-…`), recurso «GTFS_Famalicao_2026» | `opengtfs_famalicao.zip`, 20 abr 2026 – 31 dez 2026 | **Sem 2027 publicado** (dataset actualizado 19 mai 2026) | Câmara Municipal, +351 252 320 900, camaramunicipal@famalicao.pt; MobiAve +351 253 415 015; <https://www.famalicao.pt/horario-dos-autocarros>. Mantém-se o feed de 2026. |
| **Guimabus** | Minho Access Point, dataset «Rede de Transporte Público Guimabus» (`ee6d46e4-…`), recurso `gtfs_gui.zip` | 9 out 2025 – 31 dez 2026 | **Sem 2027 publicado** (dataset actualizado 20 mai 2026) | Guimabus +351 253 780 800, <https://guimabus.pt>; Município de Guimarães; Minho Access Point. Mantém-se o feed de 2026. |
| **Metro do Porto** | <https://www.metrodoporto.pt/metrodoporto/uploads/document/file/794/google_transit.zip> (página Mapas e horários `/pages/337`) | versão `2026-09-01..2026-12-31` (calendário 7 set–31 dez 2026) | **Sem GTFS 2027 publicado**; a página oficial já tem os PDFs «Horários (Sábado 02.01.2027)» (`/file/815`) e «Horários (04.01 a 08.01.2027)` (`/file/816`), mas o link «GTFS Horários (para aplicações)» ainda aponta para o arquivo 794 de setembro 2026 | `metro@metro-porto.pt`; <https://www.metrodoporto.pt/pages/337>. URL do catálogo mantém-se (o operador costuma substituir o ficheiro no mesmo id); confirmar diariamente. |
| **STCP** | Porto Open Data (CKAN), recurso mais recente «GTFS STCP 16-12-2026 Mais Recente» (`cbf5d1b1-…`) | `feed_info` 9 dez 2026 – 1 jan 2027 (`feed_version` `…@202612092335`) | **Sem recurso de janeiro de 2027 a 30/12/2026**; o catálogo aponta para o último recurso (16 dez); o board diário usa `roll=True` (repete a última semana com serviço, marcada como aproximada) | Dataset <https://dadosabertos.cm-porto.pt/dataset/horarios-paragens-e-rotas-stcp>; STCP 226 158 158; contacto do feed `powerqubit@stcp.pt`. Actualizar a URL do catálogo quando o CKAN publicar o recurso seguinte. |

## Notas

- Os feeds **Flaviamobil** e **SMTUC** foram reconstruídos com `gtfs/gohub/build.py`, validados
  com MobilityData GTFS Validator 9.0.1 (`-c PT`) com **0 erros**, e os boards e o catálogo
  (`gtfs-pt.json`) foram actualizados. Os restantes sete mantêm-se com os ficheiros/zips de 2026
  (ou último recurso STCP), até os operadores publicarem 2027.
- **CIM do Ave** continua fora do catálogo e dos packs (último feed oficial terminava a
  31 dez 2026 e falhava validação); não foi objecto desta renovação.
- Ver também `gtfs/transporte-flexivel/README.md` (serviços a pedido/flexíveis) e
  `gtfs/ferries/README.md` (Corvo e ferries).
