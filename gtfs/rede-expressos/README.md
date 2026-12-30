# Rede Expressos — GTFS pessoal (37 ligações entre 26 cidades)

Recolha pessoal do site `rede-expressos.pt` (API interna `one-way-for-selected-date` e
`one-way-itinerary`). Não é oficial e não deve ser publicado como se fosse.

## Conteúdo do zip

`rede-expressos.zip` — 1811 viagens, 104 rotas, 133 paragens, 6465 stop_times, 74 shapes, 29 dez 2026 – 31 mar 2027 (o site não dá viagens a 31 mar; algumas direções também não têm a 30 mar; os 17 pares novos dos últimos lotes começam a 30 dez):

- **37 pares de cidades, nos dois sentidos:** Lisboa (Sete Rios) ↔ Porto (Campanhã),
  Lisboa ↔ Coimbra, Porto ↔ Coimbra, Lisboa ↔ Faro, Porto ↔ Faro, Lisboa ↔ Braga,
  Porto ↔ Braga, Lisboa ↔ Évora, Lisboa ↔ Viseu, Porto ↔ Vila Real, Lisboa ↔ Albufeira,
  Lisboa ↔ Portimão, Lisboa ↔ Lagos, Lisboa ↔ Setúbal, Lisboa ↔ Leiria, Lisboa ↔ Aveiro,
  Lisboa ↔ Fátima, Lisboa ↔ Viana do Castelo, Porto ↔ Chaves, Porto ↔ Bragança,
  Lisboa ↔ Guimarães, Porto ↔ Portimão, Porto ↔ Lagos, Lisboa ↔ Bragança, Lisboa ↔ Vila Real,
  Lisboa ↔ Guarda, Lisboa ↔ Beja, Porto ↔ Viseu, Lisboa ↔ Chaves, Coimbra ↔ Faro,
  Lisboa ↔ Castelo Branco, Lisboa ↔ Covilhã, Lisboa ↔ Portalegre, Lisboa ↔ Elvas,
  Lisboa ↔ Caldas da Rainha, Porto ↔ Guimarães e Porto ↔ Aveiro
  (Porto ↔ Portimão e Porto ↔ Lagos só com o serviço directo RENEX, 1 viagem diária por
  sentido; Lisboa ↔ Chaves e Coimbra ↔ Faro só com os horários directos, cerca de 2 por dia
  por sentido; as ligações com transbordo são excluídas);
- agências separadas: Rede Expressos, RENEX e Mundial Turismo (uma viagem pode mudar de
  agência entre dias, ex. RENEX → Rede Expressos; o serviço é dividido por transportadora);
- paragens intermédias e horários por troço (`rede_itineraries.json`): **1181 padrões directos
  com `stopsCount>0` têm todos itinerário** (1184/1811 viagens com paragens intermédias; as
  restantes 627 viagens são directas, `stopsCount=0`). Inclui, por exemplo, Lisboa–Porto (Lisboa
  Oriente, Lisboa Aeroporto, Fátima, Santa Maria da Feira), Lisboa–Albufeira/Portimão/Lagos via
  Almada/Algarve, Lisboa–Leiria–Aveiro–Fátima, Lisboa–Viana do Castelo via Porto, Porto–Chaves
  via Guimarães/Vila Pouca de Aguiar, Porto–Bragança via Vila Real/Mirandela, Lisboa–Coimbra,
  Porto–Coimbra, Lisboa–Faro/Braga/Évora/Viseu, Porto–Braga/Faro, Lisboa–Chaves via
  Coimbra/Viseu, Coimbra–Faro via Lisboa/Algarve, Porto–Viseu via Aveiro/Albergaria-a-Velha,
  Lisboa–Guarda via Castelo Branco/Covilhã, Lisboa–Beja via Évora, Lisboa–Covilhã via
  Castelo Branco/Fundão, Lisboa–Castelo Branco via Torres Novas/Abrantes ou Fratel,
  Lisboa–Portalegre via Estremoz/Montemor-o-Novo ou Mora/Avis, Lisboa–Elvas via
  Évora/Borba/Terrugem, Porto–Guimarães via Porto (Aeroporto)/Polo Universitário e
  Porto–Aveiro via Santa Maria da Feira; os itinerários são pedidos
  por `scheduleId` numa data em que o horário ainda está à venda (a API responde 500 a datas
  passadas ou horários esgotados) e reaproveitados para o mesmo padrão noutros dias;
