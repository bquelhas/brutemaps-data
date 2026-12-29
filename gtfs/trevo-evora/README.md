# Trevo — Évora (GTFS pessoal, não oficial)

Recolha pessoal e **não oficial** dos horários públicos do site `https://trevo.com.pt/` (API JSON do próprio site, Ubirider: `https://external-website-bff.api.ubirider.com/network/getInfo`, `operatorID=EBUS`, `agencyID=133`), feita a 29 dez 2026. Não há relação com a Trevo/Ubirider e não foi encontrada licença aberta explícita; confirmar autorização antes de redistribuir oficialmente.

## Conteúdo

`trevo-evora.zip` — 13 rotas, 358 viagens, 300 paragens, 96 shapes, 12 719 stop_times:
- circuitos urbanos de Évora, com paragens e shapes oficiais da API;
- serviços `A-U` (dias úteis), `A-S` (sábados) e `A-DF` (domingos/feriados), com 22 `calendar_dates` de feriados;
- validade dos calendários: 2025-12-15 a 2027-12-31.

Validado com MobilityData 9.0.1 (`-c PT`): **0 erros**; 2 avisos (contacto em falta no `feed_info` e nomes de rota em maiúsculas).

## Ficheiros

- `gerar_trevo.py` — gera o GTFS a partir dos JSONs em cache/`raw/`;
- `raw/` — respostas da API usadas (network, rotas, horários).

Actualizar: correr novamente `gerar_trevo.py` com a API actual; não publicar como feed oficial.
