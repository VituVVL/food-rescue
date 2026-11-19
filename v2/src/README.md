# v2/src/: a v1 com as melhorias que ficaram como ideias

A v2 parte do código da v1 (tudo o que está abaixo continua válido) e
acrescenta as ideias do "trabalho futuro" que podiam melhorar o resultado.
Cada uma tem um interruptor em `config.py` (secção "v2"), para se poder medir
o que vale: posto a 0 ou `False`, o comportamento volta ao da v1.

| Melhoria | Antes (v1) | Agora (v2) | Porquê | Interruptor |
|---|---|---|---|---|
| **Distância com peso** na escolha da ONG | a ONG que quer mais kg ganha; a distância só desempata | pontuação = kg − 2 × km | no S1×2, ~38% das entregas atravessavam para o outro bairro | `PESO_DISTANCIA` |
| **Equidade entre ONGs** | a ONG grande ganha sempre, só por pedir mais | − 0,5 × kg que este doador já lhe deu | evitar favoritismo; equilibrar as doações | `PESO_EQUIDADE` |
| **Poupar veículos grandes** | menor tempo ÷ reputação | + 0,5 min por kg de capacidade que fica por usar | não ocupar o carro de 60 kg com 5 kg quando uma bicicleta os leva | `PESO_FOLGA_VEICULO` |
| **Dividir um lote entre resgatadores** | um lote de 30 kg esperava por um carro (S2: 70 tentativas) | se só há veículos mais pequenos livres, leva-se já a parte que cabe e o resto volta à fila | usar o transporte que existe | `DIVIDIR_ENTRE_RESGATADORES` |
| **Refrigerados esperam por uma ONG** | o excedente ia logo para o armazém | espera até 1/3 da validade por uma ONG; depois vai ao armazém | a doca e a 2.ª viagem gastam validade aos refrigerados (trade-off do S3) | `ESPERA_ONG_FRIO` |
| **AnunciarNecessidade (P1, D10)** | o armazém oferecia todo o estoque a todas as ONGs a cada ciclo | cada ONG anuncia o espaço livre de hora a hora; o armazém só oferece a quem tem espaço | menos `cfp` e `refuse` inúteis | `ANUNCIAR_NECESSIDADE` |
| **TrocarTestemunho (D8)** | reputação só local | cada doador conta aos outros o que viu; o que lhe contam pesa metade | a reputação local aprendia tarde demais | `TROCAR_TESTEMUNHOS` |
| **Falhas depois da recolha** (cenário S5) | só havia falhas antes da recolha | o resgatador pode **sumir** com a comida (falha grave: é excluído por quem o descobre e, com testemunhos, por todos) ou ter um **acidente** (avisa, não é culpado) | testar a reputação onde a falha custa comida | `PROB_SUMIR`, `PROB_ACIDENTE` |

Correr: `python -m v2.src.main S1` e `python -m v2.src.experimentos`; na
interface web (`python -m interface`), escolher "v2" na barra lateral. Os
resultados ficam em `v2/resultados/` e comparam-se com a v1 na página
"Comparar cenários". A análise está em `docs/01-requisitos.md` §1.9.9.

## Resultados (v1 contra v2)

| Cenário | Corridas v1 / v2 | Resgate v1 | Resgate v2 | Desperdiçado kg v1 → v2 | Entrou no armazém kg v1 → v2 | km/kg v1 → v2 | Jain v1 → v2 | Msg/entrega v1 → v2 |
|---|---|---|---|---|---|---|---|---|
| S1 | 5 / 5 | 0.91 (0.81–0.99) | **0.93** (0.89–0.95) | 27 → 17 | 161 → 97 | 1.73 → 1.80 | 0.96 → 0.95 | 39 → 48 |
| S2 | 5 / 5 | 0.27 (0.23–0.29) | **0.32** (0.29–0.34) | 341 → 319 | 228 → 233 | 2.04 → 1.69 | 0.83 → 0.75 | 96 → 118 |
| S3 | 5 / 5 | 0.92 (0.89–0.95) | **0.92** (0.85–0.94) | 27 → 26 | 127 → 92 | 1.77 → 1.84 | 0.93 → 0.96 | 49 → 56 |
| S1-sem-folga (4 resgatadores) | 10 / 5 | 0.69 (0.56–0.75) | **0.82** (0.76–0.90) | 66 → 46 | 119 → 97 | 1.33 → 1.56 | 0.87 → 0.92 | 71 → 51 |
| S3-sem-folga (4 resgatadores) | 10 / 5 | 0.68 (0.57–0.76) | **0.78** (0.71–0.89) | 70 → 53 | 106 → 92 | 1.38 → 1.65 | 0.87 → 0.90 | 78 → 60 |
| S4 | 15 / 15 | 0.76 (0.73–0.81) | **0.77** (0.69–0.80) | 80 → 77 | 110 → 73 | 1.41 → 1.54 | 0.94 → 0.95 | 52 → 63 |
| S4 sem reputação | 15 / 15 | 0.77 (0.74–0.81) | **0.75** (0.69–0.80) | 78 → 79 | 110 → 67 | 1.31 → 1.29 | 0.94 → 0.89 | 55 → 66 |
| S1×2 | 5 / 5 | 0.89 (0.85–0.92) | **0.91** (0.87–0.97) | 61 → 44 | 239 → 175 | 2.22 → 2.26 | 0.93 → 0.95 | 75 → 87 |

