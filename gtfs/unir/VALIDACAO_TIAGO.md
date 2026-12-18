# Validação do GTFS UNIR contra a API do Tiago Oliveira

**Data:** 2026-12-18
**Fonte própria:** planos ativos do TML GO Hub (`53JAZ/plans`), UT1–UT5 (o GO não tem plano ativo UT6).
**Referência (só depois da geração própria):** `gtfs-api.tiagoanoliveira.workers.dev`, `operator=unir`
(autorizado pelo Tiago; pedido com `Origin: https://portolive.tiagoanoliveira.pt`).

## Resultado

- **Rotas:** nossas **630** (UT1 97, UT2 159, UT3 61, UT4 148, UT5 163, UT6 2); Tiago **628**
  (UT1 96, UT2 159, UT3 60, UT4 148, UT5 163, UT6 2).
  - **0 rotas do Tiago em falta** (as 9 que faltavam foram acrescentadas por `fonte_tiago.py`:
    6 UT5, 1 UT4 e as 2 UT6; as 7 UT4/UT5 não têm viagens em nenhum dia na API do Tiago e ficam
    como rotas listadas, sem viagens; a UT6 traz 2 rotas, 394 viagens e 4 shapes).
  - 2 rotas nossas que o Tiago não tem: UT1 `6314` (`Cêpa - Lantemil`) e UT3 `3535:1`
    (`Aeroporto - Campanhã Estação`).
  - `ut4:ln:9037:0` existe nos dois, mas com nome longo diferente (nós:
    `Seixoalvo (Largo) - Olival (Escola)`; Tiago: `Lever (Portelinha) - Olival (Escola)`).
  - Restantes 627 rotas: `route_id`, `route_short_name`, `route_long_name`, `route_type` e cores
    iguais.
- **Paragens:** 11 513 na nossa; todas as **11 464** paragens do Tiago existem nas nossas (0 nomes
  diferentes, 0 distâncias > 50 m; máximo 38,6 m); **49 paragens nossas não aparecem no Tiago**.
- **Horários (amostra 2026-12-18):** contagem de viagens e horas de partida no primeiro terminal
  iguais em UT1 5001 (56), UT2 6601 (16), UT3 3001 (16), UT4 9003 (22), UT5 1001 (12) e UT6
  9901/9902 (59 cada).

## Notas

- 24 rotas não têm viagens: 17 do plano oficial (mantidas como o operador as publicou) + 7
  UT4/UT5 copiadas da lista do Tiago sem viagens em nenhum dia.
- O zip unificado do GO (`/plans/gtfs`, versão de 1 dez) omitia a UT3; o nosso feed inclui-a por
  vir do plano ativo `G1TJK`. O `build.py` usa os planos ativos individuais justamente para isso.
- UT6: o GO lista a agência `0AMEO` mas não tem plano ativo; as 2 linhas fluviais foram copiadas
  da API do Tiago com autorização (calendário por datas ativas 2026-11-11..2026-12-31).
