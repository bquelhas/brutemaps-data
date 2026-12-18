# Validação do GTFS UNIR contra a API do Tiago Oliveira

**Data:** 2026-12-18
**Fonte própria:** planos ativos do TML GO Hub (`53JAZ/plans`), UT1–UT5 (o GO não tem plano ativo UT6).
**Referência (só depois da geração própria):** `gtfs-api.tiagoanoliveira.workers.dev`, `operator=unir`
(autorizado pelo Tiago; pedido com `Origin: https://portolive.tiagoanoliveira.pt`).

## Resultado

- **Rotas:** nossas **621** (UT1 97, UT2 159, UT3 61, UT4 147, UT5 157); Tiago **628**
  (UT1 96, UT2 159, UT3 60, UT4 148, UT5 163, UT6 2).
  - 9 rotas do Tiago que não temos: 6 UT5 (`1219, 1222, 1228, 1241, 1243, 1244`), 1 UT4 (`9067`)
    e as 2 UT6 (`9901, 9902`) — UT6 não tem plano ativo no TML GO Hub.
  - 2 rotas nossas que o Tiago não tem: UT1 `6314` (`Cêpa - Lantemil`) e UT3 `3535:1`
    (`Aeroporto - Campanhã Estação`).
  - `ut4:ln:9037:0` existe nos dois, mas com nome longo diferente (nós:
    `Seixoalvo (Largo) - Olival (Escola)`; Tiago: `Lever (Portelinha) - Olival (Escola)`).
  - Restantes 619 rotas: `route_id`, `route_short_name`, `route_long_name`, `route_type` e cores
    iguais.
- **Paragens:** 11 513 na nossa (11 464 `stop_code` distintos em uso no Tiago; o Tiago tem
  12 389 linhas por repetir por operador). Todas as **11 464** paragens do Tiago existem nas
  nossas; **49 paragens nossas não aparecem no Tiago**; nos pares comuns, **0 nomes diferentes** e
  **0 distâncias > 50 m** (máximo 38,6 m; ids/coordenadas arredondadas a 6 casas).
- **Horários (amostra 2026-12-18):** contagem de viagens e horas de partida no primeiro terminal
  iguais em UT1 5001 (56), UT2 6601 (16), UT3 3001 (16), UT4 9003 (22) e UT5 1001 (12).

## Notas

- 17 rotas do plano oficial não têm viagens no plano ativo (mantidas como o operador as publicou).
- O zip unificado do GO (`/plans/gtfs`, versão de 1 dez) omitia a UT3; o nosso feed inclui-a por
  vir do plano ativo `G1TJK`. O `build.py` usa os planos ativos individuais justamente para isso.
- UT6: o GO lista a agência `0AMEO` mas não tem plano ativo; o Tiago tem 2 linhas fluviais. Fica
  pendente pedir/TMP publicar o plano UT6 (ou decidir se entra por outra fonte).
