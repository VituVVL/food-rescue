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
| G5 | Recuperar de falhas (cancelamentos, ausências, zona do armazém avariada, falta de operadores) | *Hard goal* |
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
| RNF02 | **Robustez:** o sistema continua com cancelamentos de última hora, ausências e falhas do armazém | Taxa de resgate em S3 ≥ 70% da de S1 ⚠️ | Interações, regras |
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
| Comunicação | Mensagens assíncronas; assume-se que não se perdem (ver 1.9.7) |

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

**Como ler as métricas** (o cálculo exato está em `v2/src/registo.py`, função `resumo`; acrescentado a 23/11):

- **Taxa de resgate:** kg que chegaram a uma ONG ou abrigo ÷ kg oferecidos pelos restaurantes. A comida que entra no armazém só conta quando sai para uma ONG.
- **Tempo oferta → entrega:** do momento em que o restaurante gera o lote até a comida chegar a uma ONG, em média sobre todas as partes entregues. Junta as entregas diretas (cerca de 1h30–2h) com as que passam pelo armazém (cerca de 5h, à espera de uma ONG com espaço). O que mais pesa é a capacidade das ONGs, não o transporte: no S1 oferecem-se 335 kg até às 22h, mas as 5 ONGs começam com espaço para 145 kg e libertam 33 kg por hora, à medida que distribuem.
- **Km por kg entregue:** todos os km rodados na noite ÷ kg que chegaram às ONGs. Contam também os km que não levaram comida a ninguém: o resgatador que desiste percorre metade do caminho até à recolha antes de desistir; as viagens que acabam em recusa ou acidente; no S5, o veículo avariado (até meio do caminho) e o que vai fazer o transbordo. As viagens até ao armazém também contam.
- **Equidade (índice de Jain):** J = (x₁ + … + xₙ)² ÷ (n × (x₁² + … + xₙ²)), em que xᵢ são os kg que o receptor *i* recebeu na noite e *n* é o número de receptores. Foi proposto por Jain, Chiu e Hawe (1984) para medir a justiça na partilha de recursos entre os utilizadores de uma rede. Vale 1 se todos recebem o mesmo e 1/n se um só recebe tudo; J = k/n lê-se "como se só k dos n tivessem recebido, em partes iguais". Exemplo: 5 ONGs recebem 100, 100, 100, 100 e 0 kg → 400² ÷ (5 × 40 000) = 0.80, como se 4 das 5 tivessem recebido. Mede igualdade em kg, não em proporção à necessidade (as ONGs pedem de 20 a 40 kg), por isso 1 não é exatamente o ideal.
- **Mensagens por entrega:** todas as mensagens FIPA-ACL da noite, de todos os agentes, ÷ entregas confirmadas (às ONGs e ao armazém). No S1 da v2, cerca de metade são do Contract Net de transporte (cada pedido vai a todos os resgatadores e todos respondem), um quinto são ofertas de comida e um oitavo testemunhos. Sobe com o número de agentes (no S1×2 cada pedido vai a 12 resgatadores) e quando há comida que nunca chega (S2): essa comida continua a gerar ofertas e pedidos até vencer, sem somar entregas.
- **Desperdício por motivo:** cada kg perdido tem um só motivo, pelo sítio onde estava. `validade expirada`: no armazém, em estoque. `validade expirada sem destino`: no restaurante, sem destino (nem as ONGs nem o armazém tinham espaço; na v2, também o refrigerado que esperava por uma ONG). `validade expirada antes do transporte`: no restaurante, com destino, sem resgatador livre. `recusado na entrega: quebra da cadeia de frio`: a caixa térmica falhou na viagem (`PROB_FALHA_CAIXA`, 5% por transporte) e o lote chegou quente; uma viagem longa de mais para o frio nunca chega aqui, porque o resgatador a recusa antes de aceitar.
- **Faltas** (S4): vezes, numa noite, em que o resgatador escolhido aceitou e não apareceu; média sobre as corridas, não percentagem.

## 1.8 Cenários de teste

| Cenário | Descrição | Trade-off que expõe |
|---|---|---|
| **S1: dia normal** | Oferta, resgatadores e operadores equilibrados | Linha de base |
| **S2: pico com escassez** | Muitos lotes ao fim do dia, ~40% dos resgatadores e poucos operadores | O **gargalo do armazém**: lotes à espera de operador, rapidez vs. equidade |
| **S3: falhas em cascata** | 30% de cancelamentos, a zona refrigerada avaria, operador falta | Robustez dos protocolos de realocação; risco de concentrar o frio num só local |
| **S4: participantes pouco fiáveis** | Doadores com rotulagem errada, resgatadores que aceitam e não aparecem | Valor da verificação e da reputação local |

O enunciado pede pelo menos 3 cenários contrastantes. S4 é um extra.

## 1.9 Decisões

> **Fechadas em 13/11/2026.** Linha geral, sugerida pelo professor: primeiro um
> trabalho **simples, mas completo e coerente**; os detalhes só entram depois de o
> ecossistema funcionar. D6, D7 e D8 estão fechadas como se descreve abaixo. As
> outras seguem a proposta. O histórico completo (o que mudou, como era antes,
> como ficou e porquê) está em 1.9.1 a 1.9.9, logo a seguir à tabela.

