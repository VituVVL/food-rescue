# 1. Requisitos — Food Rescue Descentralizado

> **Fase 0 do processo Gaia** (entrada da análise). O Gaia assume que os
> requisitos vêm de uma análise **orientada a objetivos** (Zambonelli et al.,
> 2003, §4.1): primeiro *quem* está envolvido e *o que* quer alcançar; só depois
> os requisitos concretos. Cada requisito aponta para o modelo Gaia que vai
> alimentar (coluna **→ Gaia**), para manter a rastreabilidade até ao código.
>
> **Versão v1 (modelo do armazém).** Em relação ao rascunho anterior, o modelo
> ficou mais simples: um **só tipo de doador** (restaurantes), **um armazém
> único** com zonas e operadores voluntários (em vez de várias geladeiras
> comunitárias), e **só ONGs e abrigos** como receptores. Ver
> [`../v1/guia_v1.html`](../v1/guia_v1.html).
>
> Estado: **rascunho para validação do grupo**. Os pontos marcados com ⚠️ são
> decisões que o grupo tem de confirmar ou alterar.

---

## 1.1 Problema e âmbito

Restaurantes deitam fora alimento ainda seguro porque não há forma rápida de o
fazer chegar a quem precisa antes de estragar. Queremos uma **rede
descentralizada** em que restaurantes, voluntários com veículo, um armazém de
alimentos (nos moldes do Banco Alimentar) e instituições receptoras se
coordenam **sem um despachante central**. O enunciado proíbe-o explicitamente:
*"without a central dispatcher"*.

| Dentro do âmbito | Fora do âmbito |
|---|---|
| Publicação de excedentes (lotes) e de necessidades | Pagamentos, faturação, benefícios fiscais |
| Emparelhamento oferta ↔ necessidade | Gestão interna de stock dos restaurantes |
| Contratação de transporte voluntário | Navegação GPS real (usamos uma grelha simplificada) |
| Armazém com zonas (seco, refrigerado, congelado) | Interface gráfica para utilizadores reais |
| Operadores voluntários dentro do armazém (receber, controlar estoque, preparar pedidos) | Dados pessoais de beneficiários finais |
| Perecibilidade e cadeia de frio | **Famílias como receptoras** (ficam para uma versão futura) |
| Cancelamentos, falhas e realocação | Outros doadores (padarias, supermercados) |
| Verificação da segurança alimentar e reputação local | |
| Simulação, métricas e cenários de teste | |

---

## 1.2 Modelo de objetivos

**G0: maximizar a quantidade de alimento seguro que chega a quem precisa antes
de expirar, sem coordenador central.**

| ID | Sub-objetivo | Tipo |
|---|---|---|
| G1 | Tornar os excedentes visíveis logo que surgem | *Hard goal* |
| G2 | Associar cada lote à necessidade mais adequada (categoria, quantidade, prazo) | *Hard goal* |
| G3 | Garantir transporte com voluntários disponíveis e capazes | *Hard goal* |
| G4 | Preservar a segurança alimentar (validade, cadeia de frio) | *Hard goal* |
| G5 | Recuperar de falhas (cancelamentos, ausências, zona do armazém avariada, falta de operadores, mensagens perdidas) | *Hard goal* |
| G6 | Promover confiança entre participantes (verificação, reputação local) | *Soft goal* |
| G7 | Distribuir de forma justa entre receptores | *Soft goal* |

*Hard goals* têm critério claro de cumprimento; *soft goals* são qualidades que
se maximizam (nomenclatura do Tropos, também nos materiais da cadeira).

```mermaid
flowchart TD
    G0["G0 Maximizar alimento seguro resgatado<br/>sem coordenador central"]
    G0 --> G1["G1 Excedentes visíveis"]
    G0 --> G2["G2 Emparelhar oferta e necessidade"]
    G0 --> G3["G3 Transporte disponível"]
    G0 --> G4["G4 Segurança alimentar"]
    G0 --> G5["G5 Recuperar de falhas"]
    G0 -.-> G6(["G6 Confiança"])
    G0 -.-> G7(["G7 Equidade"])

    D[/Doador/] --> G1
    R[/Receptor/] --> G2
    V[/Resgatador/] --> G3
    A[/Armazém/] --> G4
    A --> G5
    O[/Operador/] --> G4
    V --> G5
    R --> G6
    R --> G7
```

*Retângulos: hard goals. Formas arredondadas a tracejado: soft goals.
Paralelogramos: atores que contribuem para o objetivo.*

