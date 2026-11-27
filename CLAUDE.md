# CLAUDE.md: Food Rescue Descentralizado

Contexto para o Claude Code. Junta o que está no repositório e o que se decidiu
e explicou nas conversas com o Claude (até 27/11/2026).

## Estado atual (ler primeiro)

- **A entrega está FECHADA.** A v2 foi submetida a 23/11/2026 (zip
  `entrega/v2/food_rescue_v2.zip`, slides `.pptx`, `.pdf` e `.pdf` com as notas do orador).
  **Não alterar a entrega, o zip, os slides nem o código entregue** (as mudanças já não
  chegam aos professores).
- **Apresentação oral: 27/11/2026.** O trabalho agora é **preparar a defesa**: explicar
  como funciona (protocolos P1–P8, reputação, falhas, resultados), sempre citando o
  código (`v2/src/...:linha`) e os resultados/logs, sem inventar números.
- `ideias.txt` (não versionado) é o caderno de ideias do grupo; não entra na entrega.

## O projeto

Sistema multiagente em **SPADE 4.1.4** (Python 3.13) para resgatar excedentes
alimentares de restaurantes à noite e levá-los a ONGs/abrigos **sem despachante
central**. Coordenação só por mensagens **FIPA-ACL** (sobretudo **Contract Net**) sobre
XMPP (servidor embutido do SPADE, `spade.run(..., embedded_xmpp_server=True)`, porta 5222).

- Disciplina: Introdução aos Sistemas Inteligentes e Autónomos (FCUP/FEUP, 2026/27),
  Assignment 1, **tema K**. Grupo: Victor, Joe, Rodrigo, Marvin.
- Metodologia: **Gaia** (Zambonelli, Jennings & Wooldridge, 2003): requisitos → análise →
  design arquitetural → design detalhado → implementação → avaliação. Todas as fases feitas.
- Língua: documentação, código, comentários e commits em **português europeu** (PT-PT:
  "ficheiro", "corrida", "estoque"...). O utilizador escreve em português do Brasil;
  responder em português.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `README.md` | Visão geral e estrutura |
| `README.txt` | Instruções da entrega (instalar, correr, cenários, resultados) |
| `docs/01-requisitos.md` | Requisitos, métricas (§1.7), cenários (§1.8), decisões D1–D13 e histórico (§1.9); resultados v1 §1.9.7, v2 §1.9.9 |
| `docs/02-analise-gaia.md` | Análise Gaia: papéis, interações, regras organizacionais (OL = liveness, OS = safety); §2.6 como se resolveu o design |
| `docs/03-interacoes-fipa.md` | Speech acts, FIPA-ACL, Contract Net, tabela P1–P8 (§3.4), diagramas de sequência |
| `v2/src/` | **Versão entregue.** `README.md` tem antes → agora → porquê, ablação, regras de decisão |
| `v2/resultados/` | JSON por corrida (`<cenário>_seed<n>.json`) e `resumo.json` |
| `v1/src/`, `v1/resultados/` | Linha de base (sem as melhorias), mesma estrutura |
| `v1/guia_v1.html` | Guia visual do modelo v1 |
| `v0/` | Protótipo inicial de exploração do SPADE (36 agentes); **não** é a implementação final |
| `interface/` | Interface web local (`servidor.py` + `static/`); só lança os comandos do terminal e lê os resultados, não faz parte do SMA |
| `entrega/v2/` | O que foi submetido. `entrega/fonte_apresentacao/` tem o gerador do deck (`build.js`, `rebuild.sh`) |

Ficheiros da v2 (`v2/src/`): `main.py` (cria os agentes do cenário; liga `outros_doadores`
na linha ~190), `restaurante.py`, `resgatador.py`, `ong.py`, `armazem.py`, `doador.py`
(código partilhado de Contract Net, nova tentativa, reputação e testemunhos, usado pelo
restaurante e pelo armazém), `mensagens.py`, `config.py` (todos os parâmetros e
interruptores da v2), `cenarios.py`, `experimentos.py`, `registo.py`, `consola.py`.

## Comandos