| # | Questão | Proposta | Alternativa | Porquê a proposta |
|---|---|---|---|---|
| D1 | Espaço | Grelha abstrata 10×10 km | Grafo do Porto | Mais simples de simular e explicar; o foco é a coordenação, não o mapa |
| D2 | Escala | 5 restaurantes, 6 resgatadores, 1 armazém, 4 operadores, 3 ONGs, 2 abrigos | Mais agentes | Corre num portátil com SPADE; depois testar escalabilidade a ×2 (✅ feito a 18/11: cenário S1×2, ver 1.9.7) |
| D3 | Tempo | 1 min simulado = 0,05 s reais (dia de 8 h ≈ 30 s) | Tempo real | Permite várias *seeds* por cenário |
| D4 | Verificação | **Não agentificar**: papel VERIFICADOR desempenhado por quem recebe o lote | Agente Inspetor | Um inspetor central seria um ponto central; ver análise §2.2 |
| D5 | Limites de RNF02 e RNF04 | 70% e 30 min | Outros valores | Valores de referência para discutir no relatório |
| D6 | Do armazém ao receptor, quem transporta | ✅ **Decidido:** um resgatador, via o mesmo `ContratarResgate` (o armazém faz de doador) | O receptor retira por conta própria | Menos código: reaproveita um protocolo |
| D7 | Operadores | ✅ **Decidido:** não são agentes. OPERADOR é um papel desempenhado pelo agente Armazém, com N operadores internos (cada um com as funções que sabe fazer) e uma duração por tarefa | Agentes que pegam tarefas de um quadro (extra, se houver tempo) | Em Gaia, papel ≠ agente. Mantém o gargalo de S2 sem um protocolo a mais |
| D8 | Reputação | ✅ **Decidido:** fica, mas local a cada agente; sem troca de testemunhos (o professor citou-a). **v2:** troca de testemunhos implementada (P8), o que outro doador conta pesa metade (ver 1.9.9) | Troca de testemunhos (extra) | Mantém o modelo pequeno |
| D9 | Autonomia da caixa térmica | ⚠️ Em aberto: hoje é o mesmo `LIMITE_FORA_DO_FRIO_MIN` (60 min) que limita a doca do armazém. Proposta: um valor por veículo (geleira 60 min; carrinha refrigerada sem limite) | Manter um valor único | Mais fiel, e é uma linha por veículo em `config.py` |
| D10 | Como o armazém sabe quando oferecer o estoque | ✅ **v2:** `AnunciarNecessidade` (P1): cada ONG diz ao armazém, de hora a hora, quantos kg tem livres e para que categorias, e o armazém só oferece a quem tem espaço (ver 1.9.9). Na v1 ficou como estava: oferece tudo a cada ciclo e cada ONG decide (recusas repetidas no log) | Manter a oferta periódica | Orientado a eventos, menos mensagens, e implementa um protocolo que já está no modelo |
| D11 | Lotes perdidos por falta de resgatador livre (35 kg no cenário de demonstração) | ✅ **Resolvido (17/11):** nova tentativa, regra OL2 (ver 1.9.6). O mesmo cenário passou a 100% de resgate, com os imprevistos ligados | — | É a regra OL2, já adotada |
| D12 | Como o doador deteta que o resgatador não apareceu | ✅ **Resolvido (18/11):** `ConfirmarColeta` (P4) mínimo. Na proposta, o resgatador diz quando chega à recolha; ao recolher, avisa o doador. Sem aviso até essa hora + 15 min, o doador conclui que não vem e tenta outro (ver 1.9.7) | Manter o prazo longo (3 × a viagem) | Mais realista (o restaurante sabe a que horas devia vir alguém) e implementa um protocolo que já está no modelo |
| D13 | Um lote pode ir para várias ONGs? | ✅ **Sim (18/11, sugestão do Rodrigo).** O restaurante reparte o lote pelas ONGs que propõem (primeiro a que quer mais) e só o que nenhuma quer agora vai para o armazém. O armazém reparte o estoque da mesma forma. O `accept-proposal` leva os kg aceites e a ONG reduz a reserva (ver 1.9.7) | Um lote → uma ONG, o resto ao armazém | O resto ia ao armazém e depois à 2.ª ONG: 3 viagens em vez de 2, e o frio passava pela doca |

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
| 19–20/11 | — | **v2**: as ideias do trabalho futuro, implementadas e testadas contra a v1 (1.9.9) |
| 21/11 | — | O prazo passou para segunda-feira (23/11). A **v2 passa a ser a versão entregue**; a v1 fica como linha de base. Correções finais e ablação (1.9.9) |
| 23/11 | — | Entrega |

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
- **Agora:** dura no máximo `DURACAO_SIMULACAO_MIN` (10 h simuladas ≈ 30 s reais), ou menos se os restaurantes terminarem e o armazém ficar vazio. O relógio simulado começa quando os agentes arrancam (antes incluía os ~10 s de arranque do servidor XMPP). *Mudou de novo a 18/11:* passou a acabar quando todos os lotes estão resolvidos (ver 1.9.7).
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
- **Porquê esta fórmula, e não cumpridas / total:** o +1 e o +2 são uma suavização de Laplace (como se cada resgatador começasse com uma entrega cumprida e uma falhada "imaginárias"). Sem eles, um desconhecido daria 0 / 0 (divisão por zero), uma só falha daria 0 (nunca mais escolhido) e uma só entrega daria 1 (perfeito). Com eles: desconhecido 0.5, 1 falha 0.33, 1 cumprida 0.67. Uma só experiência não decide tudo, e com muitas entregas o valor aproxima-se da fração real. Como nunca chega a 0, a reputação pondera mas nunca exclui. Detalhe e exemplos em `v1/src/README.md`.
- **O que conta:** só o que acontece **depois do compromisso**: entrega confirmada (sobe), desistência, no-show ou frio partido (desce). **Não contam** as recusas ao `cfp` (são legítimas e até evitam desperdício), um `failure` por `ocupado` (concorrência entre dois doadores, não falta de palavra) nem uma recusa na inspeção por outro motivo que não o frio.
- **Teste:** com o carro a desistir sempre, a reputação dele desce (0.5 → 0.33 → 0.25 → 0.2 → 0.17) e as novas tentativas vão para a bicicleta de carga (sobe até 0.8). Os 3 lotes foram entregues.
- **Porquê:** decisão D8 (local, sem troca de testemunhos). A reputação **pondera, mas não exclui**: se o resgatador pouco fiável for o único a propor, continua a ser escolhido, porque é melhor do que perder o lote.

### 1.9.7 Fatia 4, Bloco B: cenários, métricas e resultados (18/11)

#### Cenários e métricas

- **Antes:** havia um só cenário pequeno (1 restaurante, 3 resgatadores, 2 ONGs) e um resumo com 10 números no fim.
- **Agora:** `v1/src/cenarios.py` define S1–S4 à **escala D2** (5 restaurantes, 6 resgatadores, 1 armazém com 4 operadores, 3 ONGs, 2 abrigos). **Todos partem do mesmo mundo base (S1)** e mudam só o que o cenário testa, para a diferença vir dessa mudança. O resumo calcula as métricas do §1.7 e grava-as em JSON. `v1/src/experimentos.py` corre cada cenário 5 vezes e faz a média, porque a seed não reproduz a corrida (§1.9.6). O cenário pequeno ficou como demonstração (`python -m v1.src.main` sem argumentos).
- **Como cada cenário do §1.8 ficou:**
  - **S2:** 6 lotes por restaurante, um a cada 30 min; 2 dos 6 resgatadores (~40%); 2 operadores.
  - **S3:** 30% de desistências depois de aceite; uma avaria tira **80% da capacidade da zona refrigerada** (fica com 40 de 200 kg, desde o início, não a meio, para simplificar); 3 operadores. *Antes (até 18/11) a zona inteira avariava (capacidade 0).* Mudou porque uma avaria total é pouco realista. Porquê 80%: no S1 a zona refrigerada chega a ~55 kg nos picos, por isso com 50% (100 kg) a avaria nem se notaria.
  - **S4:** 2 resgatadores que não aparecem 50% das vezes; 3 lotes de frio mal rotulados (declarados refrigerados, mas já a 10 °C). Há uma variante **S4 sem reputação**, para medir quanto ela vale.
  - **S1-sem-folga e S3-sem-folga (19/11), 10 corridas cada:** o S1 e o S3 só com 4 dos 6 resgatadores (saem o carro2 e a bicicarga1). Servem para testar se, sem folga de transporte, as falhas do S3 se propagam. O S1-sem-folga é a comparação justa: separa o efeito das falhas do efeito de haver menos transporte.
  - **Testes à reputação (19/11), cada um com e sem reputação, 15 corridas:** **S4-longo** (6 lotes por restaurante em vez de 3, para os doadores terem tempo de aprender) e **S4-falha-cara** (o no-show só é detetado 120 min depois da hora da recolha, em vez de 15, perto do que era antes da `ConfirmarColeta`). Foram criados porque o S4 não mostrou diferença com e sem reputação (ver a leitura do S4).
  - **S1×2 (escalabilidade, D2):** o dobro de tudo (10 restaurantes, 12 resgatadores, 2 armazéns com 4 operadores cada, 6 ONGs, 4 abrigos). A metade nova é **um segundo bairro igual ao S1, 10 km ao lado**, e não mais agentes no mesmo mapa: assim a densidade fica a mesma e só cresce o número de agentes (todos se conhecem, nos dois bairros).
- **Métricas adaptadas:** a ocupação das zonas é amostrada a cada 0.5 s reais; a "taxa de recuperação" só conta as falhas **reais** (desistiu, não apareceu), não a concorrência (`ocupado`, que se trata sozinha).

#### Mecanismos novos que os cenários precisavam

- **Verificação na recolha (S4, regra OS3).** Antes, só o destino inspecionava. Agora o resgatador também mede a temperatura **quando recebe o lote** e recusa levar um lote de frio que já vem quente (avisa o doador, que o descarta, sem baixar a reputação do resgatador). Porquê: a OS3 diz que o doador não certifica o próprio alimento, e assim evita-se uma viagem inútil.
- **Reputação que se pode desligar.** `USAR_REPUTACAO = False` faz o doador escolher só pelo tempo. Serve apenas para a comparação do S4.
- **O restaurante volta a oferecer (regra OL1).** Antes, se nenhum destino propunha, o restaurante desistia logo da parte. **Problema que o S3 revelou:** com 5 restaurantes a oferecer ao mesmo tempo, as ONGs reservam os kg na proposta e quem chega depois encontra tudo reservado por instantes. Sem zona refrigerada no armazém, os refrigerados perdiam-se na hora (o S3 dava 18% de resgate numa corrida). Agora, a parte sem destino volta a ser oferecida de 20 em 20 min até o lote vencer. É a mesma lógica da OL2, aplicada ao destino em vez do transporte.

