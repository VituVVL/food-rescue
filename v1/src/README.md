# v1/src/: implementação do grupo (Fatias 1 a 4)

Implementação do modelo v1 (ver [`../guia_v1.html`](../guia_v1.html)). Cobre:

- **Fatia 1:** AnunciarOferta + ContratarResgate + EntregarLote (restaurante → ONG, com um resgatador).
- **Fatia 2:** armazém passivo. O restaurante oferece primeiro às ONGs e o excedente ao armazém, que aceita conforme o espaço da zona.
- **Fatia 3:** operadores internos ao armazém (receber, controlar, preparar), doca com limite de frio, controlo de validade, e o armazém a voltar a oferecer o estoque às ONGs como doador.

- **Fatia 4, Bloco A:** imprevistos depois de aceite (desistência, no-show, caixa térmica que falha), nova tentativa do transporte (regra OL2) e reputação local dos resgatadores (regra OL3).

Falta o Bloco B da Fatia 4: cenários S1–S4 e métricas em ficheiro.

## Como correr

```powershell
# na pasta raiz do projeto (food-rescue), com o .venv do projeto
.venv\Scripts\python.exe -m v1.src.main
```

No PyCharm: botão direito em `v1/src/main.py` → *Run 'main'*. Não é preciso
`spade run` noutro terminal: o servidor XMPP vem embutido. Demora ~15 s.
Se a porta 5222 estiver ocupada (uma corrida anterior ficou pendurada), fechem
o Python antigo ou reiniciem o PyCharm.

## Ambiente virtual e servidor XMPP (e a justificativa)

**Ambiente virtual.** É necessário: o SPADE (`spade==4.1.4`, ver `pyproject.toml`)
só está instalado no `.venv`. No PyCharm basta o interpretador do projeto apontar
para o `.venv`; com o Python do sistema dá `ModuleNotFoundError: spade`.

**Servidor XMPP.** Os agentes SPADE são clientes XMPP: cada um tem um endereço
(`ong1@localhost`) e as mensagens passam por um servidor. Normalmente esse
servidor corre à parte (por exemplo, com `spade run` noutro terminal). Aqui
usamos o servidor **embutido** do SPADE 4, ligado na última linha de `main.py`:

```python
spade.run(seguro(), embedded_xmpp_server=True)
```

Ele nasce e morre com o programa, e o `start(auto_register=True)` regista cada
agente nele.

**Justificativa (para a defesa).** Continua a ser SPADE e a comunicação continua
real: cada agente é um processo autónomo, as mensagens são FIPA-ACL com
performativas, e viajam por XMPP e não por chamadas de função. A única diferença
é que o servidor vem embutido em vez de instalado à parte. Vantagens: nada para
instalar, cada corrida começa limpa e é reprodutível (RNF06), e é possível
correr várias simulações em sequência. O foco do trabalho é a coordenação entre
agentes, não a infraestrutura.

> ⚠️ Confirmar com o guia do professor se o assignment exige um servidor XMPP
> específico. Se exigir, a troca é pequena: tirar `embedded_xmpp_server=True` em
> `main.py` e apontar os JIDs para o servidor indicado (`DOMINIO` em `config.py`).

## O que acontece

Para cada lote que o restaurante gera:

```
Restaurante ──cfp──────────────► todas as ONGs   (AnunciarOferta)
            ◄─propose{kg} | refuse                cada uma reserva o que propõe
            ──accept / reject──►                  escolhe quem aceita mais kg
Restaurante ──cfp{excedente}───► Armazém          (AnunciarOferta)
            ◄─propose{kg} | refuse                conforme o espaço livre da zona
Restaurante ──cfp──────────────► Resgatadores    (ContratarResgate, um por parte)
            ◄─propose{tempo} | refuse             recusa viagens sem sentido (abaixo)
            ──accept / reject──►                  escolhe o mais rápido
Resgatador  ──inform{lote, temperatura}──► destino (EntregarLote, com inspeção)
            ◄─inform{confirmada | recusada}
Resgatador  ──inform{resultado}──► Restaurante   fecha o Contract Net
```

Dentro do armazém (sem mensagens: os operadores são internos, decisão D7):

```
entrega aceite ─► doca ─► "receber" (op. livre que saiba) ─► zona
                    └─ frio sem operador ao fim de LIMITE_FORA_DO_FRIO_MIN ─► descartado na hora
a cada CICLO_ESTOQUE_MIN: "controlar" (descarta o que expirou)
                          ─► AnunciarOferta de cada item às ONGs, um de cada vez,
                             o que vence primeiro primeiro (FEFO)
                          ─► "preparar" ─► ContratarResgate (o mesmo código, doador.py)
```