```powershell
pip install -r requirements.txt               # ou: uv pip install -r requirements.txt
python -m interface                           # http://localhost:8765 (só 127.0.0.1)
python -m v2.src.main S1                      # uma corrida; sem argumento = cenário de demonstração
python -m v2.src.main S3 --seed 2 --param PROB_DESISTE=0.3 --param USAR_REPUTACAO=false
python -m v2.src.experimentos S1 S3 --corridas 10   # bateria; grava em v2/resultados/
python -m v1.src.main S1                      # linha de base
```

Opções: `--seed`, `--param NOME=VALOR`, `--detalhe`, `--silencioso`, `--json F`, `--eventos F`.
Uma corrida demora 30–70 s reais (1 min simulado = 0,05 s). **Só uma simulação de cada vez**
(porta 5222). A seed fixa os sorteios por resgatador, não a ordem das mensagens: comparar
pela média de várias corridas.

## O modelo

Noite das 18:00 (min 0) ao fecho às 04:00 (`FECHO_MIN` = 600). Mapa 10 × 10 km, distância
Manhattan. Carro 0,5 km/min, bicicleta 0,25 km/min. Prazo de resposta de cada ronda:
`PRAZO_RESPOSTAS_S` = 3 s reais (= 60 min simulados); quem não responde fica de fora.

Quatro tipos de agente:
- **Restaurante (doador):** gera lotes, oferece às ONGs, manda o excedente ao armazém,
  contrata um resgatador por parte.
- **Resgatador:** carro, bicicleta de carga ou bicicleta; propõe ou recusa. Recusa
  (por ordem): `ocupado`, `acima da capacidade`, `sem caixa térmica`, `viagem longa demais
  para frio` (carregar 5 + viagem + descarregar 5 > 60 min), `chegaria fora da validade`.
- **ONG / abrigo (receptor):** reserva os kg ao propor (OS2), inspeciona à chegada,
  distribui `consumo_kg_h` por hora (a necessidade renova-se).
- **Armazém:** serviço, não coordenador. Zonas seco/refrigerado/congelado, operadores
  internos (receber, controlar, preparar; sem mensagens, D7), doca com limite de 60 min
  fora do frio, controlo de hora a hora, volta a oferecer o estoque por FEFO (é doador também).

Fim da noite: o que fica no restaurante é descartado ("sobra do dia"), o que está em
viagem termina, o que está no armazém fica para o dia seguinte.

## Protocolos (P1–P8)

| # | Nome | FIPA | Quem → quem |
|---|---|---|---|
| P1 | AnunciarNecessidade (v2) | inform | ONG → **armazéns** (de hora a hora: kg livres e categorias) |
| P2 | AnunciarOferta | Contract Net `oferta` | doador (restaurante/armazém) → ONGs e armazém |
| P3 | ContratarResgate | Contract Net `resgate` | doador → resgatadores |
| P4 | ConfirmarColeta | inform (versão mínima) | resgatador → doador, ao recolher (deteta o no-show) |
| P5 | EntregarLote | inform/propose | resgatador → destino, com inspeção |
| P6 | DistribuirTarefas | interno (D7) | armazém → os seus operadores |
| P7 | TratarImprevisto | cancel/failure + novo CNP | quem deteta → afetados (OL2; transbordo na v2) |
| P8 | TrocarTestemunho (v2) | inform | doador → todos os outros doadores |

No slide 4 da apresentação, o diagrama de fluxo desenha só P2–P5; a tabela ao lado lista P1–P8.

## Respostas preparadas para a defesa (das conversas de 26/11)

**Porque é que o P1 só informa o armazém e não os restaurantes?** Os restaurantes já
perguntam a todas as ONGs a cada lote (cfp do P2), por isso o anúncio não lhes acrescenta
nada. O armazém é que oferecia todo o estoque a todas as ONGs a cada ciclo (cfp e refuse
inúteis); com o P1 só oferece a quem tem espaço para a categoria (as ONGs que ainda não
anunciaram contam como "com espaço"). Na ablação, o P1 não tem efeito mensurável no resgate.

**P8: a quem vai, quando, quanto custa?** `main.py` liga cada doador (restaurantes e
armazém) a todos os outros (`outros_doadores`). Depois de avaliar um resgatador num
compromisso, o doador guarda o testemunho e envia-o no fim da condução do lote (bloco
`finally` em `doador.py`, ~l. 218–225): `inform(resgatador, cumpriu)`. Quem recebe guarda
à parte (`receber_testemunho`) e dá-lhe peso 0,5 (`PESO_TESTEMUNHO`). É a maior fonte do
aumento de mensagens da v2 (~6 por entrega no S1; 39 → 46 msg/entrega).

