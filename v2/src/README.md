# v2/src/: a versão entregue

A **v2 é a versão entregue** (decidido a 21/11, quando o prazo passou para
23/11). Parte do código da v1, que fica como **linha de base** em `v1/src/`, e
acrescenta as ideias do "trabalho futuro" da v1. O que está na secção "Base
comum", mais abaixo, continua válido, salvo onde se diz "v2". Cada melhoria
tem um interruptor em `config.py` (secção "v2"): posto a 0 ou `False`, o
comportamento volta ao da v1. Foi assim que se mediu o que cada uma vale
(ablação, abaixo).

| Melhoria | Antes (v1) | Agora (v2) | Porquê | Interruptor |
|---|---|---|---|---|
| **Distância com peso** na escolha da ONG | a ONG que quer mais kg ganha; a distância só desempata | pontuação = kg − 2 × km | preferir a ONG mais perto quando várias têm espaço (menos km) | `PESO_DISTANCIA` |
| **Equidade entre ONGs** | a ONG grande ganha sempre, só por pedir mais | − 0,5 × kg que a ONG já recebeu esta noite, de todos os doadores (a ONG di-lo na proposta) | evitar favoritismo; equilibrar as doações. Numa 1.ª versão contava o que *este* doador já lhe tinha dado: cada restaurante via só a sua parte e, no S2, a equidade piorava (Jain 0.83 → 0.75). Testada desligada (21/11): o resgate não muda, mas o Jain cai em todos os cenários (S1-sem-folga 0.93 → 0.87; S2, 15 corridas, 0.88 → 0.78); fica ligada | `PESO_EQUIDADE` |
| **Poupar veículos grandes** | menor tempo ÷ reputação | + 0,5 min por kg de capacidade que fica por usar | não ocupar o carro de 60 kg com 5 kg quando uma bicicleta os leva | `PESO_FOLGA_VEICULO` |
| **Dividir um lote entre resgatadores** | um lote de 30 kg esperava por um carro (S2: 70 tentativas) | se só há veículos mais pequenos livres, leva-se já a parte que cabe e o resto volta à fila | usar o transporte que existe | `DIVIDIR_ENTRE_RESGATADORES` |
| **Refrigerados esperam por uma ONG** | o excedente ia logo para o armazém | durante o 1.º terço da validade, o refrigerado fica no restaurante e volta a ser oferecido às ONGs de 20 em 20 min; depois (ou no fecho) vai ao armazém | a doca, a receção e a 2.ª viagem gastam validade aos refrigerados (trade-off do S3), e as ONGs libertam espaço de hora a hora | `ESPERA_ONG_FRIO` |
| **AnunciarNecessidade (P1, D10)** | o armazém oferecia todo o estoque a todas as ONGs a cada ciclo | cada ONG diz ao armazém, de hora a hora, quantos kg tem livres e para que categorias; o armazém só oferece a quem tem espaço | menos `cfp` e `refuse` inúteis, e implementa um protocolo que já estava no modelo | `ANUNCIAR_NECESSIDADE` |
| **TrocarTestemunho (P8, D8)** | reputação só local | cada doador conta aos outros o que viu; o que lhe contam pesa metade | a reputação local aprendia tarde demais | `TROCAR_TESTEMUNHOS` |
| **Imprevistos depois da recolha** (cenário S5) | só havia falhas antes da recolha | a meio do caminho, o veículo pode **avariar** (a comida fica intacta; avisa onde ficou e fica parado 1 h) ou ter um **acidente** (a carga estraga-se; avisa). Nenhum conta para a reputação: o resgatador avisou, e numa noite um veículo não avaria vezes suficientes para isso dizer algo sobre ele | testar a recuperação quando a falha apanha a comida a meio | `PROB_AVARIA`, `PROB_ACIDENTE`, `TEMPO_REPARACAO_MIN` |
| **Transbordo** | (não havia falhas depois da recolha) | depois de uma avaria, o doador contrata logo outro resgatador, com a recolha no sítio onde o veículo parou; o destino mantém a reserva. O tempo fora do frio conta **desde a primeira recolha**; se já não há quem chegue a tempo, a comida perde-se ("transbordo impossível") | não perder comida que está boa só porque o veículo parou | `TRANSBORDO` |
| **Cancelar só a parte que falhou** | o `cancel` libertava a reserva toda do lote no destino | o `cancel` leva os kg da parte que falhou, e o destino só liberta esses | com o lote dividido entre resgatadores, se a 1.ª parte falhava, a 2.ª chegava e era recusada ("kg acima do reservado"), e perdia-se comida boa | (sempre) |