#### Primeira bateria e o que ela mostrou

A primeira bateria (5 corridas por cenário) deu: S1 0.89, S2 0.27, S3 0.33, S4 0.59, S4 sem reputação 0.56. Só o S1 era satisfatório. Ao analisar, o grupo separou o que era **efeito legítimo do cenário** do que eram **defeitos do modelo**, e corrigiu os três defeitos:

1. **Perda de mensagens: retirada.**
   - *Antes:* o S3 perdia 5% das mensagens (estava no §1.8, no G5 e no RNF02, que escrevemos nos requisitos).
   - *Problema:* os protocolos aguentam perdas na negociação (o prazo de resposta resolve), mas não na execução: perder o aviso de entrega fazia descartar comida que tinha chegado (48 kg por corrida). Para resolver seriam precisas confirmações (*acks*) e mensagens idempotentes em todos os passos.
   - *Agora:* assume-se que as mensagens não se perdem; o S3 testa cancelamentos de última hora, a zona avariada e a falta de operador.
   - *Porquê:* o enunciado do tema K pede *perishability, cold chain, last-minute cancellations, volunteer availability, verification and reputation*; não pede perda de mensagens. Foi um acréscimo nosso que custava complexidade sem responder ao tema.
2. **Fim da corrida: quando os lotes estão resolvidos.**
   - *Antes:* a corrida parava aos 600 min (10 h). Os lotes ainda em curso contavam como não resgatados (115 kg por corrida no S2).
   - *Primeira correção (18/11):* a corrida acabava quando todos os lotes estavam resolvidos **e o armazém vazio**, com um teto de 24 h. *Problema:* o armazém ter estoque no fim não é errado (secos e congelados duram dias), e no S2 a "noite" ia até às 16h do dia seguinte, à espera de transporte para lotes que um restaurante real já teria deitado fora.
   - *Agora (fecho da noite):* a noite começa às 18h (minuto 0), quando os restaurantes deixam de vender e libertam o excedente, e **fecha às 04h** (`FECHO_MIN` = 600). A partir do fecho não se lançam nem se esperam transportes novos:
     - o que um restaurante ainda tiver sem destino ou sem resgatador livre é **descartado por ele** ("sobra do dia"), como num restaurante real ao fim do dia (é esse o desperdício que o sistema quer evitar);
     - o que estiver **em viagem termina** (a corrida nunca acaba a meio de uma entrega);
     - o que estiver no armazém **fica em estoque** para o dia seguinte.
     A corrida acaba quando os restaurantes resolveram tudo e nenhum armazém tem receções ou envios em curso. Antes do fecho, se tudo se resolver cedo e o armazém esvaziar, acaba logo. O teto de 24 h fica só como rede de segurança.
   - *Controlo final do estoque (21/11):* *antes*, o operador só controlava o estoque de hora a hora (`CICLO_ESTOQUE_MIN`), por isso um lote que vencesse depois do último controlo ficava, no fim, contado como estoque para o dia seguinte (e como não desperdiçado). *Agora*, no fim da corrida o armazém faz um último controlo (`descartar_vencidos()`) e o que venceu conta como desperdício ("validade expirada"). *Porquê:* foi apontado numa revisão do código. Só acontecia no S4-longo (3 de 15 corridas, 13–15 kg de refrigerados); voltámos a correr o S4-longo e as duas variantes. Nos outros cenários não havia nenhum caso.
   - *Sobras identificadas:* no fim, cada corrida lista o que sobrou: o lote, a categoria, os kg, onde estava, porquê e o que se fez (descartado pelo restaurante, ou em estoque e quanto falta para vencer). Fica no JSON (`sobras`) e no log.
   - *Métrica nova:* `taxa_sem_desperdicio` = 1 − (descartado + perdido) / gerado. A taxa de resgate só conta o que chegou a um receptor; o que fica em estoque não foi resgatado ainda, mas também não foi desperdiçado.
   - *Porquê:* medir o destino de cada lote numa noite real, sem cortar entregas a meio e sem fingir que o restaurante espera indefinidamente.
3. **ConfirmarColeta (P4, D12): no-show detetado na hora.**
   - *Antes:* o doador só esperava pelo resultado final e dava o resgatador como ausente ao fim de 3 × o tempo da viagem (até ~140 min simulados). Os refrigerados venciam nessa espera.
   - *Agora:* na proposta, o resgatador diz quanto tempo leva a chegar à recolha; ao recolher, avisa o doador (`inform` no protocolo `coleta`, com kg e temperatura). Se o aviso não chegar até essa hora + 15 min (`TOLERANCIA_COLETA_MIN`), o doador conclui que não vem e tenta outro. A deteção passou a 20–38 min.
   - *Porquê:* é o que um restaurante real faz (sabe a que horas devia vir alguém) e implementa um protocolo que já estava no modelo.

#### Divisão do lote pelas ONGs (D13, 18/11)

- **Antes:** o restaurante escolhia **uma** ONG (a que aceitava mais kg) e o resto ia para o armazém. Ex.: lote de 10 kg, ONG A quer 8 e ONG B quer 5 → 8 para A, 2 para o armazém, e mais tarde o armazém levava esses 2 kg a B.
- **Problema (apontado pelo Rodrigo):** 3 viagens onde bastavam 2, e os 2 kg passavam pela doca e pela fila dos operadores, o que custa validade aos refrigerados.
- **Agora:** o restaurante reparte o lote pelas ONGs que propõem, pela mesma ordem (quem quer mais primeiro; em empate, a mais perto), até o lote acabar: 8 para A, 2 para B. Só o que nenhuma ONG quer agora vai para o armazém. O `accept-proposal` leva os kg que cabem a cada ONG e, se for menos do que propôs, a ONG reduz a reserva. Não foi preciso mais nada para "diminuir o pedido" da ONG B: ela já calculava o que lhe falta como necessidade − reservado − recebido. *Depois (18/11):* o armazém também reparte cada item pelas ONGs que o querem, em vez de esperar pelo ciclo seguinte para servir a 2.ª ONG.
- **Efeito medido (S1, antes → depois):** resgate 0.92 → 0.91 e entrega direta 0.51 → 0.52, iguais dentro da variação entre corridas; km/kg 1.41 → 1.52 (mais viagens, mais pequenas). Numa corrida vê-se a divisão a funcionar (um refrigerado de 20 kg repartido em 8 + 5 + 4 kg por três ONGs e só 3 kg ao armazém), mas, com esta escala, as ONGs raramente têm espaço livre ao mesmo tempo, por isso o ganho na média é pequeno. **Mantém-se** por ser o comportamento correto (o armazém fica para o que ninguém quer agora), com o custo de mais km.

#### Resultados finais (19/11, modelo final)

Com a D13 (restaurante e armazém), o fecho da noite às 04h e a avaria parcial no S3. Seeds a partir de 1; o S4 e o S4 sem reputação correram 15 vezes (ver a leitura do S4).

