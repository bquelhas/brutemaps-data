# CIM Beira Baixa — Transporte Flexível «MOBBI» (documentação; **sem feed**)

Ver também a camada informativa central de transporte flexível em
`gtfs/transporte-flexivel/README.md` (contactos e condições de todos os TPF verificados).

Este documento registra o estado da rede de **transporte público flexível (a pedido)** da
CIM Beira Baixa, verificada a **30/12/2026**. **Não há feed GTFS publicado** para este
serviço, porque o modelo é a pedido (não tem horários/percursos fixos publicados) e não
se inventaram horários nem paragens.

## Serviço

- **Designação:** Serviço Público de Transporte de Passageiros Flexível / **MOBBI —
  Transporte Flexível Beira Baixa**.
- **Autoridade de transportes:** Comunidade Intermunicipal da Beira Baixa (CIMBB):
  Castelo Branco, Idanha-a-Nova, Oleiros, Penamacor, Proença-a-Nova, Sertã, Vila de Rei
  e Vila Velha de Ródão.
- **Como funciona:** reserva através de <https://flexivel.cimbeirabaixa.pt/> ou da linha
  telefónica gratuita **800 502 502** (dias úteis 09:00–12:30 e 14:00–15:00, até ao dia
  útil anterior à viagem). O Centro de Operações e Reservas organiza o itinerário e
  comunica a hora até às 17:30 do dia útil anterior; o veículo é partilhado quando há
  pedidos compatíveis. Passageiros sem reserva só podem embarcar se houver lotação.
- **Eixos:**
  - Idanha-a-Nova – Castelo Branco
  - Proença-a-Nova – Vila Velha de Ródão
  - Penamacor
- **Operação:** táxis / veículos com o dístico «MOBBI Transporte Flexível Beira Baixa».
- **Tarifa:** igual ao tarifário do transporte público rodoviário regular (bilhete simples
  e meio bilhete 5–12 anos; até 4 anos grátis), cobrado a bordo pelo motorista.
- **Plataforma:** aplicação React «Mobbi · Transporte Flexível Beira Baixa»
  (`flexivel.cimbeirabaixa.pt`, backend `prod.nemi.mobi/api`, app Android
  `mobi.nemi.beirabaixa`); as reservas/rotas podem eventualmente estar expostas na API
  AppSync/Cognito da plataforma, mas não há exportação GTFS nem paragens/horários
  estáticos públicos.
- **Fontes oficiais:**
  - <https://cimbeirabaixa.pt/cim-beira-baixa/mobilidade-e-transportes/servico-publico-de-transporte-de-passageiros-flexivel/>
  - <https://flexivel.cimbeirabaixa.pt/>
  - Contacto geral CIMBB: +351 272 342 540; contacto do serviço flexível via formulário
    no site da CIMBB.

## Porque não há feed GTFS

- O serviço é **a pedido / porta-a-porta flexível**, sem horários fixos publicados por
  paragem nem calendário estático; modelá-lo exigiria GTFS-Flex (padrão ainda em
  adopção) e dados de zonas/paragens que a CIMBB não publica em formato aberto.
- As paragens flexíveis coincidem com paragens de transporte público assinaladas com
  sinal específico, mas a lista completa não está publicada num ficheiro de dados.
- **Pedido a fazer à CIM Beira Baixa:** disponibilizar um GTFS-Flex (ou GTFS estático
  para os serviços regulares da CIMBB e lista de paragens/eixos do MOBBI), com licença
  aberta compatível (CC BY / ODbL), e confirmar a licença dos horários regulares da
  Transdev Interior e da Mobicab.

## Relacionado

- Rede regular Transdev Interior (19 linhas CIMBB): `gtfs/transdev-beira-baixa/`
- Mobicab Castelo Branco (21 linhas urbanas/interurbanas): `gtfs/mobicab/`
