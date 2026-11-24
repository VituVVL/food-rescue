===============================================================================
 FOOD RESCUE DESCENTRALIZADO
 Sistema multiagente em SPADE para resgatar excedentes alimentares
 sem despachante central
-------------------------------------------------------------------------------
 Introdução aos Sistemas Inteligentes e Autónomos (FCUP/FEUP, 2026/27)
 Assignment 1, tema K · Grupo: Victor, Joe, Rodrigo, Marvin
 Metodologia: Gaia (Zambonelli, Jennings & Wooldridge, 2003)
===============================================================================

1. O QUE É
----------
À noite, os restaurantes ficam com comida que já não vão vender. O sistema leva
essa comida a ONGs e abrigos antes de estragar, sem ninguém a mandar: cada
agente decide com a informação que tem e coordena-se com os outros só por
mensagens FIPA-ACL (Contract Net), sobre XMPP.

Agentes (4 tipos):
  - Restaurante (doador): oferece os lotes, reparte-os pelas ONGs, manda o
    excedente ao armazém e contrata um resgatador para cada parte.
  - Resgatador (voluntário): carro, bicicleta de carga ou bicicleta; propõe ou
    recusa transportes conforme a capacidade, a caixa térmica e a viabilidade
    da viagem; verifica a temperatura na recolha.
  - ONG / abrigo (receptor): reserva os kg de que precisa, inspeciona à chegada
    e distribui um tanto por hora.
  - Armazém (serviço, não coordenador): guarda o excedente em zonas (seco,
    refrigerado, congelado) com operadores internos e volta a oferecê-lo às
    ONGs, o que vence primeiro primeiro (FEFO).

A noite começa às 18:00 e os restaurantes fecham às 04:00. O que fica no
restaurante sem transporte é descartado; o que está em viagem termina; o que
está no armazém fica para o dia seguinte.


2. INSTALAÇÃO
-------------
Requisitos: Python 3.13 (testado em Windows 11; deve funcionar em Linux/macOS).

  a) Criar e ativar um ambiente virtual, na pasta food_rescue:

       python -m venv .venv
       .venv\Scripts\activate            (Windows)
       source .venv/bin/activate         (Linux/macOS)

  b) Instalar as dependências (versões fixadas):

       pip install -r requirements.txt

     Alternativa com uv:  uv venv --python 3.13  e  uv pip install -r requirements.txt

Não é preciso instalar nenhum servidor XMPP: o SPADE 4 traz um servidor
embutido (pyjabber) que arranca sozinho na porta 5222.


