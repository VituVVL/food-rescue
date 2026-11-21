"""
Registo de eventos.

Cada agente chama `registar(...)` quando algo relevante acontece. Isto serve a
dois fins:
  1. Ver na consola, em ordem, o que cada agente fez (útil na demo).
  2. Guardar os eventos numa lista para calcular métricas no fim
     (taxa de resgate, tempo até à entrega, ...) a partir da Fatia 4.

IMPORTANTE: isto é instrumentação, NÃO é um agente. Nenhum agente lê esta lista
para tomar decisões; seria uma visão global, que o modelo proíbe.
"""
from __future__ import annotations

import time

EVENTOS: list[dict] = []
MENSAGENS = [0]                 # mensagens enviadas (métrica "custo de coordenação")
_inicio = time.monotonic()


def contar_mensagem() -> None:
    MENSAGENS[0] += 1


def reiniciar_relogio() -> None:
    """Põe o relógio a zero (chamado quando os agentes acabam de arrancar)."""
    global _inicio
    _inicio = time.monotonic()


def agora_min() -> float:
    """Relógio simulado: minutos desde o início da corrida (ver ESCALA_S)."""
    from .config import ESCALA_S
    return (time.monotonic() - _inicio) / ESCALA_S


def registar(agente: str, evento: str, lote: str = "", **dados) -> None:
    from .config import ESCALA_S
    from .consola import mostrar
    t = time.monotonic() - _inicio
    EVENTOS.append({"t_s": round(t, 2), "agente": agente, "evento": evento,
                    "lote": lote, **dados})
    mostrar(t / ESCALA_S, t, agente, evento, lote, dados)



def _min(e: dict) -> float:
    """Instante de um evento, em minutos simulados."""
    from .config import ESCALA_S
    return e["t_s"] / ESCALA_S


