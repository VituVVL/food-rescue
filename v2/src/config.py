"""
Parâmetros da simulação (Fatias 1 a 4).

Tudo o que é "número" fica aqui, para que ninguém tenha de caçar valores
espalhados pelo código. Estes valores vêm da tabela de parâmetros do guia
(v1/guia_v1.html, secção "Antes do código"). Mudem à vontade.
"""

DOMINIO = "localhost"      # o servidor XMPP embutido do SPADE usa este domínio
SENHA = "secret"           # senha de todos os agentes (é só uma simulação local)

# ---- Tempo -----------------------------------------------------------------
# 1 minuto simulado = ESCALA_S segundos reais. Com 0.05, uma viagem de 20 min
# simulados demora 1 segundo real.
ESCALA_S = 0.05

# Tempo máximo (em segundos REAIS) que quem lança um pedido espera pelas
# respostas. É o "reply-by" do Contract Net: sem ele, esperaríamos para sempre
# por quem nunca responde.
PRAZO_RESPOSTAS_S = 3.0

# A noite começa às 18h (minuto 0): é quando os restaurantes deixam de vender e
# libertam o excedente. A corrida acaba quando todos os lotes estão resolvidos
# (entregues, descartados ou perdidos) e o armazém está vazio e parado. O teto
# só existe para o caso de algo ficar preso: 24 h simuladas ≈ 72 s reais.
TETO_SIMULACAO_MIN = 24 * 60

# Fecho da noite: 04h (10 h depois das 18h). A partir daí já não se lançam nem
# se esperam transportes novos. O que um restaurante ainda tiver sem destino ou
# sem transporte é descartado por ele, como num restaurante real ao fim do dia (é
# esse o desperdício que o sistema quer evitar). O que estiver em viagem termina;
# o que estiver no armazém fica em estoque para o dia seguinte. A corrida acaba
# quando não houver nada em curso.
FECHO_MIN = 10 * 60

# ConfirmarColeta (P4): o resgatador diz na proposta quanto tempo demora a
# chegar à recolha. Se não confirmar a recolha até esse tempo mais esta
# tolerância, o doador conclui que não vem e tenta outro.
TOLERANCIA_COLETA_MIN = 15