3. COMO CORRER
--------------
Todos os comandos correm a partir da pasta food_rescue (onde está este ficheiro).

  3.1 Interface web (recomendado)

       python -m interface

     Abre http://localhost:8765 no navegador. Nela pode-se:
       - Simular: escolher o cenário, a seed e os parâmetros (probabilidades de
         falha, reputação, fecho, tolerâncias...) e correr; os acontecimentos
         aparecem em direto;
       - Mapa da noite: repetição animada da corrida (quem levou o quê, de onde,
         para onde), com o relógio da noite; escolhe-se entre as 5 corridas
         mais recentes;
       - Resultados: indicadores, para onde foi a comida, desperdício por
         motivo, quanto recebeu cada receptor, resgatadores e sobras;
       - Comparar cenários: médias das baterias de testes (e v1 contra v2);
       - v1 contra v2: cada cenário lado a lado nas duas versões (para onde
         foi a comida, desperdício por motivo) e o que vale cada mecanismo
         da v2;
       - Bateria de testes: correr vários cenários várias vezes;
       - Como funciona: agentes, protocolos e regras;
       - Siglas e medidas: o que mede cada indicador (com as fórmulas, o
         índice de Jain, a reputação) e as siglas P1-P8, OL e OS.
     A interface só lança os mesmos comandos do terminal (abaixo) e lê os
     resultados; não faz parte do sistema multiagente.

  3.2 Terminal: uma corrida

       python -m v2.src.main                    (cenário de demonstração, pequeno)
       python -m v2.src.main S1                 (um cenário do relatório)
       python -m v2.src.main S3 --seed 2
       python -m v2.src.main S1 --param PROB_DESISTE=0.3 --param USAR_REPUTACAO=false

     A v2 é a versão entregue. A v1 (linha de base) corre da mesma forma,
     trocando v2 por v1 (python -m v1.src.main S1).

     Opções:
       --seed N             sorteio dos imprevistos
       --param NOME=VALOR   muda um parâmetro de v2/src/config.py nesta corrida
       --detalhe            mostra todos os eventos (cada mensagem e decisão)
       --silencioso         só mostra o resumo final
       --json FICHEIRO      grava as métricas em JSON
       --eventos FICHEIRO   grava o mapa, todos os eventos e o resumo (para a interface)

     Por omissão, a consola mostra uma linha por acontecimento importante
     (hora simulada, lote oferecido, entregue, perdido, imprevistos) e no fim
     um resumo: para onde foi a comida, indicadores e sobras da noite.

  3.3 Terminal: bateria de testes (várias corridas e média)

       python -m v2.src.experimentos                      (todos os cenários, 5 corridas cada)
       python -m v2.src.experimentos S1 S3 --corridas 10

     Grava um JSON por corrida e o resumo.json com as médias (e mínimo e máximo)
     em v2/resultados/ (v1/resultados/ para a v1), e mostra uma tabela no fim.

  Notas
    - Cada corrida demora 30 a 70 s reais (1 minuto simulado = 0,05 s).
    - Só pode correr uma simulação de cada vez por máquina (o servidor XMPP
      embutido usa sempre a porta 5222). Se aparecer "porta ocupada", esperar
      uns segundos que a corrida anterior feche.
    - A seed fixa os sorteios de cada resgatador, mas não a ordem das
      mensagens (são assíncronas); por isso os resultados comparam-se pela
      média de várias corridas.


4. CENÁRIOS
-----------
Todos partem do mesmo mundo (escala D2: 5 restaurantes, 6 resgatadores,
1 armazém com 4 operadores, 3 ONGs e 2 abrigos, num mapa de 10 x 10 km) e
mudam só o que o cenário testa.

  S1            Dia normal (linha de base)
  S2            Pico com escassez: 6 lotes por restaurante, 2 de 6 resgatadores, 2 operadores
  S3            Falhas simultâneas: 30% de desistências, 80% da zona refrigerada avariada,
                falta 1 operador
  S4            Pouco fiáveis: 2 resgatadores faltam 50% das vezes, 3 lotes mal rotulados
  S4-sem-rep    S4 sem reputação (escolha só pelo tempo)
  S1x2          Escalabilidade: o dobro de agentes (um segundo bairro igual)
  S5            (v2) Avarias a meio do caminho (com transbordo) e acidentes
  Testes de diagnóstico: S1/S3-sem-folga (4 resgatadores); na v1, S4-longo (6 lotes
  por restaurante) e S4-falha-cara (no-show detetado tarde); na v2,
  S4-sem-testemunhos (reputação só local), S4-mais-transporte (o dobro dos
  veículos) e S5-sem-transbordo.


