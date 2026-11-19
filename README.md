# Food Rescue Descentralizado

Sistema multiagente em **SPADE** para resgate e redistribuição de excedentes
alimentares **sem despachante central**. Tópico K do Assignment 1 de
*Introdução aos Sistemas Inteligentes e Autónomos* (FCUP/FEUP, 2026/27).

Metodologia: **Gaia** (Zambonelli, Jennings & Wooldridge, 2003).

**Instalar e correr:** ver [`README.txt`](README.txt) (é o ficheiro de instruções
da entrega). Em resumo: `pip install -r requirements.txt` e depois
`python -m interface` (interface web em http://localhost:8765) ou
`python -m v1.src.main S1` (terminal).

## Estrutura

| Pasta / ficheiro | Conteúdo | Estado |
|---|---|---|
| [`docs/01-requisitos.md`](docs/01-requisitos.md) | Fase 0: objetivos, atores, RF/RNF, métricas, cenários. §1.9: decisões e histórico de mudanças (antes → agora → porquê) e resultados dos cenários (§1.9.7) | Final (modelo v1) |
| [`docs/02-analise-gaia.md`](docs/02-analise-gaia.md) | Fase 1, análise Gaia: sub-organizações, ambiente, papéis, interações preliminares, regras organizacionais. §2.6: como se resolveu o design | Final (modelo v1) |
| [`docs/03-interacoes-fipa.md`](docs/03-interacoes-fipa.md) | Speech Acts, FIPA-ACL, Contract Net; os nossos protocolos (modelo de interações do design arquitetural) | Final (modelo v1) |
| [`README.txt`](README.txt), `requirements.txt` | Instalação e execução (entrega); dependências com versões | Final |
| `interface/` | Interface web local: correr cenários, mapa animado, resultados e comparação (`python -m interface`) | Final |
| `v0/` | Protótipo de referência (exploração inicial do SPADE); **não é a implementação final** | Referência |
| [`v1/guia_v1.html`](v1/guia_v1.html) | Modelo v1, feito pelo grupo e mais simples: restaurantes como doadores, **um armazém** com zonas e operadores voluntários, ONGs e abrigos como receptores. Inclui o roteiro até ao código | Análise preliminar |
| [`v1/src/`](v1/src/README.md) | Implementação do grupo. **Fatias 1 a 4 prontas**: restaurante → ONG → resgatador, armazém com zonas e operadores, reoferta do estoque (FEFO), falhas, nova tentativa, reputação, cenários e métricas. `python -m v1.src.main S1`; `python -m v1.src.experimentos` | Final |
| `v1/resultados/` | Resultados das corridas (um JSON por corrida e `resumo.json` com as médias) | Final |

## Processo Gaia (Fig. 6 do artigo) e onde estamos

```mermaid
flowchart LR
    R["0. Requisitos ✅<br/>docs/01"] --> A["1. Análise ✅<br/>ambiente · papéis · interações · regras<br/>docs/02"]
    A --> D1["2. Design arquitetural ✅<br/>coletivo de pares + Contract Net<br/>protocolos P1–P5 · docs/03"]
    D1 --> D2["3. Design detalhado ✅<br/>4 tipos de agente · comportamentos<br/>v1/src/README"]
    D2 --> I["4. Implementação SPADE ✅<br/>Fatias 1–4 · v1/src"]
    I --> E["5. Avaliação ✅<br/>S1–S4 + S1×2 · docs/01 §1.9.7"]
```

Todas as fases estão feitas (estado a 19/11). O que cada ponto deixado em
aberto pela análise acabou por ser está em `docs/02-analise-gaia.md` §2.6.

## Entrega

20 de novembro de 2026: código, documentação, relatório de desempenho e
apresentação com demo.
