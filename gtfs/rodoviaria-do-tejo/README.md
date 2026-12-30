# Rodoviária do Tejo — sem feed (0 viagens `RT` no motor em 30/12/2026)

A recolha pessoal não oficial do motor Bitcliq em 30/12/2026 **não devolve nenhuma
viagem com `OperatorCode` `RT`**. As 46 linhas `RT` da referência STePP 2024 surgem
atualmente noutros operadores do mesmo motor: 16 em `RDL` (Rodoviária do Lis — coberta
pelo feed oficial `cimrl`), 5 em `M2` (Meio/RMTejo — feed oficial `rmtejo-ii`), 1 em
`RZ` e 2 em `RDO` (incluídas nos feeds `rodoleziria` e `rdo-oeste`); 25 não são
devolvidas.

Por isso não foi criado um zip vazio. Usa:
- `../rdo-oeste/rdo-oeste.zip` — Rodoviária do Oeste (RDO + Rápida Verde/Azul/Rosa)
- `../rodoleziria/rodoleziria.zip` — RodoLezíria (Lezíria do Tejo)
- `../oeste-tejo/oeste-tejo.zip` — combinado dos dois
- `../cimrl/cimrl.zip` e `../rmtejo-ii/rmtejo-ii.zip` — feeds oficiais (CC-BY-4.0)
  que já cobrem RDL e M2.

Ver `../rdo-oeste/README.md` para fontes, método, validação e limitações.
