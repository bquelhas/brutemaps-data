# Rede Expressos — GTFS pessoal (25 ligações entre 19 cidades)

Recolha pessoal do site `rede-expressos.pt` (API interna `one-way-for-selected-date` e
`one-way-itinerary`). Não é oficial e não deve ser publicado como se fosse.

## Conteúdo do zip

`rede-expressos.zip` — 1381 viagens, 80 rotas, 100 paragens, 4959 stop_times, 50 shapes, 29 dez 2026 – 31 mar 2027 (o site não dá viagens a 31 mar; algumas direções também não têm a 30 mar; as 5 ligações novas começam a 30 dez):

- **25 pares de cidades, nos dois sentidos:** Lisboa (Sete Rios) ↔ Porto (Campanhã),
  Lisboa ↔ Coimbra, Porto ↔ Coimbra, Lisboa ↔ Faro, Porto ↔ Faro, Lisboa ↔ Braga,
  Porto ↔ Braga, Lisboa ↔ Évora, Lisboa ↔ Viseu, Porto ↔ Vila Real, Lisboa ↔ Albufeira,
  Lisboa ↔ Portimão, Lisboa ↔ Lagos, Lisboa ↔ Setúbal, Lisboa ↔ Leiria, Lisboa ↔ Aveiro,
  Lisboa ↔ Fátima, Lisboa ↔ Viana do Castelo, Porto ↔ Chaves, Porto ↔ Bragança,
  Lisboa ↔ Guimarães, Porto ↔ Portimão, Porto ↔ Lagos, Lisboa ↔ Bragança e Lisboa ↔ Vila Real
  (Porto ↔ Portimão e Porto ↔ Lagos só com o serviço directo RENEX, 1 viagem diária por
  sentido; as ligações com transbordo são excluídas);
- agências separadas: Rede Expressos, RENEX e Mundial Turismo (uma viagem pode mudar de
  agência entre dias, ex. RENEX → Rede Expressos; o serviço é dividido por transportadora);
- paragens intermédias e horários por troço (`rede_itineraries.json`): **922 padrões directos
  com `stopsCount>0` têm todos itinerário** (925/1381 viagens com paragens intermédias; as
  restantes 456 viagens são directas, `stopsCount=0`). Inclui, por exemplo, Lisboa–Porto (Lisboa
  Oriente, Lisboa Aeroporto, Fátima, Santa Maria da Feira), Lisboa–Albufeira/Portimão/Lagos via
  Almada/Algarve, Lisboa–Leiria–Aveiro–Fátima, Lisboa–Viana do Castelo via Porto, Porto–Chaves
  via Guimarães/Vila Pouca de Aguiar, Porto–Bragança via Vila Real/Mirandela, Lisboa–Coimbra,
  Porto–Coimbra, Lisboa–Faro/Braga/Évora/Viseu e Porto–Braga/Faro; os itinerários são pedidos
  por `scheduleId` numa data em que o horário ainda está à venda (a API responde 500 a datas
  passadas ou horários esgotados) e reaproveitados para o mesmo padrão noutros dias;
- `shapes.txt` via OSRM para os 50 sentidos;
- `calendar.txt` regular + `calendar_dates.txt` com as excepções dos dias em que o serviço não existe.

Validação MobilityData 9.0.1: **0 erros**; avisos esperados:
`route_short_name_too_long` (40) e `stop_too_far_from_shape` (443, shape OSRM directo não
passa nas paragens/terminais/intermédias).

## Ficheiros

- `routes.json` — a fonte das rotas: par de paragens, IDs do site (`Rel3`…), nomes, raw e shape;
- `raw_<direção>.json` — respostas da pesquisa por dia (93 dias: 29 dez 2026 a 31 mar 2027);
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
