#!/usr/bin/env python3
"""Horários de uma cidade num só ficheiro (`packs/<cidade>.rpk.gz`), para calcular viagens de
transportes no próprio aparelho, sem servidor. Usa GTFS abertos e recolhas regionais/experimentais
com a respectiva atribuição/licença; CP, Metro de Lisboa, SMTUC e TUB entraram nos packs por
decisão do autor (30 dez 2026). Se uma fonte falhar ou isolar uma zona, fica o pacote anterior.
`<cidade>.paragens.json` = as paragens para o mapa. Só Python padrão.

  python3 build_packs.py [--de AAAAMMDD] [--dias N] [--zips PASTA] [--saida PASTA]

Uma viagem que pare na zona fica inteira, com as paragens de fora. As mudanças a pé são em linha reta
x1,3 a 1,1 m/s, até 400 m. Se uma fonte falhar ou encolher muito, não escreve nada: fica o de antes.
"""
import argparse, csv, datetime, gzip, hashlib, io, json, math, os, re, struct, sys, time, urllib.request, zipfile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

AQUI = os.path.dirname(os.path.abspath(__file__))
# CP derivado (horários CC-BY-4.0 + traçados OSM ODbL-1.0): entra em todos os packs de Portugal
# continental e num pack nacional próprio (`cp`), por decisão do autor (30 dez 2026). Madeira e
# Açores ficam sem CP (0 viagens lá).
FONTE_CP = ('cp', 'CP — Comboios de Portugal, E.P.E. — traçados © OpenStreetMap contributors (ODbL 1.0)', 'CC-BY-4.0 + ODbL-1.0', 'gtfs/cp/cp.zip')
CIDADES = {
    'porto': {
        'zona': (40.95, -8.80, 41.42, -8.30),  # sul, oeste, norte, este
        'fontes': [
            ('stcp', 'STCP', 'CC0-1.0', 'https://dadosabertos.cm-porto.pt/dataset/71490e40-9e19-11f1-84ed-6abdb6d5cf34/resource/cbf5d1b1-4b8d-408c-9429-39ce96d57bb2/download/gtfs_feed.zip'),
            ('metro-porto', 'Metro do Porto, S.A. — traçados © OpenStreetMap contributors (ODbL 1.0); feed derivado brutemaps-data', 'CC-BY-4.0 + ODbL-1.0', 'gtfs/metro-porto/metro-porto.zip'),
            ('metrobus-porto', 'Metro do Porto; traçado © OpenStreetMap contributors', 'ODbL-1.0', 'gtfs/metrobus-porto/metrobus-porto.zip'),
            ('unir', 'Transportes Metropolitanos do Porto (UNIR)', 'CC-BY-4.0', 'gtfs/unir/unir.zip'),
            FONTE_CP,
        ],
    },
    'lisboa': {
        'zona': (38.41, -9.5, 39.08, -8.45),
        'fontes': [
            ('carris', 'Carris - Companhia Carris de Ferro de Lisboa, S.A.', 'CC-BY-4.0', 'https://gateway.carris.pt/gateway/gtfs/api/v2.8/GTFS'),
            ('carris-metropolitana', 'TML - Transportes Metropolitanos de Lisboa, E.M.T., S.A.', 'CC-BY-4.0', 'https://api.carrismetropolitana.pt/v2/gtfs'),
            ('fertagus', 'Fertagus, S.A.', 'CC-BY-4.0', 'https://www.fertagus.pt/GTFSTMLzip/Fertagus_GTFS.zip'),
            ('mts', 'MTS - Metro, Transportes do Sul, S.A.', 'CC-BY-4.0', 'https://www.mts.pt/imt/MTS-20240129.zip'),
            ('mobicascais', 'Cascais Próxima, E.M., S.A.', 'CC-BY-4.0', 'https://drive.usercontent.google.com/u/0/uc?id=13ucYiAJRtu-gXsLa02qKJrGOgDjbnUWX&export=download'),
            ('transtejo-soflusa', 'Transtejo / Soflusa (TTSL)', 'CC-BY-4.0', 'gohub:Y4FLB/YYS70'),
            ('tcb-barreiro', 'Serviços Municipalizados de Transportes Colectivos do Barreiro', 'CC-BY-4.0', 'https://backend.tcbarreiro.pt/download-gtfs'),
            FONTE_CP,
            ('metro-lisboa', 'Metropolitano de Lisboa, E.P.E. — traçados © OpenStreetMap contributors (ODbL 1.0); feed derivado brutemaps-data', 'CC-BY-4.0 + ODbL-1.0', 'gtfs/metro-lisboa/metro-lisboa.zip'),
        ],
    },
    # Minho: os 4 feeds do Minho Access Point (Cávado L1/L2, Guimabus, Barcelos,
    # Famalicão) terminam a 31 dez 2026 e não há versões 2027; a CIM do Ave só tem o
    # feed de recurso 2027 em gtfs/cim-ave, que fica fora dos packs até haver GTFS
    # oficial. Zona retirada dos packs a 30 dez 2026; a app usa o GTFS directo do
    # catálogo (gtfs-pt.json) até os operadores publicarem feeds 2027:
    #   'minho': {
    #       'zona': (41.17, -8.9, 41.86, -7.73),
    #       'fontes': [
    #           ('cim-cavado-1', 'CIM do Cávado (Mov Cávado; Transdev & Avic Cávado)', 'CC-BY-4.0', 'https://minhoaccesspoint.eu/dataset/332cc43a-5567-4521-88aa-6a0fc8d11eaa/resource/b42515d8-f6c6-44dd-bba4-1756d675340a/download/gtfs_cav_9.4.2_20251120_l1.zip'),
    #           ('cim-cavado-2', 'CIM do Cávado (Mov Cávado; Transdev & Avic Cávado)', 'CC-BY-4.0', 'https://minhoaccesspoint.eu/dataset/332cc43a-5567-4521-88aa-6a0fc8d11eaa/resource/655b4bec-3a0b-45ee-9805-89c0d9cacaab/download/gtfs_cav_v9.4.1_20251120_l2.zip'),
    #           ('guimabus', 'Município de Guimarães / Guimabus', 'CC-BY-4.0', 'https://minhoaccesspoint.eu/dataset/ee6d46e4-9f19-4f4a-ab93-1a3cd69df349/resource/8ccbc875-55ac-4adb-85e2-88294cd7e39e/download/xi_gmr_gtfs_complete.zip'),
    #           ('barcelos', 'Município de Barcelos (TUBA)', 'CC-BY-4.0', 'https://minhoaccesspoint.eu/dataset/1842a15c-1aec-4f65-8e29-e57c8b4cbd74/resource/6221b66c-f160-45be-810d-0fb16aa7ab6f/download/11_gtfs_bcl_v4.4.1_20251120-tuba.zip'),
    #           ('famalicao', 'Município de Vila Nova de Famalicão', 'CC-BY-4.0', 'https://minhoaccesspoint.eu/dataset/fe6015e4-86c7-437a-8d31-10759fe21a1d/resource/f4c4f4c2-0397-41dc-98d3-6afd52bae32e/download/opengtfs_famalicao.zip'),
    #       ],
    #   },
    'coimbra': {
        'zona': (39.85, -8.91, 40.65, -7.69),
        'fontes': [
            ('metro-mondego', 'Metro Mondego, S.A.; AGIT (fonte oficial); feed limpo próprio', 'ODbL-1.0', 'gtfs/metro-mondego/metro-mondego.zip'),
            ('sit-coimbra', 'Busway Coimbra, S.A. / CIM Região de Coimbra', 'CC-BY-4.0', 'https://gtfs.itbusway.eu/GTFS_SIT_Metropolitano.zip'),
            FONTE_CP,
            ('smtuc', 'SMTUC — Serviços Municipalizados de Transportes Urbanos de Coimbra (feed oficial gtfs.smtuc.pt / API estática; licença não especificada)', 'licença não especificada (feed oficial)', 'gtfs/smtuc/smtuc.zip'),
        ],
    },
    'aveiro': {
        'zona': (40.14, -8.86, 41.05, -8.16),
        'fontes': [
            ('cira-aveiro', 'Busway CIRAVEIRO, S.A. / CIM Região de Aveiro', 'CC-BY-4.0', 'https://gtfs.itbusway.eu/GTFS_CIRA.zip'),
            FONTE_CP,
        ],
    },
    'tamega-sousa': {
        'zona': (40.92, -8.62, 41.52, -7.73),
        'fontes': [
            ('tamega-sousa', 'CIM Tâmega e Sousa / Município de Lousada (Transdev, Expressdiagram, Etapas Remotas, Rota da Razão)', 'CC-BY-4.0', 'gtfs/tamega-sousa/tamega-sousa.zip'),
            FONTE_CP,
        ],
    },
    'alto-tamega': {
        'vazios': 10,  # sem viagens ao fim de semana e feriados
        'zona': (41.15, -8.09, 41.91, -7.15),
        'fontes': [
            # E7QUK: plano 2027 (calendário 1 jan–31 dez 2027); o GO ainda o marca
            # is_active=false mas já tem operation_gtfs_normalized_url.
            ('flaviamobil', 'Autoridade de Transportes da CIM do Alto Tâmega e Barroso / Flaviamobil', 'CC-BY-4.0', 'gohub:QCY2N/E7QUK'),
            FONTE_CP,
        ],
    },
    'medio-tejo': {
        'zona': (39.23, -9.08, 40.02, -7.82),
        'fontes': [
            ('rmtejo-ii', 'CIM Médio Tejo / TML GO Hub', 'CC-BY-4.0', 'gohub:Y4FLB/DHDVR'),
            FONTE_CP,
        ],
    },
    'tras-os-montes': {
        'vazios': 12,  # sem viagens ao fim de semana e feriados
        'zona': (41.08, -7.76, 41.98, -6.21),
        'fontes': [
            ('cim-terras-tras-os-montes', 'CIM Terras de Trás-os-Montes', 'CC-BY-SA-4.0', 'https://transporte-regular.cim-ttm.pt/MobilityHub.Api/api/Gtfs'),
            FONTE_CP,
        ],
    },
    'algarve': {
        'zona': (36.85, -9.05, 37.55, -7.30),
        'fontes': [
            ('vamus', 'VAMUS Algarve — regional (GTFS TRENMO/AMAL; integração experimental não oficial; sem licença aberta declarada)', 'experimental não oficial (licença desconhecida)', 'gtfs/vamus/vamus.zip'),
            ('algarve-a-onda', 'A Onda — Lagos (urbano; GTFS TRENMO; integração experimental não oficial; sem licença aberta declarada)', 'experimental não oficial (licença desconhecida)', 'gtfs/algarve-a-onda/algarve-a-onda.zip'),
            ('algarve-vai-e-vem', 'Vai e Vem — Portimão (urbano; GTFS TRENMO; integração experimental não oficial; sem licença aberta declarada)', 'experimental não oficial (licença desconhecida)', 'gtfs/algarve-vai-e-vem/algarve-vai-e-vem.zip'),
            ('algarve-circuito-olhao', 'Circuito Olhão (urbano; GTFS TRENMO; integração experimental não oficial; sem licença aberta declarada)', 'experimental não oficial (licença desconhecida)', 'gtfs/algarve-circuito-olhao/algarve-circuito-olhao.zip'),
            ('algarve-giro-albufeira', 'GIRO — Albufeira (urbano; GTFS TRENMO; integração experimental não oficial; sem licença aberta declarada)', 'experimental não oficial (licença desconhecida)', 'gtfs/algarve-giro-albufeira/algarve-giro-albufeira.zip'),
            ('algarve-proximo-faro', 'Próximo — Faro (urbano; GTFS TRENMO; integração experimental não oficial; sem licença aberta declarada)', 'experimental não oficial (licença desconhecida)', 'gtfs/algarve-proximo-faro/algarve-proximo-faro.zip'),
            ('algarve-sobe-e-desce', 'Sobe e Desce — Tavira (urbano; GTFS TRENMO; integração experimental não oficial; sem licença aberta declarada)', 'experimental não oficial (licença desconhecida)', 'gtfs/algarve-sobe-e-desce/algarve-sobe-e-desce.zip'),
            ('loule', 'Apanha-me! — Loulé (urbano)', 'CC-BY-4.0', 'gtfs/loule/loule.zip'),
            FONTE_CP,
        ],
    },
    'alentejo': {
        'zona': (37.35, -9.0, 39.7, -6.8),
        'fontes': [
            ('taa', 'TAA — Alto Alentejo', 'recolha pessoal (não oficial)', 'gtfs/taa/taa.zip'),
            ('averomar', 'AVEROMAR — Alentejo Litoral', 'recolha pessoal (não oficial)', 'gtfs/averomar/averomar.zip'),
            ('trimbal-aba', 'TRIMBAL / ABA — Baixo Alentejo', 'recolha pessoal (não oficial)', 'gtfs/trimbal-aba/trimbal-aba.zip'),
            ('trevo-evora', 'Trevo — Évora', 'recolha pessoal (não oficial)', 'gtfs/trevo-evora/trevo-evora.zip'),
            ('smat-portalegre', 'SMAT Portalegre', 'recolha pessoal (não oficial)', 'gtfs/smat-portalegre/smat-portalegre.zip'),
            ('rodoviaria-alentejo', 'Rodoviária do Alentejo', 'recolha pessoal (não oficial)', 'gtfs/rodoviaria-alentejo/rodoviaria-alentejo.zip'),
            ('rodoviaria-alentejo-restantes', 'Rodoviária do Alentejo (restantes)', 'recolha pessoal (não oficial)', 'gtfs/rodoviaria-alentejo-restantes/rodoviaria-alentejo-restantes.zip'),
            ('rodoviaria-alentejo-central', 'Rodoviária do Alentejo — Alentejo Central', 'recolha pessoal (não oficial)', 'gtfs/rodoviaria-alentejo-central/rodoviaria-alentejo-central.zip'),
            ('rodoviaria-alentejo-central-restantes', 'Rodoviária do Alentejo — Alentejo Central (restantes)', 'recolha pessoal (não oficial)', 'gtfs/rodoviaria-alentejo-central-restantes/rodoviaria-alentejo-central-restantes.zip'),
            ('tpac', 'TPAC — Transportes do Alentejo Central (TAC – Transportes do Alentejo Central, S.A.)', 'recolha pessoal (não oficial)', 'gtfs/tpac/tpac.zip'),
            ('vendas-novas-mais-perto', 'Vendas Novas — «Mais Perto» (linhas A/B/C)', 'recolha pessoal (não oficial)', 'gtfs/vendas-novas-mais-perto/vendas-novas-mais-perto.zip'),
            ('atlantic-ferries', 'Atlantic Ferries — Setúbal/Tróia (ferry e catamarã; horários públicos 2026; recolha pessoal não oficial; sem licença aberta declarada)', 'recolha pessoal (não oficial)', 'gtfs/atlantic-ferries/atlantic-ferries.zip'),
            FONTE_CP,
        ],
    },
    'beira-interior': {
        'zona': (39.7, -8.4, 41.15, -6.7),
        'fontes': [
            ('transdev-bse', 'Transdev — Beiras e Serra da Estrela (regional)', 'recolha pessoal (não oficial)', 'gtfs/transdev-bse/transdev-bse.zip'),
            ('transdev-beira-baixa', 'Transdev Interior — Beira Baixa (CIM Beira Baixa)', 'recolha pessoal (não oficial)', 'gtfs/transdev-beira-baixa/transdev-beira-baixa.zip'),
            ('covilha-mobilidade', 'Covilhã Mobilidade (Covilhã urbano)', 'recolha pessoal (não oficial)', 'gtfs/covilha-mobilidade/covilha-mobilidade.zip'),
            ('guarda-stug', 'Guarda — STUG/ETUG (urbanos U01–U06)', 'recolha pessoal (não oficial)', 'gtfs/guarda-stug/guarda-stug.zip'),
            ('seia-vaievem', 'Seia — VAIeVEM (circuitos urbanos)', 'recolha pessoal (não oficial)', 'gtfs/seia-vaievem/seia-vaievem.zip'),
            ('gouveia-estrelinha', 'Gouveia — Transporte Urbano «Estrelinha»', 'recolha pessoal (não oficial)', 'gtfs/gouveia-estrelinha/gouveia-estrelinha.zip'),
            ('mobicab', 'Mobicab — Castelo Branco', 'recolha pessoal (não oficial)', 'gtfs/mobicab/mobicab.zip'),
            ('mobi-viseu-dl', 'MobiViseuDãoLafões — VDL Mobilidade (CIM Viseu Dão Lafões)', 'recolha pessoal (não oficial)', 'gtfs/mobi-viseu-dl/mobi-viseu-dl.zip'),
            ('muv-viseu', 'MUV Viseu', 'recolha pessoal (não oficial)', 'gtfs/muv-viseu/muv-viseu.zip'),
            ('pinhel-siga-o-falcao', 'Pinhel — «Siga o Falcão» (5 circuitos regulares de 2.ª a 6.ª feira; recolha pessoal não oficial do PDF oficial; paragens a pedido e circuito do comboio fora; sem licença aberta declarada)', 'recolha pessoal (não oficial)', 'gtfs/pinhel-siga-o-falcao/pinhel-siga-o-falcao.zip'),
            ('trancoso-sim', 'Trancoso — «Trancoso-SIM» (7 circuitos regulares de 2.ª a 6.ª feira; recolha pessoal não oficial do PDF oficial 2026; paragens a pedido e circuito de Vila Franca das Naves fora; sem licença aberta declarada)', 'recolha pessoal (não oficial)', 'gtfs/trancoso-sim/trancoso-sim.zip'),
            FONTE_CP,
        ],
    },
    'douro': {
        'zona': (40.8, -8.3, 41.6, -6.85),
        'fontes': [
            ('transdev-douro', 'Transdev — Douro (regional)', 'recolha pessoal (não oficial)', 'gtfs/transdev-douro/transdev-douro.zip'),
            ('cim-douro-rodonorte', 'CIM Douro — linhas restantes do grupo Rodonorte (28 linhas; recolha pessoal não oficial; myinfo dez 2026; sem licença aberta declarada)', 'recolha pessoal (não oficial)', 'gtfs/cim-douro-rodonorte/cim-douro-rodonorte.zip'),
            ('cim-douro-restantes', 'CIM Douro — Transdev SIM Armamar e Moimenta (18 rotas; recolha pessoal não oficial; AVT em falta; sem licença aberta declarada)', 'recolha pessoal (não oficial)', 'gtfs/cim-douro-restantes/cim-douro-restantes.zip'),
            ('lamego', 'Vale do Ave — Lamego (Verdinho + linhas municipais)', 'recolha pessoal (não oficial)', 'gtfs/lamego/lamego.zip'),
            ('regua-tupr', 'Peso da Régua — TUPR (Linhas Verde e Vermelha)', 'recolha pessoal (não oficial)', 'gtfs/regua-tupr/regua-tupr.zip'),
            FONTE_CP,
        ],
    },
    'oeste': {
        'zona': (38.4, -9.6, 39.8, -7.6),
        'fontes': [
            ('rdo-oeste', 'Rodoviária do Oeste — RDO + Rápida Verde, Azul e Rosa', 'recolha pessoal (não oficial)', 'gtfs/rdo-oeste/rdo-oeste.zip'),
            ('rodoleziria', 'RodoLezíria — Lezíria do Tejo (grupo Rodoviária do Tejo)', 'recolha pessoal (não oficial)', 'gtfs/rodoleziria/rodoleziria.zip'),
            ('oeste-urbanas', 'Redes urbanas do Oeste (CHITA, e...peras, Dinobus, OBI, Peniche, TOMA, ONDA Nazaré, TUT Torres Vedras, TUC Carregado, Boa Viagem 65 Sobral, TUA-C.A.S.A. Arruda)', 'recolha pessoal (não oficial)', 'gtfs/oeste-urbanas/oeste-urbanas.zip'),
            ('barraqueiro-oeste-interurbano', 'Barraqueiro Oeste — carreiras interurbanas (pessoal não oficial; PDFs 2026; sem licença aberta declarada)', 'recolha pessoal (não oficial)', 'gtfs/barraqueiro-oeste-interurbano/barraqueiro-oeste-interurbano.zip'),
            ('boa-viagem-interurbano', 'Boa Viagem — carreiras interurbanas e escolares (pessoal não oficial; PDFs 2026 incl. raster 8/87 OCR; sem licença aberta declarada)', 'recolha pessoal (não oficial)', 'gtfs/boa-viagem-interurbano/boa-viagem-interurbano.zip'),
            ('tejo-restantes', 'Lezíria do Tejo — lacunas urbanas/RT (Scalabus Santarém, TUC Cartaxo, RodoLezíria Azambuja–Rio Maior; recolha pessoal não oficial; sem licença aberta declarada)', 'recolha pessoal (não oficial)', 'gtfs/tejo-restantes/tejo-restantes.zip'),
            ('ribatejana-verde', 'Ribatejana Verde — Lezíria do Tejo (Magos Bus e carreiras 901–942; recolha pessoal não oficial; PDFs Nov 2026; sem licença aberta declarada)', 'recolha pessoal (não oficial)', 'gtfs/ribatejana-verde/ribatejana-verde.zip'),
            FONTE_CP,
        ],
    },
    'braganca': {
        'vazios': 12,  # fins de semana e 1–3 jan sem serviço
        'zona': (41.0, -7.5, 42.0, -6.2),
        'fontes': [
            ('braganca', 'STUB — Bragança (urbano)', 'recolha pessoal (não oficial)', 'gtfs/braganca/braganca.zip'),
            ('braganca-rural', 'STUB — Bragança (rural e industrial)', 'recolha pessoal (não oficial)', 'gtfs/braganca-rural/braganca-rural.zip'),
            ('braganca-concessionadas', 'Bragança — linhas concessionadas Rodonorte (C_3003–C_3030; recolha pessoal não oficial; Inter 2000 em falta; sem licença aberta declarada)', 'recolha pessoal (não oficial)', 'gtfs/braganca-concessionadas/braganca-concessionadas.zip'),
            FONTE_CP,
        ],
    },
    'braga': {
        'zona': (41.45, -8.55, 41.65, -8.3),
        'fontes': [
            ('tub-braga', 'Transportes Urbanos de Braga, Empresa Municipal — feed oficial TUB (licença não especificada)', 'licença não especificada (feed oficial)', 'https://www.tub.pt/developer/gtfs/feed/tub.zip'),
            FONTE_CP,
        ],
    },
    'cp': {
        'zona': (36.8, -9.7, 42.3, -6.0),
        'fontes': [FONTE_CP],
    },
    'acores': {
        'zona': (36.9, -31.3, 39.8, -24.9),
        'fontes': [
            ('azoresbus', 'AzoresBus — São Miguel (Açores)', 'recolha pessoal (não oficial)', 'gtfs/azoresbus/azoresbus.zip'),
            ('terceira', 'Terceira (Açores)', 'recolha pessoal (não oficial)', 'gtfs/terceira/terceira.zip'),
            ('faial', 'Faial (Açores)', 'recolha pessoal (não oficial)', 'gtfs/faial/faial.zip'),
            ('pico', 'Pico (Açores)', 'recolha pessoal (não oficial)', 'gtfs/pico/pico.zip'),
            ('graciosa', 'Graciosa (Açores)', 'recolha pessoal (não oficial)', 'gtfs/graciosa/graciosa.zip'),
            ('flores', 'Flores (Açores)', 'recolha pessoal (não oficial)', 'gtfs/flores/flores.zip'),
            ('santa-maria', 'Santa Maria (Açores)', 'recolha pessoal (não oficial)', 'gtfs/santa-maria/santa-maria.zip'),
            ('sao-jorge', 'Rumo à Natureza — São Jorge (Açores)', 'recolha pessoal (não oficial)', 'gtfs/sao-jorge/sao-jorge.zip'),
            ('atlanticoline', 'Atlânticoline — Açores (ferries inter-ilhas; recolha pessoal experimental não oficial; termos restritivos — ver README; sem licença aberta declarada)', 'recolha pessoal experimental (não oficial; termos restritivos)', 'gtfs/atlanticoline/atlanticoline.zip'),
        ],
    },
    'madeira': {
        'zona': (32.62, -17.26, 33.1, -16.29),
        'fontes': [
            ('madeira-siga', 'IMT - Instituto de Mobilidade e Transportes IP-RAM', 'CC-BY-4.0', 'https://gtfs.tiim.pt/rede-siga/rede-siga-gtfs.zip'),
            ('porto-santo-line', 'Porto Santo Line — Funchal/Porto Santo (Lobo Marinho; horários mensais; recolha pessoal não oficial; sem licença aberta declarada)', 'recolha pessoal (não oficial)', 'gtfs/porto-santo-line/porto-santo-line.zip'),
        ],
    },
}
GOHUB = 'https://go.tmlmobilidade.pt/hub/api/v1/{}/plans'
DIAS = 27
MAX_PE, DESVIO, PASSO = 400.0, 1.3, 1.1