### Correções finais (21/11)

| O quê | Antes | Agora | Porquê |
|---|---|---|---|
| Tempo fora do frio no transbordo | o 2.º resgatador contava o tempo fora do frio a partir de zero, como se o lote acabasse de sair do frigorífico | o veículo avariado diz a que horas recolheu o lote; o 2.º resgatador soma esse tempo (viagem até à avaria, espera e a sua viagem) e recusa se passar dos 60 min. Se ninguém consegue, o lote perde-se ("perdido no caminho: avaria, transbordo impossível"). O fecho às 04h já não interrompe um transbordo (é uma entrega em curso) | era uma falha: a comida passava mais tempo fora do frio do que a regra OS4 permite. O S5 desce de 0.90 para 0.82 (ver abaixo); o número novo é o honesto |
| Ordem de arranque dos agentes | as ONGs arrancavam antes do armazém; o 1.º anúncio de necessidade era saltado, contando que o arranque coubesse em 1 h simulada (3 s reais) | os armazéns arrancam antes das ONGs | com 17 ou mais agentes o arranque demora mais do que 3 s, e o 2.º anúncio também chegava antes de o armazém estar a ouvir ("No behaviour matched" no S1 e no S1×2; no S2, com menos agentes, nunca). Na bateria final, 0 mensagens perdidas |
| Divisão repetida do mesmo lote | se uma parte já dividida voltava a dividir-se (uma falta a meio), o resto novo substituía o anterior | os restos acumulam-se | perdiam-se kg e ficava uma reserva presa na ONG (S4-sem-testemunhos, seed 12: 5 kg) |
| Controlo final do estoque (também na v1) | o operador controlava o estoque de hora a hora, e o que vencia depois do último controlo contava como estoque para o dia seguinte | no fim da corrida, o armazém faz um último controlo e o que venceu conta como desperdício | foi apontado numa revisão do código; só acontecia no S4-longo da v1 (3 de 15 corridas, 13–15 kg) |
| Registo da reputação | o evento `resgatador_escolhido` mostrava a reputação sem os testemunhos | mostra a que o doador usou para escolher (com testemunhos) | o log não batia com a decisão |

Correr: `python -m v2.src.main S1` e `python -m v2.src.experimentos`; na
interface web (`python -m interface`), escolher "v2" na barra lateral. Os
resultados ficam em `v2/resultados/` e comparam-se com a v1 na página
"Comparar cenários". A análise está em `docs/01-requisitos.md` §1.9.9.

## Resultados (v1, linha de base, contra v2)

Código final, mesmas seeds; médias, e mínimo–máximo do resgate.

| Cenário | Corridas v1 / v2 | Resgate v1 | Resgate v2 | Desperdiçado kg v1 → v2 | Entrou no armazém kg v1 → v2 | km/kg v1 → v2 | Jain v1 → v2 | Msg/entrega v1 → v2 |
|---|---|---|---|---|---|---|---|---|
| S1 | 5 / 5 | 0.91 (0.82–0.99) | **0.91** (0.87–0.93) | 27 → 21 | 161 → 88 | 1.73 → 1.78 | 0.96 → 0.96 | 39 → 46 |
| S2 | 5 / 15 | 0.27 (0.24–0.29) | **0.33** (0.29–0.37) | 341 → 313 | 228 → 211 | 2.04 → 1.59 | 0.83 → 0.88 | 96 → 108 |
| S3 | 5 / 5 | 0.92 (0.89–0.96) | **0.92** (0.89–0.96) | 27 → 16 | 127 → 89 | 1.77 → 1.83 | 0.93 → 0.96 | 49 → 54 |
| S1-sem-folga (4 resgatadores) | 10 / 5 | 0.69 (0.56–0.75) | **0.78** (0.76–0.82) | 66 → 51 | 119 → 81 | 1.33 → 1.73 | 0.87 → 0.93 | 71 → 54 |
| S3-sem-folga (4 resgatadores) | 10 / 5 | 0.68 (0.57–0.76) | **0.76** (0.72–0.80) | 70 → 59 | 107 → 91 | 1.39 → 1.83 | 0.87 → 0.94 | 78 → 61 |
| S4 (v2: reputação partilhada) | 15 / 15 | 0.76 (0.73–0.81) | **0.76** (0.72–0.80) | 80 → 77 | 110 → 79 | 1.41 → 1.55 | 0.94 → 0.96 | 52 → 65 |
| S4 sem testemunhos (reputação só local) | — / 15 | — | **0.76** (0.65–0.80) | — / 76 | — / 80 | — / 1.57 | — / 0.97 | — / 54 |
| S4 sem reputação | 15 / 15 | 0.77 (0.74–0.81) | **0.76** (0.73–0.81) | 78 → 73 | 110 → 81 | 1.32 → 1.45 | 0.94 → 0.96 | 55 → 56 |
| S1×2 | 5 / 5 | 0.89 (0.85–0.92) | **0.93** (0.89–0.96) | 61 → 32 | 239 → 183 | 2.23 → 2.29 | 0.93 → 0.97 | 75 → 87 |