**Leilões?** Os "leilões" do projeto são instâncias do **FIPA Contract Net**: leilão
reverso, de uma ronda, com propostas seladas (cfp → propose/refuse → accept/reject). Quem
conduz é o dono do lote (restaurante, ou o armazém quando oferece o seu estoque). Cada lote
passa por dois: P2 (restaurante → ONGs) e P3 (transporte → resgatadores).
- P2 é **multi-vencedor**: a proposta são os kg que a ONG quer (reservados ao propor); o lote
  reparte-se por pontuação `kg − 2 × km − 0,5 × kg já recebidos esta noite` (D13); o
  excedente vai ao armazém.
- P3 é **um vencedor**: a proposta é o tempo total (e a hora de recolha); ganha o menor
  `tempo ÷ reputação + 0,5 × kg de capacidade por usar`; se nenhum veículo livre leva o lote
  todo, divide-se.
- Diferenças de um leilão clássico: não há dinheiro (o "preço" é tempo ou kg/pontuação), o
  vencedor não é só a melhor proposta (a reputação pondera), não é inglês nem holandês
  (`fipa-auction-english/dutch` não são usados) e não há leiloeiro central (cada restaurante
  conduz os seus leilões em paralelo). Um resgatador já contratado por outro doador responde
  `failure "ocupado"` ao accept, e o doador tenta os outros sem penalizar a reputação.

**Reputação (OL3).** Por doador, por resgatador: `(cumpridas + 1) / (cumpridas + falhas + 2)`
(Laplace; 0,5 para quem não se conhece; nunca chega a 0, pondera mas não exclui). Na v2
soma-se 0,5 × o que foi contado. Só muda em pontos de resultado do contrato em `doador.py`
(~l. 206–214 e ~400–413), nunca a meio do caminho. Conta como **falha**: desistir, não
aparecer (sem ConfirmarColeta até hora prevista + 15 min), entrega recusada por **frio
partido**. Conta como **cumprida**: entrega confirmada. **Não conta**: `refuse` ao cfp
(ainda não prometeu nada), `failure "ocupado"`, recusa na inspeção por outro motivo, e as
**avarias e acidentes** do S5 (avisou; uma noite não chega para julgar um veículo).

**Falhas depois da recolha.** Caixa térmica que falha (o lote chega a 12 °C, a ONG recusa,
conta para a reputação) e, só no S5, avaria (comida intacta, veículo parado 60 min,
transbordo) e acidente (carga perdida). O tempo fora do frio no transbordo conta desde a
primeira recolha (correção de 21/11; o S5 desceu de 0,90 para 0,82, o número honesto).

**Porque é que a ONG recusa entregas?** No código: quebra da cadeia de frio, ou kg acima do
reservado. Nos logs da v2, **só aparece a quebra da cadeia de frio**; o "kg acima do
reservado" deixou de acontecer quando o `cancel` passou a levar só os kg da parte que falhou.

**Nova tentativa (OL2)** pelo motivo da falha, sem número fixo: desistiu/não apareceu →
tenta já; todos ocupados → espera 20 min; todos por motivo permanente → desiste;
frio partido → descarta; o limite é a validade.

**Servidor XMPP embutido:** continua a ser SPADE com comunicação real (agentes autónomos,
FIPA-ACL, XMPP); só não é preciso instalar o servidor. Corridas limpas e reprodutíveis (RNF06).

## Mais respostas para a defesa (conversas de 26–27/11)

**Quando se reparte um lote?** Em dois sítios.
- *Entre ONGs (P2):* `dividir_lote` (`doador.py:64-77`) ordena por pontuação (não por kg); a 1.ª
  leva `min(kg pedidos, resto)` e só o que sobra passa à seguinte. Se a mais bem pontuada quer
  tudo, não há divisão (querer mais kg pesa na pontuação). O que nenhuma ONG quer vai ao armazém
  (destino único, `restaurante.py:169-175`), exceto refrigerados no 1.º terço da validade, que
  esperam no restaurante (`espera_por_ong`, `restaurante.py:149-158`). O armazém reparte o seu
  estoque da mesma forma (`armazem.py:349-350`).