**Fila dos operadores.** As tarefas à espera formam uma fila por prioridade: um
operador livre pega sempre a mais urgente que sabe fazer (a de prazo mais
próximo: a validade do lote, ou o limite do frio na doca).

**Sem raio: todos conhecem todos.** O que limita é a viabilidade de cada viagem,
que o resgatador avalia ao receber o `cfp` e recusa se:
- o lote é de frio e ficaria mais de `LIMITE_FORA_DO_FRIO_MIN` fora da refrigeração (carregar + viajar + descarregar);
- o lote chegaria ao destino já fora da validade.

**A necessidade das ONGs renova-se.** Cada ONG distribui `consumo_kg_h` por hora
e esse espaço volta a ficar livre. É assim que o armazém tem valor: guarda o
excedente de agora e devolve-o quando as ONGs voltarem a precisar.

Cenário de demonstração (em `config.py`): 1 restaurante; 3 resgatadores (carro
com caixa térmica, bicicleta sem caixa, bicicleta de carga com caixa, que leva
frio mas só perto); 1 ONG e 1 abrigo, com consumo por hora; 1 armazém com 3
operadores. Os 4 lotes são maiores do que a necessidade das ONGs: o excedente
vai para o armazém e sai à medida que as ONGs distribuem. A corrida dura no
máximo `DURACAO_SIMULACAO_MIN` (10 h simuladas ≈ 30 s), ou menos, se tudo acabar.

O resumo no fim separa o que chegou direto aos receptores, o que passou pelo
armazém, o que ficou em estoque e o que foi descartado ou perdido.

## Regras de decisão em detalhe

### Como o resgatador avalia um pedido de transporte

Ao receber um `cfp` de transporte, o resgatador verifica, por esta ordem, e
**recusa** (`refuse`) no primeiro motivo que encontrar:

| # | Verificação | Motivo da recusa |
|---|---|---|
| 1 | Já está a fazer outro transporte | `ocupado` |
| 2 | O lote pesa mais do que a capacidade do veículo | `acima da capacidade` |
| 3 | O lote é de frio e o veículo não tem caixa térmica | `sem caixa térmica` |
| 4 | O lote é de frio e o tempo **com a carga** (carregar 5 min + viajar da origem ao destino + descarregar 5 min) passa de `LIMITE_FORA_DO_FRIO_MIN` (60 min) | `viagem longa demais para frio` |
| 5 | Agora + tempo total (ir à origem + carregar + viajar + descarregar) passa da validade do lote | `chegaria fora da validade` |

Se nenhuma se aplicar, **propõe** o tempo total estimado, e o doador escolhe o
mais rápido. A distância é Manhattan numa grelha de 10×10 km. As velocidades
são 0,5 km/min (carro) e 0,25 km/min (bicicleta).

**Exemplo do cenário de demonstração:** a bicicleta de carga com caixa térmica
recusa levar o congelado do restaurante (2,3) ao abrigo (9,9). São 13 km a
0,25 km/min = 52 min, mais 10 min de manuseio = 62 min > 60. O carro faz a mesma
viagem em 36 min e leva-o.

### Como funciona a caixa térmica

**Modelo atual:** a caixa térmica é **passiva** (como uma geleira com gelo) e
mantém a temperatura durante um tempo limitado, que é o mesmo
`LIMITE_FORA_DO_FRIO_MIN` (60 min).

- **Sem caixa:** o veículo nunca leva frio (verificação 3). A pergunta "esta viagem faz sentido?" nem chega a pôr-se.
- **Com caixa:** leva frio, mas só em viagens de até 60 min com a carga (verificação 4). Dentro desse tempo, o lote chega à temperatura certa (3 °C refrigerado, −18 °C congelado).
- **A verificação 5 (validade) vale para todos**, com ou sem caixa e para qualquer categoria: é sobre o alimento, não sobre a temperatura.

Ou seja: **não** assumimos que a caixa mantém a temperatura para sempre. A
regra dos 60 min só se aplica a quem tem caixa, porque quem não tem já recusa
qualquer lote de frio.

> ⚠️ **Simplificação a decidir (D9 em `docs/01-requisitos.md` §1.9).** Hoje o mesmo valor (60 min) serve para duas
> coisas diferentes: a **autonomia da caixa térmica** e o **tempo máximo de um
> lote parado na doca** do armazém. Uma versão mais fiel separaria os dois e
> daria a cada veículo a sua autonomia (ex.: geleira 60 min; carrinha
> refrigerada sem limite). É uma linha a mais em `config.py` por veículo.

