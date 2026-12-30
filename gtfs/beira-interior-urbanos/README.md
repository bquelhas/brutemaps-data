# Urbanos da Beira Interior / Serra da Estrela e Douro — o que existe e o que falta (documentação, sem feed GTFS)

Ver também a camada informativa central de transporte flexível em
`gtfs/transporte-flexivel/README.md`.

Estado verificado a **30/12/2026**. Esta pasta **não tem zip nem feed**: documenta as
redes urbanas/flexíveis da região que **não** têm horários regulares públicos
suficientes para um GTFS estático, e prepara os pedidos a fazer. (O Pinhel
«Siga o Falcão» — 5 circuitos regulares — e os 7 circuitos regulares do
Trancoso-SIM 2026 foram publicados em separado em `gtfs/pinhel-siga-o-falcao/`
e `gtfs/trancoso-sim/`; as paragens/circuitos a pedido continuam aqui
documentados.)

## Redes urbanas publicadas (pastas próprias)

| Rede | Feed | Estado |
|---|---|---|
| Guarda (STUG/ETUG, U01–U06) | `gtfs/guarda-stug/` | publicado (pessoal, não oficial, 0 erros) |
| Seia (VAIeVEM, 2 circuitos) | `gtfs/seia-vaievem/` | publicado (pessoal, não oficial, 0 erros) |
| Gouveia (Estrelinha, 1 circuito) | `gtfs/gouveia-estrelinha/` | publicado (pessoal, não oficial, 0 erros) |
| Peso da Régua (TUPR, Linha Verde/Vermelha) | `gtfs/regua-tupr/` | publicado (pessoal, não oficial, 0 erros) |
| Covilhã (Covilhã Mobilidade) | `gtfs/covilha-mobilidade/` | já publicado anteriormente |
| Pinhel (Siga o Falcão — 5 circuitos regulares de 2.ª a 6.ª) | `gtfs/pinhel-siga-o-falcao/` | publicado (pessoal, não oficial, 0 erros; paragens a pedido e comboio fora) |
| Trancoso (Trancoso-SIM — 7 circuitos regulares de 2.ª a 6.ª) | `gtfs/trancoso-sim/` | publicado (pessoal, não oficial, 0 erros; paragens a pedido e circuito Vila Franca das Naves fora) |

Cobertura regional associada já existente: `transdev-bse` (50 carreiras regionais
das Beiras e Serra da Estrela), `transdev-beira-baixa` (19 linhas CIM Beira Baixa),
`transdev-douro` (44 carreiras), `mobicab` (Castelo Branco), `mobi-viseu-dl` (VDL),
`lamego` e `muv-viseu`. O transporte flexível da CIM Beira Baixa (MOBBI) está em
`gtfs/beira-baixa-flexivel/`.

## Sem feed: serviços a pedido / flexíveis / horários só impressos

### Fundão — sem rede urbana regular; só transporte a pedido (Mobiflex.BSE)

