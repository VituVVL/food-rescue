"""
Cenários de teste do relatório (docs/01-requisitos.md §1.8), à escala D2:
5 restaurantes, 6 resgatadores, 1 armazém com 4 operadores, 3 ONGs e 2 abrigos.

    python -m v2.src.main S1            (um cenário, uma corrida)
    python -m v2.src.experimentos       (todos os cenários, várias corridas, média)

Todos partem do mesmo mundo base (S1) e mudam SÓ o que o cenário testa. Assim a
diferença nos números vem dessa mudança e não de outro mapa.

Cada cenário é um dicionário com as listas do mundo (restaurantes, resgatadores,
ongs, armazens) e, opcionalmente, "parametros": valores de config.py que mudam
nesse cenário (ex.: PROB_DESISTE).
"""
from __future__ import annotations

import copy

DIA = 24 * 60
H = 60

# =============================================================================
# S1: dia normal (linha de base)
# =============================================================================
# Lotes de cada restaurante: categorias e validades variadas, um de 80 em 80 min.
_LOTES = {
    "restaurante1": [("seco", 30, 3 * DIA), ("refrigerado", 20, 6 * H), ("congelado", 25, 7 * DIA)],
    "restaurante2": [("refrigerado", 15, 5 * H), ("seco", 25, 3 * DIA), ("refrigerado", 20, 4 * H)],
    "restaurante3": [("congelado", 30, 7 * DIA), ("seco", 20, 3 * DIA), ("refrigerado", 15, 6 * H)],
    "restaurante4": [("seco", 35, 3 * DIA), ("refrigerado", 20, 4 * H), ("congelado", 20, 7 * DIA)],
    "restaurante5": [("refrigerado", 25, 6 * H), ("seco", 20, 3 * DIA), ("congelado", 15, 7 * DIA)],
}


def _lotes(lista):
    return [{"categoria": c, "kg": kg, "validade_min": v} for c, kg, v in lista]


_POS_RESTAURANTES = {"restaurante1": (1, 2), "restaurante2": (2, 8), "restaurante3": (5, 1),
                     "restaurante4": (8, 3), "restaurante5": (4, 5)}

S1 = {
    "descricao": "Dia normal: oferta, resgatadores e operadores equilibrados (linha de base)",
    "restaurantes": [{"nome": n, "pos": p, "lotes": _lotes(_LOTES[n]), "pausa_s": 4.0}
                     for n, p in _POS_RESTAURANTES.items()],
    # 2 carros com caixa, 2 bicicletas de carga com caixa, 2 bicicletas simples.
    "resgatadores": [
        {"nome": "carro1", "pos": (3, 3), "capacidade_kg": 60, "caixa_termica": True, "velocidade_km_min": 0.5},
        {"nome": "carro2", "pos": (7, 7), "capacidade_kg": 60, "caixa_termica": True, "velocidade_km_min": 0.5},
        {"nome": "bicicarga1", "pos": (2, 6), "capacidade_kg": 25, "caixa_termica": True, "velocidade_km_min": 0.25},
        {"nome": "bicicarga2", "pos": (7, 3), "capacidade_kg": 25, "caixa_termica": True, "velocidade_km_min": 0.25},
        {"nome": "bici1", "pos": (4, 8), "capacidade_kg": 15, "caixa_termica": False, "velocidade_km_min": 0.25},
        {"nome": "bici2", "pos": (6, 2), "capacidade_kg": 15, "caixa_termica": False, "velocidade_km_min": 0.25},
    ],
    # 3 ONGs (volumes maiores) e 2 abrigos (menos volume, mais perecíveis).
    "ongs": [
        {"nome": "ong1", "pos": (8, 7), "categorias": {"seco", "refrigerado"}, "necessidade_kg": 40, "consumo_kg_h": 10},
        {"nome": "ong2", "pos": (2, 6), "categorias": {"seco", "refrigerado"}, "necessidade_kg": 30, "consumo_kg_h": 8},
        {"nome": "ong3", "pos": (7, 1), "categorias": {"seco", "refrigerado", "congelado"}, "necessidade_kg": 30, "consumo_kg_h": 6},
        {"nome": "abrigo1", "pos": (9, 9), "categorias": {"seco", "congelado"}, "necessidade_kg": 25, "consumo_kg_h": 5},
        {"nome": "abrigo2", "pos": (1, 9), "categorias": {"refrigerado", "congelado"}, "necessidade_kg": 20, "consumo_kg_h": 4},
    ],
    "armazens": [
        {"nome": "armazem1", "pos": (5, 5),
         "zonas": {"seco": 500, "refrigerado": 200, "congelado": 100},
         "operadores": [
             {"nome": "op1", "funcoes": {"receber", "controlar"}},
             {"nome": "op2", "funcoes": {"preparar"}},
             {"nome": "op3", "funcoes": {"receber", "preparar"}},
             {"nome": "op4", "funcoes": {"receber", "controlar", "preparar"}},
         ]},
    ],
    "parametros": {},
}