def resumo(lotes_gerados: list[dict], kg_em_estoque: float = 0.0,
           receptores: list[str] | None = None, n_operadores: int = 0,
           ocupacao_zonas: dict | None = None) -> dict:
    """
    Métricas no fim da corrida (docs/01-requisitos.md §1.7). A comida pode chegar
    a um receptor por dois caminhos: direto do restaurante, ou passando pelo
    armazém. Os kg que entram no armazém só contam como resgatados quando saem
    para um receptor.
    """
    from .config import DURACAO_TAREFAS_MIN
    entregas = [e for e in EVENTOS
                if e["evento"] == "lote_entregue" and e.get("resultado") == "confirmada"]
    a_receptores = [e for e in entregas if e["tipo_destino"] == "ong"]
    kg_gerados = sum(l["kg"] for l in lotes_gerados)
    kg_direto = sum(e["kg"] for e in a_receptores if not e["lote"].endswith("-A"))
    kg_via_armazem = sum(e["kg"] for e in a_receptores if e["lote"].endswith("-A"))
    kg_para_armazem = sum(e["kg"] for e in entregas if e["tipo_destino"] == "armazem")
    descartes = [e for e in EVENTOS if e["evento"] == "lote_descartado"]
    kg_descartados = sum(e["kg"] for e in descartes)
    kg_receptores = kg_direto + kg_via_armazem
    duracao_min = max((_min(e) for e in EVENTOS), default=0)

    # Desperdício por motivo: descartado (estragou) ou perdido (ficou no restaurante).
    desperdicio: dict[str, float] = {}
    for e in EVENTOS:
        if e["evento"] in ("lote_descartado", "lote_perdido"):
            desperdicio[e["motivo"]] = desperdicio.get(e["motivo"], 0) + e["kg"]
    kg_perdidos = sum(e["kg"] for e in EVENTOS if e["evento"] == "lote_perdido")

    # Tempo oferta -> entrega: do lote gerado no restaurante até chegar a um receptor.
    gerado_em = {e["lote"]: _min(e) for e in EVENTOS if e["evento"] == "lote_gerado"}
    tempos = [_min(e) - gerado_em[e["lote"].removesuffix("-A").split("#")[0]] for e in a_receptores
              if e["lote"].removesuffix("-A").split("#")[0] in gerado_em]

    # Regra OL2: das partes em que o resgatador escolhido falhou (desistiu ou
    # não apareceu), quantas acabaram entregues numa nova tentativa? "Todos
    # ocupados" e "ocupado" (outro doador escolheu-o primeiro) não são falhas:
    # são concorrência, e a nova tentativa trata-as na mesma.
    com_falha = {e["lote"] for e in EVENTOS if e["evento"] == "entrega_falhou"
                 and e["motivo"] in ("resgatador: desistiu", "resgatador não apareceu",
                                     "resgatador: avaria")}
    recuperadas = {e["lote"] for e in entregas if e["lote"] in com_falha}
    conflitos = sum(1 for e in EVENTOS if e["evento"] == "entrega_falhou"
                    and e["motivo"] == "resgatador: ocupado")

    # Equidade: índice de Jain sobre os kg recebidos por receptor (1 = igual para todos).
    recebido = {r: 0.0 for r in (receptores or [])}
    for e in EVENTOS:
        if e["evento"] == "entrega_aceita" and e["agente"] in recebido:
            recebido[e["agente"]] += e["kg"]
    x = list(recebido.values())
    jain = (sum(x) ** 2 / (len(x) * sum(v * v for v in x))) if x and sum(x) else 0

    # Armazém: espera até ao fim do "receber" e utilização dos operadores.
    tarefas = [e for e in EVENTOS if e["evento"] == "tarefa_iniciada"]
    esperas = [e["espera_min"] + DURACAO_TAREFAS_MIN["receber"]
               for e in tarefas if e["funcao"] == "receber"]
    ocupado_min = sum(DURACAO_TAREFAS_MIN[e["funcao"]] for e in tarefas)

    km = sum(e["km"] for e in EVENTOS if e["evento"] == "viagem")

    def taxa(v):
        return round(v / kg_gerados, 3) if kg_gerados else 0

    def media(v):
        return round(sum(v) / len(v), 1) if v else None

    return {
        "lotes_gerados": len(lotes_gerados),
        "kg_gerados": kg_gerados,
        "kg_direto_receptores": kg_direto,
        "kg_entraram_armazem": kg_para_armazem,
        "kg_armazem_para_receptores": kg_via_armazem,
        "kg_em_estoque_no_fim": round(kg_em_estoque, 2),
        "kg_descartados": kg_descartados,
        "kg_perdidos": kg_perdidos,
        # Ainda em curso quando a corrida acabou (à espera de destino ou de
        # transporte, ou a caminho): nem resgatado, nem desperdiçado.
        "kg_por_resolver_no_fim": round(kg_gerados - kg_receptores - kg_descartados
                                        - kg_perdidos - kg_em_estoque, 2),
        "taxa_de_resgate": taxa(kg_receptores),        # chegou a quem precisa
        "taxa_entrega_direta": taxa(kg_direto),
        "desperdicio_por_motivo": {k: round(v, 1) for k, v in sorted(desperdicio.items())},
        "tempo_oferta_entrega_min": media(tempos),
        "violacoes_cadeia_frio": sum(1 for e in descartes if "frio" in e["motivo"]),
        "mal_rotulados_detetados": len({e["lote"] for e in EVENTOS
                                        if e["evento"] == "recolha_recusada"}),
        "partes_com_falha_de_transporte": len(com_falha),
        "recuperadas_em_nova_tentativa": len(recuperadas),
        "taxa_de_recuperacao": round(len(recuperadas) / len(com_falha), 2) if com_falha else None,
        "conflitos_de_concorrencia": conflitos,
        "km_por_kg_entregue": round(km / kg_receptores, 3) if kg_receptores else None,
        "equidade_jain": round(jain, 3),
        "mensagens": MENSAGENS[0],
        "mensagens_por_entrega": round(MENSAGENS[0] / len(entregas), 1) if entregas else None,
        "ocupacao_zonas": ocupacao_zonas or {},
        "espera_armazem_min": media(esperas),
        "utilizacao_operadores": (round(ocupado_min / (n_operadores * duracao_min), 3)
                                  if n_operadores and duracao_min else None),
        "duracao_min": round(duracao_min, 1),
    }