---

## 1.3 Atores (stakeholders)

| Ator | Exemplos | Interesse próprio | Restrições |
|---|---|---|---|
| **Doador** | Restaurante | Escoar excedentes depressa e com pouco esforço | Janela de recolha curta (ex.: ao fecho) |
| **Resgatador** | Motorista de carro, ciclista, carrinha refrigerada | Recolhas compatíveis com o seu horário e trajeto | Capacidade (kg), com/sem caixa térmica, turno, pode desistir |
| **Armazém** (papel Armazenador) | Armazém nos moldes do Banco Alimentar | Não exceder a capacidade de cada zona, manter a temperatura | Zonas podem avariar; depende dos operadores para processar |
| **Operador** | Voluntário dentro do armazém | Tarefas compatíveis com o que sabe fazer e com o turno | Funções que domina, turno, pode desistir |
| **Receptor** | ONG, abrigo | Receber alimento adequado e a tempo | Categorias aceites, capacidade de receção, horário |

Os atores têm **interesses próprios** e **entram e saem** do sistema (um
voluntário acaba o turno, um restaurante só aparece ao fim do dia). No
vocabulário do Gaia (Zambonelli et al., 2003, §2.1) é um **sistema aberto**.
Por isso as regras organizacionais (análise §2.5) têm peso: não podemos confiar
que todos se comportam bem.

---

## 1.4 Requisitos funcionais

| ID | Requisito | Objetivo | → Gaia |
|---|---|---|---|
| RF01 | O doador publica uma oferta com categoria (seco, refrigerado, congelado), quantidade (kg), validade e janela de recolha | G1 | Ambiente, papéis |
| RF02 | O receptor publica a sua necessidade (categorias aceites, kg, janela de receção) | G2 | Ambiente, papéis |
| RF03 | As ofertas chegam aos pares relevantes **sem diretório central** (ex.: por vizinhança geográfica) | G1, G2 | Interações, regras |
| RF04 | A escolha do resgatador considera distância, capacidade, caixa térmica e disponibilidade | G3 | Papéis, interações |
| RF05 | O destino (receptor direto ou armazém) é escolhido conforme a adequação, a distância e o tempo de vida restante | G2, G4 | Papéis, regras |
| RF06 | O armazém aceita ou recusa um lote conforme a capacidade **da zona** da categoria, o estado da zona e a disponibilidade de operadores | G4 | Ambiente, interações |
| RF07 | Um cancelamento (de doador, resgatador, operador ou receptor) desencadeia realocação automática | G5 | Interações, regras |
| RF08 | O estado do alimento é verificado na recolha e na entrega (temperatura, kg, aspeto, validade) | G4, G6 | Papéis, regras |
| RF09 | Cada participante mantém uma reputação **local** dos pares com quem interagiu | G6 | Papéis |
| RF10 | A atribuição tem em conta o histórico já recebido por cada receptor | G7 | Regras |
| RF11 | O armazém volta a oferecer o estoque (aos receptores) antes de expirar | G2, G4 | Papéis, interações |
| RF12 | Itens expirados ou inseguros são descartados e registados, nunca entregues | G4 | Regras |
| RF13 | Os operadores voluntários executam as tarefas internas do armazém (receber e armazenar, controlar estoque, preparar pedido) escolhendo tarefas de um quadro, conforme as suas funções e o turno | G4, G5 | Papéis, interações |
| RF14 | Se uma zona avariar, o armazém oferece de imediato o estoque dessa zona | G4, G5 | Interações, regras |

## 1.5 Requisitos não funcionais

| ID | Requisito | Critério mensurável | → Gaia |
|---|---|---|---|
| RNF01 | **Descentralização:** nenhum agente decide destinos por outros nem tem visão global; o armazém é um **serviço de armazenagem**, não um coordenador | Com o armazém indisponível, doadores e receptores continuam a trocar lotes diretamente | Estrutura organizacional (design) |
| RNF02 | **Robustez:** o sistema continua com perda de mensagens e saída de agentes | Taxa de resgate em S3 ≥ 70% da de S1 ⚠️ | Interações, regras |
| RNF03 | **Escalabilidade:** o custo de mensagens cresce ~linearmente com o nº de agentes | Mensagens/entrega estável ao duplicar a população | Estrutura organizacional |
| RNF04 | **Latência:** lotes urgentes são emparelhados rapidamente | Emparelhamento < 30 min simulados ⚠️ | Regras (liveness) |
| RNF05 | **Privacidade:** receptores partilham só a necessidade agregada, sem dados pessoais | Nenhuma mensagem contém dados de pessoas | Ambiente, permissões |
| RNF06 | **Reprodutibilidade:** simulações parametrizáveis com *seed* fixa | Mesma *seed* → mesmos eventos gerados | Implementação |

