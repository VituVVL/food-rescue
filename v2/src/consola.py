"""
Apresentação na consola (só leitura: não decide nada).

Três modos, escolhidos no main:
  - "resumido" (por omissão): uma linha por acontecimento importante (lote
    gerado, entregue, descartado, imprevistos), com a hora simulada (a noite
    começa às 18:00), e um resumo legível no fim;
  - "detalhe": todos os eventos, como o registo os guarda (útil para depurar);
  - "silencioso": nada durante a corrida, só o resumo.
"""
from __future__ import annotations

MODO = ["resumido"]
HORA_INICIO = 18 * 60          # minuto 0 da simulação = 18:00


def hora(minutos: float) -> str:
    """Minutos simulados -> relógio (18:00 é o minuto 0)."""
    m = int(HORA_INICIO + minutos)
    return f"{(m // 60) % 24:02d}:{m % 60:02d}"


def _nome(jid) -> str:
    return str(jid).split("@")[0]


def linha_resumida(minuto: float, agente: str, evento: str, lote: str, d: dict) -> str | None:
    """Texto curto para os eventos que interessam a quem assiste; None = não mostrar."""
    h = hora(minuto)
    if evento == "lote_gerado":
        return f"{h}  + {agente:<13} oferece {lote}: {d.get('categoria')} {d.get('kg')} kg"
    if evento == "lote_entregue":
        destino = _nome(d.get("destino", ""))
        tent = d.get("tentativas", 1)
        extra = f" (à {tent}.ª tentativa)" if tent and tent > 1 else ""
        if d.get("tipo_destino") == "armazem":
            return f"{h}  > {lote:<20} {d.get('kg')} kg guardados no {destino}{extra}"
        return f"{h}  > {lote:<20} {d.get('kg')} kg entregues a {destino}{extra}"
    if evento in ("lote_descartado", "lote_perdido"):
        return f"{h}  x {lote:<20} {d.get('kg')} kg perdidos: {d.get('motivo')}"
    if evento == "imprevisto":
        return f"{h}  ! {agente:<13} {d.get('tipo')} ({lote})"
    if evento == "transbordo":
        return f"{h}  ~ {lote:<20} {d.get('kg')} kg: veículo avariado; outro resgatador vai buscá-los a {tuple(d.get('pos', []))}"
    if evento == "transporte_dividido":
        return f"{h}  ~ {lote:<20} {d.get('kg')} kg não cabem num só veículo: divide-se ({d.get('parte_kg')} kg já)"
    if evento == "recolha_recusada":
        return f"{h}  ! {agente:<13} recusou {lote} na recolha: {d.get('motivo', 'lote quente')}"
    return None


def mostrar(minuto: float, t_s: float, agente: str, evento: str, lote: str, dados: dict) -> None:
    modo = MODO[0]
    if modo == "detalhe":
        detalhe = " ".join(f"{k}={v}" for k, v in dados.items())
        print(f"[{t_s:6.2f}s] {agente:<13} {evento:<22} {lote:<16} {detalhe}", flush=True)
    elif modo == "resumido":
        texto = linha_resumida(minuto, agente, evento, lote, dados)
        if texto:
            print(texto, flush=True)


# ---- resumo final ----------------------------------------------------------------
def _barra(fracao: float, largura: int = 24) -> str:
    cheio = round(max(0.0, min(1.0, fracao)) * largura)
    return "█" * cheio + "░" * (largura - cheio)


def _linha_kg(rotulo: str, kg: float, total: float, barra: bool = True, recuo: int = 2) -> str:
    frac = kg / total if total else 0
    b = f"  {_barra(frac)}" if barra else ""
    return f"{' ' * recuo}{rotulo:<{28 - recuo}}{kg:>7.0f} kg {frac:>5.0%}{b}"


def imprimir_resumo(r: dict, cenario: str, seed: int, descricao: str) -> None:
    total = r["kg_gerados"] or 1
    receptores = r["kg_direto_receptores"] + r["kg_armazem_para_receptores"]
    titulo = f" RESUMO · {cenario} · seed {seed} "
    print("\n" + titulo.center(64, "═"))
    print(f"  {descricao}")
    print(f"  Noite: 18:00 → {hora(r['duracao_min'])}  ·  {r['lotes_gerados']} lotes, "
          f"{r['kg_gerados']:.0f} kg oferecidos")

    print("\n  PARA ONDE FOI A COMIDA")
    print(_linha_kg("Chegou a quem precisa", receptores, total))
    print(_linha_kg("direto do restaurante", r["kg_direto_receptores"], total, False, 4))
    print(_linha_kg("passou pelo armazém", r["kg_armazem_para_receptores"], total, False, 4))
    print(_linha_kg("Em estoque (dia seguinte)", r["kg_em_estoque_no_fim"], total))
    print(_linha_kg("Desperdiçada", r["kg_descartados"] + r["kg_perdidos"], total))
    if r.get("kg_por_resolver_no_fim", 0) > 0.5:
        print(_linha_kg("Por resolver (teto)", r["kg_por_resolver_no_fim"], total))
    for motivo, kg in sorted(r["desperdicio_por_motivo"].items(), key=lambda kv: -kv[1]):
        print(f"    · {motivo:<52}{kg:>5.0f} kg")

    print("\n  INDICADORES")
    t = r.get("tempo_oferta_entrega_min")
    print(f"  Taxa de resgate {r['taxa_de_resgate']:.0%}   ·  sem desperdício "
          f"{r.get('taxa_sem_desperdicio', 0):.0%}   ·  oferta → entrega "
          f"{(f'{t:.0f} min' if t else '–')}")
    print(f"  Falhas de transporte {r['partes_com_falha_de_transporte']} "
          f"(recuperadas {r['recuperadas_em_nova_tentativa']})  ·  violações de frio "
          f"{r['violacoes_cadeia_frio']}  ·  mal rotulados apanhados {r['mal_rotulados_detetados']}")
    print(f"  {r['km_por_kg_entregue']:.2f} km por kg entregue  ·  equidade (Jain) "
          f"{r['equidade_jain']}  ·  {r['mensagens']} mensagens "
          f"({r['mensagens_por_entrega']} por entrega)")
    if r.get("utilizacao_operadores") is not None:
        print(f"  Armazém: espera {r.get('espera_armazem_min')} min, operadores ocupados "
              f"{(r.get('utilizacao_operadores') or 0):.0%} do tempo")

    sobras = r.get("sobras") or []
    print("\n  SOBRAS NO FIM DA NOITE" + ("" if sobras else ": nenhuma"))
    for s in sobras:
        print(f"    · {s['lote']:<20} {s['categoria']:<11} {s['kg']:>5} kg  {s['onde']:<11} "
              f"{s['porque']} → {s['feito']}")
    print("═" * 64, flush=True)