A v2 ganha sobretudo onde falta transporte (sem folga: +10 a +13 pontos; S2:
+5) e reduz o desperdício em todos os cenários; a reputação continua sem efeito
no S4; equidade e distância anulam-se (no S1×2 as entregas entre bairros
aumentaram). No S5 (falhas depois da recolha), a reputação com testemunhos e
exclusão reduz a comida roubada de 61 para 33 kg por corrida (−46%).
Leitura completa: `docs/01-requisitos.md` §1.9.9.

---

# Base comum: a implementação da v1 (Fatias 1 a 4)

Implementação do modelo v1 (ver [`../../v1/guia_v1.html`](../../v1/guia_v1.html)). Cobre:

- **Fatia 1:** AnunciarOferta + ContratarResgate + EntregarLote (restaurante → ONG, com um resgatador).
- **Fatia 2:** armazém passivo. O restaurante oferece primeiro às ONGs e o excedente ao armazém, que aceita conforme o espaço da zona.
- **Fatia 3:** operadores internos ao armazém (receber, controlar, preparar), doca com limite de frio, controlo de validade, e o armazém a voltar a oferecer o estoque às ONGs como doador.

- **Fatia 4, Bloco A:** imprevistos depois de aceite (desistência, no-show, caixa térmica que falha), nova tentativa do transporte (regra OL2) e reputação local dos resgatadores (regra OL3).
- **Fatia 4, Bloco B:** cenários S1–S4 do relatório à escala D2 (`cenarios.py`), métricas do §1.7 dos requisitos em JSON, várias corridas por cenário com média (`experimentos.py`). Para os cenários terem o que medir: verificação na recolha de lotes mal rotulados (S4), reputação que se pode desligar (S4), o restaurante a voltar a oferecer o que ficou sem destino (OL1), `ConfirmarColeta` para detetar no-shows na hora (D12) e a corrida a acabar quando todos os lotes estão resolvidos.

## Como correr

```powershell
# na pasta raiz do projeto (food-rescue), com o .venv do projeto
.venv\Scripts\python.exe -m v1.src.main
```

No PyCharm: botão direito em `v1/src/main.py` → *Run 'main'*. Não é preciso
`spade run` noutro terminal: o servidor XMPP vem embutido. Demora ~30 s.
Se a porta 5222 estiver ocupada (uma corrida anterior ficou pendurada), fechem
o Python antigo ou reiniciem o PyCharm.

Sem argumentos corre o **cenário de demonstração** (pequeno, de `config.py`,
bom para ler o log). Os **cenários do relatório** estão em `cenarios.py`:

```powershell
.venv\Scripts\python.exe -m v1.src.main S2                         # uma corrida do S2
.venv\Scripts\python.exe -m v1.src.main S2 --seed 7 --json s2.json # seed e resumo em JSON
.venv\Scripts\python.exe -m v1.src.experimentos                    # todos, 5 corridas cada (~20 min)
.venv\Scripts\python.exe -m v1.src.experimentos S1 S3 --corridas 3
```

O `experimentos` grava cada corrida em `v1/resultados/<cenário>_seed<n>.json`,
a média em `v1/resultados/resumo.json` e imprime a tabela comparativa. Os logs
de cada corrida ficam em `v1/resultados/logs/` (fora do git).

**O que aparece na consola** (`consola.py`). Por omissão, uma linha por
acontecimento importante, com a hora simulada (a noite começa às 18:00): lote
oferecido (`+`), entregue ou guardado (`>`), perdido (`x`) e imprevistos (`!`).
No fim, um resumo legível: para onde foi a comida (com barras), indicadores e
sobras da noite. `--detalhe` mostra todos os eventos (cada mensagem e decisão,
como antes) e o JSON completo; `--silencioso` só o resumo. `--param NOME=VALOR`
muda um parâmetro de `config.py` só nessa corrida; `--eventos f.json` grava o
mapa, os eventos e o resumo (é o que a interface usa).