> **Nota sobre o RNF01.** Com um armazém único, existe um ponto sensível: se
> ele falhar, perde-se a capacidade de armazenar. A defesa é de arquitetura: o
> armazém **não decide** destinos nem transportes, e o doador pode sempre
> oferecer **direto** aos receptores. A medição está em S3 (zona avariada) e
> numa variante com o armazém indisponível. ⚠️ Confirmar com o professor que
> esta leitura de "sem despachante central" é aceite.

## 1.6 Pressupostos de domínio

Estes pressupostos entram diretamente no **modelo de ambiente** (análise §2.2).

| Aspeto | Pressuposto |
|---|---|
| Categorias de conservação | **Seco** (vida de dias), **refrigerado** (vida de horas, no máximo 60 min fora do frio ⚠️), **congelado** (vida de dias, precisa de caixa térmica no transporte). Valores iniciais: seco 3 dias, refrigerado 6 h, congelado 7 dias |
| Armazém | Um local, três zonas com capacidade em kg (inicial: seco 500, refrigerado 200, congelado 100). Cada zona só guarda a sua categoria e pode avariar |
| Operadores | 4 voluntários com turno e 1 ou 2 funções cada (receber e armazenar · controlar estoque · preparar pedido). Duração inicial: 10 · 5 · 15 min |
| Veículos | Carro (≈30 km/h, 60 kg), bicicleta (≈15 km/h, 15 kg); uma fração tem caixa térmica |
| Resgatadores | Têm turnos; aceitam e podem desistir (com aviso) ou não aparecer (sem aviso) |
| Geração de excedentes | Estocástica, com **pico ao fecho** dos restaurantes |
| Necessidade dos receptores | Renova-se ao longo do dia. ONGs aceitam volumes maiores; abrigos precisam de refeições e perecíveis (diferença só de parâmetros) |
| Espaço | Grelha abstrata de 10×10 km com distância Manhattan ⚠️ |
| Comunicação | Mensagens assíncronas, podem perder-se |

## 1.7 Métricas de desempenho

| Métrica | Fórmula / definição | Objetivo medido |
|---|---|---|
| Taxa de resgate | kg entregues ÷ kg oferecidos | G0 |
| Desperdício | kg expirados ou rejeitados (por motivo) | G4 |
| Tempo oferta → entrega | média em min simulados | G2, RNF04 |
| Violações da cadeia de frio | nº de lotes refrigerados fora do frio > limite | G4 |
| Taxa de recuperação | lotes entregues após ≥1 falha ÷ lotes com falha | G5 |
| Km por kg entregue | km percorridos ÷ kg entregues | G3 (eficiência) |
| Equidade | Índice de Jain sobre kg recebidos por receptor | G7 |
| Custo de coordenação | mensagens ÷ entrega concluída | RNF03 |
| **Ocupação das zonas** | média de ocupado ÷ capacidade, por zona | G4 |
| **Espera no armazém** | tempo médio entre a chegada de um lote e o fim da tarefa "receber e armazenar" | G4, G5 |
| **Utilização dos operadores** | tempo ocupado ÷ tempo em turno | G5 |

## 1.8 Cenários de teste

| Cenário | Descrição | Trade-off que expõe |
|---|---|---|
| **S1: dia normal** | Oferta, resgatadores e operadores equilibrados | Linha de base |
| **S2: pico com escassez** | Muitos lotes ao fim do dia, ~40% dos resgatadores e poucos operadores | O **gargalo do armazém**: lotes à espera de operador, rapidez vs. equidade |
| **S3: falhas em cascata** | 30% de cancelamentos, a zona refrigerada avaria, operador falta, 5% de mensagens perdidas | Robustez dos protocolos de realocação; risco de concentrar o frio num só local |
| **S4: participantes pouco fiáveis** | Doadores com rotulagem errada, resgatadores que aceitam e não aparecem | Valor da verificação e da reputação local |

O enunciado pede pelo menos 3 cenários contrastantes. S4 é um extra.

## 1.9 Decisões