def f32(x):
    return struct.unpack('<f', struct.pack('<f', x))[0]


def data_int(n):
    return datetime.date(n // 10000, n // 100 % 100, n % 100)


def int_data(d):
    return d.year * 10000 + d.month * 100 + d.day


def diferenca_fuso(de_tz, para_tz, dia):
    """Segundos a somar às horas de `de_tz` para as ler em `para_tz`, nesse dia."""
    zd, zp = ZoneInfo(de_tz), ZoneInfo(para_tz)
    d = data_int(dia)
    local = datetime.datetime(d.year, d.month, d.day, 12, 0, tzinfo=zd)
    inst = local.astimezone(datetime.timezone.utc)
    off_de = inst.astimezone(zd).utcoffset().total_seconds()
    off_para = inst.astimezone(zp).utcoffset().total_seconds()
    return int(off_para - off_de)


def acerto_fuso(feed_tz, fuso, de, ate):
    """Como CityGtfs.java: um acerto fixo por feed e `ate` antes da mudança de hora."""
    if not feed_tz or not fuso or feed_tz == fuso:
        return 0, ate
    acerto = diferenca_fuso(feed_tz, fuso, de)
    while ate > de and diferenca_fuso(feed_tz, fuso, ate) != acerto:
        ate = int_data(data_int(ate) - datetime.timedelta(1))
    return acerto, ate


def fuso_do_zip(caminho, fonte):
    """O fuso da primeira agência do feed (valida os restantes)."""
    with zipfile.ZipFile(caminho) as z:
        tz = None
        for l in linhas(z, 'agency.txt'):
            x = l('agency_timezone')
            if not x:
                continue
            try:
                ZoneInfo(x)
            except (ZoneInfoNotFoundError, ValueError):
                raise SystemExit(f'{fonte}: fuso {x}')
            if tz is None:
                tz = x
        return tz


def linhas(z, nome):
    """Cada linha como função coluna -> texto sem espaços nas pontas."""
    if nome not in z.namelist():
        return
    with z.open(nome) as f:
        r = csv.reader(io.TextIOWrapper(f, 'utf-8-sig', newline=''))
        col = {c.strip(): i for i, c in enumerate(next(r))}
        for l in r:
            if l:
                yield lambda c, l=l: l[col[c]].strip(' ') if c in col and col[c] < len(l) else ''


def num(s):
    return int(''.join(c for c in s if c in '0123456789') or 0)


def hora(s):
    if len(s) < 5:
        return -1
    h, m, *x = s.split(':')
    return int(h) * 3600 + int(m) * 60 + (int(x[0]) if x else 0)


def graus(s):
    """Cem-milésimos de grau (~1 m)."""
    if 'e' in s.lower():
        return math.floor(float(s) * 1e5 + 0.5)
    a, _, b = s.lstrip('-').partition('.')
    v = int((a or '0') + (b + '00000')[:5])
    return -v if s.startswith('-') else v


def fnv(s):
    h = 0x811c9dc5
    for b in s.encode():
        h = (h ^ b) * 0x01000193 & 0xffffffff
    return h or 1


_CM_VARIANT = re.compile(r'^\[[^\]]*\](\[[^\]]*\]\d+_\d+_\d+)')


def chaves(fonte, viagem):
    """(exata, variante): com o que se reconhece a viagem de um veículo ao vivo. 0 = sem chave.
    Igual a live_keys() em build_gtfs_package.py / RaptorLive.java."""
    exact = variant = None
    if fonte == 'stcp':          # 107_0_2|340|D1|T2|N14
        p = viagem.split('|')
        if len(p) >= 4:
            exact, variant = '|'.join([p[0]] + p[2:]), p[0]
    elif fonte == 'smtuc':       # 19T_0_1|D5|0610_0635|C107|S63|V85
        variant = viagem.split('|')[0]
    elif fonte == 'carris':      # 5465_20260606_199_3_3
        p = viagem.split('_')
        exact = viagem
        if len(p) == 5:
            variant = p[2] + '_' + p[3]
    elif fonte == 'carris-metropolitana':
        m = _CM_VARIANT.match(viagem)
        variant = m.group(1) if m else None
    elif fonte == 'unir':        # ut1:A-U:6009:0:2:0615
        p = viagem.split(':')
        if len(p) == 6:
            variant = ':'.join([p[0]] + p[2:5])
    elif fonte == 'cp':          # 5104_20261213
        exact = viagem.split('_')[0]
    elif viagem:                 # fontes GTFS-RT genéricas: trip_id completo
        exact = viagem
    return (fnv(fonte + ':' + exact) if exact else 0,
            fnv(fonte + '#' + variant) if variant else 0)


def cor(s):
    s = s.strip().lstrip('#')
    try:
        v = int(s, 16) if len(s) == 6 else -1
    except ValueError:
        return -1
    return -1 if v == 0xffffff else v


def simples(pts):
    """Sem os pontos que não mudam o desenho mais de 6 m (Douglas-Peucker). [pts]: (sequência, lat, lon)."""
    pts = sorted(pts, key=lambda p: p[0])
    y, x = [p[1] for p in pts], [p[2] for p in pts]
    m = 1.1132
    mx = m * math.cos(math.radians(y[0] / 1e5))
    fica, pilha = {0, len(y) - 1}, [(0, len(y) - 1)]
    while pilha:
        a, b = pilha.pop()
        dx, dy = (x[b] - x[a]) * mx, (y[b] - y[a]) * m
        l2, pior, qual = dx * dx + dy * dy, 36.0, -1
        for i in range(a + 1, b):
            ex, ey = (x[i] - x[a]) * mx, (y[i] - y[a]) * m
            t = 0 if l2 == 0 else max(0, min(1, (ex * dx + ey * dy) / l2))
            ex -= t * dx
            ey -= t * dy
            d = ex * ex + ey * ey
            if d > pior:
                pior, qual = d, i
        if qual >= 0:
            fica.add(qual)
            pilha += [(a, qual), (qual, b)]
    return [(y[i], x[i]) for i in sorted(fica)]


def a_pe(pos):
    """Para cada paragem, as outras a menos de 400 m e os segundos até lá."""
    if not pos:
        return
    m = 111320.0
    g = f32(m * math.cos(math.radians(max(abs(p[0]) for p in pos))))
    chao = lambda v: math.floor(f32(v / MAX_PE))
    grelha = {}
    for i, (la, lo) in enumerate(pos):
        grelha.setdefault((chao(f32(la * m)), chao(f32(lo * g))), []).append(i)
    for i, (la, lo) in enumerate(pos):
        y, mlo = f32(la * m), f32(m * math.cos(math.radians(la)))
        cy, cx = chao(y), chao(f32(lo * g))
        out = []
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                for j in grelha.get((cy + dy, cx + dx), ()):
                    if j == i:
                        continue
                    d = math.hypot(f32(f32(pos[j][0] * m) - y), f32(f32(pos[j][1] - lo) * mlo))
                    if d <= MAX_PE:
                        out.append((j, math.ceil(d * f32(DESVIO) / f32(PASSO))))
        yield out


def fazer(zips, zona, de, ate):
    """O pacote (bytes) e quantas viagens deu cada fonte. [zips]: (id, caminho)."""
    textos, ordem_t = {}, []

    def s(x):
        if not x:
            return -1
        if x not in textos:
            textos[x] = len(ordem_t)
            ordem_t.append(x)
        return textos[x]

    paragens, pos, nome, ident = {}, [], [], []
    servicos, svc, exc = {}, [], []
    viagens, passagens = {}, []        # passagens[viagem] = [(sequência, paragem, chega, parte)]
    linhas_de, rt = {}, []
    dados = []                          # por viagem: serviço, linha, destino, traçado, chaves
    tracados, porfonte = [], {}
    dentro = lambda la, lo: zona[0] <= la <= zona[2] and zona[1] <= lo <= zona[3]
    fusos = [(fonte, fuso_do_zip(caminho, fonte)) for fonte, caminho in zips]
    fuso = next((f for _, f in fusos if f), None)
    if not fuso:
        raise SystemExit('sem agency_timezone nos feeds')
    for (fonte, caminho), (_, fuso_feed) in zip(zips, fusos):
        if not fuso_feed:
            porfonte[fonte] = 0
            continue
        acerto, ate_f = acerto_fuso(fuso_feed, fuso, de, ate)
        with zipfile.ZipFile(caminho) as z:
            sitio = {}
            for l in linhas(z, 'stops.txt'):
                if l('location_type') in ('', '0') and l('stop_lat') and l('stop_lon'):
                    sitio[l('stop_id')] = dentro(float(l('stop_lat')), float(l('stop_lon')))
            for l in linhas(z, 'calendar.txt'):
                a, b = num(l('start_date')), num(l('end_date'))
                if b < de or a > ate_f:
                    continue
                m = sum(1 << i for i, d in enumerate(('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')) if num(l(d)) == 1)
                servicos[fonte, l('service_id')] = len(svc)
                svc.append((a, min(b, ate_f), m))
                exc.append([])
            for l in linhas(z, 'calendar_dates.txt'):
                d = num(l('date'))
                if not de <= d <= ate_f:
                    continue
                k = fonte, l('service_id')
                if k not in servicos:
                    servicos[k] = len(svc)
                    svc.append((0, 0, 0))
                    exc.append([])
                exc[servicos[k]].append((d, num(l('exception_type'))))
            # só as viagens que andam nestes dias e param na zona
            andam = {l('trip_id') for l in linhas(z, 'trips.txt') if (fonte, l('service_id')) in servicos}
            tocam = {l('trip_id') for l in linhas(z, 'stop_times.txt') if sitio.get(l('stop_id'))} & andam
            antes = len(viagens)
            for l in linhas(z, 'stop_times.txt'):
                t, p = l('trip_id'), l('stop_id')
                if t not in tocam or p not in sitio:
                    continue
                a, b = hora(l('arrival_time')), hora(l('departure_time'))
                a = b if a < 0 else a
                b = a if b < 0 else b
                if a < 0:
                    continue
                a += acerto
                b += acerto
                if a < 0:
                    continue
                k = paragens.setdefault((fonte, p), len(paragens))
                v = viagens.setdefault((fonte, t), len(viagens))
                if v == len(passagens):
                    passagens.append([])
                passagens[v].append((num(l('stop_sequence')), k, a, a + max(0, b - a)))
            n = len(paragens) - len(pos)
            pos += [None] * n
            nome += [-1] * n
            ident += [-1] * n
            for l in linhas(z, 'stops.txt'):
                k = paragens.get((fonte, l('stop_id')))
                if k is not None:
                    pos[k] = f32(float(l('stop_lat'))), f32(float(l('stop_lon')))
                    nome[k], ident[k] = s(l('stop_name')), s(fonte + ':' + l('stop_id'))
            dados += [None] * (len(viagens) - len(dados))
            meus = {}
            for l in linhas(z, 'trips.txt'):
                v, sv = viagens.get((fonte, l('trip_id'))), servicos.get((fonte, l('service_id')))
                if v is None or sv is None:
                    continue
                r = linhas_de.setdefault((fonte, l('route_id')), len(linhas_de))
                if r == len(rt):
                    rt.append((-1, -1, 3, -1))
                f = l('shape_id')
                if f and f not in meus:
                    meus[f] = len(tracados)
                    tracados.append(None)
                dados[v] = sv, r, s(l('trip_headsign')), meus.get(f, -1), chaves(fonte, l('trip_id'))
            # «de 10 em 10 minutos»: a viagem é só o molde, repete-se do início ao fim de cada período
            periodos = {}
            for l in linhas(z, 'frequencies.txt'):
                v = viagens.get((fonte, l('trip_id')))
                if v is not None and num(l('headway_secs')) > 0:
                    periodos.setdefault(v, []).extend(range(hora(l('start_time')) + acerto, hora(l('end_time')) + acerto, num(l('headway_secs'))))
            for v, partidas in periodos.items():
                molde = passagens[v]
                zero = min(molde)[3]
                for n, h in enumerate(sorted(set(partidas))):
                    novas = [(q, k, a + h - zero, b + h - zero) for q, k, a, b in molde]
                    if n == 0:
                        passagens[v] = novas
                    else:
                        viagens[fonte, v, h] = len(viagens)
                        passagens.append(novas)
                        dados.append(dados[v])
            porfonte[fonte] = len(viagens) - antes
            for l in linhas(z, 'routes.txt'):
                r = linhas_de.get((fonte, l('route_id')))
                if r is not None:
                    rt[r] = s(l('route_short_name')), s(l('route_long_name')), num(l('route_type')), cor(l('route_color'))
            pts = {}
            for l in linhas(z, 'shapes.txt'):
                if l('shape_id') in meus:
                    pts.setdefault(l('shape_id'), []).append((num(l('shape_pt_sequence')), graus(l('shape_pt_lat')), graus(l('shape_pt_lon'))))
            for f, p in pts.items():
                if len(p) > 1:
                    tracados[meus[f]] = simples(p)

    # viagens com as mesmas paragens, pela mesma ordem = um percurso
    percursos = {}
    for v, p in enumerate(passagens):
        p.sort(key=lambda x: x[0])
        if dados[v] and len(p) >= 2:
            percursos.setdefault(tuple(x[1] for x in p), []).append(v)
    total = sum(map(len, percursos.values()))
    o = io.BytesIO()
    i32 = lambda *v: o.write(struct.pack(f'<{len(v)}i', *v))
    o.write(b'RPTR2\0\0\0')
    i32(2, len(pos), len(rt), len(svc), len(percursos), total, len(ordem_t), 0)
    for x in ordem_t:
        b = x.encode()
        o.write(struct.pack('<H', len(b)) + b)
    for (a, b, m), x in zip(svc, exc):
        o.write(struct.pack('<iiBBH', a, b, m, 0, len(x)))
        for d, t in x:
            o.write(struct.pack('<iB', d, t))
    for (la, lo), n, k in zip(pos, nome, ident):
        o.write(struct.pack('<ffii', la, lo, n, k))
    for r in rt:
        i32(*r[:3])
    ordem = []
    for q, l in percursos.items():
        l.sort(key=lambda v: (passagens[v][0][3], v))
        o.write(struct.pack('<HHi', len(q), 0, len(l)))
        i32(*q)
        for v in l:
            ordem.append(v)
            i32(*dados[v][:3], *(h for x in passagens[v] for h in x[2:]))
    for out in a_pe(pos):
        i32(len(out))
        for j, t in out:
            o.write(struct.pack('<iH', j, t))
    o.write(b'LIVE')
    i32(total)
    for q in (0, 1):
        o.write(struct.pack(f'<{total}I', *(dados[v][4][q] for v in ordem)))
    # cores das linhas, traçados usados e o de cada percurso
    usados, qual = {}, []
    for l in percursos.values():
        f = next((dados[v][3] for v in l if dados[v][3] >= 0 and tracados[dados[v][3]]), -1)
        qual.append(usados.setdefault(f, len(usados)) if f >= 0 else -1)
    o.write(b'FORM')
    i32(len(rt), *(r[3] for r in rt), len(usados))
    for f in usados:
        i32(len(tracados[f]), *(c for p in tracados[f] for c in p))
    i32(*qual)
    # paragens para o mapa: [nome, lat, lon, 1 se não for só de autocarro]
    ferro = {k for q, l in percursos.items() if rt[dados[l[0]][1]][2] not in (3, 11) and not 700 <= rt[dados[l[0]][1]][2] < 900 for k in q}
    usadas = {k for q in percursos for k in q}
    mapa = [[ordem_t[nome[k]] if nome[k] >= 0 else '', round(pos[k][0], 5), round(pos[k][1], 5), int(k in ferro)] for k in sorted(usadas) if dentro(*pos[k])]
    return o.getvalue(), mapa, porfonte, len(pos), total, dias_vazios(svc, exc, {dados[v][0] for v in ordem}, de, ate), fuso


def datas(de, ate):
    d, f = (datetime.datetime.strptime(str(x), '%Y%m%d').date() for x in (de, ate))
    while d <= f:
        yield d
        d += datetime.timedelta(1)


def dias_vazios(svc, exc, usados, de, ate):
    """Dias sem viagem nenhuma: sinal de horários acabados."""
    out = []
    for d in datas(de, ate):
        n = int(d.strftime('%Y%m%d'))
        def anda(i):
            e = dict(exc[i]).get(n)
            return e == 1 or e != 2 and svc[i][0] <= n <= svc[i][1] and svc[i][2] >> d.weekday() & 1
        if not any(anda(i) for i in usados):
            out.append(n)
    return out


def morada(url):
    """`gohub:<organização>/<plano>`: o ficheiro do plano muda de sítio, pergunta-se à TML.
    Um plano indicado explicitamente (ex.: E7QUK da Flaviamobil, já publicado para 2027
    mas ainda `is_active=false` no GO) é aceite quando tem URL GTFS normalizado."""
    if not url.startswith('gohub:'):
        return url
    org, plano = url[6:].split('/')
    with urllib.request.urlopen(urllib.request.Request(GOHUB.format(org), headers={'User-Agent': 'brutemaps-data'}), timeout=60) as r:
        for p in json.load(r)['data']:
            if p['_id'] != plano:
                continue
            if p.get('is_active'):
                return p.get('operation_gtfs_normalized_url') or p['operation_gtfs_original_url']
            if p.get('operation_gtfs_normalized_url'):
                return p['operation_gtfs_normalized_url']
    raise ValueError(f'{url}: o plano já não está ativo')


def ir_buscar(url, destino):
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(morada(url), headers={'User-Agent': 'brutemaps-data'}), timeout=90) as r, open(destino, 'wb') as f:
                f.write(r.read())
            zipfile.ZipFile(destino).close()
            return
        except Exception as e:
            print(f'  {url}: {e}', file=sys.stderr)
            time.sleep(5 * (t + 1))
    raise SystemExit(f'sem resposta: {url}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--de', type=int)
    ap.add_argument('--dias', type=int, default=DIAS)
    ap.add_argument('--zips', help='pasta com <id>.zip já descarregados')
    ap.add_argument('--so', help='só estas cidades, separadas por vírgulas')
    ap.add_argument('--saida', default=os.path.join(AQUI, 'packs'))
    a = ap.parse_args()
    # desde ontem: de madrugada ainda andam as viagens da véspera
    d0 = datetime.datetime.strptime(str(a.de), '%Y%m%d').date() if a.de else datetime.date.today() - datetime.timedelta(1)
    de, ate = (int((d0 + datetime.timedelta(n)).strftime('%Y%m%d')) for n in (0, a.dias))
    cache = os.path.join(AQUI, 'cache', 'packs')
    os.makedirs(cache, exist_ok=True)
    os.makedirs(a.saida, exist_ok=True)
    indice = os.path.join(a.saida, 'index.json')
    velho = json.load(open(indice)) if os.path.exists(indice) else {}
    novo, falhas = dict(velho), []
    for cidade, c in CIDADES.items():
        if a.so and cidade not in a.so.split(','):
            continue
        # uma cidade que falhe fica com o pacote anterior e não estraga as outras
        try:
            novo[cidade] = cidade_nova(cidade, c, a, cache, de, ate, velho.get(cidade, {}))
        except (SystemExit, Exception) as e:
            print(f'FALHOU {cidade}: {type(e).__name__} {e}', file=sys.stderr)
            falhas.append(cidade)
    with open(indice, 'w') as f:
        json.dump(novo, f, ensure_ascii=False, indent=1)
        f.write('\n')
    if falhas:
        raise SystemExit('ficaram com o pacote anterior: ' + ', '.join(falhas))