| S5 (só v2, 10 corridas cada) | Resgate (mín–máx) | Sem desperdício | Desperdiçado kg | Perdido em avarias kg | Perdido em acidentes kg | Oferta → entrega min |
|---|---|---|---|---|---|---|
| S5: com transbordo | **0.82** (0.74–0.89) | 0.85 | **50** | 10 | 7 | 180 |
| S5 sem transbordo | 0.78 (0.69–0.83) | 0.80 | 68 | 43 | 9 | 157 |

No S5 houve 49 avarias em 10 corridas; o transbordo recuperou 37 (3 em 4). As
outras 12 perderam-se porque o frio ou a validade já não davam tempo a outro
resgatador. Os transbordos também ocupam veículos: vence mais comida no
restaurante à espera de transporte (19 contra 9 kg por corrida).

S4-mais-transporte: o S4 com o dobro dos veículos (cada um com um gémeo no
mesmo sítio e com a mesma fiabilidade: 12 veículos, 4 pouco fiáveis), para ver
se a reputação funciona quando há alternativa.

| Variante (15 corridas cada) | Escolhas para os pouco fiáveis | Faltas por corrida (± erro da média) | Resgate (mín–máx) | Oferta → entrega min | Msg/entrega |
|---|---|---|---|---|---|
| S4 sem reputação | 53% | 22.3 ± 1.8 | 0.76 (0.73–0.81) | 190 | 56 |
| S4, reputação só local | 48% | 19.7 ± 1.2 | 0.76 (0.65–0.80) | 188 | 54 |
| S4, reputação partilhada | 46% | 19.5 ± 1.6 | 0.76 (0.72–0.80) | 190 | 65 |
| S4-mais-transporte sem reputação | 47% | 18.4 ± 1.4 | 0.78 (0.76–0.81) | 165 | 88 |
| S4-mais-transporte, reputação só local | 39% | 14.8 ± 1.2 | 0.79 (0.77–0.81) | 166 | 81 |
| S4-mais-transporte, reputação partilhada | **28%** | **10.3 ± 0.8** | 0.79 (0.76–0.81) | 154 | 86 |

### Ablação: o que vale cada mecanismo

Desliga-se **um** mecanismo de cada vez (5 corridas por linha) nos dois
cenários onde falta transporte. Diferenças de resgate abaixo de ~0.03 estão
dentro da variação entre corridas. No S2, as linhas de 5 corridas comparam-se com uma v2 completa de 15; com só 5 corridas, essa mesma v2 completa deu 0.29 e Jain 0.69, por isso no S2 só contam as diferenças grandes. A ablação correu antes das três primeiras
correções finais (frio no transbordo, arranque, divisão repetida), que não
mexem nestes mecanismos; a linha "v2 completa" é a da bateria final.