# ---- Mapa ------------------------------------------------------------------
# Posições são (x, y) em km numa grelha; a distância é Manhattan.
def distancia(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

# ---- Segurança alimentar ---------------------------------------------------
TEMP_MAX_REFRIGERADO_C = 5      # acima disto, quem recebe recusa um lote refrigerado
TEMP_MAX_CONGELADO_C = -18      # acima disto, quem recebe recusa um lote congelado


def fora_do_frio(categoria: str, temperatura_c: float) -> bool:
    """True se um lote desta categoria a esta temperatura já não é seguro."""
    if categoria == "refrigerado":
        return temperatura_c > TEMP_MAX_REFRIGERADO_C
    if categoria == "congelado":
        return temperatura_c > TEMP_MAX_CONGELADO_C
    return False

LIMITE_FORA_DO_FRIO_MIN = 60    # "limite L": tempo máximo de um lote de frio fora da
                                # refrigeração. Vale na viagem (da recolha à entrega,
                                # o resgatador recusa se passar disto) e na doca do
                                # armazém (passado isto sem operador, é descartado)

# ---- Armazém (Fatia 3) -----------------------------------------------------
# Os operadores não são agentes: são um recurso interno do armazém. Cada tarefa
# ocupa um operador que saiba fazê-la durante estes minutos simulados.
DURACAO_TAREFAS_MIN = {"receber": 10, "controlar": 5, "preparar": 15}
CICLO_ESTOQUE_MIN = 60          # de quanto em quanto tempo o armazém controla e reoferece

# ---- Imprevistos e nova tentativa (Fatia 4) --------------------------------
# Probabilidade de cada imprevisto num transporte JÁ ACEITE (as recusas ao cfp
# não são imprevistos: são respostas legítimas). Cada resgatador pode ter os
# seus próprios valores no cenário (chaves com o mesmo nome em RESGATADORES).
SEED = 42                       # mesma sequência de sorteios por resgatador (ver README)
PROB_DESISTE = 0.10             # aceita e depois desiste (avisa com failure)
PROB_NAO_APARECE = 0.05         # aceita e não aparece (não responde mais)
PROB_FALHA_CAIXA = 0.05         # a caixa térmica falha no caminho: o lote de frio chega quente

# Regra OL2: uma falha de transporte leva a nova tentativa enquanto o lote for
# seguro. Não há número fixo de tentativas: se o escolhido falhou, tenta-se já;
# se estavam todos ocupados, espera-se isto; se ninguém consegue fazer a viagem
# (capacidade, caixa, frio, validade), desiste-se logo. O limite é a validade.
PAUSA_SE_OCUPADOS_MIN = 20      # ≈ uma viagem: dá tempo a alguém de ficar livre

# Reputação local (regra OL3): cada doador conta, por resgatador, as entregas
# cumpridas e as falhas DEPOIS de aceitar. Na escolha, o tempo proposto é
# dividido pela reputação: reputação = (cumpridas + 1) / (cumpridas + falhas + 2),
# que vale 0.5 para quem ainda não se conhece.
USAR_REPUTACAO = True           # False: escolhe só pelo tempo (para medir o valor da
                                # reputação no cenário S4)

# ---- Cenário de demonstração --------------------------------------------------
# Pequeno de propósito, para ler o log (é o que corre com `python -m v1.src.main`).
# Os cenários S1 a S4 do relatório, à escala D2, estão em cenarios.py.

RESTAURANTES = [
    {"nome": "restaurante1", "pos": (2, 3)},
]

# Não há raio: numa cidade, todos os participantes se conhecem. O que limita é a
# viabilidade de cada viagem (frio e validade), avaliada pelo resgatador.

RESGATADORES = [
    # velocidade em km por minuto simulado: carro ~30 km/h = 0.5 ; bicicleta ~15 km/h = 0.25
    {"nome": "resgatador1", "pos": (5, 5), "capacidade_kg": 60,      # carro com caixa térmica
     "caixa_termica": True, "velocidade_km_min": 0.5},
    {"nome": "resgatador2", "pos": (4, 7), "capacidade_kg": 15,      # bicicleta simples
     "caixa_termica": False, "velocidade_km_min": 0.25},
    {"nome": "resgatador3", "pos": (3, 3), "capacidade_kg": 25,      # bicicleta de carga com caixa:
     "caixa_termica": True, "velocidade_km_min": 0.25},              # leva frio, mas só perto
]

# ONGs e abrigos são o mesmo agente (papel Receptor) com parâmetros diferentes.
# A necessidade renova-se: cada uma distribui `consumo_kg_h` por hora.
ONGS = [
    {"nome": "ong1", "pos": (8, 7), "categorias": {"seco", "refrigerado"},
     "necessidade_kg": 30, "consumo_kg_h": 10},
    {"nome": "abrigo1", "pos": (9, 9), "categorias": {"seco", "congelado"},
     "necessidade_kg": 25, "consumo_kg_h": 5},
]

ARMAZENS = [
    {"nome": "armazem1", "pos": (6, 6),
     "zonas": {"seco": 500, "refrigerado": 200, "congelado": 100},
     "operadores": [
         {"nome": "op1", "funcoes": {"receber", "controlar"}},
         {"nome": "op2", "funcoes": {"preparar"}},
         {"nome": "op3", "funcoes": {"receber", "preparar"}},
     ]},
]

# Lotes que o restaurante gera (um de cada vez, com pausa entre eles). São
# maiores do que a necessidade das ONGs de propósito: o excedente vai para o
# armazém, que o devolve à medida que as ONGs distribuem e voltam a ter espaço.
# Os dois refrigerados (L2 e L4) mostram o FEFO: sai primeiro o que vence antes.
LOTES = [
    {"categoria": "seco",        "kg": 40, "validade_min": 3 * 24 * 60},
    {"categoria": "refrigerado", "kg": 25, "validade_min": 6 * 60},
    {"categoria": "congelado",   "kg": 30, "validade_min": 7 * 24 * 60},
    {"categoria": "refrigerado", "kg": 20, "validade_min": 4 * 60},
]
PAUSA_ENTRE_LOTES_S = 4.0       # 4 s reais = 80 min simulados


# =============================================================================
# v2: melhorias a partir das ideias da v1 (docs/01-requisitos.md §1.9.9)
# =============================================================================
# Escolha do destino (doador): pontuação = kg - PESO_DISTANCIA * km
#                                         - PESO_EQUIDADE * kg que essa ONG já recebeu esta noite
# (de todos os doadores; a ONG di-lo na proposta). Na v1, a ONG que queria mais
# kg ganhava sempre e a distância só desempatava.
PESO_DISTANCIA = 2.0            # kg que "vale" 1 km a mais (0 = como na v1)
# Equidade: ligada. Uma bateria com 0 (desligada) deu o mesmo resgate, mas o
# Jain caiu em todos os cenários (S1 0.96 -> 0.94, S1-sem-folga 0.93 -> 0.87,
# S4 0.96 -> 0.93; S2, 15 corridas cada, 0.88 -> 0.78). O "ganho" de resgate
# no S2 sem equidade que a ablação de 5 corridas sugeria (0.34) não se repetiu
# com 15 (0.32 contra 0.33).
PESO_EQUIDADE = 0.5             # quanto pesa cada kg que a ONG já recebeu esta noite (0 = como na v1)

# Escolha do resgatador: custo = tempo / reputação + PESO_FOLGA_VEICULO * kg de
# capacidade que ficariam por usar. Poupa os veículos grandes para os lotes grandes.
PESO_FOLGA_VEICULO = 0.5        # minutos por kg de folga (0 = como na v1)

# Um lote maior do que qualquer veículo livre divide-se entre resgatadores
# (na v1 esperava por um veículo que o levasse todo).
DIVIDIR_ENTRE_RESGATADORES = True

# Refrigerados (4-6 h) esperam por uma ONG até esta fração da validade antes de
# o excedente ir para o armazém (doca + 2.ª viagem gastam validade). 0 = como na v1.
ESPERA_ONG_FRIO = 1 / 3

# AnunciarNecessidade (P1): cada ONG avisa o armazém quando liberta espaço; o
# armazém só oferece o estoque a quem anunciou espaço (menos cfp e refuse inúteis).
ANUNCIAR_NECESSIDADE = True

# TrocarTestemunho (D8): cada doador conta aos outros doadores as entregas
# cumpridas e falhadas de cada resgatador. O que lhe contam pesa menos do que o
# que viu (um doador pode enganar-se ou mentir).
TROCAR_TESTEMUNHOS = True
PESO_TESTEMUNHO = 0.5

# Imprevistos DEPOIS da recolha, a meio do caminho (novos na v2; por omissão
# desligados, o cenário S5 liga-os). Nos dois casos o resgatador AVISA (failure):
#  - avaria: o veículo para, a comida está intacta. O doador contrata outro
#    resgatador para a ir buscar onde ficou (transbordo). O veículo fica
#    parado TEMPO_REPARACAO_MIN;
#  - acidente: a carga estraga-se.
# Nenhum dos dois conta para a reputação: o resgatador avisou, e numa noite um
# veículo não avaria vezes suficientes para isso dizer algo sobre ele.
PROB_AVARIA = 0.0
PROB_ACIDENTE = 0.0
TEMPO_REPARACAO_MIN = 60
TRANSBORDO = True               # False: a comida de um veículo avariado perde-se
