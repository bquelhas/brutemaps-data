# Corvo e ferries — estado e fontes (30/12/2026)

Documento informativo (sem feed novo nesta pasta). Verifica o Corvo e os ferries
relevantes em falta no catálogo, com fontes, eventual GTFS e termos.

## Corvo — não tem autocarro regular
- **Não existe transporte público colectivo regular de autocarros no Corvo.** A
  Resolução n.º 34/2025 (DR, 11/02/2025) refere que a RAA pretende contratar o serviço
  regular para **todas as ilhas com exceção do Corvo, «que não dispõe de sistema público
  de transporte coletivo regular de passageiros»**. O Plano de Transportes para os Açores
  2021–2030 também diz que existem autocarros em todas as ilhas **com exceção do Corvo**.
- Na prática, a vila é pequena e o aeródromo fica a ~5 minutos a pé; os deslocamentos
  internos fazem-se a pé, de táxi ou em táxis/viaturas de operadores turísticos (ex.:
  subida ao Caldeirão). Fontes: <https://byacores.com/autocarros/corvo>,
  <https://doazores.com/blog/transport/buses-in-the-azores>.
- Por isso **não há feed de autocarro do Corvo** (nem no catálogo nem nos feeds dos
  Açores). A ligação à ilha é feita por **ferry (Linha Rosa, Atlânticoline)** e por
  avião (SATA).

## Transtejo / Soflusa (TTSL) — corrigido no catálogo
- Entrada `transtejo-soflusa` em `gtfs-pt.json`: o URL antigo do object storage do
  TML GO Hub devolvia **404** (o *token* do caminho expirou; o plano `YYS70` mantém-se).
- URL actual (plano activo `YYS70`, org `Y4FLB`, plano com `feed_info` 11 jul 2026 –
  1 jul 2027 e calendário até 31 dez 2028):
  <https://objectstorage.eu-frankfurt-1.oraclecloud.com/p/0snFdx39VRBSwCJ3LKeAFmbyxIlJL9Z0XVGZAgq39nq-veE0AFZ5OSlL45mmvnTo/n/frdvdrigd38a/b/tmlmobilidade-sae-production/o/plans/YYS70/8N012.zip>
- Licença: **CC BY 4.0** (dados do TML GO Hub); operador TTSL (`apoio.cliente@ttsl.pt`,
  +351 808 203 050; <https://ttsl.pt>). Validado com MobilityData 9.0.1 (`-c PT`):
  **0 erros** (apenas infos de `service_window_outside_feed_period`, colunas/ficheiro desconhecidos
  e serviço para além da janela).
- O ficheiro oficial `https://api.transtejo.pt/files/GTFS.zip` continua por usar: o
  certificado TLS não corresponde ao hostname e não declara licença; o MDB tem o espelho
  `mdb-2921` (última cópia 17 ago 2026, intervalo 6 mai 2020 – 31 dez 2028).

## Atlânticoline (Açores) — horários públicos, sem GTFS e termos restritivos
- **Serviço:** operador marítimo inter-ilhas dos Açores. No inverno de 2026/2027 opera
  sobretudo as linhas do Triângulo (**Horta–Madalena**, **Horta–Pico–Velas**) e a
  **Linha Rosa Santa Cruz das Flores–Vila do Corvo**; no verão (jun–set) há ligações
  sazonais a Graciosa/Terceira e mais Pico–São Jorge (a operação sazonal alargada está
  suspensa desde 2020; ver comunicados/notícias).
- **Horários oficiais:** <https://www.atlanticoline.pt/horarios/> e reservas/consulta
  dinâmica em <https://booking.atlanticoline.pt/pt/horarios> (timestamps de 29/12/2026;
  horários publicados até 31 mai 2027; junho de 2027 por publicar).
- **Flores–Corvo (Linha Rosa):** lancha *Ariel*, 12 passageiros, **sem viaturas**, ~40 min.
  Inverno (dez 2026–abr 2027): terças e sábados; maio 2027: terças, quintas e sábados.
  Santa Cruz das Flores→Corvo 10:00–10:40 e 17:00–17:40; Corvo→Flores 09:00–09:40 e
  16:00–16:40; check-in fecha 20 min antes; tarifa adulto 16,30 € (ida, dez 2026).
  Confirmar sempre no site/comunicados (cancelamentos por meteorologia).
- **GTFS/API:** não foi encontrado GTFS nem GTFS-Flex público da Atlânticoline no NAP
  Portugal, Mobility Database (`feeds_v2.csv` de 30/12/2026) nem Transitland; o site tem
  apenas a ferramenta pública de horários (`atl-horarios`).
- **Termos:** os Termos de Utilização da Atlânticoline
  (<https://www.atlanticoline.pt/termos-e-condicoes/>) dizem que os materiais/informação
  do site estão sujeitos a direitos de autor e que **não é concedida licença para
  reprodução, cópia, distribuição ou modificação sem autorização prévia por escrito**.
  Por isso **não se converte/publica** um feed a partir do site/booking sem autorização.
  Contacto: +351 292 242 000, <https://www.atlanticoline.pt/contactos/> — pedir GTFS
  oficial e/ou autorização escrita.

## Outros ferries relevantes
- **Atlantic Ferries (Setúbal–Tróia):** duas linhas (ferry de viaturas/passageiros e
  catamarã só passageiros), serviço 24 h; horários oficiais sazonais em PDF (época baixa/
  intermédia/alta 2026) em <https://www.atlanticferries.pt/horarios-e-tarifas>; contactos
  geral@atlanticferries.pt / +351 265 235 101. O PAROU diz que usa «dados abertos (GTFS)»
  do operador, mas **não foi encontrada URL pública de GTFS nem licença/termos de
  reutilização** no site da Atlantic Ferries em 30/12/2026; fica documentado, sem feed.
- **Porto Santo Line (Funchal–Porto Santo):** navio *Lobo Marinho*; horários publicados
  mês a mês em <https://reservasc.portosantoline.pt/pt/horarios/> (não é grelha fixa
  semanal; manutenção anual prevista a partir de 4 jan 2027, última viagem 3 jan 2027,
  regresso previsto ~6 semanas depois). **Sem API/GTFS público encontrado**; não incluído.
- **Aveiro / Ria:** a linha fluvial 13 já está nos feeds `aveirobus`/`cira` (não é um
  ferry urbano separado).
- **Transtejo/Soflusa:** ver acima (já no catálogo).