- *Entre resgatadores (P3):* se ninguém propõe e algum livre recusou por `acima da capacidade`,
  o maior desses leva o que cabe e o resto volta à fila (`doador.py:358-370`, `278-288`;
  `restaurante.py:138-141`). Só o restaurante divide (`restaurante.py:88`). Divide antes de
  esperar: mesmo com o carro ocupado, usa já as bicicletas livres.

**"A alocação global ninguém a calcula: emerge das Contract Nets" (slide 5).** Não há otimizador
global: cada lote tem o seu `ConduzirLote` e os seus leilões; cada ONG só conhece o seu espaço,
cada resgatador o seu estado. A soma é sempre coerente porque a ONG reserva ao propor
(`ong.py:83-84`, OS2), o resgatador responde `failure "ocupado"` a um 2.º accept
(`resgatador.py:163-165`) e `reject`/`cancel` libertam reservas (`ong.py:91-103`). Não é ótima
(gulosa, depende da ordem das mensagens); prova-se boa pelos resultados (perto do teto do transporte).

**"O armazém é um buffer no tempo" (slide 6).** Muda a comida de *hora*, não de sítio: os
restaurantes oferecem em blocos, as ONGs absorvem `consumo_kg_h` por hora. O armazém guarda o
excedente e volta a oferecê-lo de hora a hora (`CICLO_ESTOQUE_MIN = 60`) por FEFO, quando as ONGs
já têm espaço (`armazem.py:8-9`). Não coordena nem é obrigatório (ONGs primeiro). Custo: 2.ª
viagem, doca (máx. 60 min para frio), receber 10 + preparar 15 min; por isso o frio espera.

**Operadores (funções)** (`cenarios.py:66-71`; `armazem.py:22-27`: uma tarefa de cada vez, fila
por prazo):

| Configuração | Operadores | receber | controlar | preparar |
|---|---|:-:|:-:|:-:|
| S1, S4, S5 (base) | op1 rec+ctl, op2 prep, op3 rec+prep, op4 todas | 3 | 2 | 3 |
| S2 | op1 rec+ctl, op2 prep | 1 | 1 | 1 |
| S3 (sai o op4, `[:3]`) e demonstração (`config.py:125-129`) | op1–op3 | 2 | 1 | 2 |
| S1×2 | 2 armazéns como o S1 | 3+3 | 2+2 | 3+3 |

**Slide 9, "Resgate (6 / 12)":** número de veículos (S4 normal / dobro dos veículos). Sem rep.
0,763 / 0,779; local 0,758 / 0,787; partilhada 0,758 / 0,789 (`resumo.json`). O resgate quase
não muda (falta detetada a tempo; teto 0,81); as diferenças de 1–3 pontos estão dentro da variação.

**Lotes mal rotulados (S4).** 3 lotes que o restaurante declara refrigerados mas já estão a 10 °C
(limite 5 °C) (`cenarios.py:120-128`). Quem rotulou mal: o doador (de boa-fé; não se modela
porquê: tabuleiro fora do frigorífico, frigorífico com falha...). O resgatador mede na recolha e
recusa (`resgatador.py:231-241`); o restaurante descarta e cancela a reserva (`doador.py:271-277`);
a reputação não muda (só "quebra da cadeia de frio" conta, `doador.py:420-422`). Justificação:
o S4 vem dos requisitos (`01-requisitos.md:192`) e testa a **OS3**, separação de funções: o doador
não certifica o próprio alimento (`02-analise-gaia.md:587`). 3 de 3 apanhados em todas as
corridas; 65 de 335 kg → teto 0,81. Os doadores não são avaliados (limitação; trabalho futuro).

**Slide 10, "Custos".** km/kg v1 → v2: S1 1,73 → 1,78; S1-sem-folga 1,33 → 1,73; S3-sem-folga
1,39 → 1,83; S2 2,04 → 1,59 (desce, pesa a distância). Causa: dividir lotes = mais viagens
pequenas (`01-requisitos.md:610`). Mensagens S1 39 → 46, sobretudo testemunhos (~6/entrega); sem
folga descem (71 → 54), porque dividir evita rondas de "todos ocupados".

