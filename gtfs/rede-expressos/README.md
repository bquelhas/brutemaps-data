# Rede Expressos — GTFS pessoal (Lisboa/Porto/Coimbra)

Recolha pessoal do site `rede-expressos.pt` (API interna `one-way-for-selected-date` e
`one-way-itinerary`). Não é oficial e não deve ser publicado como se fosse.

## Conteúdo do zip

`rede-expressos.zip` — 231 viagens, 8 rotas, 9 paragens, 4 shapes:
- Lisboa (Sete Rios) ↔ Porto (Campanhã), 2026-12-22..2027-01-22, com paragens intermédias reais
  quando existem na pesquisa (Lisboa Oriente, Lisboa Aeroporto, Fátima, Leiria, Coimbra, Aveiro,
  Santa Maria da Feira);
- Lisboa (Sete Rios) ↔ Coimbra, 2026-12-22..2026-12-28, só com as pontas (sem paragens intermédias);
- agências separadas: Rede Expressos, RENEX, Mundial Turismo;
- `shapes.txt` via OSRM (Lisboa↔Porto e Lisboa↔Coimbra);
- `calendar.txt` regular + `calendar_dates.txt` com as excepções dos dias em que o serviço não existe.

Validação MobilityData 9.0.1: 0 erros; 2 avisos (`stop_too_far_from_shape` em 14 paragens porque o
shape OSRM não passa pelo terminal; `trip_coverage_not_active_for_next7_days`).

## Ficheiros

- `raw_lis_por_...json`, `raw_por_lis_...json`, `raw_lis_coi_...json`, `raw_coi_lis_...json` — pesquisa;
- `rede_itineraries.json` — `one-way-itinerary` (paragens/horas por troço);
- `osrm_*.json` — geometria OSRM para `shapes.txt`;
- `stop_coords.json` — cache Nominatim das paragens;
- `build_gtfs.py` — gera o zip;
- `scrape.py` — volta a correr a pesquisa Lisboa↔Porto com Chrome (perfil persistente em
  `~/.cache/rede-expressos-chrome`) e no fim corre `build_gtfs.py`. O troço Lisboa↔Coimbra está nos
  raw próprios (`Rel3`↔`Rel15`); para o actualizar repetir os mesmos pedidos ou acrescentar a `CX`;
- `query_test.py DATA ORIGEM DESTINO` — lista as viagens do zip para essa data.

## Actualizar

```bash
cd dist/rede-expressos
python3 scrape.py
```

A API limita a ~20 pedidos/minuto; o script espera 3,6 s entre pedidos e respeita `429`.