> **Fechadas em 13/11/2026.** Linha geral, sugerida pelo professor: primeiro um
> trabalho **simples, mas completo e coerente**; os detalhes só entram depois de o
> ecossistema funcionar. D6, D7 e D8 estão fechadas como se descreve abaixo. As
> outras seguem a proposta. O histórico completo (o que mudou, como era antes,
> como ficou e porquê) está em 1.9.1 a 1.9.6, logo a seguir à tabela.

| # | Questão | Proposta | Alternativa | Porquê a proposta |
|---|---|---|---|---|
| D1 | Espaço | Grelha abstrata 10×10 km | Grafo do Porto | Mais simples de simular e explicar; o foco é a coordenação, não o mapa |
| D2 | Escala | 5 restaurantes, 6 resgatadores, 1 armazém, 4 operadores, 3 ONGs, 2 abrigos | Mais agentes | Corre num portátil com SPADE; depois testar escalabilidade a ×2 |
| D3 | Tempo | 1 min simulado = 0,05 s reais (dia de 8 h ≈ 30 s) | Tempo real | Permite várias *seeds* por cenário |
| D4 | Verificação | **Não agentificar**: papel VERIFICADOR desempenhado por quem recebe o lote | Agente Inspetor | Um inspetor central seria um ponto central; ver análise §2.2 |
| D5 | Limites de RNF02 e RNF04 | 70% e 30 min | Outros valores | Valores de referência para discutir no relatório |
| D6 | Do armazém ao receptor, quem transporta | ✅ **Decidido:** um resgatador, via o mesmo `ContratarResgate` (o armazém faz de doador) | O receptor retira por conta própria | Menos código: reaproveita um protocolo |
| D7 | Operadores | ✅ **Decidido:** não são agentes. OPERADOR é um papel desempenhado pelo agente Armazém, com N operadores internos (cada um com as funções que sabe fazer) e uma duração por tarefa | Agentes que pegam tarefas de um quadro (extra, se houver tempo) | Em Gaia, papel ≠ agente. Mantém o gargalo de S2 sem um protocolo a mais |
| D8 | Reputação | ✅ **Decidido:** fica, mas local a cada agente; sem troca de testemunhos (o professor citou-a) | Troca de testemunhos (extra) | Mantém o modelo pequeno |
| D9 | Autonomia da caixa térmica | ⚠️ Em aberto: hoje é o mesmo `LIMITE_FORA_DO_FRIO_MIN` (60 min) que limita a doca do armazém. Proposta: um valor por veículo (geleira 60 min; carrinha refrigerada sem limite) | Manter um valor único | Mais fiel, e é uma linha por veículo em `config.py` |
| D10 | Como o armazém sabe quando oferecer o estoque | ⚠️ Em aberto: hoje oferece tudo a cada ciclo e cada ONG decide (recusas repetidas no log). Proposta: `AnunciarNecessidade` (P1) mínimo: a ONG avisa o armazém quando volta a ter espaço | Manter a oferta periódica | Orientado a eventos, menos mensagens, e implementa um protocolo que já está no modelo |
| D11 | Lotes perdidos por falta de resgatador livre (35 kg no cenário de demonstração) | ✅ **Resolvido (17/11):** nova tentativa, regra OL2 (ver 1.9.6). O mesmo cenário passou a 100% de resgate, com os imprevistos ligados | — | É a regra OL2, já adotada |
| D12 | Como o doador deteta que o resgatador não apareceu | ⚠️ Em aberto: hoje só ao fim de 3 × o tempo da viagem, porque espera pelo resultado final. Proposta: `ConfirmarColeta` (P4) mínimo: o resgatador avisa quando recolhe, e o doador deteta o no-show na hora prevista da recolha | Manter o prazo longo | Mais realista (o restaurante sabe a que horas devia vir alguém) e implementa um protocolo que já está no modelo |

### 1.9.1 Linha do tempo