- **Fontes:** <https://www.cm-fundao.pt/index.php/81-viver-fnd/571-transporte-a-pedido>
  (página «Transporte a pedido» do Município do Fundão); parecer AMT n.º 16/2026
  (contratualização do transporte flexível no Fundão pela CIM Beiras e Serra da
  Estrela, 13/03/2026: <https://www.amt-autoridade.pt/>).
- **O que existe:** serviço de **transporte a pedido Mobiflex.BSE**, em dois
  circuitos piloto, com marcação prévia (linha gratuita **800 222 800**, até às
  15:00 do dia útil anterior):
  - **Vale d'Urso** (segundas e quartas): Vale d'Urso, Casal Álvaro Pires, Vale
    Mendinho, Courela, Vale Palaio, Freixial, Telhado, Sítio da Borralheira,
    Aldeia de Joanes e Fundão (Nossa Senhora da Conceição);
  - **Quintas da Torre** (terças e quintas): Quintas da Torre, Póvoa Palhaça,
    Enxames, Fatela, Valverde, Catrão, Monte Leal, Cortiçada, Vale de Prazeres e
    Fundão (Nossa Senhora da Conceição).
- **Não convertido:** não há horários fixos por paragem (é a pedido) nem rede
  urbana regular própria publicada; a ligação regional é feita pela Transdev
  Interior (já em `transdev-bse` / `transdev-beira-baixa`) e pela ATF — Auto
  Transportes do Fundão (<https://atf.pt/Horarios.html>: linhas Fundão–S. Jorge da
  Beira e Fundão–Telhado, não urbanas). A Auto Gare/Terminal de Fundão é a central
  de camionagem desde 2025.
- **Contactos:** Município do Fundão — `geral@cm-fundao.pt`, tel. 275 779 060
  (geral) / 275 779 079; página de contacto em <https://www.cm-fundao.pt/>.

### Trancoso — «Trancoso-SIM» (7 circuitos regulares + paragens/circuito a pedido)

- **Fontes (reverificado 30/12/2026):** <https://www.cm-trancoso.pt/municipio/transportes-trancoso-sim>;
  **PDF «Horários Trancoso-SIM 2026»**
  <https://www.cm-trancoso.pt/wp-content/uploads/2026/06/horarios-transp-Trancoso-Sim-2026.pdf>
  (15 páginas em imagem; SHA-256 `9b61c4455a62f5ca41c37ef38b8369c93b6569dd7aa11ea03cb5bd49b337a973`;
  substitui o PDF 2023-2024); Diagnóstico Social de Trancoso 2024.
- **Feed pessoal publicado:** **`gtfs/trancoso-sim/`** (recolha pessoal não
  oficial, 0 erros MobilityData 9.0.1): **7 circuitos regulares** (Sebadelhe 2.ª;
  Guilheiro e Aldeia Nova 3.ª; Póvoa do Concelho / Vila Franca das Naves 4.ª;
  Ribeira do Freixo 5.ª; Vilares 6.ª; A do Cavalo «Mercado em Trancoso» 6.ª),
  14 viagens, 80 paragens, 295 `stop_times` e 14 shapes OSRM aproximados.
  As paragens assinaladas **«(a pedido)»** (Montes, Benvende na volta, Barrocal,
  Dominga Chã, Vale Mouro, Falachos, São Martinho, Avelal, Freixial) e o circuito
  inteiramente a pedido **Vila Franca das Naves ↔ Trancoso** ficaram fora do feed
  e estão documentados no README de `gtfs/trancoso-sim/`.
- **Tarifas/agendamento:** tarifa 0,50 € (centro urbano) / 1 € (restantes
  percursos); o agendamento só se aplica aos percursos a pedido, através dos
  telefones **271 829 120** (Câmara Municipal) e **271 813 259** (Central de
  Camionagem). As carreiras regionais de Trancoso (4008, 4015–4019, 4021, 4032,
  4051, 4055, 4103; várias Trancoso-SIM) estão na Transdev / `transdev-bse`.
- **Em falta:** representação GTFS-Flex/booking rules das paragens e circuito a
  pedido; confirmação oficial/licença aberta do município para o feed regular.
- **Contactos:** `geral@cm-trancoso.pt`, tel. 271 829 120; Trancoso, Praça do
  Município, 6420-107 Trancoso; Transdev Interior 232 319 100 (271 812 189 é
  fax).

### Pinhel — «Siga o Falcão» (circuitos semanais + transporte a pedido)

- **Fontes:** <https://www.cm-pinhel.pt/viver-pinhel/siga-falcao>;
  PDF dos circuitos regulares <https://www.cm-pinhel.pt/wp-content/uploads/2019/09/Circuitos-Semanais.pdf>
  (SHA-256 `2e9787ae86e8afc0b89fa8f6e42c5be6298965af6623f61cf79c1669aba054e1`)
  e PDF da ligação a Vila Franca das Naves/Comboio
  <https://www.cm-pinhel.pt/wp-content/uploads/2026/10/Pinhel-Vila-Franca-Comboio.pdf>
  (out/2026; SHA-256 `051cb409b3aad40508446f714bf4a85b3a787cd8696320dd1e090cc25a359bbb`).
- **O que existe:** cinco circuitos regulares (um por dia útil) que ligam as
  localidades à sede do concelho, a 0,50 € por viagem; algumas localidades
  marcadas no PDF com «olho» são **a pedido** (Cidadelhe, Quinta Nova, João
  Durão, Espedrada, Argomil, Carvalhal de Gouveias, Arco, Roque, Vendada,
  Freixinho, Granja e Salgueiral), assim como o circuito do comboio (sexta e
  domingo; reserva até às 12:00 de sexta-feira para Vila Franca das Naves→Pinhel
  e até às 12:00 de domingo para Pinhel→Vila Franca das Naves; sem reservas não
  se realiza).
- **Convertido:** publicado em **`gtfs/pinhel-siga-o-falcao/`** (recolha pessoal
  não oficial, 5 rotas, 10 viagens, 62 paragens regulares, 134 `stop_times`,
  shapes OSRM aproximados, MobilityData 9.0.1 `-c PT` **0 erros**). As paragens
  a pedido e o circuito do comboio ficaram de fora e estão listados no README do
  feed; confirmar a actualidade do PDF de 2019 com o município.
- **Contactos:** `cm-pinhel@cm-pinhel.pt`, tel. 271 410 000 / 271 410 115 /
  **914 844 112** (reservas); Município de Pinhel.

### Outros municípios da CIM Beiras e Serra da Estrela / CIM Douro

Verificação expedita dos sites municipais/pesquisa web a 30/12/2026: **não foi
identificada rede urbana regular própria** publicada em Almeida, Belmonte, Celorico
da Beira, Figueira de Castelo Rodrigo, Fornos de Algodres, Manteigas, Mêda,
Sabugal (CIM BSE), Vila Nova de Foz Côa, Moimenta da Beira, Sernancelhe, Tabuaço,
Armamar e restantes concelhos do Douro sem feed próprio. Estes concelhos são
cobertos pelas carreiras regionais da Transdev (`transdev-bse` / `transdev-douro`)
e pelo transporte flexível Mobiflex.BSE / CIM Douro (a confirmar município a
município); não há horários urbanos regulares para converter. A Guarda tem ainda
**transporte flexível** (circuitos Aldeia do Bispo, Aldeia Viçosa, Amoreiras,
Avelãs da Ribeira, Castanheira, Codeceiro e Vila Fernando, PDFs em
<https://transportes.mun-guarda.pt/Documentos>), não incluído no feed urbano
`guarda-stug` por ser a pedido.

## Pedidos a fazer (rascunho)

Enviar à **CIM Beiras e Serra da Estrela** (<https://www.cimbse.pt/>), **CIM
Douro** (<https://www.cimdouro.pt/>), **Município do Fundão**
(`geral@cm-fundao.pt`), **Município de Trancoso** (`geral@cm-trancoso.pt`),
**Município de Pinhel** (`cm-pinhel@cm-pinhel.pt`), **Transdev**
(<https://www.transdev.pt/>), **ATF** (<https://atf.pt/>) e **Marques**
(<https://marques.pt/>):

> **Assunto:** dados GTFS/GTFS-Flex das redes urbanas e flexíveis da Beira
> Interior / Serra da Estrela e Douro
>
> Bom dia. Estamos a construir um mapa pessoal de transportes públicos em Portugal
> (brute maps, repositório público `github.com/bquelhas/brutemaps-data`) e faltam
> dados em formato aberto para algumas redes urbanas/flexíveis. Pedimos:
>
> 1. **Município do Fundão / CIM BSE:** GTFS ou GTFS-Flex do serviço Mobiflex.BSE
>    (circuitos Vale d'Urso e Quintas da Torre), zonas, paragens e calendário, e
>    confirmação de que não existe rede urbana regular própria; indicação dos
>    operadores/linhas urbanas se existirem.
> 2. **Trancoso-SIM:** confirmação oficial dos 7 circuitos regulares do PDF
>    2026 e licença aberta (ou GTFS oficial); GTFS-Flex/regras de reserva para
>    as paragens «(a pedido)» e para o circuito Vila Franca das Naves ↔ Trancoso.
> 3. **Siga o Falcão (Pinhel):** GTFS-Flex oficial das paragens a pedido e do
>    circuito Vila Franca das Naves/Comboio (os 5 circuitos regulares já estão
>    no feed pessoal `gtfs/pinhel-siga-o-falcao/`); confirmação da actualidade do
>    PDF de 2019 e licença aberta.
> 4. **CIM BSE / CIM Douro / Transdev / Rodonorte:** GTFS oficial (ou indicam URL
>    pública) das redes regionais das Beiras e Serra da Estrela e do Douro, e
>    coeficientes de exploração/paragens; licença aberta (CC BY / ODbL) compatível
>    com redistribuição.
> 5. **Operadores urbanos já convertidos** (ETUG/Guarda, VAIeVEM/Seia,
>    Estrelinha/Gouveia, TUPR/Peso da Régua, Covilhã Mobilidade): publicação de um
>    GTFS oficial atualizado e indicação da licença; os nossos feeds são recolhas
>    pessoais não oficiais e serão substituídos se existir feed oficial.
>
> Obrigado. — brute maps, `https://github.com/bquelhas/brutemaps-data/issues`

Pedidos já preparados noutras pastas: TUMG/Marinha Grande (`gtfs/tumg/README.md`),
CIM Beira Baixa/MOBBI (`gtfs/beira-baixa-flexivel/README.md`).