### Imprevistos (Fatia 4)

Só acontecem **depois** de o resgatador ser aceite. Cada um tem uma
probabilidade em `config.py` (`PROB_DESISTE`, `PROB_NAO_APARECE`,
`PROB_FALHA_CAIXA`), que cada resgatador pode ter diferente no cenário. Cada
resgatador sorteia com o seu próprio gerador aleatório, com seed derivada de
`SEED` e do nome: com a mesma seed, cada resgatador tira **a mesma sequência** de
sorteios. Mas qual lote apanha qual sorteio depende da ordem em que as
mensagens chegam, que varia um pouco entre corridas. Por isso, duas corridas com
a mesma seed podem dar números diferentes, e os cenários devem ser comparados
pela **média de várias corridas**.

| Imprevisto | O que o resgatador faz | Como o doador percebe |
|---|---|---|
| Desiste | A meio do caminho para a recolha, avisa com `failure` | Recebe o `failure` |
| Não aparece | Nada: não responde mais | O prazo acaba (3 × o tempo da viagem + margem) |
| Caixa térmica falha | Leva o lote, mas ele chega a 12 °C | O destino recusa na inspeção (`quebra da cadeia de frio`) |

### Nova tentativa (regra OL2)

Quando o transporte falha, o doador (restaurante ou armazém, o código é o mesmo
em `doador.py`) decide pelo **motivo da falha** se ainda faz sentido tentar.
**Não há um número fixo de tentativas:** o limite é a validade do lote.

| O que aconteceu | O que o doador faz | Porquê |
|---|---|---|
| Entrega confirmada | Fim (`lote_entregue`, com o número de tentativas) | |
| O escolhido desistiu ou não apareceu | **Nova tentativa já** | Outros resgatadores podem estar livres agora |
| Ninguém pôde levar, e **algum** recusou por `ocupado` | **Espera** `PAUSA_SE_OCUPADOS_MIN` (20 min) e tenta de novo | É temporário: alguém vai ficar livre |
| Ninguém pôde levar, e **todos** por motivo permanente (capacidade, sem caixa, viagem longa demais para frio, chegaria vencido) | **Desiste já** (`transporte_abandonado`) | Esperar não muda nada e só prenderia a reserva do destino |
| Recusado na inspeção (frio partido) | **Desiste**: o lote é descartado | O alimento já não é seguro |
| O lote venceu enquanto se tentava | Descartado | Fim da regra OL2 ("enquanto o lote for seguro") |

Quando desiste, o doador cancela a reserva do destino (ver abaixo). No
restaurante, a parte perde-se (`lote_perdido`). No armazém, o item fica em
estoque e volta a ser oferecido no ciclo seguinte, talvez a uma ONG mais perto.

**A reserva do destino.** Quando uma ONG (ou o armazém) aceita uma oferta, separa
logo esses kg no seu espaço livre, para não prometer o mesmo espaço a outro
doador enquanto o lote não chega (regra OS2). A reserva desfaz-se quando o lote
chega (passa a recebido) ou quando o doador desiste e envia um `cancel`. Durante
as novas tentativas, a ONG continua a guardar esse espaço para o lote.

### Reputação local (regra OL3)

Cada doador guarda, **só para si**, quantas entregas cada resgatador cumpriu e
quantas falhou **depois de aceitar**:

```
reputação = (cumpridas + 1) / (cumpridas + falhas + 2)      # 0.5 para quem não se conhece
escolha   = menor  tempo proposto ÷ reputação
```

Um resgatador que costuma falhar perde para um um pouco mais lento, mas
fiável. A reputação **pondera a escolha, mas não exclui ninguém**: se for o
único a propor, continua a ser escolhido (melhor do que perder o lote).

**O que conta e o que não conta.** No Contract Net há dois momentos:

- **Antes do compromisso (`refuse` ao `cfp`):** recusar é uma resposta legítima. O resgatador ainda não prometeu nada, e as recusas por viabilidade (verificações 4 e 5) até **evitam** desperdício. **Não conta.**
- **Depois do compromisso (`accept-proposal` recebido):** conta como falha desistir, não aparecer ou entregar um lote recusado por **frio partido**. Uma entrega confirmada conta como cumprida.
- **Exceções que não contam:** um `failure` com motivo `ocupado` (foi escolhido por dois doadores ao mesmo tempo; é concorrência, não falta de palavra) e uma recusa na inspeção por outro motivo que não o frio (não é culpa de quem transporta).

Resumo: a reputação mede **se cumpre o que aceitou**, não o que recusou.

