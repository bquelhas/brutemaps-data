# Rede Expressos — GTFS pessoal (20 ligações entre 18 cidades)

Recolha pessoal do site `rede-expressos.pt` (API interna `one-way-for-selected-date` e
`one-way-itinerary`). Não é oficial e não deve ser publicado como se fosse.

## Conteúdo do zip

`rede-expressos.zip` — 1300 viagens, 70 rotas, 71 paragens, 3671 stop_times, 40 shapes, 29 dez 2026 – 31 mar 2027 (o site não dá viagens a 31 mar; algumas direções também não têm a 30 mar):

- **20 pares de cidades, nos dois sentidos:** Lisboa (Sete Rios) ↔ Porto (Campanhã),
  Lisboa ↔ Coimbra, Porto ↔ Coimbra, Lisboa ↔ Faro, Porto ↔ Faro, Lisboa ↔ Braga,
  Porto ↔ Braga, Lisboa ↔ Évora, Lisboa ↔ Viseu, Porto ↔ Vila Real, Lisboa ↔ Albufeira,
  Lisboa ↔ Portimão, Lisboa ↔ Lagos, Lisboa ↔ Setúbal, Lisboa ↔ Leiria, Lisboa ↔ Aveiro,
  Lisboa ↔ Fátima, Lisboa ↔ Viana do Castelo, Porto ↔ Chaves, Porto ↔ Bragança;
- agências separadas: Rede Expressos, RENEX e Mundial Turismo (uma viagem pode mudar de
  agência entre dias, ex. RENEX → Rede Expressos; o serviço é dividido por transportadora);
- paragens intermédias e horários por troço onde o site os dá (`rede_itineraries.json`):
  Lisboa–Porto (Lisboa Oriente, Lisboa Aeroporto, Fátima, Santa Maria da Feira), e as novas
  ligações (ex. Lisboa–Albufeira com Lisboa Aeroporto/Oriente, Lisboa–Portimão e
  Lagos via Almada/Albufeira/Algarve, Lisboa–Leiria–Aveiro–Fátima, Lisboa–Viana do Castelo via
  Porto, Porto–Chaves via Guimarães/Vila Pouca de Aguiar, Porto–Bragança via Vila Real/Mirandela,
  etc.); Lisboa–Coimbra, Porto–Coimbra, Lisboa–Faro/Braga/Évora/Viseu e Porto–Braga/Faro têm
  por agora só as pontas; nos horários novos de 23 jan–31 mar 2027 não foi recolhido
  `one-way-itinerary`, pelo que essas viagens ficam com as pontas quando o padrão não estava
  já em cache;
- `shapes.txt` via OSRM para os 40 sentidos;
- `calendar.txt` regular + `calendar_dates.txt` com as excepções dos dias em que o serviço não existe.

Validação MobilityData 9.0.1: **0 erros**; avisos esperados:
`trip_coverage_not_active_for_next7_days`, `route_short_name_too_long` (32) e
`stop_too_far_from_shape` (175, shape OSRM directo não passa nas paragens/terminais).

## Ficheiros

- `routes.json` — a fonte das rotas: par de paragens, IDs do site (`Rel3`…), nomes, raw e shape;
- `raw_<direção>.json` — respostas da pesquisa por dia (93 dias: 29 dez 2026 a 31 mar 2027);
- `rede_itineraries.json` — `one-way-itinerary` (paragens/horas por troço, quando existem);
- `osrm_<direção>.json` — geometria OSRM para `shapes.txt`;
- `stop_coords.json` — cache Nominatim das paragens;
- `build_gtfs.py` — gera `rede-expressos.zip` a partir de `routes.json`;
- `scrape.py` — Chrome com sessão (perfil persistente em `~/.cache/rede-expressos-chrome` ou
  `REDE_PROFILE`) para passar o Cloudflare; completa datas em falta e no fim corre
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