def _variante(base: dict, descricao: str, **mudancas) -> dict:
    c = copy.deepcopy(base)
    c["descricao"] = descricao
    c.update(mudancas)
    return c


# =============================================================================
# S2: pico com escassez -> o gargalo do armazém
# =============================================================================
# Cada restaurante despeja 6 lotes seguidos (um a cada 30 min), só ~40% dos
# resgatadores estão disponíveis (2 de 6) e o armazém tem só 2 operadores.
_PICO = [("seco", 30, 3 * DIA), ("refrigerado", 20, 5 * H), ("congelado", 20, 7 * DIA),
         ("refrigerado", 15, 4 * H), ("seco", 25, 3 * DIA), ("refrigerado", 20, 6 * H)]
S2 = _variante(
    S1, "Pico com escassez: 6 lotes seguidos por restaurante, 2 de 6 resgatadores, 2 operadores",
    restaurantes=[{"nome": n, "pos": p, "lotes": _lotes(_PICO), "pausa_s": 1.5}
                  for n, p in _POS_RESTAURANTES.items()],
    resgatadores=[r for r in copy.deepcopy(S1["resgatadores"]) if r["nome"] in ("carro1", "bicicarga2")],
)
S2["armazens"][0]["operadores"] = [
    {"nome": "op1", "funcoes": {"receber", "controlar"}},
    {"nome": "op2", "funcoes": {"preparar"}},
]

# =============================================================================
# S3: falhas em cascata -> robustez dos protocolos
# =============================================================================
# 30% dos transportes aceites são cancelados à última hora (o resgatador
# desiste), uma avaria tira 80% da capacidade da zona refrigerada (fica com 40
# de 200 kg) e falta um operador. Porquê 80%: no S1 a zona refrigerada chega a
# ~55 kg nos picos; com 50% (100 kg) a avaria nem se notaria.
AVARIA_REFRIGERADO = 0.8
S3 = _variante(S1, "Falhas em cascata: 30% desistências, 80% da zona refrigerada avariada, "
                   "falta 1 operador",
               parametros={"PROB_DESISTE": 0.30})
S3["armazens"][0]["zonas"]["refrigerado"] = round(
    S1["armazens"][0]["zonas"]["refrigerado"] * (1 - AVARIA_REFRIGERADO))
S3["armazens"][0]["operadores"] = S3["armazens"][0]["operadores"][:3]

# =============================================================================
# S4: participantes pouco fiáveis -> valor da verificação e da reputação
# =============================================================================
# Dois resgatadores aceitam e não aparecem metade das vezes. Três lotes de frio
# estão mal rotulados: o restaurante diz "refrigerado", mas já estão a 10 °C.
S4 = _variante(S1, "Pouco fiáveis: 2 resgatadores faltam 50% das vezes, 3 lotes mal rotulados")
for r in S4["resgatadores"]:
    if r["nome"] in ("carro2", "bicicarga1"):
        r["prob_nao_aparece"] = 0.5
for nome, i in (("restaurante1", 1), ("restaurante2", 2), ("restaurante5", 0)):
    rest = next(r for r in S4["restaurantes"] if r["nome"] == nome)
    rest["lotes"][i]["temperatura_real_c"] = 10

# S4 sem reputação: igual ao S4, mas o doador escolhe só pelo tempo proposto.
# A diferença entre os dois mostra quanto vale a reputação local (OL3).
S4_SEM_REPUTACAO = _variante(S4, "Igual ao S4, mas sem reputação (escolha só pelo tempo)",
                             parametros={"USAR_REPUTACAO": False, "TROCAR_TESTEMUNHOS": False})
