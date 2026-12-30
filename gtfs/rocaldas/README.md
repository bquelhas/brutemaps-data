# Rocaldas — já coberta por `rdo-oeste` + `oeste-urbanas` (sem feed próprio)

A **Rede Rocaldas** é a rede da **Rodoviária do Oeste (RDO)** no concelho das
Caldas da Rainha: segundo a própria RDO, “a Rede Rocaldas inclui as carreiras
interurbanas do Concelho das Caldas da Rainha e a rede urbana TOMA”
(`https://rodoviariadooeste.pt/rede-de-transportes/`, mapa
`MAPA-DA-REDE-ROCALDAS-RDO_OK.pdf`).

Não é criado um feed `rocaldas` para **não duplicar**:

- **Carreiras interurbanas de Caldas da Rainha:** já estão no feed `../rdo-oeste/`
  (Rodoviária do Oeste + Rápida Verde/Azul/Rosa; 111 rotas, 996 viagens, 584
  paragens, 8 538 `stop_times`, 0 erros), que inclui as linhas 5101–5203, 5431,
  557, 563, 648, 716, 968, 989, 1122, 1124/1125, 1251, 3010, etc. devolvidas pelo
  motor Bitcliq do site RDO em 30/12/2026.
- **Rede urbana TOMA (Caldas da Rainha):** já está no feed `../oeste-urbanas/`
  (5 rotas, 67 paragens, 70 viagens, 1 776 `stop_times`; PDFs oficiais do
  município em `mcr.pt/viver/toma`).

## Contexto de licença e pedido

O antigo GTFS público da RDO/Transitland (`f-e-rdoeste`, 129 rotas, 2 763
paragens, CC0-1.0) expirou a 31/12/2025; o `rdo-oeste` atual é uma recolha pessoal
não oficial do motor Bitcliq, sem licença aberta declarada. Como a RDO/TRENMO já
publicou um GTFS com licença CC0-1.0, vale a pena pedir a **atualização oficial**
desse feed (cobrindo RDO + Rocaldas + TOMA) em vez de multiplicar feeds pessoais.

> **Assunto: atualização do GTFS oficial da Rodoviária do Oeste / Rocaldas**
>
> Bom dia,
>
> A Rodoviária do Oeste disponibilizou anteriormente um GTFS público (Transitland
> `f-e-rdoeste`, CC0-1.0, 129 rotas, válido até 31/12/2025). Esse feed expirou e
> os horários atuais só estão disponíveis no motor Bitcliq e em PDFs. Venho pedir
> a publicação de uma **versão atualizada do GTFS oficial** (RDO + Rocaldas +
> TOMA, ou separada por operador/rede), com a mesma licença aberta (CC0 ou
> CC BY 4.0) e indicação da validade/periodicidade de atualização.
>
> Com os melhores cumprimentos,
> [nome / contacto]

Ver também: `../rdo-oeste/README.md`, `../oeste-urbanas/README.md`,
`../boa-viagem/README.md`, `../barraqueiro-oeste/README.md`.