**Interface web.** `python -m interface` (na pasta `food_rescue`) abre
`http://localhost:8765`: correr cenários com parâmetros à escolha, mapa animado
da noite, gráficos dos resultados, comparação de cenários e baterias. Ver o
`README.txt` da raiz.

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
            ──accept{kg} / reject──►              reparte o lote: quem quer mais primeiro (D13)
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
vai para o armazém e sai à medida que as ONGs distribuem. A noite começa às
18h (minuto 0) e fecha às 04h (`FECHO_MIN`): daí em diante não se lançam nem se
esperam transportes novos. O que um restaurante ainda tiver é descartado por ele
("sobra do dia"), o que está em viagem termina e o que está no armazém fica em
estoque para o dia seguinte. A corrida acaba quando não há nada em curso (ou
antes, se tudo se resolver e o armazém esvaziar). No fim, a corrida lista as
**sobras**: o lote, a categoria, os kg, onde estava, porquê e o que se fez.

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
| Não aparece | Nada: não responde mais | Não chega o aviso de recolha (`ConfirmarColeta`) até à hora prevista + 15 min |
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

**Porquê o +1 e o +2.** É como se cada resgatador começasse com uma entrega
cumprida e uma falhada "imaginárias" (suavização de Laplace):

| Histórico | Fração simples (cumpridas / total) | Fórmula usada |
|---|---|---|
| Ninguém o conhece | 0 / 0: **divisão por zero** | 1 / 2 = **0.5** (neutro) |
| 1 falha | 0 / 1 = 0: nunca mais seria escolhido | 1 / 3 = 0.33 |
| 1 cumprida | 1 / 1 = 1: perfeito após uma só entrega | 2 / 3 = 0.67 |
| 8 cumpridas, 2 falhas | 0.80 | 9 / 12 = 0.75 |

Com poucas entregas, uma só experiência não decide tudo. Com muitas, a fórmula
aproxima-se da fração real. E nunca chega a 0, por isso a reputação nunca
exclui ninguém, só pondera.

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
| `mensagens.py` | | Como se cria e se lê uma mensagem; templates; esperar respostas com prazo; `enviar` (conta as mensagens) |
| `registo.py` | | Relógio simulado; imprime e guarda os eventos; métricas do resumo. **Não** é um agente |
| `doador.py` | Doador | Código partilhado de AnunciarOferta e ContratarResgate, com nova tentativa e reputação local. As decisões estão em `escolher_destino`, `escolher_resgatador` e `reputacao` |
| `restaurante.py` | Doador | Gera lotes; ONGs primeiro, excedente ao armazém, um resgatador por parte |
| `armazem.py` | Armazenador + Operador (+ Doador do estoque) | Reserva por zona, inspeciona, operadores internos, controlo de validade, reoferta do estoque |
| `resgatador.py` | Resgatador | Propõe ou recusa transportes (capacidade, caixa térmica, viabilidade da viagem); recolhe e entrega; sorteia os imprevistos depois de aceite |
| `ong.py` | Receptor | Reserva kg ao propor, inspeciona na entrega, distribui por hora. Serve para ONGs e abrigos |
| `main.py` | | Cria os agentes do cenário pedido (com o que cada um conhece), espera o fim, mostra e grava o resumo |
| `cenarios.py` | | Os cenários S1–S4 do relatório (§1.8 dos requisitos), todos a partir do mesmo mundo base |
| `consola.py` | | O que se mostra na consola: linhas resumidas por acontecimento e o resumo final legível. Só apresentação |
| `experimentos.py` | | Corre os cenários várias vezes (um processo por corrida) e faz a média das métricas |

## SPADE em 4 ideias (o suficiente para ler o código)

1. **Agent**: cada restaurante, ONG e resgatador é um processo autónomo com um endereço (`ong1@localhost`).
2. **Behaviour**: o que o agente faz. `CyclicBehaviour` repete para sempre (a *Inbox* que espera pedidos); `OneShotBehaviour` corre uma vez (a vida de um lote).
3. **Message**: tem uma *performative* FIPA (`cfp`, `propose`, ...) e um corpo JSON.
4. **Template**: filtro que decide que comportamento recebe cada mensagem. Aqui usamos o campo `fase` ("pedido" / "resposta") para a mensagem nunca ir parar a dois comportamentos ao mesmo tempo.

## Limitações conhecidas (o que falta)