- `shapes.txt` via OSRM para os 74 sentidos;
- `calendar.txt` regular + `calendar_dates.txt` com as excepções dos dias em que o serviço não existe.

Validação MobilityData 9.0.1: **0 erros**; avisos esperados:
`route_short_name_too_long` (54) e `stop_too_far_from_shape` (615, shape OSRM directo não
passa nas paragens/terminais/intermédias).

## Limitações

- Recolha pessoal e não oficial; horários, serviços e operadores podem mudar sem aviso.
- Só são incluídos serviços directos (`transfersCount==0`); as ligações com transbordo
  ficam de fora.
- `shapes.txt` são geometrias OSRM directas entre terminais, aproximadas, e não seguem
  as paragens intermédias (daí `stop_too_far_from_shape`); paragens rurais novas usam
  coordenadas Nominatim aproximadas.
- Os itinerários são reaproveitados por `scheduleId` noutros dias do mesmo padrão; a API
  pode responder 500 a datas passadas ou horários esgotados (ex.: um horário de
  Castelo Branco→Lisboa usa o itinerário de outro dia do mesmo padrão).
- O site não devolve viagens a 31 mar 2027; alguns pares só têm serviço a partir de 30 dez
  e vários horários não existem em certos dias (ver `calendar_dates.txt`).

## Ficheiros

- `routes.json` — a fonte das rotas: par de paragens, IDs do site (`Rel3`…), nomes, raw e shape;
- `raw_<direção>.json` — respostas da pesquisa por dia (93 dias: 29 dez 2026 a 31 mar 2027;
  92 dias em 10 pares de lotes anteriores, que só têm serviço desde 30 dez; nos 7 pares novos
  o 29 dez está registado sem viagens);
- `rede_itineraries.json` — `one-way-itinerary` (paragens/horas por troço; só a janela actual
  29 dez 2026–31 mar 2027);
- `osrm_<direção>.json` — geometria OSRM para `shapes.txt`;
- `stop_coords.json` — cache Nominatim das paragens;
- `build_gtfs.py` — gera `rede-expressos.zip` a partir de `routes.json`;
- `scrape.py` — Chrome com sessão (perfil persistente em `~/.cache/rede-expressos-chrome` ou
  `REDE_PROFILE`) para passar o Cloudflare; completa datas em falta, recolhe `one-way-itinerary`
  só para padrões directos (`transfersCount==0`) com `stopsCount>0` e no fim corre
  `build_gtfs.py`. Exemplos:
  - `python3 scrape.py` — todas as rotas, janela 29 dez 2026..31 mar 2027;
  - `python3 scrape.py --from 2027-01-23 --to 2027-03-31` — alargar a janela;
  - `python3 scrape.py --only lis_far,far_lis --no-itineraries --no-build` — só um par;
- `query_test.py DATA ORIGEM DESTINO` — lista as viagens do zip para essa data.

## Actualizar

```bash
cd dist/rede-expressos
python3 scrape.py
```

A API limita a ~20 pedidos/minuto; o script espera 3,6 s entre pedidos e respeita `429`.
A janela útil do site chega a 31 mar 2027 (em 29 dez 2026). Para acrescentar outra cidade,
basta uma entrada em `routes.json` (e `osrm_<direção>.json`); as paragens terminais estão
em `ENDPOINTS` no `build_gtfs.py`.
