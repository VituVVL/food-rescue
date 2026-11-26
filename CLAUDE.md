# CLAUDE.md: Food Rescue Descentralizado

Contexto para o Claude Code. Junta o que está no repositório e o que se decidiu
e explicou nas conversas com o Claude (até 26/11/2026).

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