| Cenário | Corridas | Resgate (mín–máx) | Sem desperdício | Entrega direta | Descartado kg | dos quais no fecho | Em estoque kg | Oferta → entrega min | Recuperação | km/kg | Jain | Msg/entrega | Utilização operadores | Duração min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 dia normal | 5 | **0.91** (0.82–0.99) | 0.92 | 0.50 | 27 | 0 | 3 | 214 | 1.00 | 1.73 | 0.96 | 39 | 0.12 | 679 |
| S2 pico com escassez | 5 | **0.27** (0.24–0.29) | 0.47 | 0.21 | 341 | 99 | 135 | 277 | 0.90 | 2.04 | 0.83 | 96 | 0.25 | 698 |
| S3 falhas em cascata | 5 | **0.92** (0.89–0.96) | 0.92 | 0.60 | 27 | 0 | 1 | 217 | 0.98 | 1.77 | 0.93 | 49 | 0.15 | 674 |
| S4 pouco fiáveis | 15 | **0.76** (0.73–0.81) | 0.76 | 0.47 | 80 | 0 | 1 | 184 | 0.81 | 1.41 | 0.94 | 52 | 0.08 | 647 |
| S4 sem reputação | 15 | **0.77** (0.74–0.81) | 0.77 | 0.47 | 78 | 0 | 1 | 184 | 0.83 | 1.31 | 0.94 | 55 | 0.08 | 644 |
| S1-sem-folga (4 resgatadores) | 10 | **0.69** (0.56–0.75) | 0.80 | 0.51 | 66 | 5 | 38 | 212 | 0.85 | 1.33 | 0.87 | 71 | 0.09 | 664 |
| S3-sem-folga (4 resgatadores) | 10 | **0.68** (0.57–0.76) | 0.79 | 0.54 | 70 | 8 | 39 | 197 | 0.89 | 1.39 | 0.87 | 78 | 0.09 | 685 |
| S1×2 escalabilidade | 5 | **0.89** (0.85–0.92) | 0.91 | 0.59 | 61 | 0 | 15 | 196 | 1.00 | 2.23 | 0.93 | 75 | 0.09 | 707 |

"Sem desperdício" = 1 − (descartado + perdido) / gerado: conta como não desperdiçado o que chegou a um receptor **e** o que ficou em estoque para o dia seguinte. Os números completos por corrida, incluindo a lista de sobras de cada uma, estão em `v1/resultados/` (o `resumo.json` tem as médias, o mínimo e o máximo de cada métrica e o desperdício por motivo). Nenhuma corrida chegou ao teto de 24 h.

**Atenção à variação:** o S1 vai de 0.82 a 0.99 entre corridas. Num total de 335 kg, um só lote de 15–20 kg vale 5–6 pontos, e basta uma caixa térmica falhar (5%) ou um refrigerado vencer à espera para mudar a média. Por isso diferenças de 2–3 pontos entre cenários, com 5 corridas, **não** são conclusivas.

**Leitura:**

- **S1 (linha de base):** 91% chega a quem precisa. Os 27 kg desperdiçados vêm de refrigerados que vencem à espera de transporte (15 kg), de caixas térmicas que falham (8 kg) e de lotes que vencem depois (5 kg). O km/kg subiu em relação à bateria anterior (1.52 → 1.73) porque, com a D13 também no armazém, há mais viagens pequenas.
- **S2:** com o fecho às 04h, a escassez de transporte mostra-se inteira. Só 27% chega a receptores, 21% fica em estoque no armazém (secos e congelados, para o dia seguinte) e 52% perde-se: ~200 kg vencem à espera de transporte e ~100 kg são sobras que os restaurantes deitam fora no fecho por não haver resgatador livre.
  - **Porque caiu de 0.62 para 0.27:** antes do fecho, a "noite" do S2 ia até às ~16h do dia seguinte (1321 min). Os secos e congelados duram dias e acabavam por ser entregues de manhã e à tarde. Agora a noite acaba às 04h. O que antes era entregue depois disso fica agora em estoque (21%) ou é deitado fora pelo restaurante no fecho (15%): 0.27 + 0.21 + 0.15 ≈ 0.62. **O sistema não piorou: deixou de contar como "noite" um dia inteiro de entregas.** O gargalo **não é o armazém** (utilização dos operadores de 25%), são os **resgatadores**: 2 para 30 lotes. O §1.8 previa o gargalo no armazém; com esta proporção, falta transporte antes de faltar operador.
- **S3:** cumpre o RNF02 com folga (0.92 contra o mínimo de 0.64, 70% de S1) e fica ao nível do S1.
  - **Objetivo do cenário:** testar o RNF02, ou seja, se o sistema continua a funcionar quando **várias falhas acontecem ao mesmo tempo** (desistências de última hora, menos capacidade de frio no armazém, menos operadores). "Em cascata" queria dizer que uma falha agrava a seguinte: as desistências obrigam a novas tentativas, que ocupam resgatadores, que atrasam outros lotes, que vencem.
  - **O que cada falha fez, de facto (S1 → S3, médias de 5 corridas):**
    - **Desistências (30%):** as falhas de transporte passam de 5.4 para 11.4 por corrida, e são todas recuperadas (recuperação 0.98). O resgatador avisa (`failure`) e desiste **antes** de recolher, por isso a comida continua segura no restaurante. O doador tenta logo outro (OL2) e, com 6 resgatadores para 15 lotes, há quase sempre alguém livre. Cada desistência custa minutos, não o lote.
    - **Falta de um operador:** **nenhum impacto mensurável.** A espera no armazém fica igual (10.2 contra 10.2 min) e a utilização dos operadores sobe de 12% para 15%. Com tão pouca utilização, 3 operadores chegam.
    - **Zona refrigerada a 20%:** **muda o caminho, não o resultado.** Entram menos 34 kg por corrida no armazém (161 → 127), que vão direto às ONGs (entrega direta 0.50 → 0.60). Em ~1.4 ocasiões por corrida, nenhum destino tinha espaço e o restaurante voltou a oferecer 20 min depois (OL1). Nada se perdeu por isso: os refrigerados duram 4–6 h e as ONGs libertam espaço entretanto.
  - **Portanto, não houve cascata:** as falhas aconteceram, mas não se propagaram.
  - **E sem folga? Também não (S1-sem-folga e S3-sem-folga, 10 corridas cada).** Com só 4 resgatadores, o resgate cai de 0.91 para 0.69, mas o S3 continua igual ao S1 (0.68 contra 0.69):

    | | 6 resgatadores | 4 resgatadores |
    |---|---|---|
    | Sem falhas (S1) | 0.91 | 0.69 |
    | Com as falhas do S3 | 0.92 | 0.68 |

    Tirar 2 resgatadores custa 22 pontos; as falhas do S3 custam ~0, com e sem folga. A nossa hipótese inicial ("sem folga, as falhas propagam-se") **não se confirmou**. As falhas do S3 são **baratas por natureza**: a desistência é avisada e acontece antes da recolha, por isso o resgatador fica livre logo e a comida continua segura no restaurante. Perde-se tempo, não comida, e o transporte perdido é pouco. Ver a conclusão transversal, abaixo.
- **S4:** os 65 kg mal rotulados são **inaproveitáveis por definição**, e a verificação na recolha apanhou-os todos (3 de 3 em todas as corridas): nenhum chegou a um receptor. O máximo possível é por isso 0.81, e o S4 chega a ~94% desse máximo.
- **Reputação: três testes, 15 corridas cada, com e sem reputação.** Na bateria anterior, com 5 corridas, a reputação tinha dado +4 a +5 pontos; era ruído e corrigimos aqui essa leitura.

  | Teste | Com reputação | Sem reputação | Diferença |
  |---|---|---|---|
  | S4 (3 lotes por restaurante) | 0.76 | 0.77 | nenhuma (erro da média 0.006) |
  | S4-longo (6 lotes por restaurante) | 0.50 | 0.48 | nenhuma (0.46–0.54 contra 0.44–0.53) |
  | S4-falha-cara (no-show detetado 120 min depois) | 0.69 | 0.70 | nenhuma no resgate; **−36 min** do lote gerado à entrega (229 contra 265) |

  - **O mecanismo funciona:** quando há alternativa, os dois resgatadores pouco fiáveis são escolhidos menos (no S4, 22 contra 30 vezes por corrida).
  - **Mas o resultado não muda, por três razões:**
    1. **Muitas vezes não há alternativa.** Em ~1/3 das escolhas no S4, e em mais de metade no S4-longo, o pouco fiável é o **único** a propor: os outros estão ocupados ou não levam o lote (os de 30 kg só cabem em carros). A reputação **pondera mas não exclui** (decisão de desenho), por isso ele é escolhido na mesma.
    2. **Cada falha custa pouco.** As falhas modeladas são todas **antes da recolha**, com a comida segura no restaurante, e a `ConfirmarColeta` deteta-as em 20–38 min. A falha custa tempo, não comida.
    3. **A aprendizagem é local.** Cada doador só aprende com as suas falhas. Mais lotes por doador (S4-longo) não chegaram para mudar isto, porque a carga também aumenta e a alternativa fica ocupada.
  - **O que o S4-falha-cara mostra:** quando a falha é cara, o resgate cai de 0.76 para 0.69. **A `ConfirmarColeta` (deteção rápida) vale ~7 pontos**, e é ela, não a reputação, que protege a comida neste modelo. A reputação só encurta a espera (−36 min).
  - **É um argumento contra a reputação?** Contra a reputação **local**, nesta escala e com estas falhas, sim: é redundante com a deteção rápida. Valeria mais onde a falha custa comida, por exemplo um resgatador que some **depois** de recolher (trabalho futuro, ponto 3), ou com reputação partilhada (D8). Mantém-se no modelo porque o tema a pede e porque muda as escolhas como deve. O resultado medido fica registado tal como é.
