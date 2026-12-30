#!/usr/bin/env python3
"""
Painéis de paragens a partir de GTFS que ainda não estão no Transitous.

Para cada rede gera, em boards/<rede>/:
  meta.json   linhas, destinos e os serviços ativos em cada dia dos próximos DAYS dias
  t/<x>_<y>.json  paragens de uma quadrícula de TILE graus, cada uma com as partidas
                  [linha, destino, segundos desde a meia-noite (pode passar das 24h),
                  conjunto de serviços (meta.sets: a partida existe se algum estiver ativo no dia)]
  s/<linha>_<sentido>.txt  traçado mais comum dessa linha nesse sentido (polyline, precisão 5)
e boards/index.json com o nome, a licença e o retângulo de cada rede.

A app lê isto quando o Transitous não tem a paragem. Corre todas as semanas (GitHub Actions).
"""
import csv, io, json, math, os, shutil, sys, urllib.parse, urllib.request, zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

DAYS = 21
TILE = 0.02
OUT = "boards"
UA = {"User-Agent": "curl/8 (brutemaps-data)"}  # o servidor da Busway recusa User-Agents de browser

MINHO = "https://minhoaccesspoint.eu/dataset"
NETWORKS = [
    dict(id="cim-cavado-1", name="CIM do Cávado", licence="CC-BY 4.0 (Minho Access Point)", trips=True,
         url=f"{MINHO}/332cc43a-5567-4521-88aa-6a0fc8d11eaa/resource/b42515d8-f6c6-44dd-bba4-1756d675340a/download/gtfs_cav_9.4.2_20251120_l1.zip"),
    dict(id="cim-cavado-2", name="CIM do Cávado", licence="CC-BY 4.0 (Minho Access Point)", trips=True,
         url=f"{MINHO}/332cc43a-5567-4521-88aa-6a0fc8d11eaa/resource/655b4bec-3a0b-45ee-9805-89c0d9cacaab/download/gtfs_cav_v9.4.1_20251120_l2.zip"),
    dict(id="guimabus", name="Guimabus", licence="CC-BY 4.0 (Minho Access Point)", trips=True,
         url=f"{MINHO}/ee6d46e4-9f19-4f4a-ab93-1a3cd69df349/resource/08f1ee6c-2d3f-4fb3-a861-5d6fb347a6d4/download/gtfs_gui.zip"),
    dict(id="barcelos", name="Barcelos", licence="CC-BY 4.0 (Minho Access Point)", trips=True,
         url=f"{MINHO}/1842a15c-1aec-4f65-8e29-e57c8b4cbd74/resource/6221b66c-f160-45be-810d-0fb16aa7ab6f/download/11_gtfs_bcl_v4.4.1_20251120-tuba.zip"),
    dict(id="famalicao", name="V. N. de Famalicão", licence="CC-BY 4.0 (Minho Access Point)", trips=True,
         url=f"{MINHO}/fe6015e4-86c7-437a-8d31-10759fe21a1d/resource/f4c4f4c2-0397-41dc-98d3-6afd52bae32e/download/opengtfs_famalicao.zip"),
    dict(id="cim-ave", name="CIM do Ave / Ave Mobilidade", licence="CC-BY 4.0 (CIM do Ave / Minho Access Point; feed 2027 derivado do oficial 2026)",
         trips=True, url="https://bquelhas.github.io/brutemaps-data/gtfs/cim-ave/cim-ave.zip"),
    dict(id="sit-coimbra", name="SIT Região de Coimbra", licence="dados abertos (Busway)", trips=True,
         url="https://gtfs.itbusway.eu/GTFS_SIT_Metropolitano.zip"),
    dict(id="cira", name="Região de Aveiro (Busway)", licence="dados abertos (Busway)", trips=True,
         url="https://gtfs.itbusway.eu/GTFS_CIRA.zip"),
    dict(id="tamega-sousa", name="Tâmega e Sousa", licence="dados abertos (CIM Tâmega e Sousa)", trips=True,
         url="https://transportes.cimtamegaesousa.pt/Servico/services/consultas.svc/Feed/OpenGTFS"),
    dict(id="smtuc", name="SMTUC", licence="gtfs.smtuc.pt (licença não especificada)", trips=True,
         url="https://gtfs-api.smtuc.pt/api/static/"),
    # a STCP publica o horário mensal tarde (às vezes semanas depois de caducar): roll=True repete a última
    # semana com serviço nos dias sem horário; a app mostra essas partidas como aproximadas ("~")
    dict(id="stcp", name="STCP", licence="CC-BY 4.0 (Câmara do Porto, dados abertos)", roll=True, trips=True, shelters=True,
         dataset="https://dadosabertos.cm-porto.pt/api/3/action/package_show?id=horarios-paragens-e-rotas-stcp"),
    # UNIR (AMP): GTFS próprio a partir dos planos oficiais TML GO Hub + UT6 (2 linhas
    # fluviais, 9901/9902) da API do Tiago Oliveira. Inclui UT6 nos boards.
    dict(id="unir", name="UNIR", licence="CC-BY 4.0 (TMP via TML GO Hub) + UT6 (Tiago Oliveira)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/unir/unir.zip",
         trips=True),
    # Flaviamobil (Alto Tâmega e Barroso) e RMTejo II (Médio Tejo): GTFS próprio a partir
    # dos planos normalizados do TML GO Hub (gtfs/gohub/build.py).
    dict(id="flaviamobil", name="Flaviamobil", licence="CC-BY 4.0 (TML GO Hub)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/flaviamobil/flaviamobil.zip",
         trips=True),
    dict(id="rmtejo-ii", name="RMTejo II", licence="CC-BY 4.0 (TML GO Hub)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/rmtejo-ii/rmtejo-ii.zip",
         trips=True),
    # CIM Região de Leiria (NAP #10230): RDL regional, Mobilis (Leiria) e POMBUS (Pombal).
    dict(id="cimrl", name="CIM Região de Leiria (Rodoviária do Lis)", licence="CC-BY 4.0 (CIM Região de Leiria / TRENMO)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/cimrl/cimrl.zip", trips=True),
    dict(id="mobilis", name="Mobilis (Leiria)", licence="CC-BY 4.0 (CIM Região de Leiria / TRENMO)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/mobilis/mobilis.zip", trips=True),
    dict(id="pombus", name="POMBUS (Pombal)", licence="CC-BY 4.0 (CIM Região de Leiria / TRENMO)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/pombus/pombus.zip", trips=True),
    dict(id="cim-terras-tras-os-montes", name="CIM Terras de Trás-os-Montes", licence="CC-BY-SA 4.0 (CIM TTM)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/cim-terras-tras-os-montes/cim-terras-tras-os-montes.zip", trips=True),
    dict(id="tuviana", name="TUViana (Viana do Castelo)", licence="recolha pessoal (CM Viana / transportesviana.pt)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/tuviana/tuviana.zip", trips=True),
    dict(id="beja", name="Urbanas de Beja", licence="recolha pessoal (CM Beja / urbanasbeja.pt)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/beja/beja.zip", trips=True),
    dict(id="muv-viseu", name="MUV Viseu", licence="recolha pessoal (Câmara Municipal de Viseu / MUV)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/muv-viseu/muv-viseu.zip", trips=True),
    dict(id="cim-alto-minho", name="CIM Alto Minho", licence="recolha pessoal (CIM Alto Minho)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/cim-alto-minho/cim-alto-minho.zip", trips=True),
    dict(id="aveirobus", name="AveiroBus", licence="recolha pessoal (AveiroBus / aveirobus.pt)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/aveirobus/aveirobus.zip", trips=True),
    dict(id="trevo-evora", name="Trevo Évora", licence="recolha pessoal (site trevo.com.pt / Ubirider)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/trevo-evora/trevo-evora.zip", trips=True),
    dict(id="taa", name="TAA — Alto Alentejo", licence="recolha pessoal (site TAA / Opt.MoveMe3)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/taa/taa.zip", trips=True),
    dict(id="averomar", name="AVEROMAR — Alentejo Litoral", licence="recolha pessoal (site AVEROMAR / Opt.MoveMe3)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/averomar/averomar.zip", trips=True),
    dict(id="trimbal-aba", name="TRIMBAL / ABA — Baixo Alentejo", licence="recolha pessoal (site TRIMBAL / Opt.MoveMe3)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/trimbal-aba/trimbal-aba.zip", trips=True),
    dict(id="tpac", name="TPAC — Transportes do Alentejo Central", licence="recolha pessoal (site TPAC / Opt.MoveMe3)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/tpac/tpac.zip", trips=True),
    dict(id="terceira", name="Terceira (Açores)", licence="recolha pessoal (MobAzores / Ubirider)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/terceira/terceira.zip", trips=True),
    dict(id="faial", name="Faial (Açores)", licence="recolha pessoal (Farias / Ubirider)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/faial/faial.zip", trips=True),
    dict(id="pico", name="Pico (Açores)", licence="recolha pessoal (UTC Pico)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/pico/pico.zip", trips=True),
    dict(id="graciosa", name="Graciosa (Açores)", licence="recolha pessoal (ECTIG)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/graciosa/graciosa.zip", trips=True),
    dict(id="flores", name="Flores (Açores)", licence="recolha pessoal (UTC)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/flores/flores.zip", trips=True),
    dict(id="santa-maria", name="Santa Maria (Açores)", licence="recolha pessoal (TSM)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/santa-maria/santa-maria.zip", trips=True),
    dict(id="smat-portalegre", name="SMAT Portalegre", licence="recolha pessoal (SMAT Portalegre)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/smat-portalegre/smat-portalegre.zip", trips=True),
    dict(id="rodoviaria-alentejo", name="Rodoviária do Alentejo", licence="recolha pessoal (Rodoviária do Alentejo)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/rodoviaria-alentejo/rodoviaria-alentejo.zip", trips=True),
    dict(id="oeste-tejo-rapidas", name="Oeste/Tejo — Rápidas", licence="recolha pessoal (RDO / RodoLezíria)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/oeste-tejo-rapidas/oeste-tejo-rapidas.zip", trips=True),
    dict(id="rodoviaria-alentejo-restantes", name="Rodoviária do Alentejo (restantes)", licence="recolha pessoal (Rodoviária do Alentejo)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/rodoviaria-alentejo-restantes/rodoviaria-alentejo-restantes.zip", trips=True),
    # Novas redes de Portugal (feeds publicados em gtfs/<id>/<id>.zip).
    dict(id="loule", name="Apanha-me! — Loulé (urbano)", licence="CC-BY-4.0",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/loule/loule.zip", trips=True),
    # Algarve (VAMUS + 6 urbanos): feeds públicos TRENMO integrados experimentalmente
    # (licença desconhecida; pedido NAP/AMAL/TRENMO em gtfs/algarve/README.md).
    dict(id="vamus", name="VAMUS Algarve (regional)", licence="experimental não oficial (licença desconhecida)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/vamus/vamus.zip", trips=True),
    dict(id="algarve-a-onda", name="A Onda — Lagos (urbano)", licence="experimental não oficial (licença desconhecida)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/algarve-a-onda/algarve-a-onda.zip", trips=True),
    dict(id="algarve-vai-e-vem", name="Vai e Vem — Portimão (urbano)", licence="experimental não oficial (licença desconhecida)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/algarve-vai-e-vem/algarve-vai-e-vem.zip", trips=True),
    dict(id="algarve-circuito-olhao", name="Circuito Olhão (urbano)", licence="experimental não oficial (licença desconhecida)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/algarve-circuito-olhao/algarve-circuito-olhao.zip", trips=True),
    dict(id="algarve-giro-albufeira", name="GIRO — Albufeira (urbano)", licence="experimental não oficial (licença desconhecida)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/algarve-giro-albufeira/algarve-giro-albufeira.zip", trips=True),
    dict(id="algarve-proximo-faro", name="Próximo — Faro (urbano)", licence="experimental não oficial (licença desconhecida)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/algarve-proximo-faro/algarve-proximo-faro.zip", trips=True),
    dict(id="algarve-sobe-e-desce", name="Sobe e Desce — Tavira (urbano)", licence="experimental não oficial (licença desconhecida)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/algarve-sobe-e-desce/algarve-sobe-e-desce.zip", trips=True),
    dict(id="azoresbus", name="AzoresBus — São Miguel (Açores)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/azoresbus/azoresbus.zip", trips=True),
    dict(id="sao-jorge", name="Rumo à Natureza — São Jorge (Açores)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/sao-jorge/sao-jorge.zip", trips=True),
    dict(id="braganca", name="STUB — Bragança (urbano)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/braganca/braganca.zip", trips=True),
    dict(id="braganca-rural", name="STUB — Bragança (rural e industrial)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/braganca-rural/braganca-rural.zip", trips=True),
    dict(id="rdo-oeste", name="Rodoviária do Oeste — RDO + Rápida Verde, Azul e Rosa", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/rdo-oeste/rdo-oeste.zip", trips=True),
    dict(id="rodoleziria", name="RodoLezíria — Lezíria do Tejo (grupo Rodoviária do Tejo)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/rodoleziria/rodoleziria.zip", trips=True),
    dict(id="oeste-tejo", name="Oeste/Tejo — combinado RDO + RodoLezíria", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/oeste-tejo/oeste-tejo.zip", trips=True),
    dict(id="oeste-urbanas", name="Redes urbanas do Oeste (CHITA, e...peras, Dinobus, OBI, Peniche, TOMA, ONDA Nazaré, TUT Torres Vedras, TUC Carregado, Boa Viagem 65 Sobral, TUA-C.A.S.A. Arruda)",
         licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/oeste-urbanas/oeste-urbanas.zip", trips=True),
    dict(id="barraqueiro-oeste-interurbano", name="Barraqueiro Oeste — carreiras interurbanas (pessoal não oficial; PDFs 2026; sem licença aberta declarada)",
         licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/barraqueiro-oeste-interurbano/barraqueiro-oeste-interurbano.zip", trips=True),
    dict(id="boa-viagem-interurbano", name="Boa Viagem — carreiras interurbanas e escolares (pessoal não oficial; PDFs 2026 incl. raster 8/87 OCR; sem licença aberta declarada)",
         licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/boa-viagem-interurbano/boa-viagem-interurbano.zip", trips=True),
    dict(id="ribatejana-verde", name="Ribatejana Verde — Lezíria do Tejo (Magos Bus e carreiras 901–942; recolha pessoal não oficial; sem licença aberta declarada)",
         licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/ribatejana-verde/ribatejana-verde.zip", trips=True),
    dict(id="tejo-restantes", name="Lezíria do Tejo — lacunas urbanas/RT (Scalabus Santarém, TUC Cartaxo, Azambuja–Rio Maior; recolha pessoal não oficial)",
         licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/tejo-restantes/tejo-restantes.zip", trips=True),
    dict(id="cim-douro-rodonorte", name="CIM Douro — linhas restantes do grupo Rodonorte (28 linhas; recolha pessoal não oficial; sem licença aberta declarada)",
         licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/cim-douro-rodonorte/cim-douro-rodonorte.zip", trips=True),
    dict(id="cim-douro-restantes", name="CIM Douro — Transdev SIM Armamar e Moimenta (18 rotas; recolha pessoal não oficial; AVT em falta; sem licença aberta declarada)",
         licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/cim-douro-restantes/cim-douro-restantes.zip", trips=True),
    dict(id="braganca-concessionadas", name="Bragança — linhas concessionadas Rodonorte (C_3003–C_3030; recolha pessoal não oficial)",
         licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/braganca-concessionadas/braganca-concessionadas.zip", trips=True),
    dict(id="rodoviaria-alentejo-central", name="Rodoviária do Alentejo — Alentejo Central", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/rodoviaria-alentejo-central/rodoviaria-alentejo-central.zip", trips=True),
    dict(id="rodoviaria-alentejo-central-restantes", name="Rodoviária do Alentejo — Alentejo Central (restantes)",
         licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/rodoviaria-alentejo-central-restantes/rodoviaria-alentejo-central-restantes.zip", trips=True),
    dict(id="covilha-mobilidade", name="Covilhã Mobilidade (Covilhã urbano)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/covilha-mobilidade/covilha-mobilidade.zip", trips=True),
    dict(id="lamego", name="Vale do Ave — Lamego (Verdinho + linhas municipais)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/lamego/lamego.zip", trips=True),
    dict(id="transdev-bse", name="Transdev — Beiras e Serra da Estrela (regional)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/transdev-bse/transdev-bse.zip", trips=True),
    dict(id="transdev-douro", name="Transdev — Douro (regional)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/transdev-douro/transdev-douro.zip", trips=True),
    dict(id="mobi-viseu-dl", name="MobiViseuDãoLafões — VDL Mobilidade (CIM Viseu Dão Lafões)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/mobi-viseu-dl/mobi-viseu-dl.zip", trips=True),
    dict(id="mobicab", name="Mobicab — Castelo Branco", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/mobicab/mobicab.zip", trips=True),
    dict(id="transdev-beira-baixa", name="Transdev Interior — Beira Baixa (CIM Beira Baixa)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/transdev-beira-baixa/transdev-beira-baixa.zip", trips=True),
    dict(id="vendas-novas-mais-perto", name="Vendas Novas — «Mais Perto» (linhas A/B/C)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/vendas-novas-mais-perto/vendas-novas-mais-perto.zip", trips=True),
    dict(id="guarda-stug", name="Guarda — STUG/ETUG (urbanos U01–U06)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/guarda-stug/guarda-stug.zip", trips=True),
    dict(id="regua-tupr", name="Peso da Régua — TUPR (Linhas Verde e Vermelha)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/regua-tupr/regua-tupr.zip", trips=True),
    dict(id="gouveia-estrelinha", name="Gouveia — Transporte Urbano «Estrelinha»", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/gouveia-estrelinha/gouveia-estrelinha.zip", trips=True),
    dict(id="seia-vaievem", name="Seia — VAIeVEM (circuitos urbanos)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/seia-vaievem/seia-vaievem.zip", trips=True),
    dict(id="pinhel-siga-o-falcao", name="Pinhel — «Siga o Falcão» (5 circuitos regulares de 2.ª a 6.ª feira)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/pinhel-siga-o-falcao/pinhel-siga-o-falcao.zip", trips=True),
    dict(id="trancoso-sim", name="Trancoso — «Trancoso-SIM» (7 circuitos regulares de 2.ª a 6.ª feira)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/trancoso-sim/trancoso-sim.zip", trips=True),
    dict(id="atlanticoline", name="Atlânticoline — Açores (ferries inter-ilhas; recolha pessoal experimental não oficial; termos restritivos)",
         licence="recolha pessoal experimental (não oficial; termos restritivos)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/atlanticoline/atlanticoline.zip", trips=True),
    dict(id="atlantic-ferries", name="Atlantic Ferries — Setúbal/Tróia (ferry e catamarã; horários públicos 2026)",
         licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/atlantic-ferries/atlantic-ferries.zip", trips=True),
    dict(id="porto-santo-line", name="Porto Santo Line — Funchal/Porto Santo (Lobo Marinho; horários mensais)",
         licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/porto-santo-line/porto-santo-line.zip", trips=True),
    dict(id="tumg", name="TUMG — Marinha Grande (linhas 1–16/5-6, 7-8, 14V, 14N, 16N, N)", licence="recolha pessoal (não oficial)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/tumg/tumg.zip", trips=True),
    # Rede Expressos: GTFS pessoal publicado em gtfs/rede-expressos (10 pares entre 8 cidades).
    dict(id="rede-expressos", name="Rede Expressos", licence="recolha pessoal (site Rede Expressos)",
         url="https://bquelhas.github.io/brutemaps-data/gtfs/rede-expressos/rede-expressos.zip",
         trips=True),
    # boards com gerador próprio (não vêm de GTFS): o board é mantido no repo e este script só o
    # mantém no índex. Sem isto a atualização diária apagava-os do índex (aconteceu ao M1).
    dict(id="metrobus-porto", name="Metrobus do Porto", licence="ODbL (OpenStreetMap) + horário Metro do Porto",
         prebuilt=True, vehicleMode="BUS", bbox=[41.1555, -8.6719, 41.1619, -8.6306]),
    dict(id="teleferico-gaia", name="Teleférico de Gaia", licence="ODbL (OpenStreetMap); horário Teleférico de Gaia",
         prebuilt=True, vehicleMode="GONDOLA", bbox=[41.1372, -8.6163, 41.138, -8.6094]),
]


def fetch(net):
    url = net.get("url")
    if not url:  # dados.gov.pt: o ficheiro muda de nome a cada versão; o mais recente
        d = json.load(urllib.request.urlopen(urllib.request.Request(net["dataset"], headers=UA), timeout=60))
        d = d.get("result", d)  # CKAN (package_show) embrulha em "result"
        res = [r for r in d["resources"] if r["url"].lower().endswith(".zip")]
        url = max(res, key=lambda r: r.get("last_modified") or r.get("created_at") or r.get("created") or "")["url"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
        return zipfile.ZipFile(io.BytesIO(r.read()))


def rows(z, name):
    if name not in z.namelist():
        return
    with z.open(name) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))


def secs(t):
    h, m, s = (t.strip() or "0:0:0").split(":")
    return int(h) * 3600 + int(m) * 60 + int(float(s))


def encode(points):
    """Polyline do Google, precisão 5."""
    out, plat, plon = [], 0, 0
    for lat, lon in points:
        ilat, ilon = round(lat * 1e5), round(lon * 1e5)
        for v in (ilat - plat, ilon - plon):
            v = ~(v << 1) if v < 0 else v << 1
            while v >= 0x20:
                out.append(chr((0x20 | (v & 0x1f)) + 63)); v >>= 5
            out.append(chr(v + 63))
        plat, plon = ilat, ilon
    return "".join(out)


def simplify(pts, tol=0.00004):
    """Douglas-Peucker (~4 m), iterativo (circuitos fechados: início == fim)."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (y1, x1), (y2, x2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        if dx * dx + dy * dy < 1e-18:
            best, idx = 0, -1
            for i in range(a + 1, b):
                d = math.hypot(pts[i][1] - x1, pts[i][0] - y1)
                if d > best:
                    best, idx = d, i
            if best > tol and idx >= 0:
                keep[idx] = True
                stack += [(a, idx), (idx, b)]
            continue
        n = math.hypot(dx, dy)
        best, idx = 0, -1
        for i in range(a + 1, b):
            y, x = pts[i]
            d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / n
            if d > best:
                best, idx = d, i
        if best > tol:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]


def roll(z, days):
    """Dias sem serviço → o mesmo dia da semana da última semana com horário. Devolve os dias aproximados."""
    full = defaultdict(set)
    wd = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    for c in rows(z, "calendar.txt"):
        d, e = datetime.strptime(c["start_date"].strip(), "%Y%m%d").date(), datetime.strptime(c["end_date"].strip(), "%Y%m%d").date()
        while d <= e:
            if c[wd[d.weekday()]].strip() == "1":
                full[d.strftime("%Y%m%d")].add(c["service_id"])
            d += timedelta(1)
    for c in rows(z, "calendar_dates.txt"):
        k = c["date"].strip()
        (full[k].add if c["exception_type"].strip() == "1" else full[k].discard)(c["service_id"])
    last = {}  # dia da semana → serviços do último dia com horário
    for k in sorted(k for k, v in full.items() if v):
        last[datetime.strptime(k, "%Y%m%d").weekday()] = full[k]
    approx = []
    for k in days:
        if not days[k] and not full.get(k):
            w = datetime.strptime(k, "%Y%m%d").weekday()
            if w in last:
                days[k] = set(last[w]); approx.append(k)
    return approx


def osm_shelters(bbox, step=0.1, old=()):
    """Paragens de autocarro do OSM com abrigo conhecido na área: [(lat, lon, 1/0)]. Em quadrados de
    [step]° (a área toda de uma vez esgota o Overpass), cada um tentado 3 vezes; um quadrado que falhe
    fica com o que havia nele em [old] (a última resposta boa)."""
    import time
    s0, w0, n0, e0 = bbox
    out = []
    la = s0
    while la < n0:
        lo = w0
        while lo < e0:
            b = (la, lo, min(la + step, n0), min(lo + step, e0))
            part = None
            for attempt in range(3):
                part = _overpass_shelters(b)
                if part is not None:
                    break
                time.sleep(15 * (attempt + 1))
            if part is None:
                part = [x for x in old if b[0] <= x[0] < b[2] and b[1] <= x[1] < b[3]]
                print(f"  overpass: quadrado {b} falhou — {len(part)} da última vez", file=sys.stderr)
            out += part
            lo += step
        la += step
    return out


def _overpass_shelters(b):
    q = f'[out:json][timeout:90];node["highway"="bus_stop"]["shelter"]({b[0]},{b[1]},{b[2]},{b[3]});out;'
    for url in ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
        try:
            # o Overpass recusa User-Agents genéricos (curl → 406)
            req = urllib.request.Request(url, data=("data=" + urllib.parse.quote(q)).encode(),
                                         headers={"User-Agent": "brutemaps-data (github.com/bquelhas/brutemaps-data)"})
            d = json.load(urllib.request.urlopen(req, timeout=120))
            if "remark" in d and "error" in d["remark"].lower():
                print(f"  overpass {url}: {d['remark'][:80]}", file=sys.stderr)
                continue
            return [(x["lat"], x["lon"], 1 if x["tags"].get("shelter") == "yes" else 0) for x in d["elements"]]
        except Exception as ex:
            print(f"  overpass {url}: {ex}", file=sys.stderr)
    return None


def trip_key(tid):
    """STCP: "107_0_2|340|D1|T2|N14" — o 2.º campo é o plano e muda entre o GTFS publicado e o tempo real."""
    p = tid.split("|")
    return "|".join([p[0]] + p[2:]) if len(p) >= 4 else tid


def active_days(z, today):
    days = [today + timedelta(i) for i in range(-1, DAYS)]  # ontem: viagens que passam da meia-noite
    on = defaultdict(set)
    wd = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    for c in rows(z, "calendar.txt"):
        s, e = c["start_date"].strip(), c["end_date"].strip()
        for d in days:
            k = d.strftime("%Y%m%d")
            if s <= k <= e and c[wd[d.weekday()]].strip() == "1":
                on[k].add(c["service_id"])
    for c in rows(z, "calendar_dates.txt"):
        k = c["date"].strip()
        if k in {d.strftime("%Y%m%d") for d in days}:
            (on[k].add if c["exception_type"].strip() == "1" else on[k].discard)(c["service_id"])
    return {d.strftime("%Y%m%d"): on[d.strftime("%Y%m%d")] for d in days}


def build(net, today):
    z = fetch(net)
    days = active_days(z, today)
    approx = roll(z, days) if net.get("roll") else []
    live = set().union(*days.values())
    if not live:
        print(f"  {net['id']}: sem serviço nos próximos {DAYS} dias — ignorada", file=sys.stderr)
        return None

    exclude_agencies = set(net.get("exclude_agencies") or ())
    routes = {r["route_id"]: r for r in rows(z, "routes.txt") if r.get("agency_id") not in exclude_agencies}
    trips = {t["trip_id"]: t for t in rows(z, "trips.txt") if t["service_id"] in live and t["route_id"] in routes}

    lines, line_ix = [], {}
    heads, head_ix = [], {}
    svcs, svc_ix = [], {}

    def ix(table, index, key, value=None):
        if key not in index:
            index[key] = len(table); table.append(value if value is not None else key)
        return index[key]

    def line_of(rid):
        r = routes[rid]
        name = (r.get("route_short_name") or r.get("route_long_name") or rid).strip()
        color = (r.get("route_color") or "").strip().upper()
        return ix(lines, line_ix, rid, [name, color if len(color) == 6 else "", (r.get("route_long_name") or "").strip()])

    # paragens de cada viagem, pela ordem; a última dá o destino quando falta trip_headsign
    by_trip = defaultdict(list)
    for st in rows(z, "stop_times.txt"):
        if st["trip_id"] in trips:
            t = st["departure_time"] or st["arrival_time"]
            if t:
                by_trip[st["trip_id"]].append((int(float(st["stop_sequence"])), st["stop_id"], secs(t), st.get("pickup_type", "").strip()))
    stops = {s["stop_id"]: s for s in rows(z, "stops.txt")}

    deps = defaultdict(list)
    vtrips = defaultdict(lambda: defaultdict(list))  # linha → viagem → [(partida, [(paragem, hora)])]
    shape_use = Counter()
    for tid, sts in by_trip.items():
        sts.sort()
        t = trips[tid]
        last = stops.get(sts[-1][1], {}).get("stop_name", "")
        head = (t.get("trip_headsign") or "").strip().rstrip("*") or last
        li, hi, si = line_of(t["route_id"]), ix(heads, head_ix, head), ix(svcs, svc_ix, t["service_id"])
        if net.get("trips"):
            vtrips[li][trip_key(tid)].append((sts[0][2], tuple((sid, s) for _, sid, s, _ in sts), si, hi))
        for _, sid, s, pick in sts[:-1]:  # na última paragem não se apanha
            if pick != "1":
                deps[sid].append([li, hi, s, si])
        if t.get("shape_id"):
            shape_use[(li, (t.get("direction_id") or "0").split(".")[0], t["shape_id"])] += 1

    # traçados: o mais usado de cada linha/sentido
    best = {}
    for (li, d, sh), n in shape_use.most_common():
        best.setdefault((li, d), sh)
    want = set(best.values())
    pts = defaultdict(list)
    for p in rows(z, "shapes.txt"):
        if p["shape_id"] in want:
            pts[p["shape_id"]].append((int(float(p["shape_pt_sequence"])), float(p["shape_pt_lat"]), float(p["shape_pt_lon"])))

    out = os.path.join(OUT, net["id"])
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(os.path.join(out, "t")); os.makedirs(os.path.join(out, "s"))
    for (li, d), sh in best.items():
        p = [(a, b) for _, a, b in sorted(pts.get(sh, []))]
        if len(p) >= 2:
            with open(os.path.join(out, "s", f"{li}_{d}.txt"), "w") as f:
                f.write(encode(simplify(p)))

    # viagens por linha (para acertar as horas pelos autocarros ao vivo): v/<linha>.json
    # {"s": [[id, lat, lon, nome]…], "t": {viagem: [[partida, [[i_paragem, hora]…], serviço, destino]…]}}
    # (serviço = índice em meta.days; destino = índice em meta.heads)
    if vtrips:
        os.makedirs(os.path.join(out, "v"))
        for li, ts in vtrips.items():
            ids, iix = [], {}
            def si_(sid):
                if sid not in iix:
                    iix[sid] = len(ids); st = stops.get(sid, {})
                    ids.append([sid, round(float(st.get("stop_lat") or 0), 6), round(float(st.get("stop_lon") or 0), 6), (st.get("stop_name") or "").strip()])
                return iix[sid]
            t_out = {k: [[s0, [[si_(sid), t] for sid, t in seq], sv, hd] for s0, seq, sv, hd in sorted(set(v))] for k, v in ts.items()}
            with open(os.path.join(out, "v", f"{li}.json"), "w") as f:
                json.dump(dict(s=ids, t=t_out), f, separators=(",", ":"))

    # abrigo (OSM shelter=yes/no) da paragem do OSM a ≤ 25 m: "a": 1/0; sem dado, sem campo
    shelter = {}
    if net.get("shelters"):
        pts = [(float(stops[sid]["stop_lat"]), float(stops[sid]["stop_lon"])) for sid in deps if stops.get(sid, {}).get("stop_lat")]
        if pts:
            # o Overpass falha muitas vezes: guarda-se a última resposta (cache/, no git) para os quadrados que falhem
            cache = os.path.join("cache", f"shelters_{net['id']}.json")
            old = [tuple(x) for x in json.load(open(cache))] if os.path.exists(cache) else []
            osm = osm_shelters((min(p[0] for p in pts) - .01, min(p[1] for p in pts) - .01, max(p[0] for p in pts) + .01, max(p[1] for p in pts) + .01), old=old)
            if osm:
                os.makedirs("cache", exist_ok=True)
                json.dump(osm, open(cache, "w"))
            grid = defaultdict(list)  # quadrícula de ~100 m com chaves inteiras
            for la, lo, v in osm:
                grid[(int(la * 1000), int(lo * 1000))].append((la, lo, v))
            for sid in deps:
                st = stops.get(sid)
                if not st or not st.get("stop_lat"):
                    continue
                la, lo = float(st["stop_lat"]), float(st["stop_lon"])
                near = None
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for a, b, v in grid.get((int(la * 1000) + dx, int(lo * 1000) + dy), []):
                            d = math.hypot((a - la) * 111320, (b - lo) * 111320 * math.cos(math.radians(la)))
                            if d <= 25 and (near is None or d < near[0]):
                                near = (d, v)
                if near:
                    shelter[sid] = near[1]
            print(f"  {net['id']}: abrigo conhecido em {len(shelter)} paragens ({sum(shelter.values())} com)", file=sys.stderr)

    sets, set_ix = [], {}
    tiles = defaultdict(list)
    lat0 = lon0 = 1e9; lat1 = lon1 = -1e9
    for sid, ds in deps.items():
        s = stops.get(sid)
        if not s or not s.get("stop_lat"):
            continue
        lat, lon = float(s["stop_lat"]), float(s["stop_lon"])
        # a mesma partida em vários serviços (dias úteis/aulas/férias…) fica uma só, com o conjunto
        merged = defaultdict(set)
        for li, hi, t, si in ds:
            merged[(li, hi, t)].add(si)
        ds = sorted(([li, hi, t, ix(sets, set_ix, tuple(sorted(v)), sorted(v))] for (li, hi, t), v in merged.items()), key=lambda d: d[2])
        lines_here = sorted({d[0] for d in ds})
        o = dict(n=s["stop_name"].strip(), i=sid, p=[round(lat, 6), round(lon, 6)], l=lines_here, d=ds)
        if sid in shelter:
            o["a"] = shelter[sid]
        tiles[(math.floor(lat / TILE), math.floor(lon / TILE))].append(o)
        lat0, lat1, lon0, lon1 = min(lat0, lat), max(lat1, lat), min(lon0, lon), max(lon1, lon)
    for (x, y), ss in tiles.items():
        with open(os.path.join(out, "t", f"{x}_{y}.json"), "w") as f:
            json.dump(ss, f, ensure_ascii=False, separators=(",", ":"))

    meta = dict(id=net["id"], name=net["name"], agencies=sorted({(a.get("agency_name") or "").strip() for a in rows(z, "agency.txt")} - {""}),
                tile=TILE, lines=lines, heads=heads, sets=sets,
                days={k: sorted(svc_ix[s] for s in v if s in svc_ix) for k, v in days.items()}, approx=approx)
    with open(os.path.join(out, "meta.json"), "w") as f:
        json.dump(meta, f, ensure_ascii=False, separators=(",", ":"))
    print(f"  {net['id']}: {len(lines)} linhas, {sum(len(v) for v in tiles.values())} paragens, {len(tiles)} quadrículas, {len(best)} traçados", file=sys.stderr)
    return dict(id=net["id"], name=net["name"], licence=net["licence"], bbox=[round(lat0, 4), round(lon0, 4), round(lat1, 4), round(lon1, 4)])


def main():
    today = date.today()
    only = set(sys.argv[1:])
    index_path = os.path.join(OUT, "index.json")
    old = {n["id"]: n for n in json.load(open(index_path))["networks"]} if os.path.exists(index_path) else {}
    out = {}
    for net in NETWORKS:
        if net.get("prebuilt"):
            # board próprio: não se gera nada, mas tem de continuar no índex
            if os.path.isdir(os.path.join(OUT, net["id"])):
                e = dict(id=net["id"], name=net["name"], licence=net["licence"], bbox=net["bbox"])
                if net.get("vehicleMode"):
                    e["vehicleMode"] = net["vehicleMode"]
                out[net["id"]] = e
            else:
                print(f"  {net['id']}: board pré-construído em falta", file=sys.stderr)
            continue
        if only and net["id"] not in only:
            if net["id"] in old:
                out[net["id"]] = old[net["id"]]
            continue
        try:
            r = build(net, today)
            if r:
                out[net["id"]] = r
        except Exception as e:  # uma rede em baixo não estraga as outras: fica a versão anterior
            print(f"  {net['id']}: falhou ({e}) — fica a versão anterior", file=sys.stderr)
            if net["id"] in old:
                out[net["id"]] = old[net["id"]]
    os.makedirs(OUT, exist_ok=True)
    with open(index_path, "w") as f:
        json.dump(dict(generated=today.isoformat(), networks=list(out.values())), f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
