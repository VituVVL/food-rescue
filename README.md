# Food Rescue Descentralizado

Sistema multiagente em **SPADE** para resgate e redistribuição de excedentes
alimentares **sem despachante central**. Tópico K do Assignment 1 de
*Introdução aos Sistemas Inteligentes e Autónomos* (FCUP/FEUP, 2026/27).

Metodologia: **Gaia** (Zambonelli, Jennings & Wooldridge, 2003).

**Instalar e correr:** ver [`README.txt`](README.txt) (é o ficheiro de instruções
da entrega). Em resumo: `pip install -r requirements.txt` e depois
`python -m interface` (interface web em http://localhost:8765) ou
`python -m v2.src.main S1` (terminal). **A versão entregue é a v2**; a v1 fica
como linha de base (`python -m v1.src.main S1`).

## Estrutura

| Pasta / ficheiro | Conteúdo | Estado |
|---|---|---|
| [`docs/01-requisitos.md`](docs/01-requisitos.md) | Fase 0: objetivos, atores, RF/RNF, métricas, cenários. §1.9: decisões e histórico de mudanças (antes → agora → porquê) e resultados dos cenários (v1: §1.9.7; v2: §1.9.9) | Final |
| [`docs/02-analise-gaia.md`](docs/02-analise-gaia.md) | Fase 1, análise Gaia: sub-organizações, ambiente, papéis, interações preliminares, regras organizacionais. §2.6: como se resolveu o design | Final (com P1 e P8 da v2) |
| [`docs/03-interacoes-fipa.md`](docs/03-interacoes-fipa.md) | Speech Acts, FIPA-ACL, Contract Net; os nossos protocolos (modelo de interações do design arquitetural) | Final (com P1 e P8 da v2) |
| [`README.txt`](README.txt), `requirements.txt` | Instalação e execução (entrega); dependências com versões | Final |
| `interface/` | Interface web local: correr cenários, mapa animado, resultados, comparação de cenários e página "v1 contra v2" (`python -m interface`) | Final |
| `entrega/` | Os dois pacotes de entrega, para escolher: `v1/` (a v1 entregue, a v2 como experimento) e `v2/` (a v2 entregue, a v1 como linha de base), cada um com a apresentação (`.pptx`, `.pdf` e `.pdf` com as notas do orador) e o ZIP. `v1/original_20-11/` guarda a entrega de 20/11; `fonte_apresentacao/` tem o gerador do deck da v2. Só no repositório (não vai dentro dos ZIP) | Final |
| `v0/` | Protótipo de referência (exploração inicial do SPADE); **não é a implementação final** | Referência |
| [`v1/guia_v1.html`](v1/guia_v1.html) | Modelo v1, feito pelo grupo e mais simples: restaurantes como doadores, **um armazém** com zonas e operadores voluntários, ONGs e abrigos como receptores. Inclui o roteiro até ao código | Análise preliminar |
| [`v1/src/`](v1/src/README.md) | Implementação do grupo, **linha de base**. Fatias 1 a 4: restaurante → ONG → resgatador, armazém com zonas e operadores, reoferta do estoque (FEFO), falhas, nova tentativa, reputação, cenários e métricas. `python -m v1.src.main S1`; `python -m v1.src.experimentos` | Final |
| `v1/resultados/` | Resultados das corridas (um JSON por corrida e `resumo.json` com as médias) | Final |
| [`v2/src/`](v2/src/README.md), `v2/resultados/` | **Versão entregue.** A v1 com as melhorias: distância e equidade na escolha da ONG, poupar veículos grandes, dividir lotes, refrigerados à espera de uma ONG, AnunciarNecessidade (P1), testemunhos (P8), cenário S5 com transbordo. O README tem o antes → agora → porquê, a ablação e os resultados contra a v1. `python -m v2.src.main S1`; `python -m v2.src.experimentos` | Final |

## Processo Gaia (Fig. 6 do artigo) e onde estamos

```mermaid
flowchart LR
    R["0. Requisitos ✅<br/>docs/01"] --> A["1. Análise ✅<br/>ambiente · papéis · interações · regras<br/>docs/02"]
    A --> D1["2. Design arquitetural ✅<br/>coletivo de pares + Contract Net<br/>protocolos P1–P5 · docs/03"]
    D1 --> D2["3. Design detalhado ✅<br/>4 tipos de agente · comportamentos<br/>v1/src/README"]
    D2 --> I["4. Implementação SPADE ✅<br/>Fatias 1–4 · v1/src<br/>melhorias · v2/src"]
    I --> E["5. Avaliação ✅<br/>S1–S5 + S1×2 · v1 contra v2<br/>docs/01 §1.9.7 e §1.9.9"]
```

Todas as fases estão feitas (estado a 21/11). O que cada ponto deixado em
aberto pela análise acabou por ser está em `docs/02-analise-gaia.md` §2.6.

## Entrega

23 de novembro de 2026 (era 20/11; o prazo foi alargado): código, documentação,
relatório de desempenho e apresentação com demo.