- **S1×2 (escalabilidade):** o resgate mantém-se (0.89 contra 0.91, dentro da variação), por isso **o sistema escala em eficácia**. O custo está na coordenação e nas distâncias:
  - mais mensagens por entrega (39 → 75), porque todos falam com todos: cada `cfp` vai a 10 receptores e 12 resgatadores;
  - mais km/kg (1.73 → 2.23), porque cerca de 1/3 das entregas às ONGs atravessam para o outro bairro. A causa é a capacidade: o lote reparte-se pelas ONGs com espaço (D13), e as do próprio bairro enchem. (Uma primeira leitura atribuía-o à distância só desempatar; a v2 mostrou que pesar a distância não muda esta fração, ver §1.9.9.)

#### Conclusão transversal: a capacidade define o teto, os protocolos mantêm o sistema perto dele

Lendo os cenários juntos, há dois fatores **independentes**:

1. **A capacidade de transporte define o teto.** É o que mais mexe no resultado: 6 resgatadores dão 0.91 (S1), 4 dão 0.69 (S1-sem-folga), 2 para o dobro dos lotes dão 0.27 (S2). No S2, os 2 resgatadores andam ocupados a noite inteira (a soma das viagens que aceitam passa as 10 h da noite). Nenhum protocolo cria um carro.
2. **Os protocolos mantêm o sistema perto desse teto quando há falhas.** As falhas do S3 (desistências de última hora, zona refrigerada a 20%, um operador a menos) não custam nada, nem com 6 nem com 4 resgatadores. A razão é **como** o sistema reage, não a folga:
   - a desistência é **avisada** e o doador tenta logo outro (OL2);
   - o no-show é **detetado depressa** (`ConfirmarColeta`): com deteção lenta, o S4 perde 7 pontos (S4-falha-cara);
   - o que fica sem destino **volta a ser oferecido** (OL1): sem esta regra, o S3 deu 18% numa corrida;
   - as falhas acontecem **antes da recolha**, com a comida segura no restaurante. **A falha custa tempo, não comida.**

**Em resumo:** o sistema **aguenta falhas** porque os protocolos as tornam baratas; o que ele **não aguenta é falta de capacidade**, e aí degrada de forma controlada (o que não se entrega fica em estoque ou é identificado como sobra, S2). Para saber se um sistema destes aguenta, olha-se para as duas coisas: se os protocolos recuperam (sim, em todos os cenários) e se o recurso mais escasso, aqui o transporte, chega para a carga.

**Limite deste teste:** todas as falhas modeladas acontecem antes da recolha. Uma falha que custe comida (o resgatador que some depois de recolher, trabalho futuro, ponto 3) seria a que poderia propagar-se de verdade.

#### Trabalho futuro (ideias para uma v2)

Registadas a 18/11, para não ficarem perdidas (detalhe no `ideias.txt` do grupo):

1. **Alocação inteligente de veículos:** quando só um veículo consegue levar um lote grande, reservá-lo para esse lote e passar as outras entregas dele para outros resgatadores; ou, mais simples, dividir um lote grande entre vários resgatadores.
2. **Quanto esperar por uma ONG antes do armazém:** para refrigerados, esperar enquanto a validade restante for maior do que a viagem mais uma margem (ex.: até 1/3 da validade), e só então ir para o armazém. Secos e congelados vão logo.
3. **Resgatador que some depois de recolher:** por conta própria é falha grave (exclusão dos resgatadores); por fator externo (acidente, avaria) tem de avisar, para não ser culpado e para o doador e o destino saberem que a entrega não chega.
4. **Equidade entre ONGs:** cada restaurante guardar quanto já doou a cada ONG e preferir quem recebeu menos (ou escolher pela necessidade relativa), para uma ONG grande não ganhar sempre só por pedir mais.
5. **Distância com peso na escolha do destino:** pontuar kg e distância em conjunto, em vez de a distância só desempatar (no S1×2, cerca de 1/3 das entregas atravessam para o outro bairro).
6. **Reputação partilhada (protocolo `TrocarTestemunho`, D8):** depois de cada entrega cumprida ou falhada, o doador manda um `inform` (protocolo `testemunho`) aos outros doadores que conhece. Cada um guarda o que viu e o que lhe contaram, e junta os dois com menos peso no que lhe contaram (ex.: (cumpridas próprias + 0.5 × cumpridas contadas + 1) / (total próprio + 0.5 × total contado + 2)), porque um doador pode mentir ou enganar-se. Sem central: cada um decide com o que sabe. Não foi feito (~1,5–2 h) porque, nos três testes ao S4, a reputação local não mudou o resultado por razões que a partilha não resolve (o pouco fiável é muitas vezes o único a propor; a falha custa tempo, não comida). Valeria mais junto com falhas que custam comida (ponto 3), ou com uma regra de "esperar por um fiável" quando o único a propor tem reputação baixa e o lote ainda tem tempo.
7. **Avaria a meio da corrida**, em vez de desde o início; D9 e D10, ainda em aberto.

### 1.9.8 Ver os resultados: consola e interface web (19/11)