def cidade_nova(cidade, c, a, cache, de, ate, velho):
    zips = []
    for fonte, _, _, url in c['fontes']:
        fora = url.startswith(('http', 'gohub:'))
        f = os.path.join(a.zips, fonte + '.zip') if a.zips else os.path.join(cache, fonte + '.zip') if fora else os.path.join(AQUI, url)
        if fora and not a.zips:
            ir_buscar(url, f)
        zips.append((fonte, f))
    b, mapa, porfonte, paragens, viagens, vazios, fuso = fazer(zips, c['zona'], de, ate)
    # horários que acabam a meio (fim do ano): o pacote vale até ao último dia com viagens
    dia = lambda n: datetime.datetime.strptime(str(n), '%Y%m%d').date()
    while vazios and vazios[-1] == ate:
        vazios.pop()
        ate = int((dia(ate) - datetime.timedelta(1)).strftime('%Y%m%d'))
    antes = velho.get('viagens_por_fonte', {})
    maus = [f for f, n in porfonte.items() if n == 0 or n < antes.get(f, 0) * 0.4]
    gz = gzip.compress(b, 9, mtime=0)
    print(cidade, porfonte, paragens, 'paragens', viagens, 'viagens', len(b), 'bytes,', len(gz), 'comprimidos; dias vazios:', vazios, flush=True)
    curto = (dia(ate) - dia(de)).days < 3
    if maus or curto or len(vazios) > c.get('vazios', 2):  # Natal e Ano Novo podem parar tudo
        raise SystemExit(f'fontes a menos {maus}, até {ate}, dias vazios {vazios}')
    with open(os.path.join(a.saida, cidade + '.rpk.gz'), 'wb') as f:
        f.write(gz)
    with open(os.path.join(a.saida, cidade + '.paragens.json'), 'w') as f:
        json.dump(mapa, f, ensure_ascii=False, separators=(',', ':'))
    return {
        'ficheiro': cidade + '.rpk.gz', 'zona': c['zona'], 'de': de, 'ate': ate, 'fuso': fuso, 'bytes': len(gz),
        'sha256': hashlib.sha256(gz).hexdigest(), 'paragens': paragens, 'viagens': viagens, 'viagens_por_fonte': porfonte,
        'fontes': [{'id': f, 'nome': n, 'licenca': l} for f, n, l, _ in c['fontes']],
    }


if __name__ == '__main__':
    main()
