# v1/src/: implementação do grupo (Fatias 1 a 3)

Implementação do modelo v1 (ver [`../guia_v1.html`](../guia_v1.html)). Cobre:

- **Fatia 1:** AnunciarOferta + ContratarResgate + EntregarLote (restaurante → ONG, com um resgatador).
- **Fatia 2:** armazém passivo. O restaurante oferece primeiro às ONGs e o excedente ao armazém, que aceita conforme o espaço da zona.
- **Fatia 3:** operadores internos ao armazém (receber, controlar, preparar), doca com limite de frio, controlo de validade, e o armazém a voltar a oferecer o estoque às ONGs como doador.

Falta a Fatia 4: imprevistos com nova tentativa (OL2), reputação local e cenários S1–S4.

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

### As recusas afetam a reputação?

**Não devem**, e a Fatia 4 vai implementá-la assim. No Contract Net há uma
diferença clara entre dois momentos:

- **Antes do compromisso (`refuse` ao `cfp`):** recusar é uma resposta legítima. O resgatador ainda não prometeu nada, e as recusas por viabilidade (verificações 4 e 5) até **evitam** desperdício. **Não conta para a reputação.**
- **Depois do compromisso (`accept-proposal` recebido):** se falhar, conta. São os casos de desistir (`failure`), não aparecer (sem resposta até ao prazo) ou entregar um lote que é recusado na inspeção (frio partido).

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
| `doador.py` | Doador | Código partilhado de AnunciarOferta e ContratarResgate. As decisões estão em `escolher_destino` e `escolher_resgatador` |
| `restaurante.py` | Doador | Gera lotes; ONGs primeiro, excedente ao armazém, um resgatador por parte |
| `armazem.py` | Armazenador + Operador (+ Doador do estoque) | Reserva por zona, inspeciona, operadores internos, controlo de validade, reoferta do estoque |
| `resgatador.py` | Resgatador | Propõe ou recusa transportes (capacidade, caixa térmica, viabilidade da viagem); recolhe e entrega |
| `ong.py` | Receptor | Reserva kg ao propor, inspeciona na entrega, distribui por hora. Serve para ONGs e abrigos |
| `main.py` | | Cria os agentes (com o que cada um conhece), espera o fim, mostra o resumo |

## SPADE em 4 ideias (o suficiente para ler o código)

1. **Agent**: cada restaurante, ONG e resgatador é um processo autónomo com um endereço (`ong1@localhost`).
2. **Behaviour**: o que o agente faz. `CyclicBehaviour` repete para sempre (a *Inbox* que espera pedidos); `OneShotBehaviour` corre uma vez (a vida de um lote).
3. **Message**: tem uma *performative* FIPA (`cfp`, `propose`, ...) e um corpo JSON.
4. **Template**: filtro que decide que comportamento recebe cada mensagem. Aqui usamos o campo `fase` ("pedido" / "resposta") para a mensagem nunca ir parar a dois comportamentos ao mesmo tempo.

## Limitações conhecidas (o que falta)

- Se o resgatador **desiste ou não aparece**, ou se não há resgatador livre, o doador só cancela e essa parte perde-se. Falta reabrir o `ContratarResgate` (regra OL2). → Fatia 4
- Falta a reputação local (OL3). → Fatia 4
- O restaurante contrata o transporte das partes em sequência (com poucos resgatadores, em paralelo daria `ocupado`).
- Os operadores não têm turnos.
- O armazém oferece todo o estoque a cada ciclo, mesmo que nada tenha mudado (dá recusas repetidas no log): não conhece a necessidade das ONGs, porque `AnunciarNecessidade` não está implementado.
- Falta o `ConfirmarColeta` (comparar kg e temperatura declarados com os medidos).
- A temperatura é fixa por tipo de veículo e categoria.

## Próxima fatia

4. Imprevistos com nova tentativa (OL2), reputação local (OL3), métricas em ficheiro e cenários S1–S4.