- **Antes:** cada corrida escrevia uma linha por evento (mais de 1000 linhas no S1, com o nome interno de cada evento) e, no fim, o resumo em JSON. Difícil de ler numa primeira olhada.
- **Agora:**
  - **Consola** (`v1/src/consola.py`): por omissão, só os acontecimentos importantes (lote oferecido, entregue ou guardado, perdido, imprevistos), com a hora simulada (18:00 = minuto 0), e no fim um resumo legível (para onde foi a comida com barras, indicadores, sobras). O registo completo continua disponível com `--detalhe`, e as baterias usam-no nos logs.
  - **Interface web** (`interface/`, `python -m interface` → http://localhost:8765): escolher cenário, seed e parâmetros e correr; ver os acontecimentos em direto; repetição animada da noite no mapa; gráficos dos resultados; comparação dos cenários (e de versões); correr baterias. Inspirada no painel web do SPADE (slide 11 da aula 1), mas focada no problema e não em cada agente.
  - **Página "v1 contra v2"** (23/11, `interface/static/v1-ou-v2.html`). *Antes:* comparar as versões era só a tabela de "Comparar cenários", com uma linha por cenário e versão. *Agora:* uma página própria (ligação na barra lateral): o resgate de todos os cenários nas duas versões, com o mínimo–máximo entre corridas; para cada cenário, os indicadores lado a lado, para onde foi a comida e o desperdício por motivo, com uma leitura; o que vale cada mecanismo da v2 (ablação) e a reputação com o dobro dos veículos. Lê os `resumo.json` das duas versões quando abre; as letras vêm do Google Fonts e, sem internet, ficam as do sistema. *Porquê:* para perceber, cenário a cenário, onde a v2 ganha e porquê, antes de escolher a versão a apresentar.
  - **Lista de cenários em "Simular"** (23/11). *Antes:* cada opção mostrava só os primeiros 60 caracteres da descrição, e as mais longas (S1, S2, S3, S4 e variantes, S5) ficavam cortadas a meio, muitas vezes dentro dos parênteses. *Agora:* a opção mostra a descrição completa. *Porquê:* o texto cortado escondia justamente o que distingue o cenário (por exemplo, "sem carro2 e bicicarga1"). Na mesma altura, o servidor passou a mandar `Cache-Control: no-cache` nas páginas, CSS e JS: *antes*, o navegador guardava o `app.js` antigo e uma correção só aparecia depois de forçar a atualização (Ctrl+F5); *agora*, confirma sempre se o ficheiro mudou.
  - **Tamanho do mapa** (23/11). *Antes:* o mapa ocupava toda a largura do cartão e, sendo quadrado, ficava mais alto do que o ecrã; era preciso fazer scroll para chegar aos controlos (play, relógio, velocidade) e à legenda. *Agora:* a altura do mapa fica limitada ao ecrã menos ~165 px (no mínimo 500 px; com um pequeno scroll, o mapa e o play cabem juntos), centrado na largura, e os ícones e nomes crescem com a escala do mapa (até 1,5x; no S1, 1,24x; o S1×2, com dois bairros, fica como estava). Duas tentativas antes disto deixavam o mapa de um bairro pequeno de mais: guardar espaço também para a legenda (mínimo 320 px) e caber tudo sem scroll (mínimo 440 px); a velocidade está na mesma linha do relógio; o painel "O que está a acontecer" acompanha a altura do mapa; abaixo de 1100 px de largura, os dois ficam um por baixo do outro. *Porquê:* ver o mapa e os controlos ao mesmo tempo, sem scroll.
  - **Escolher a corrida no mapa** (23/11). *Antes:* o mapa mostrava a corrida mais recente (ou a última aberta na tabela de "Simular"), sem forma de trocar ali. *Agora:* no canto do "Mapa da noite" há uma lista com as 5 corridas mais recentes (ou todas, se houver menos), com data, versão, cenário e seed; a que está aberta entra sempre na lista. Trocar de corrida para a repetição e volta às 18:00. *Porquê:* comparar no mapa noites diferentes (por exemplo, a mesma seed na v1 e na v2) sem sair da página.
  - **Velocidade da repetição** (23/11). *Antes:* 5, 20, 40 e 90 min simulados por segundo, com o 5 no fim da lista. *Agora:* 5, 10, 20, 40 e 90, por ordem (40 continua a ser a de partida). *Porquê:* 5 era lento de mais e 20, às vezes, rápido de mais para seguir o que acontece.
  - **Ler os indicadores e as siglas** (23/11). *Antes:* a página "v1 contra v2" mostrava os indicadores (Jain, mensagens por entrega, km por kg, faltas) e as siglas (P1–P8, OL, OS) sem dizer o que eram; no desperdício por motivo, três linhas "validade expirada" pareciam sobrepor-se; a secção dos mecanismos dizia que tudo vinha da ablação, mas a reputação e o transbordo mediram-se noutros cenários; e "Como funciona" chamava OL1 a "nenhum lote esquecido" e OL3 à fórmula da reputação, diferente de `docs/02` §2.5. *Agora:* a página tem uma secção "Siglas e medidas" (cada indicador com a fórmula e um exemplo, a origem do índice de Jain, a reputação e a escolha do resgatador, a pontuação da ONG, P1–P8, OL e OS); o desperdício diz onde a comida estava ("venceu no restaurante, à espera de transporte", "venceu no restaurante, sem destino", "venceu no armazém"…, com o motivo do registo ao passar o rato); cada mecanismo diz onde foi medido, e "poupar veículos grandes" tem um exemplo da conta; a coluna das faltas chama-se "Faltas por noite (média)"; na barra "Para onde foi a comida", a parte que se chamava "Perdido no caminho" passou a "Sem veículo possível (ficou no restaurante)", porque são os kg que nenhum resgatador consegue levar (os perdidos no caminho do S5 estão em "Desperdiçado"); "Como funciona" segue a numeração de `docs/02` (OL1 + OL5, OL3 = inspeção que alimenta a reputação) e diz o que são P, OL e OS. A explicação das métricas também ficou em §1.7. *Porquê:* quem não acompanhou o trabalho (os professores) não tinha como saber de onde vinham estes termos e estas contas.
  - **Aba "Siglas e medidas"** (23/11). *Antes:* o glossário estava só no fim da página "v1 contra v2", com a mesma letra e o mesmo tipo de quadro do resto da página, e parecia mais uma secção de resultados. *Agora:* é também uma aba própria do painel ("Siglas e medidas", depois de "Como funciona"); o conteúdo está num só ficheiro (`interface/static/siglas.html`, estilo em `siglas.css`), que as duas páginas carregam, por isso só se edita num sítio. Fica numa caixa cor de papel, com o texto em letra serifada e as fórmulas em caixa, para se ler como explicação e não como mais uma secção de resultados; as entradas são uma lista em duas colunas, em três grupos (indicadores, como os agentes escolhem, siglas e termos do modelo), com um índice no topo. Uma versão com cada entrada num cartão, com cor por grupo, foi posta de lado: lia-se pior. Ganhou também a lista completa das regras OL1–OL6 e OS1–OS8, os objetivos G0–G7 (o slide 2 citava o "G0" sem que nenhum outro slide os explicasse; saiu de lá), um exemplo da pontuação da ONG e uma ficha sobre o Contract Net. *Porquê:* é a referência para quem não acompanhou o trabalho; deve encontrar-se logo no painel e ler-se como explicação, não como resultado.
  - **`--param NOME=VALOR`** muda um parâmetro de `config.py` só nessa corrida, também nos módulos que o importaram pelo nome (antes, um cenário que mudasse um parâmetro importado assim não tinha efeito nesse módulo).
- **Porquê:** o professor sugeriu uma interface amigável para correr os testes e mudar a configuração. A interface **não faz parte do sistema multiagente**: só lança o mesmo comando do terminal e lê os ficheiros de resultados, por isso não cria nenhuma visão global a que os agentes tenham acesso. Usa só a biblioteca padrão do Python (sem dependências novas) e funciona sem internet.

### 1.9.9 v2: as ideias do trabalho futuro, implementadas; a versão entregue (19–21/11)

- **Antes:** a v1 ficou fechada como entrega, com uma lista de ideias para melhorar (1.9.7, "Trabalho futuro").
- **Agora:** a pasta `v2/` parte do código da v1 e implementa as ideias que podiam melhorar o resultado:
  - distância com peso e equidade na escolha da ONG;
  - poupar os veículos grandes;
  - dividir um lote entre resgatadores;
  - refrigerados que esperam por uma ONG antes do armazém;
  - `AnunciarNecessidade` (P1, D10);
  - reputação partilhada, `TrocarTestemunho` (P8, D8);
  - um cenário novo, **S5**, com imprevistos **depois** da recolha: o veículo avaria a meio do caminho (a comida fica intacta e outro resgatador vai buscá-la onde ele parou, o **transbordo**) ou tem um acidente (a carga perde-se).

  A tabela antes → agora → porquê de cada melhoria está em `v2/src/README.md`. Cada uma tem um interruptor em `v2/src/config.py`; posto a 0 ou `False`, volta ao comportamento da v1.
- **Porquê:** a 19–20/11, a entrega era a v1 (completa e testada) e a v2 entrava como **trabalho futuro já testado**, para substituir a v1 se, com os mesmos cenários, fosse claramente melhor. A 21/11 o prazo passou para segunda-feira (23/11), e a **v2 passou a ser a versão entregue**: com os mesmos cenários e seeds, ganha onde falta transporte e desperdiça menos em todos os cenários, sem piorar nenhum (tabela abaixo). A v1 fica como linha de base.
- **Ficou por fazer:** a avaria da zona a meio da corrida, a autonomia da caixa térmica (D9) e reatribuir entregas já aceites (só se poupa o veículo grande na escolha e se divide o lote).

#### Mudanças depois da primeira bateria da v2 (antes → agora → porquê)

| O quê | Antes | Agora | Porquê |
|---|---|---|---|
| Falhas depois da recolha (S5) | o resgatador podia **sumir** com a comida; era excluído e, com testemunhos, avisavam-se os outros doadores | **avaria** a meio do caminho, com a comida intacta e **transbordo** (outro resgatador vai buscá-la onde o veículo parou; o destino mantém a reserva; o veículo fica parado 1 h); o acidente (carga perdida) fica. Saiu a exclusão | voluntários a ficar com comida doada não é um cenário realista; uma avaria é, e testa a recuperação quando a falha apanha a comida a meio |
| Avaria e reputação | (numa versão intermédia, a avaria contava como falha para a reputação) | nem a avaria nem o acidente contam | o resgatador avisou, e numa noite um veículo não avaria vezes suficientes para isso dizer algo sobre ele |
| Equidade | − 0,5 × kg que **este** doador já deu à ONG | − 0,5 × kg que a ONG já recebeu esta noite, de **todos** os doadores; a ONG di-lo na proposta | cada restaurante só via a sua parte: era puxado para ONGs a quem ainda não tinha dado, mesmo que estivessem bem servidas por outros, e no S2 a equidade piorava (Jain 0.83 → 0.75) |
| Cancelar uma parte | o `cancel` libertava a reserva **toda** do lote no destino; o destino também gastava a reserva de uma parte **antes** de a inspecionar | o `cancel` leva os kg da parte que falhou e o destino só liberta esses; a reserva só se gasta quando a parte é **aceite** | com o lote dividido entre resgatadores, se a 1.ª parte falhava, a 2.ª chegava, boa, e era recusada ("kg acima do reservado", "lote sem reserva"). A necessidade da ONG não muda: os kg libertados voltam a estar livres para outra oferta |
| Testemunhos no S4 sem reputação | ligados | desligados; novo cenário **S4 sem testemunhos** (reputação só local) | sem reputação os testemunhos não servem para nada; o cenário novo separa o valor de partilhar do valor de ter reputação |

**Afinação dos pesos da distância e da equidade** (S1×2 e S2, 3 corridas por combinação; distância 2, 4 ou 10 kg por km, equidade 0, 0.5 ou 1): ficou **distância 2 e equidade 0.5**, a melhor combinação no S2 (resgate 0.34). No S1×2, nenhuma combinação muda a fração de entregas que atravessam para o outro bairro (~1/3, mesmo com a distância a valer 10 kg por km).

**Correção de uma leitura da v1:** atribuímos essa fração (escrita como "~38%") à distância só desempatar. Medida de novo nos logs, é ~35% das entregas às ONGs (por número; ~25% por kg), igual na v1 e na v2. A causa é a **capacidade**: o lote reparte-se pelas ONGs com espaço (D13), e as do próprio bairro enchem. Também não houve o aumento para "~45%" que uma primeira análise da v2 indicava; essa conclusão ("equidade e distância anulam-se") foi retirada.

#### Correções finais, antes de a v2 passar a versão entregue (21/11)

- **Tempo fora do frio no transbordo.**
  - *Antes:* o 2.º resgatador contava o tempo fora do frio a partir de zero, como se o lote acabasse de sair do frio.
  - *Agora:* o veículo avariado diz no `failure` a que horas recolheu o lote, e o 2.º resgatador conta desde essa hora (viagem até à avaria, espera e a sua viagem). Se o total passa dos 60 min, ou a validade acaba antes de alguém chegar, ninguém aceita e o lote perde-se ("perdido no caminho: avaria, transbordo impossível"). O fecho às 04h já não interrompe um transbordo: é uma entrega em curso e termina.
  - *Porquê:* era uma falha (a comida ficava mais tempo fora do frio do que a regra OS4 permite). O S5 desce de 0.90 para 0.82; o número novo é o honesto.
- **Ordem de arranque dos agentes.**
  - *Antes:* as ONGs arrancavam antes do armazém e saltavam o 1.º anúncio de necessidade, contando que o arranque coubesse em 1 h simulada (3 s reais).
  - *Agora:* os armazéns arrancam antes das ONGs.
  - *Porquê:* com 17 ou mais agentes, o arranque demora mais do que 3 s, e o 2.º anúncio também chegava antes de o armazém estar a ouvir ("No behaviour matched" nos logs do S1 e do S1×2; no S2, com menos agentes, nunca). Na bateria final, nenhuma mensagem perdida.
- **Divisão repetida do mesmo lote.**
  - *Antes:* se uma parte já dividida voltava a dividir-se (uma falta a meio), o resto novo substituía o anterior.
  - *Agora:* os restos acumulam-se.
  - *Porquê:* perdiam-se kg e ficava uma reserva presa na ONG (S4-sem-testemunhos, seed 12: 5 kg).
- **Controlo final do estoque** (nas duas versões): ver 1.9.7, "Fim da corrida".
- **Equidade: desligada e ligada de novo.**
  - *Antes:* a ablação (abaixo, 5 corridas) sugeria que, sem equidade, o S2 subia (0.32 → 0.34). Desligámo-la (`PESO_EQUIDADE` = 0) e corremos a bateria toda.
  - *Agora:* ligada outra vez (0.5).
  - *Porquê:* sem ela, o resgate ficou igual em todos os cenários, o ganho no S2 não se repetiu (0.32), e o Jain caiu para o nível da v1 (S1 0.96 → 0.94, S1-sem-folga 0.93 → 0.87, S4 0.96 → 0.93, S1×2 0.97 → 0.94). No S2, com 5 corridas, o Jain variava demasiado (0.59 a 0.91) para concluir; com 15 corridas com e sem equidade: resgate 0.33 contra 0.32 (igual) e Jain 0.88 contra 0.78. A equidade melhora a distribuição em todos os cenários, sem custar comida.

#### Resultados (v1 contra v2, código final, mesmas seeds; médias, mínimo–máximo do resgate)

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

**Leitura:**

- **A v2 ganha onde falta transporte.** Sem folga (4 resgatadores): S1 0.69 → **0.78** e S3 0.68 → **0.76**, sem sobreposição entre corridas; no S2, 0.27 → **0.33** (0.29–0.37 contra 0.24–0.29, 15 corridas na v2). Os lotes grandes deixam de esperar por um carro: dividem-se entre os veículos livres.
- **Com folga, o resgate fica igual (ou sobe pouco), mas o desperdício cai:** S1 27 → 21 kg, S3 27 → 16 kg, S1×2 61 → 32 kg. Entra menos comida no armazém (S1 161 → 88 kg), porque os refrigerados esperam por uma ONG e a comida vai mais vezes direta.
- **A equidade fica igual ou melhora em todos os cenários** (Jain 0.96–0.97 em S1, S3, S4 e S1×2; sem folga 0.87 → 0.93; S2 0.83 → 0.88, com 15 corridas, porque com 5 variava de 0.59 a 0.86).
- **Custo: mais km por kg** (S1 1.73 → 1.78, sem folga 1.33 → 1.73). Cada viagem leva menos, porque os lotes se dividem entre veículos e a bicicleta leva o que lhe cabe. No S2, onde a distância pesa mais, desce.
- **Custo: mais mensagens por entrega** onde há folga (S1 39 → 46), quase todas dos testemunhos: cada avaliação de um resgatador vai aos outros doadores (~6 mensagens por entrega no S1). As rondas de contratação até descem, e muito sem folga (71 → 54 no total), porque se divide o lote em vez de esperar por um carro.
- **Reputação partilhada no S4: sem efeito no resgate** (0.76 nas três variantes). As razões da v1 mantêm-se: as falhas do S4 são antes da recolha e custam tempo, não comida, e o pouco fiável é muitas vezes o único disponível. O teste seguinte (S4-mais-transporte) dá-lhe alternativas.
- **Teto do S4: 0.81.** Os 65 kg mal rotulados perdem-se sempre (a verificação trava-os na recolha ou na entrega), com ou sem reputação. O resgate fica entre 0.65 e 0.81 em todas as variantes e não tem margem para mostrar a reputação. O que ela pode mudar são as **faltas** (resgatador que não aparece) e o tempo até à entrega.

#### Ablação: o que vale cada mecanismo (21/11)

- **Antes:** a comparação v1 contra v2 liga todos os mecanismos ao mesmo tempo, e não diz qual deles traz o ganho.
- **Agora:** desliga-se **um** de cada vez (`--param`, 5 corridas por linha) nos dois cenários onde falta transporte. A ablação correu antes das três primeiras correções finais (frio no transbordo, arranque, divisão repetida), que não mexem nestes mecanismos; a linha "v2 completa" é a da bateria final.
- **Porquê:** para saber o que dá resultado e o que só custa código e mensagens.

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

Diferenças de resgate abaixo de ~0.03 estão dentro da variação entre corridas (o erro da média é ~0.01–0.02). No S2, as linhas de 5 corridas comparam-se com uma v2 completa de 15; com só 5 corridas, essa mesma v2 completa deu 0.29 e Jain 0.69, por isso no S2 só contam as diferenças grandes.

- **Dividir o lote entre resgatadores** é o que mais vale: sem ele, o resgate cai para perto da v1 (S1-sem-folga 0.78 → 0.71; S2 0.33 → 0.27) e as mensagens sobem (54 → 78 por entrega no S1-sem-folga), porque o lote grande fica a ser recontratado à espera de um carro.
- **Refrigerados à espera de uma ONG** cortam o desperdício: sem eles, o S1-sem-folga desperdiça 75 kg em vez de 51 e mete 124 kg no armazém em vez de 81.
- **Distância:** menos km por kg (S1-sem-folga 1.79 → 1.73; S2 1.79 → 1.59). No resgate, sem efeito no S1-sem-folga; no S2, 0.29 contra 0.33, no limite da variação.
- **Equidade:** não muda o resgate e sobe o Jain em todos os cenários (no S2, com 15 corridas, 0.78 → 0.88; ver "Correções finais"). O "ganho" de resgate sem ela no S2 (0.34) era variação entre corridas.
- **Poupar veículos grandes** e **AnunciarNecessidade:** sem efeito mensurável no resgate (S1-sem-folga igual; S2 0.30 contra 0.33, no limite da variação). O primeiro deixou de fazer falta quando os lotes passaram a dividir-se; o segundo, porque o armazém já só oferecia o estoque de hora a hora e os anúncios também custam mensagens. Ficam: não custam comida, e o P1 é um protocolo do modelo.

#### S4-mais-transporte: a reputação quando há alternativa (só v2)

- **Antes:** no S4, a reputação (local ou partilhada) não mudou o resultado, e explicámos isso com "falta alternativa, não informação": o doador sabe que o carro2 falha, mas muitas vezes não há outro livre.
- **Agora:** um cenário novo testa essa explicação. É o S4 com o dobro dos veículos: cada um ganha um gémeo no mesmo sítio, com a mesma fiabilidade. Ficam 12 veículos, 4 deles pouco fiáveis (a mesma proporção do S4), e o doador tem quase sempre por onde escolher. Nenhuma regra muda, nas três variantes (sem reputação, só local, partilhada).
- **Porquê:** para ver se a reputação funciona quando o doador pode de facto evitar quem falha.

| Variante (15 corridas cada) | Escolhas para os pouco fiáveis | Faltas por corrida (± erro da média) | Resgate (mín–máx) | Oferta → entrega min | Msg/entrega |
|---|---|---|---|---|---|
| S4 sem reputação | 53% | 22.3 ± 1.8 | 0.76 (0.73–0.81) | 190 | 56 |
| S4, reputação só local | 48% | 19.7 ± 1.2 | 0.76 (0.65–0.80) | 188 | 54 |
| S4, reputação partilhada | 46% | 19.5 ± 1.6 | 0.76 (0.72–0.80) | 190 | 65 |
| S4-mais-transporte sem reputação | 47% | 18.4 ± 1.4 | 0.78 (0.76–0.81) | 165 | 88 |
| S4-mais-transporte, reputação só local | 39% | 14.8 ± 1.2 | 0.79 (0.77–0.81) | 166 | 81 |
| S4-mais-transporte, reputação partilhada | **28%** | **10.3 ± 0.8** | 0.79 (0.76–0.81) | 154 | 86 |

"Escolhas para os pouco fiáveis" conta todas as escolhas de resgatador (cada parte e cada nova tentativa); "faltas" são as vezes em que o escolhido não apareceu (`ConfirmarColeta`). Os 4 pouco fiáveis são 1/3 dos veículos nos dois cenários.

- **Com alternativa, a reputação funciona.** As faltas caem 20% com a reputação só local (18.4 → 14.8 por corrida) e 44% com a partilhada (→ 10.3). No S4, com 6 veículos, a queda é de 12–13% (22.3 → 19.7 e 19.5), perto da variação entre corridas.
- **Partilhar passa a valer.** Com alternativas, aprender também com as falhas que os outros doadores viram evita mais 4.5 faltas por corrida (14.8 → 10.3). No S4 original, local e partilhada dão o mesmo (19.7 e 19.5).
- **O resgate não muda** (0.78–0.79 nas três variantes, perto do teto de 0.81). Uma falta custa tempo, não comida, e com 12 veículos o lote é recontratado logo. O que sobe o resgate (0.76 → 0.79) e encurta a entrega (~190 → ~155–166 min) é haver mais transporte, com ou sem reputação.
- **Conclusão:** a explicação confirma-se. A reputação faz o que deve, evita quem falha e, partilhada, aprende mais depressa, mas só quando há alternativa. Neste modelo, o ganho aparece nas faltas e não na comida, porque a falta é detetada a tempo e custa pouco.

#### S5: imprevistos depois da recolha (só v2)

Dois veículos (carro2 e bicicarga1) avariam a meio do caminho 30% das vezes; todos têm 2% de acidentes.

| Variante (10 corridas cada) | Resgate (mín–máx) | Sem desperdício | Desperdiçado kg | Perdido em avarias kg | Perdido em acidentes kg | Oferta → entrega min |
|---|---|---|---|---|---|---|
| S5: com transbordo | **0.82** (0.74–0.89) | 0.85 | **50** | 10 | 7 | 180 |
| S5 sem transbordo | 0.78 (0.69–0.83) | 0.80 | 68 | 43 | 9 | 157 |

- **O transbordo recupera 3 em cada 4 avarias.** Houve 49 avarias em 10 corridas (~5 por corrida); 37 foram recuperadas por outro resgatador. As outras 12 perderam-se porque o tempo fora do frio, contado desde a primeira recolha, ou a validade já não davam tempo a ninguém. Sem transbordo, cada avaria perde a carga: 43 kg por corrida, contra 10.
- **Vale ~4 pontos de resgate** (0.78 → 0.82), menos do que os 33 kg poupados nas avarias: os transbordos ocupam veículos, e vence mais comida no restaurante à espera de transporte (19 contra 9 kg por corrida). Antes da correção do tempo fora do frio, valia 10 pontos (0.80 → 0.90), à custa de entregas que violavam a regra do frio.
- **Custo: tempo.** A comida de um transbordo chega mais tarde (oferta → entrega 180 contra 157 min; sem transbordo, essa comida nem chega, por isso não entra na média).
- **Os acidentes custam 7–9 kg por corrida** nas duas variantes: são azar, e nenhum protocolo os evita.
- **Confirma a conclusão da v1 noutra forma:** a falha passa a apanhar a comida a meio do caminho e, mesmo assim, o protocolo certo (avisar e ir buscar) volta a torná-la, na maioria das vezes, uma falha que custa tempo, não comida. Quando a comida é de frio e já viajou muito, não há protocolo que a salve.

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
- Jain, R., Chiu, D.-M., & Hawe, W. (1984). *A Quantitative Measure of Fairness and Discrimination for Resource Allocation in Shared Computer Systems*. DEC Research Report TR-301.
- Enunciado do Assignment 1, tópico K.