| Desligado (um de cada vez) | S1-sem-folga: resgate | desperdiçado kg | entrou no armazém kg | km/kg | S2: resgate | Jain | km/kg | msg/entrega |
|---|---|---|---|---|---|---|---|---|
| v2 completa (bateria final) | 0.78 | 51 | 81 | 1.73 | 0.33 | 0.88 | 1.59 | 108 |
| **sem dividir o lote** | 0.71 | 55 | 86 | 1.33 | 0.27 | 0.79 | 2.11 | 114 |
| **sem refrigerados à espera de uma ONG** | 0.74 | 75 | 124 | 1.71 | 0.30 | 0.80 | 1.77 | 99 |
| sem distância | 0.79 | 57 | 80 | 1.79 | 0.29 | 0.76 | 1.79 | 113 |
| sem equidade | 0.78 | 50 | 79 | 1.71 | 0.34 | 0.83 | 1.63 | 107 |
| sem poupar veículos grandes | 0.79 | 48 | 86 | 1.71 | 0.30 | 0.76 | 1.85 | 108 |
| sem AnunciarNecessidade | 0.82 | 37 | 88 | 1.66 | 0.30 | 0.75 | 1.80 | 113 |
| v1 (tudo desligado) | 0.69 | 66 | 119 | 1.33 | 0.27 | 0.83 | 2.04 | 96 |
| sem equidade, S2 com 15 corridas | | | | | 0.32 | 0.78 | 1.62 | 106 |

- **Dividir o lote entre resgatadores** é o que mais vale: sem ele, o resgate cai para perto da v1 (S1-sem-folga 0.78 → 0.71; S2 0.33 → 0.27).
- **Refrigerados à espera de uma ONG** cortam o desperdício: sem eles, o S1-sem-folga desperdiça 75 kg em vez de 51 e mete 124 kg no armazém em vez de 81.
- **Distância:** menos km por kg (S1-sem-folga 1.79 → 1.73; S2 1.79 → 1.59). No resgate, sem efeito no S1-sem-folga; no S2, 0.29 contra 0.33, no limite da variação.
- **Equidade:** não muda o resgate e sobe o Jain em todos os cenários (bateria com ela desligada: S1 0.96 → 0.94, S1-sem-folga 0.93 → 0.87, S4 0.96 → 0.93; S2, 15 corridas cada: 0.78 → 0.88). O "ganho" de resgate sem ela no S2 (0.34, 5 corridas) não se repetiu com 15 (0.32).
- **Poupar veículos grandes** e **AnunciarNecessidade:** sem efeito mensurável no resgate (S1-sem-folga igual; S2 0.30 contra 0.33, no limite da variação). O primeiro deixou de fazer falta quando os lotes passaram a dividir-se; o segundo, porque o armazém já só oferecia de hora a hora e os anúncios também custam mensagens.

**Mensagens por entrega.** Sobem com a v2 (S1 39 → 46). Quase tudo vem dos
testemunhos: cada avaliação de um resgatador vai aos outros doadores (~6
mensagens por entrega no S1). As rondas de contratação até descem um pouco, e
muito onde falta transporte (S1-sem-folga 71 → 54 msg/entrega no total),
porque se divide o lote em vez de esperar por um carro.

**Em resumo.** A v2 ganha onde falta transporte (sem folga: +8 a +9 pontos; S2: 0.27 → 0.33) e, com folga, desperdiça menos (S1×2: 61 → 32 kg). O ganho vem de dividir os lotes e de os refrigerados esperarem por uma ONG (ablação). Custa mais km por kg (cada viagem leva menos) e mais mensagens (testemunhos). No S4, o resgate nunca passa de 0.81 (os 65 kg mal rotulados perdem-se sempre); a reputação mede-se pelas faltas, e só as corta quando há alternativa (S4-mais-transporte: −20% só local, −44% partilhada). No S5, o transbordo recupera 3 em cada 4 avarias (0.78 → 0.82). Leitura completa: `docs/01-requisitos.md` §1.9.9.

---

# Base comum: a implementação da v1 (Fatias 1 a 4)

O que se segue descreve a v1, que a v2 mantém. Onde a v2 muda, está marcado
"**v2:**". Implementação do modelo v1 (ver [`../../v1/guia_v1.html`](../../v1/guia_v1.html)). Cobre:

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
a cada CICLO_ESTOQUE_MIN: "controlar" (descarta o que expirou; e uma última vez no fim da corrida)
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