**Slide 10, "Variância alta; todos conhecem todos".** Ex.: v1 S1 0,82–0,99; v2 S5 0,74–0,89; v2
S4-sem-testemunhos 0,65–0,80. A seed fixa os sorteios, não qual lote apanha qual sorteio (ordem das
mensagens; `01-requisitos.md:358`); poucos lotes (um de 20 kg = 6 pontos no S4). Por isso médias e
nada concluído de 1–2 pontos. Todos conhecem todos: cada cfp vai a todas as ONGs e todos os
resgatadores; no S1×2 msg/entrega 46 → 87 e km/kg 1,78 → 2,29 (~1/3 das entregas mudam de bairro).
Trabalho futuro: vizinhança limitada.

**Trabalho futuro: autonomia da caixa térmica por veículo (D9, `01-requisitos.md:214`).** Hoje a
caixa é só sim/não e todos usam `LIMITE_FORA_DO_FRIO_MIN` = 60 min (`config.py:59-62`;
`resgatador.py:122-123`), a mesma constante da doca: mistura o tempo que o alimento pode estar
fora do frio com o tempo que a caixa aguenta. O carro nunca bate no limite (18 km a 0,5 km/min =
36 + 10 min); a bicicleta de carga só faz ~12,5 km com frio. Proposta: um valor por veículo
(geleira 60 ou 30 min, carrinha refrigerada sem limite).

**Trabalho futuro: reatribuir entregas já aceites** (`v2/src/README.md:436`). Depois do accept o
resgatador fica `ocupado` até ao fim (`resgatador.py:174`, `205`, `304`); só volta ao leilão se
falhar (P7), nunca por haver alternativa melhor. Ex.: carro contratado para 5 kg às 20:00, às
20:05 aparecem 30 kg e só há bicicletas. A v2 atenua na escolha (poupar veículos grandes,
`doador.py:112`; dividir o lote), não depois. Reatribuir = *decommitment* (cancel + novo CNP):
custa mensagens, km já feitos, instabilidade, negociação sem coordenador, e não deve contar para
a reputação.

## Apresentação (27/11): notas só no portátil

Win + P → **Expandir** (em Duplicar as notas aparecem na tela). PowerPoint, separador
Apresentação de Diapositivos: marcar **Utilizar a Vista de Apresentador** e, em Monitor, escolher a
tela externa. F5 (início) / Shift + F5 (slide atual). Se ficar trocado: Definições de Apresentação →
Trocar Vista de Apresentador e Apresentação. A+/A− aumentam as notas; B escurece a tela. Antes: testar
na sala, "Não incomodar" (Win + N), fechar o resto, carregador, PDF dos slides numa pen e PDF com
notas no telemóvel. Para mostrar a interface: arrastar o navegador para a tela grande ou Duplicar só
durante a demo; correr ou abrir resultados antes (30–70 s por corrida, uma de cada vez).

## Estudo para a defesa: simulação de perguntas (proposta de 26/11)

O Victor quer estudar a apresentação tirando dúvidas, sobretudo as **técnicas** (é onde se
sente menos seguro; o professor fez esse tipo de pergunta aos grupos que já apresentaram, mas
não só desse tipo). Quando ele disser para retomar o estudo:

- **Método:** o Claude faz de professor. **Uma pergunta de cada vez**, em PT-PT como na sala;
  o Victor responde sem consultar; o Claude corrige: o que estava certo, o que faltou e onde
  está no código (`ficheiro:linha`) ou nos resultados, para ele poder apontar se lhe pedirem.
  Ele pode interromper com dúvidas próprias a qualquer momento. Não inventar números; confirmar
  as linhas no código antes de as citar.
- **Base:** o deck está em `entrega/fonte_apresentacao/build.js` (texto dos 10 slides, anexos
  A1–A8 e notas do orador em `addNotes`). O PDF não se lê aqui (falta o poppler).