# v2: S4 com reputação só local (sem TrocarTestemunho). A diferença para o S4
# mostra quanto vale partilhar a reputação.
S4_SEM_TESTEMUNHOS = _variante(S4, "Igual ao S4, mas sem partilhar testemunhos (reputação só local)",
                               parametros={"TROCAR_TESTEMUNHOS": False})

# S3-sem-folga: as mesmas falhas do S3, mas só com 4 dos 6 resgatadores (saem o
# carro2 e a bicicarga1: fica um carro, uma bicicleta de carga e as duas
# bicicletas simples). Testa a conclusão "robustez = protocolos + folga": com
# folga, o S3 fica igual ao S1; sem folga, as falhas propagam-se (cascata)?
# O S1-sem-folga (S1 com os mesmos 4 resgatadores) é a comparação justa: separa o
# efeito das falhas do efeito de haver menos transporte.
_MENOS_TRANSPORTE = ("carro2", "bicicarga1")
S1_SEM_FOLGA = _variante(S1, "S1 com só 4 de 6 resgatadores (sem carro2 e bicicarga1)",
                         resgatadores=[r for r in copy.deepcopy(S1["resgatadores"])
                                       if r["nome"] not in _MENOS_TRANSPORTE])
S3_SEM_FOLGA = _variante(S3, "S3 com só 4 de 6 resgatadores (sem carro2 e bicicarga1)",
                         resgatadores=copy.deepcopy(S1_SEM_FOLGA["resgatadores"]))

# S4-longo: igual ao S4, mas cada restaurante dá o dobro dos lotes (os seus 3,
# duas vezes; o último sai às ~02h). Serve para testar PORQUÊ a reputação local
# não mudou o S4: com 3 lotes, cada doador aprende tarde demais. Com 6, tem
# tempo de usar o que aprendeu?
S4_LONGO = _variante(S4, "Igual ao S4, mas 6 lotes por restaurante (mais tempo para a reputação aprender)")
for r in S4_LONGO["restaurantes"]:
    r["lotes"] = r["lotes"] + copy.deepcopy(r["lotes"])
S4_LONGO_SEM_REPUTACAO = _variante(S4_LONGO, "Igual ao S4-longo, mas sem reputação",
                                   parametros={"USAR_REPUTACAO": False})

# S4-falha-cara: igual ao S4, mas o no-show demora a ser detetado (tolerância de
# 120 min em vez de 15, perto do que era antes da ConfirmarColeta). Testa a
# hipótese de que a reputação só vale quando cada falha custa caro.
S4_FALHA_CARA = _variante(S4, "Igual ao S4, mas o no-show só é detetado 120 min depois da hora da recolha",
                          parametros={"TOLERANCIA_COLETA_MIN": 120})
S4_FALHA_CARA_SEM_REPUTACAO = _variante(S4_FALHA_CARA, "Igual ao S4-falha-cara, mas sem reputação",
                                        parametros={"TOLERANCIA_COLETA_MIN": 120, "USAR_REPUTACAO": False})

# =============================================================================
# S1x2: escalabilidade (D2: "depois testar escalabilidade a ×2")
# =============================================================================
# O dobro de tudo: 10 restaurantes, 12 resgatadores, 2 armazéns (4 operadores
# cada), 6 ONGs e 4 abrigos. A metade nova é um segundo bairro igual ao S1, 10 km
# a leste, (x, y) -> (x + 10, y): a densidade fica a mesma, só cresce o número de
# agentes (todos se conhecem, nos dois bairros). Se a taxa de resgate se mantiver,
# o sistema escala; as mensagens por entrega mostram quanto custa coordenar mais.
def _bairro2(pos):
    return (pos[0] + 10, pos[1])


def _renomear(nome: str, n: int) -> str:
    base = nome.rstrip("0123456789")
    return f"{base}{int(nome[len(base):]) + n}"


S1x2 = _variante(S1, "Escalabilidade: o dobro do S1 (um segundo bairro igual)")
S1x2["restaurantes"] += [{**copy.deepcopy(r), "nome": _renomear(r["nome"], 5), "pos": _bairro2(r["pos"])}
                         for r in S1["restaurantes"]]