### Como o armazém volta a oferecer o estoque

**O armazém não conhece a necessidade das ONGs.** O protocolo
`AnunciarNecessidade` (P1) está no modelo, mas não está implementado.

O que acontece é isto: em cada ciclo (`CICLO_ESTOQUE_MIN` = 60 min), o armazém
oferece **cada item** do estoque (pela ordem FEFO) a **todas** as ONGs com um
`cfp`, e **cada ONG decide sozinha**, olhando para o seu espaço livre: propõe os
kg que cabem, ou recusa. Por isso, "só sai quando a ONG precisa" é um resultado
das decisões locais das ONGs, não algo que o armazém saiba de antemão.

- **Vantagem:** simples, e coerente com "sem visão global": o armazém não precisa de saber nada sobre as ONGs.
- **Custo:** em cada ciclo há recusas repetidas no log, mesmo quando nada mudou.
- **Alternativa (por decidir, D10 em `docs/01-requisitos.md` §1.9):** implementar o P1 na versão mínima. A ONG avisa (`inform`) os armazéns que conhece quando volta a ter espaço, e o armazém só oferece nessa altura. Fica orientado a eventos, com menos mensagens, e implementa um protocolo que já está no modelo.

## Ficheiros

| Ficheiro | Papel Gaia | O que tem |
|---|---|---|
| `config.py` | | **Todos os números** (mapa, tempos, frio, armazém, operadores, consumo das ONGs, agentes, lotes) |
| `mensagens.py` | | Como se cria e se lê uma mensagem; templates; esperar respostas com prazo |
| `registo.py` | | Relógio simulado; imprime e guarda os eventos; métricas do resumo. **Não** é um agente |
| `doador.py` | Doador | Código partilhado de AnunciarOferta e ContratarResgate, com nova tentativa e reputação local. As decisões estão em `escolher_destino`, `escolher_resgatador` e `reputacao` |
| `restaurante.py` | Doador | Gera lotes; ONGs primeiro, excedente ao armazém, um resgatador por parte |
| `armazem.py` | Armazenador + Operador (+ Doador do estoque) | Reserva por zona, inspeciona, operadores internos, controlo de validade, reoferta do estoque |
| `resgatador.py` | Resgatador | Propõe ou recusa transportes (capacidade, caixa térmica, viabilidade da viagem); recolhe e entrega; sorteia os imprevistos depois de aceite |
| `ong.py` | Receptor | Reserva kg ao propor, inspeciona na entrega, distribui por hora. Serve para ONGs e abrigos |
| `main.py` | | Cria os agentes (com o que cada um conhece), espera o fim, mostra o resumo |

## SPADE em 4 ideias (o suficiente para ler o código)

1. **Agent**: cada restaurante, ONG e resgatador é um processo autónomo com um endereço (`ong1@localhost`).
2. **Behaviour**: o que o agente faz. `CyclicBehaviour` repete para sempre (a *Inbox* que espera pedidos); `OneShotBehaviour` corre uma vez (a vida de um lote).
3. **Message**: tem uma *performative* FIPA (`cfp`, `propose`, ...) e um corpo JSON.
4. **Template**: filtro que decide que comportamento recebe cada mensagem. Aqui usamos o campo `fase` ("pedido" / "resposta") para a mensagem nunca ir parar a dois comportamentos ao mesmo tempo.

## Limitações conhecidas (o que falta)

- Um no-show só é detetado ao fim de 3 × o tempo da viagem (até ~180 min simulados), porque o doador só espera pelo resultado final. Com o `ConfirmarColeta` (P4), o doador perceberia na hora da recolha. Ver D12 em `docs/01-requisitos.md` §1.9.
- Se um transporte falha de vez, o restaurante não volta a oferecer essa parte a outro destino (por exemplo, ao armazém); só reabre o `ContratarResgate`.
- A reputação é só dos resgatadores, vista pelos doadores. Os receptores não avaliam os doadores (rotulagem errada, do cenário S4).
- O restaurante contrata o transporte das partes em sequência (com poucos resgatadores, em paralelo daria `ocupado`).
- Os operadores não têm turnos.
- O armazém oferece todo o estoque a cada ciclo, mesmo que nada tenha mudado (dá recusas repetidas no log): não conhece a necessidade das ONGs, porque `AnunciarNecessidade` não está implementado.
- A temperatura é fixa por tipo de veículo e categoria.

## Próximo passo

Fatia 4, Bloco B: cenários S1–S4 com nome (`python -m v1.src.main S2`), métricas do §1.7 dos requisitos em ficheiro, e a tabela comparativa para o relatório.