- **Temas técnicos prováveis, por ordem:**
  1. Contract Net no SPADE (não vem pronto): performativa e campos nos metadados, corpo JSON,
     `thread` = lote (`mensagens.py:30-40`); prazo de resposta / reply-by (`esperar_respostas`,
     `mensagens.py:94-119`; `PRAZO_RESPOSTAS_S`).
  2. Encaminhamento: campo `fase` pedido/resposta e Template por lote, porque o SPADE entrega
     uma mensagem a **todos** os comportamentos cujo Template combina (`mensagens.py:11-16`,
     `83-90`).
  3. Behaviours: Cyclic = `Inbox` de cada agente; OneShot = `GerirLote`/`ConduzirLote`
     (`doador.py:125`, `restaurante.py:85`), `Entrega`, `Desistir` (`resgatador.py:186`, `207`),
     `Receber` (`armazem.py:273`); Periodic = `CicloEstoque` (`armazem.py:307`), `Distribuir`
     (`ong.py:47`). Cada lote ganha o seu comportamento com `template_respostas(lote)`
     (`restaurante.py:82`, `armazem.py:331`).
  4. Concorrência: reserva ao propor (OS2), `failure "ocupado"` a um 2.º accept, `reject`/
     `cancel` libertam reservas (ver "A alocação global ninguém a calcula" acima).
  5. Tempo simulado vs real (`ESCALA_S`, `dormir_minutos`) e porque a seed não reproduz a corrida.
  6. Reputação: fórmula, quando muda, o que não conta; testemunhos (P8).
  7. Porque é descentralizado se o armazém parece um ponto central (OS1; serviço, não coordenador).
- **Onde ficou:** foi feita a **Pergunta 1**, ainda **sem resposta**: *"O SPADE não traz uma
  implementação de Contract Net. Como é que vocês o implementaram? Mostrem-me o que acontece,
  ao nível das mensagens e dos comportamentos, desde que um restaurante gera um lote até
  escolher a ONG."* Retomar por aqui.

## Resultados (v2, entregue; médias de 5–15 corridas)

Taxa de resgate = kg que chegaram a quem precisa ÷ kg oferecidos. Equidade = índice de
Jain (1 = todos recebem o mesmo; 1/n = um recebe tudo).

| Cenário | v1 | v2 | Nota |
|---|---|---|---|
| S1 dia normal | 0,91 | 0,91 | desperdício 27 → 21 kg |
| S2 pico com escassez | 0,27 | 0,33 | o gargalo é o transporte |
| S3 falhas simultâneas | 0,92 | 0,92 | desperdício 27 → 16 kg |
| S1-sem-folga (4 resgatadores) | 0,69 | 0,78 | |
| S3-sem-folga | 0,68 | 0,76 | |
| S4 pouco fiáveis | 0,76 | 0,76 | teto 0,81 (65 kg mal rotulados perdem-se sempre) |
| S1×2 escalabilidade | 0,89 | 0,93 | desperdício 61 → 32 kg |
| S5 avarias (só v2) | – | 0,82 | sem transbordo 0,78; 3 em 4 avarias recuperadas |

Mensagens-chave: a capacidade de transporte define o teto e os protocolos mantêm o sistema
perto dele; a falha custa tempo, não comida; a v2 ganha onde falta transporte. Ablação:
o que mais vale é **dividir o lote entre resgatadores**, depois **refrigerados à espera de
uma ONG** (1.º terço da validade). Equidade não muda o resgate mas sobe o Jain; distância
corta km/kg; poupar veículos grandes e P1 sem efeito mensurável. A reputação só se nota
com alternativa: no S4-mais-transporte, a partilhada corta 44% das faltas (só local −20%).
Detalhes: `v2/src/README.md` e `docs/01-requisitos.md` §1.9.9.

Limitações conhecidas (para perguntas): D9 (a autonomia da caixa térmica é 60 min para todos
os veículos e é o mesmo valor do limite da doca), a avaria da zona refrigerada do S3 existe
desde o início (não a meio), não se reatribuem entregas já aceites, os receptores não avaliam
os doadores, sem perdas de mensagens (não há acks na execução), operadores sem turnos.

## Verificação da entrega (26/11)

O zip foi extraído e testado num venv limpo (Python 3.13, spade 4.1.4): instala, a interface
serve todas as páginas e rotas da API, e uma corrida v2 S1 completou-se com indicadores.
A interface escuta só em `127.0.0.1:8765`: os professores veem-na no próprio computador,
outras máquinas da rede não lhe chegam.