S1x2["resgatadores"] += [{**r, "nome": _renomear(r["nome"], 2), "pos": _bairro2(r["pos"])}
                         for r in S1["resgatadores"]]
S1x2["ongs"] += [{**o, "nome": _renomear(o["nome"], 3 if o["nome"].startswith("ong") else 2),
                  "pos": _bairro2(o["pos"])} for o in S1["ongs"]]
S1x2["armazens"] += [{**copy.deepcopy(S1["armazens"][0]), "nome": "armazem2", "pos": _bairro2(S1["armazens"][0]["pos"])}]

# =============================================================================
# S4-mais-transporte (v2): a reputação funciona quando há alternativa?
# =============================================================================
# No S4, a reputação (local ou partilhada) não mudou nada, e a explicação foi
# "falta alternativa, não informação": quando o doador sabe que o carro2 falha,
# muitas vezes não há outro livre. Aqui o S4 tem o dobro dos veículos: cada um
# ganha um gémeo no mesmo sítio (carro3, ..., bici4), com a mesma fiabilidade.
# Ficam 12 resgatadores, 4 pouco fiáveis (a mesma proporção do S4), e o doador
# tem quase sempre por onde escolher.
S4_MAIS_TRANSPORTE = _variante(S4, "S4 com o dobro dos veículos (12, 4 pouco fiáveis): há quase sempre alternativa")
S4_MAIS_TRANSPORTE["resgatadores"] += [{**r, "nome": _renomear(r["nome"], 2)} for r in S4["resgatadores"]]
S4_MAIS_TRANSPORTE_SEM_TESTEMUNHOS = _variante(
    S4_MAIS_TRANSPORTE, "Igual ao S4-mais-transporte, mas com reputação só local",
    parametros={"TROCAR_TESTEMUNHOS": False})
S4_MAIS_TRANSPORTE_SEM_REPUTACAO = _variante(
    S4_MAIS_TRANSPORTE, "Igual ao S4-mais-transporte, mas sem reputação",
    parametros={"USAR_REPUTACAO": False, "TROCAR_TESTEMUNHOS": False})

# =============================================================================
# S5 (v2): imprevistos DEPOIS da recolha -> quando a falha apanha a comida a meio
# =============================================================================
# Na v1, todas as falhas eram antes da recolha (a comida ficava segura no
# restaurante). Aqui, dois veículos (carro2 e bicicarga1) avariam a meio do
# caminho 30% das vezes: a comida fica intacta, outro resgatador vai buscá-la
# (transbordo) e o veículo fica parado 1 h. Todos têm 2% de acidentes, que
# estragam a carga. Testa o transbordo: o S5-sem-transbordo perde a comida de
# cada avaria. (Avarias e acidentes não contam para a reputação.)
S5 = _variante(S1, "Imprevistos no caminho: 2 veículos avariam 30% das vezes (transbordo); 2% de acidentes")
for r in S5["resgatadores"]:
    r["prob_acidente"] = 0.02
    if r["nome"] in ("carro2", "bicicarga1"):
        r["prob_avaria"] = 0.3
S5_SEM_TRANSBORDO = _variante(S5, "Igual ao S5, mas sem transbordo (a comida do veículo avariado perde-se)",
                              parametros={"TRANSBORDO": False})

CENARIOS = {"S1": S1, "S2": S2, "S3": S3,
            "S1-sem-folga": S1_SEM_FOLGA, "S3-sem-folga": S3_SEM_FOLGA, "S4": S4, "S4-sem-rep": S4_SEM_REPUTACAO,
            "S4-longo": S4_LONGO, "S4-longo-sem-rep": S4_LONGO_SEM_REPUTACAO,
            "S4-falha-cara": S4_FALHA_CARA, "S4-falha-cara-sem-rep": S4_FALHA_CARA_SEM_REPUTACAO,
            "S1x2": S1x2,
            "S4-sem-testemunhos": S4_SEM_TESTEMUNHOS,
            "S4-mais-transporte": S4_MAIS_TRANSPORTE,
            "S4-mais-transporte-sem-testemunhos": S4_MAIS_TRANSPORTE_SEM_TESTEMUNHOS,
            "S4-mais-transporte-sem-rep": S4_MAIS_TRANSPORTE_SEM_REPUTACAO,
            "S5": S5, "S5-sem-transbordo": S5_SEM_TRANSBORDO}