**v2: testemunhos (P8 TrocarTestemunho).** Depois de avaliar um resgatador, o
doador conta-o aos outros doadores (`inform`: resgatador, cumpriu ou falhou).
Quem recebe guarda-o à parte (`testemunhos`) e junta-o ao que viu com metade
do peso (`PESO_TESTEMUNHO` = 0.5):

```
reputação = (cumpridas + 0.5 × cumpridas_contadas + 1) / (cumpridas + falhas + 0.5 × (cumpridas_contadas + falhas_contadas) + 2)
custo     = tempo proposto ÷ reputação + 0.5 × kg de capacidade que ficariam por usar
```

### Como o armazém volta a oferecer o estoque

**Na v1, o armazém não conhece a necessidade das ONGs.** O protocolo
`AnunciarNecessidade` (P1) está no modelo, mas não está implementado na v1.
**v2:** está. De hora a hora, cada ONG diz ao armazém quantos kg tem livres e
para que categorias, e o armazém só oferece cada item às ONGs com espaço para
essa categoria (as que ainda não anunciaram contam como "com espaço").

O que acontece é isto: em cada ciclo (`CICLO_ESTOQUE_MIN` = 60 min), o armazém
oferece **cada item** do estoque (pela ordem FEFO) a **todas** as ONGs com um
`cfp`, e **cada ONG decide sozinha**, olhando para o seu espaço livre: propõe os
kg que cabem, ou recusa. Por isso, "só sai quando a ONG precisa" é um resultado
das decisões locais das ONGs, não algo que o armazém saiba de antemão.

- **Vantagem:** simples, e coerente com "sem visão global": o armazém não precisa de saber nada sobre as ONGs.
- **Custo:** em cada ciclo há recusas repetidas no log, mesmo quando nada mudou.
- **Alternativa (D10 em `docs/01-requisitos.md` §1.9; feita na v2):** implementar o P1 na versão mínima. A ONG avisa (`inform`) os armazéns que conhece quando volta a ter espaço, e o armazém só oferece nessa altura. Fica orientado a eventos, com menos mensagens, e implementa um protocolo que já está no modelo.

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

Da v1; as marcadas "v2" ficaram resolvidas na v2.

- Se um transporte falha de vez (nenhum resgatador consegue a viagem), o restaurante não volta a oferecer essa parte a outro destino mais perto; só a parte que **não encontrou destino** volta a ser oferecida (OL1).
- Assume-se que as mensagens não se perdem (o tema não o pede). Os protocolos aguentariam perdas na **negociação** (o prazo de resposta trata um `cfp`, `propose` ou `refuse` perdido), mas não na **execução**, onde faltariam confirmações (*acks*). Ver §1.9.7 dos requisitos.
- A avaria da zona refrigerada do S3 (80% da capacidade) existe desde o início, não a meio da corrida (também na v2).
- A caixa térmica tem a mesma autonomia em todos os veículos, 60 min (D9; também na v2).
- Não se reatribuem entregas já aceites: a v2 só poupa os veículos grandes na escolha e divide o lote.
- A reputação é só dos resgatadores, vista pelos doadores. Os receptores não avaliam os doadores (rotulagem errada, do cenário S4). (Continua na v2; a v2 só partilha a reputação entre doadores.)
- O restaurante contrata o transporte das partes em sequência (com poucos resgatadores, em paralelo daria `ocupado`).
- Os operadores não têm turnos.
- O armazém oferece todo o estoque a cada ciclo, mesmo que nada tenha mudado (dá recusas repetidas no log): não conhece a necessidade das ONGs, porque `AnunciarNecessidade` não está implementado. **v2:** implementado.
- A temperatura é fixa por tipo de veículo e categoria.
- Um lote maior do que a capacidade de qualquer resgatador livre não se divide entre resgatadores: espera por um que o leve todo (ex.: 30 kg só cabem nos carros). **v2:** divide-se.
- Todos os agentes se conhecem e o lote reparte-se pelas ONGs com espaço: no S1×2, cerca de 1/3 das entregas atravessam para o outro bairro, porque as ONGs do próprio bairro enchem.

## Resultados da v1 (linha de base, 19/11)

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

Entrega a 23/11, com a v2. Fica em aberto D9 (autonomia da caixa térmica por
veículo); D10 (`AnunciarNecessidade`) está feito na v2.