| Data | Quem | O quê |
|---|---|---|
| 10/10 | Victor | Versão inicial (`v0/`): protótipo para explorar o SPADE |
| 16/10 | Victor | Requisitos, análise Gaia e proposta FIPA (`docs/01` a `03`) |
| 23/10 | Victor | Guia v1: o modelo do grupo, mais simples que o v0 |
| 05/11 | Victor | **Fatia 1**: restaurante → ONG → resgatador em SPADE; docs atualizados para o armazém único |
| 09/11 | Joe | **Fatia 2**: armazém passivo e atribuição parcial de lotes (PR #2) |
| 13/11 | Grupo | Decisões D6, D7 e D8 fechadas; regras organizacionais adotadas |
| 13/11 | Victor | **Fatia 3**: operadores internos, doca, controlo de validade, reoferta do estoque |
| 13/11 | Rodrigo | Ajustes pequenos ao armazém (absorvidos pela Fatia 3, ver 1.9.4) |
| 13/11 | Victor | Descarte na doca passa a ser imediato ao fim do limite de frio |
| 16/11 | Grupo | Raio removido; viabilidade da viagem, consumo das ONGs e FEFO |
| 17/11 | Victor | **Fatia 4, Bloco A**: imprevistos, nova tentativa (OL2) e reputação local (OL3) |
| 19–20/11 | — | Entrega |

### 1.9.2 Modelo: do v0 ao v1

**Antes (v0 e primeira versão do v1).** Vários tipos de doador, várias
geladeiras comunitárias espalhadas, famílias como receptores, 8 protocolos
(incluindo `UsarArmazenamento` e `TrocarTestemunho`).

**Agora (v1).** Um tipo de doador (restaurante), **um armazém** com zonas (seco,
refrigerado, congelado) e operadores voluntários, ONGs e abrigos como
receptores, 7 protocolos.

**Porquê.** Um modelo que já começa complexo fica inviável. Famílias são mais
delicadas (privacidade, sem estrutura de entidade) e ficam para depois.

### 1.9.3 Decisões de modelação (fechadas a 13/11)

#### D6: do armazém ao receptor, quem transporta?

- **Antes:** em aberto. Hipóteses: um resgatador, ou o receptor vir buscar.
- **Agora:** um resgatador, com o **mesmo** protocolo `ContratarResgate`. O armazém faz o papel de doador e usa o mesmo código que o restaurante (`v1/src/doador.py`).
- **Porquê:** menos código (não há protocolo de retirada) e coerência: quem tem o lote conduz a conversa, seja restaurante ou armazém.

#### D7: os operadores são agentes?

- **Antes:** proposta de serem agentes que pegam tarefas de um quadro, com o protocolo P6 `DistribuirTarefas` como Contract Net.
- **Agora:** **não são agentes.** O papel Gaia OPERADOR é desempenhado pelo agente Armazém. Os operadores são um recurso interno: cada um tem um nome e as funções que sabe fazer (`config.py`), e faz uma tarefa de cada vez. P6 passou a ser interno, sem mensagens.
- **Porquê:** em Gaia, **papel ≠ agente** (um agente pode desempenhar vários papéis), por isso é coerente com a análise. Poupa um protocolo inteiro e mantém o efeito que interessa: os operadores limitam a vazão do armazém (o gargalo do cenário S2). Operadores como agentes ficam como extra.

#### D8: reputação

- **Antes:** proposta de a deixar como extra.
- **Agora:** **fica**, na versão mais simples: cada agente guarda **localmente** quantas vezes cada par cumpriu ou falhou e usa isso nas escolhas. Sem papel Avaliador nem `TrocarTestemunho`. Entra na Fatia 4.
- **Porquê:** o professor citou-a. A versão local é pequena e cobre o RF09 e o objetivo G6.

#### O armazém centraliza a rede?

- **Antes:** dúvida aberta ("o armazém é um ponto único de falha?").
- **Agora:** o armazém é um **serviço de armazenagem, não um coordenador**. Não decide destinos por ninguém: só decide o que entra (conforme o espaço da zona) e o que volta a oferecer. O restaurante oferece **primeiro** às ONGs e só o excedente vai para o armazém. Se o armazém falhar, a rede continua a funcionar.
- **Porquê:** responde ao "sem despachante central" do enunciado. **O professor concordou.**

#### Regras organizacionais

- **Antes:** o guia dizia "ainda por escrever", mas o `docs/02-analise-gaia.md` §2.5 já tinha 14 regras (OL1–OL6, OS1–OS8).
- **Agora:** para a primeira versão completa adotámos um subconjunto (§2.5.1): OS2 (um destino e um resgatador por lote), OS6 (capacidades), OS4 + OS5 (frio e validade), OL1 + OL5 (nenhum lote esquecido), OL2 (nova tentativa, Fatia 4) e OL3 (reputação, Fatia 4).
- **Porquê:** são as que a simulação consegue garantir e mostrar no log. As restantes ficam no modelo e entram se houver tempo.

### 1.9.4 Implementação, fatia a fatia

#### Fatia 1 (05/11): o núcleo

Restaurante → ONG → resgatador, com AnunciarOferta, ContratarResgate (Contract
Net) e EntregarLote. Decisões técnicas que ficaram:

- **Servidor XMPP embutido** no SPADE 4 (`embedded_xmpp_server=True`), em vez de um servidor à parte. A comunicação continua real (FIPA-ACL sobre XMPP). Consequência: só pode correr **uma simulação de cada vez** por máquina (porta 5222).
- **Campo `fase`** (pedido/resposta) nas mensagens: o SPADE entrega uma mensagem a todos os comportamentos cujo Template combina, e a `fase` evita que a mesma mensagem vá parar a dois comportamentos.
- **Reserva na proposta:** quem propõe receber já reserva os kg, para não prometer o mesmo espaço duas vezes (OS2, OS6).

#### Fatia 2 (09/11, Joe): armazém passivo

- **Antes:** só existiam ONGs; o que nenhuma ONG queria ficava "sem destino".
- **Agora:** o restaurante oferece primeiro às ONGs e o **excedente** ao armazém. O armazém tem três zonas com capacidade própria, reserva o espaço na proposta e inspeciona na entrega (categoria, kg e cadeia de frio). Um lote pode ser **dividido**: parte para uma ONG, parte para o armazém.
- **Resumo da corrida:** passou a separar kg entregues às ONGs e ao armazém.

#### Fatia 3 (13/11): operadores e reoferta do estoque

- **Código do doador partilhado** (`doador.py`): o restaurante e o armazém usam as mesmas funções para AnunciarOferta e ContratarResgate (decisão D6).
- **Operadores internos** (decisão D7) com três tarefas: `receber` (10 min), `controlar` (5 min) e `preparar` (15 min). Uma tarefa espera até haver um operador livre que a saiba fazer.
- **Doca:** um lote entregue fica na doca até um operador o receber.
- **Controlo de validade:** em cada ciclo, a tarefa `controlar` descarta o que expirou.
- **Reoferta do estoque:** o armazém volta a oferecer o estoque às ONGs, como doador. Cada item do estoque ganha um id novo (`<lote>-A`), para as conversas do armazém não se misturarem com as do lote original.
- **Fim da corrida:** quando os restaurantes terminaram e o armazém está parado (mais tarde, também um tempo máximo; ver 1.9.5).
- **Métricas:** o resumo separa o que chegou direto aos receptores, o que entrou no armazém, o que saiu dele para receptores, o que ficou em estoque, o que foi descartado e o que se perdeu. A **taxa de resgate** passou a contar só o que chegou a quem precisa (o que entra no armazém ainda não está resgatado).

**Alterações do Rodrigo (13/11).** Documentou o comportamento do armazém,
corrigiu a indentação de `livre_kg`, trocou o `-18` fixo pela constante
`TEMP_MAX_CONGELADO_C` e removeu um `#` solto. No merge com a Fatia 3 ficou a
versão da Fatia 3, mas **nada se perdeu**: as quatro alterações já lá estavam
(a constante, inclusive, também passou a ser usada pelas ONGs).

### 1.9.5 Ajustes depois da Fatia 3

#### Descarte na doca: imediato ao fim do limite (13/11)

- **Antes:** um lote de frio só era descartado quando um operador ficava livre e o pegava. Num teste, um lote esperou **96,9 min** antes de ser descartado, com um limite de 60.
- **Agora:** a espera por operador tem um prazo máximo. Para lotes de frio esse prazo é `LIMITE_FORA_DO_FRIO_MIN` (60 min). Passado o prazo sem operador, o **armazém** descarta o lote na hora e tira-o da fila (no teste: 60,2 min). Os secos continuam sem prazo.
- **Porquê:** não faz sentido esperar por um operador para declarar estragado um lote que já passou do limite. Quem vigia é o armazém (atividade *MonitorarTemperatura* do papel Armazenador), sem precisar de operador.

#### Raio do restaurante: introduzido e depois removido (13/11 → 16/11)

- **Primeira versão (13/11):** cada restaurante só conhecia as ONGs a 10 km (`RAIO_DOADOR_KM`); o armazém conhecia todas. Objetivo: mostrar o valor do armazém, que alcançava ONGs que o restaurante não alcançava.
- **Problema:** isto criava uma **assimetria estrutural**. Algumas ONGs só eram alcançáveis através do armazém, que assim passava a ser, para elas, um ponto central, contra a ideia de "sem despachante central". Também não é realista: numa cidade, os participantes conhecem-se.
- **Agora (16/11):** **sem raio: todos conhecem todos.** O que limita é a **viabilidade de cada viagem**, avaliada pelo resgatador (ver `v1/src/README.md`, "Regras de decisão em detalhe").
- **Porquê:** é mais realista, a decisão é local (de quem faz a viagem) e o armazém deixa de ter um papel privilegiado.

#### Necessidade das ONGs: de fixa a renovável (16/11)

- **Antes:** cada ONG tinha uma necessidade fixa (ex.: 30 kg). Quando enchia, nunca mais abria espaço.
- **Agora:** cada ONG **distribui** `consumo_kg_h` por hora (ex.: 10 kg/h) e esse espaço volta a ficar livre.
- **Porquê:** sem o raio, o armazém só tem utilidade se a necessidade se renovar; senão o estoque nunca sairia. Assim o armazém passa a ser um **buffer no tempo**: guarda o excedente de agora e devolve-o quando as ONGs voltarem a precisar. É o papel realista de um banco alimentar e reforça que o armazém é um serviço, não um coordenador.

#### FEFO: o que vence primeiro sai primeiro (16/11)

- **Antes:** o armazém oferecia os itens todos de uma vez, sem ordem, e os operadores pegavam as tarefas por ordem de chegada. Um item que vencia em 1 h podia perder o lugar para um seco que durava 3 dias.
- **Agora**, em dois pontos:
  1. **Na oferta:** em cada ciclo, o armazém oferece o estoque **um item de cada vez, por ordem de vencimento**. O espaço livre das ONGs vai primeiro para o mais urgente.
  2. **Nos operadores:** as tarefas à espera formam uma **fila por prioridade**. Um operador livre pega sempre a mais urgente que sabe fazer (a de prazo mais próximo: a validade do lote, ou o limite do frio na doca).
- **Teste:** dois refrigerados no armazém; o L2-A chegou primeiro, mas o L3-A (vence em 3 h) saiu antes do L2-A (vence em 8 h).
- **Porquê:** é a regra de logística usada em bancos alimentares e reduz o descarte por validade.

#### Duração da corrida (16/11)

- **Antes:** a corrida acabava quando o armazém ficava parado.
- **Agora:** dura no máximo `DURACAO_SIMULACAO_MIN` (10 h simuladas ≈ 30 s reais), ou menos se os restaurantes terminarem e o armazém ficar vazio. O relógio simulado começa quando os agentes arrancam (antes incluía os ~10 s de arranque do servidor XMPP).
- **Porquê:** com a reoferta contínua do estoque, o armazém só fica parado quando está vazio.

### 1.9.6 Fatia 4, Bloco A: falhas, nova tentativa e reputação (17/11)

#### Imprevistos

- **Antes:** nada falhava por acaso. Um resgatador aceite entregava sempre.
- **Agora:** depois de aceite, o resgatador pode **desistir** (avisa com `failure`), **não aparecer** (deixa de responder) ou ter a **caixa térmica a falhar** (o lote de frio chega quente e é recusado na inspeção). As probabilidades estão em `config.py` (10%, 5% e 5% por omissão) e podem ser diferentes por resgatador. Com uma **seed** fixa, cada resgatador tira sempre a mesma sequência de sorteios. Mas qual lote apanha qual sorteio depende da ordem das mensagens, que varia entre corridas: a mesma seed **não** garante a mesma corrida (numa corrida com a seed 42 houve 20 kg descartados e noutra 0). Os cenários devem ser comparados pela média de várias corridas.
- **Porquê:** sem falhas não há nada para a regra OL2 e para a reputação mostrarem. Os imprevistos só acontecem depois do `accept`, porque recusar um `cfp` não é um imprevisto: é uma resposta legítima.

#### Nova tentativa (regra OL2)

- **Antes:** se o transporte falhava, o doador cancelava e a parte perdia-se. No cenário de demonstração perdiam-se 35 kg (70% de resgate).
- **Primeira versão (17/11, de manhã):** o doador relançava o `ContratarResgate` **até 3 vezes, sempre com 20 min de pausa**, enquanto o lote estivesse na validade. A reserva do destino mantinha-se (a ONG continuava a guardar o espaço para o lote). Um lote recusado por **frio partido não tinha nova tentativa**: já não é seguro e é descartado.
- **Problemas que o grupo apontou:** (1) esperar 20 min não faz sentido quando o escolhido desistiu, porque outros podem estar livres na hora; (2) o limite de 3 era arbitrário (porquê 3 e não 4?); (3) no armazém, o limite era decorativo: o item voltava ao estoque e ganhava mais 3 tentativas no ciclo seguinte. A regra OL2 diz "enquanto o lote for seguro", não "até 3 vezes".
- **Agora (17/11, à tarde):** sem número fixo de tentativas. O doador decide pelo **motivo da falha**:
  - o escolhido desistiu ou não apareceu → **nova tentativa já**;
  - ninguém pôde levar, mas algum estava `ocupado` → **espera 20 min** (o tempo de uma viagem) e tenta de novo, porque é temporário;
  - ninguém pôde levar, todos por motivo permanente (capacidade, sem caixa, viagem longa demais para frio, chegaria vencido) → **desiste já** e cancela a reserva, porque esperar não muda nada e só prenderia o espaço da ONG;
  - frio partido na entrega → descartado; lote vencido → descartado.
  
  O limite passa a ser a **validade do lote**, mais a viabilidade que os próprios resgatadores avaliam: quando nenhum consegue entregar a tempo, todos recusam por motivo permanente e o doador desiste.
- **Testes:** o carro desiste → nova tentativa no mesmo instante, entregue na 2.ª; só bicicletas para um congelado longe → desiste na hora e o abrigo liberta a reserva; todos ocupados → espera e tenta até alguém ficar livre. O cenário de demonstração, com os imprevistos ligados, ficou entre 83% e 100% de resgate (contra 70% sem a regra OL2), e todas as falhas de transporte foram recuperadas.
- **Porquê:** é a leitura literal da regra OL2, sem números arbitrários, e cada decisão tem uma razão que se explica na defesa.

#### Reputação local (regra OL3)

- **Antes:** o doador escolhia sempre o resgatador mais rápido.
- **Agora:** cada doador guarda, só para si, as entregas cumpridas e as falhas de cada resgatador. Reputação = (cumpridas + 1) / (total + 2), que vale 0.5 para quem não se conhece. A escolha é o menor **tempo ÷ reputação**.
- **O que conta:** só o que acontece **depois do compromisso**: entrega confirmada (sobe), desistência, no-show ou frio partido (desce). **Não contam** as recusas ao `cfp` (são legítimas e até evitam desperdício), um `failure` por `ocupado` (concorrência entre dois doadores, não falta de palavra) nem uma recusa na inspeção por outro motivo que não o frio.
- **Teste:** com o carro a desistir sempre, a reputação dele desce (0.5 → 0.33 → 0.25 → 0.2 → 0.17) e as novas tentativas vão para a bicicleta de carga (sobe até 0.8). Os 3 lotes foram entregues.
- **Porquê:** decisão D8 (local, sem troca de testemunhos). A reputação **pondera, mas não exclui**: se o resgatador pouco fiável for o único a propor, continua a ser escolhido, porque é melhor do que perder o lote.

---

## 1.10 Rastreabilidade (requisito → análise)

| Requisito | Elemento da análise Gaia |
|---|---|
| RF01, RF02 | Recursos `Lote[i]`, `Necessidade[r]`; papéis DOADOR, RECEPTOR |
| RF03 | Regra organizacional OS1 (sem visão global); protocolos AnunciarNecessidade, AnunciarOferta |
| RF04 | Papel ORGANIZADOR DE TRANSPORTE; protocolo ContratarResgate |
| RF05, RF10 | Papel EMPARELHADOR (atividade <ins>EscolherDestino</ins>); regra OL4 |
| RF06, RF11, RF14 | Papel ARMAZENADOR; protocolos AnunciarOferta (responde e inicia), TratarImprevisto; recurso `Zona[z]` |
| RF07 | Protocolo TratarImprevisto; regra OL2 |
| RF08, RF12 | Papel VERIFICADOR; regras OS3, OS4, OS5 |
| RF09 | Papel AVALIADOR (conhecimento local `Reputação[self][*]`) |
| RF13 | Papel OPERADOR (desempenhado pelo agente Armazém, D7); atividade interna DistribuirTarefas |
| RNF01 | Regra OS1 |
| RNF05 | Permissões de RECEPTOR; regra OS7 |

## Referências

- Zambonelli, F., Jennings, N. R., & Wooldridge, M. (2003). *Developing Multiagent Systems: The Gaia Methodology*. ACM TOSEM, 12(3), 317–370.
- Bresciani, P. et al. (2004). *Tropos: An Agent-Oriented Software Development Methodology*. AAMAS, 8, 203–236.
- Enunciado do Assignment 1, tópico K.