- Se um transporte falha de vez (nenhum resgatador consegue a viagem), o restaurante não volta a oferecer essa parte a outro destino mais perto; só a parte que **não encontrou destino** volta a ser oferecida (OL1).
- Assume-se que as mensagens não se perdem (o tema não o pede). Os protocolos aguentariam perdas na **negociação** (o prazo de resposta trata um `cfp`, `propose` ou `refuse` perdido), mas não na **execução**, onde faltariam confirmações (*acks*). Ver §1.9.7 dos requisitos.
- A avaria da zona refrigerada do S3 (80% da capacidade) existe desde o início, não a meio da corrida.
- A reputação é só dos resgatadores, vista pelos doadores. Os receptores não avaliam os doadores (rotulagem errada, do cenário S4).
- O restaurante contrata o transporte das partes em sequência (com poucos resgatadores, em paralelo daria `ocupado`).
- Os operadores não têm turnos.
- O armazém oferece todo o estoque a cada ciclo, mesmo que nada tenha mudado (dá recusas repetidas no log): não conhece a necessidade das ONGs, porque `AnunciarNecessidade` não está implementado.
- A temperatura é fixa por tipo de veículo e categoria.
- Um lote maior do que a capacidade de qualquer resgatador livre não se divide entre resgatadores: espera por um que o leve todo (ex.: 30 kg só cabem nos carros).
- Todos os agentes se conhecem e o destino escolhe-se por kg, com a distância só a desempatar: no S1×2, ~38% das entregas atravessam para o outro bairro.

## Resultados dos cenários (19/11, modelo final)

| Cenário | Corridas | Resgate (mín–máx) | Sem desperdício | Entrega direta | Descartado kg | dos quais no fecho | Em estoque kg | Oferta → entrega min | Recuperação | km/kg | Jain | Msg/entrega | Utilização operadores | Duração min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 dia normal | 5 | **0.91** (0.82–0.99) | 0.92 | 0.50 | 27 | 0 | 3 | 214 | 1.00 | 1.73 | 0.96 | 39 | 0.12 | 679 |
| S2 pico com escassez | 5 | **0.27** (0.24–0.29) | 0.47 | 0.21 | 341 | 99 | 135 | 277 | 0.90 | 2.04 | 0.83 | 96 | 0.25 | 698 |
| S3 falhas em cascata | 5 | **0.92** (0.89–0.96) | 0.92 | 0.60 | 27 | 0 | 1 | 217 | 0.98 | 1.77 | 0.93 | 49 | 0.15 | 674 |
| S4 pouco fiáveis | 15 | **0.76** (0.73–0.81) | 0.76 | 0.47 | 80 | 0 | 1 | 184 | 0.81 | 1.41 | 0.94 | 52 | 0.08 | 647 |
| S4 sem reputação | 15 | **0.77** (0.74–0.81) | 0.77 | 0.47 | 78 | 0 | 1 | 184 | 0.83 | 1.31 | 0.94 | 55 | 0.08 | 644 |
| S1×2 escalabilidade | 5 | **0.89** (0.85–0.92) | 0.91 | 0.59 | 61 | 0 | 15 | 196 | 1.00 | 2.23 | 0.93 | 75 | 0.09 | 707 |

Como se lê, o que mudou para chegar aqui e porquê: `docs/01-requisitos.md` §1.9.7.
Em resumo:
- no S2, o gargalo é o transporte, não o armazém; com o fecho às 04h, ~100 kg são sobras deitadas fora pelos restaurantes (antes do fecho dava 0.62 porque a "noite" ia até às 16h);
- o S3 cumpre o RNF02: as falhas acontecem onde os protocolos recuperam barato, e há folga de recursos (o operador em falta e a zona a 20% não tiveram impacto mensurável);
- **a capacidade define o teto, os protocolos mantêm o sistema perto dele**: as falhas do S3 custam ~0 pontos com 6 e com 4 resgatadores (S1-sem-folga 0.69, S3-sem-folga 0.68), porque são avisadas e acontecem antes da recolha (a falha custa tempo, não comida); o que mexe no resultado é o número de resgatadores (0.91 → 0.69 → S2 0.27);
- no S4, a verificação na recolha trava todos os lotes mal rotulados; a reputação local **não** muda o resultado em três testes (S4, S4-longo, S4-falha-cara, 15 corridas cada). O que protege a comida é a deteção rápida do no-show (`ConfirmarColeta`, ~7 pontos);
- o S1×2 mantém a taxa de resgate, mas quase duplica as mensagens por entrega e aumenta os km (entregas entre bairros).

## Próximo passo

Relatório e apresentação (entrega a 20/11). Em aberto, se houver tempo: D9
(autonomia da caixa térmica) e D10 (`AnunciarNecessidade`).