5. RESULTADOS PRINCIPAIS (v2, a versão entregue; médias de 5 a 15 corridas)
---------------------------------------------------------------------------
  Taxa de resgate = kg que chegaram a quem precisa / kg oferecidos.
  Equidade = índice de Jain sobre os kg recebidos por cada receptor:
  J = (x1 + ... + xn)^2 / (n x (x1^2 + ... + xn^2)); 1 = todos recebem o
  mesmo, 1/n = um só recebe tudo (Jain, Chiu e Hawe, 1984).
  O que quer dizer cada indicador (e as siglas P1-P8, OL, OS): docs/01-requisitos.md
  §1.7, docs/02-analise-gaia.md §2.4-2.5 e a aba "Siglas e medidas" da interface.

                 v1 (linha de base)   v2
    S1                 0,91          0,91   (desperdício 27 -> 21 kg)
    S2                 0,27          0,33
    S3                 0,92          0,92   (desperdício 27 -> 16 kg)
    S1-sem-folga       0,69          0,78
    S3-sem-folga       0,68          0,76
    S4                 0,76          0,76
    S1x2               0,89          0,93   (desperdício 61 -> 32 kg)
    S5 (só v2)          -            0,82   (sem transbordo: 0,78)

  - A capacidade de transporte define o teto (S1 0,91; com 4 resgatadores 0,78;
    2 para o dobro dos lotes -> 0,33); os protocolos mantêm o sistema perto
    desse teto quando há falhas (o S3 fica igual ao S1, com e sem folga).
  - A v2 ganha onde falta transporte (os lotes dividem-se entre os veículos
    livres) e, com folga, desperdiça menos (os refrigerados esperam por uma ONG
    em vez de irem ao armazém). Custa mais km por kg e mais mensagens.
  - A falha custa tempo, não comida: as desistências são avisadas e os no-shows
    detetados na hora da recolha (ConfirmarColeta, que vale ~7 pontos na v1).
    No S5, quando um veículo avaria com a carga, outro vai buscá-la onde ele
    parou (transbordo): 3 em cada 4 avarias recuperadas.
  - A verificação na recolha apanha todos os lotes mal rotulados. Esses 65 kg
    perdem-se sempre, por isso o máximo possível no S4 é 0,81.
  - A reputação só se nota quando há alternativa: com o dobro dos veículos
    (S4-mais-transporte), a reputação partilhada corta 44% das faltas de quem
    não aparece; o resgate não muda, porque a falta custa tempo, não comida.
  Análise completa: docs/01-requisitos.md, secções 1.9.7 (v1) e 1.9.9 (v2).


6. VERSÕES
----------
  v2/  a versão entregue. Parte da v1 e acrescenta: distância e equidade na
       escolha da ONG, poupar veículos grandes, dividir lotes entre
       resgatadores, refrigerados que esperam por uma ONG, AnunciarNecessidade
       (P1), reputação partilhada (TrocarTestemunho) e o cenário S5 (avarias
       depois da recolha, com transbordo). Cada melhoria tem um interruptor em
       v2/src/config.py; a ablação (o que vale cada uma) está em
       v2/src/README.md.
  v1/  a linha de base: o modelo completo antes das melhorias, com os mesmos
       cenários, para comparar. Corre-se trocando v2 por v1 nos comandos.
  Na interface web, escolhe-se a versão na barra lateral.


7. ESTRUTURA
------------
  README.txt                 este ficheiro (instalação e execução)
  requirements.txt           dependências com versões
  interface/                 interface web (servidor.py + static/)
  v2/src/                    código do sistema multiagente (v2, a versão entregue)
    main.py                  cria os agentes de um cenário e mostra o resumo
    restaurante.py           agente Restaurante (doador)
    resgatador.py            agente Resgatador
    ong.py                   agente ONG / abrigo (receptor)
    armazem.py               agente Armazém (com operadores internos)
    doador.py                conversas partilhadas pelos doadores (Contract Net,
                             nova tentativa, reputação)
    mensagens.py             criar e ler mensagens FIPA-ACL; esperar respostas
    config.py                todos os parâmetros (tempos, frio, probabilidades)
    cenarios.py              cenários de teste
    experimentos.py          bateria de testes (várias corridas, média)
    registo.py, consola.py   registo de eventos e métricas; apresentação na consola
    README.md                o que mudou da v1 e porquê, ablação e regras de decisão
  v2/resultados/             resultados das baterias da v2 (JSON)
  v1/src/, v1/resultados/    a v1 (linha de base, mesma estrutura) e os seus resultados
  v1/guia_v1.html            guia visual do modelo v1
  docs/
    01-requisitos.md         requisitos, métricas, cenários; §1.9: todas as
                             decisões (antes -> agora -> porquê) e resultados
    02-analise-gaia.md       análise Gaia: papéis, interações, regras organizacionais
    03-interacoes-fipa.md    protocolos (Speech Acts, FIPA-ACL, Contract Net)
  v0/                        protótipo inicial de exploração do SPADE (só no repositório,
                             não faz parte da entrega)
