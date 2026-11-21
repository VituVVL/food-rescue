"""
Ponto de entrada da simulação (Fatias 1 a 4).

    python -m v2.src.main                    cenário de demonstração (config.py)
    python -m v2.src.main S2                 um cenário do relatório (cenarios.py)
    python -m v2.src.main S2 --seed 7 --json saida.json
(a partir da pasta raiz do projeto) ou, no PyCharm, Run 'main'.

Cria os agentes, deixa-os trabalhar até todos os lotes terminarem e mostra um
resumo. O servidor XMPP embutido do SPADE é arrancado automaticamente: NÃO é
preciso correr `spade run` noutro terminal.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import multiprocessing
import os
import sys
import traceback
from pathlib import Path

# Permite correr este ficheiro diretamente (PyCharm) além de `python -m v2.src.main`.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # pasta raiz do projeto
    __package__ = "v2.src"

import spade

from . import config as C
from . import mensagens as M
from . import consola, registo
from .cenarios import CENARIOS
from .ong import OngAgent
from .restaurante import RestauranteAgent
from .resgatador import ResgatadorAgent
from .armazem import ArmazemAgent

TEMPO_MAXIMO_S = C.TETO_SIMULACAO_MIN * C.ESCALA_S + 30   # rede de segurança em tempo real


def jid(nome: str) -> str:
    return f"{nome}@{C.DOMINIO}"


def ler_argumentos():
    p = argparse.ArgumentParser(description="Simulação Food Rescue")
    p.add_argument("cenario", nargs="?", default="demo",
                   help=f"demo (config.py) ou um de: {', '.join(CENARIOS)}")
    p.add_argument("--seed", type=int, default=C.SEED)
    p.add_argument("--json", help="grava o resumo das métricas neste ficheiro")
    p.add_argument("--eventos", help="grava o mundo, todos os eventos e o resumo neste "
                                     "ficheiro (usado pela interface web)")
    p.add_argument("--param", action="append", default=[], metavar="NOME=VALOR",
                   help="muda um parâmetro de config.py nesta corrida (ex.: PROB_DESISTE=0.3); "
                        "pode repetir-se")
    modo = p.add_mutually_exclusive_group()
    modo.add_argument("--detalhe", action="store_true", help="mostra todos os eventos")
    modo.add_argument("--silencioso", action="store_true", help="só mostra o resumo final")
    return p.parse_args()


def mudar_parametro(nome: str, valor) -> None:
    """Muda um parâmetro de config.py. Também nos módulos que o importaram pelo
    nome (from .config import X), senão a mudança não chegava lá."""
    if not hasattr(C, nome):
        raise SystemExit(f"Parâmetro desconhecido: {nome}")
    setattr(C, nome, valor)
    prefixo = __package__ + "."
    for nome_mod, mod in list(sys.modules.items()):
        if nome_mod.startswith(prefixo) and mod is not C and hasattr(mod, nome):
            setattr(mod, nome, valor)


def ler_valor(texto: str):
    """'0.3' -> 0.3, 'true' -> True, '600' -> 600; o resto fica texto."""
    try:
        return json.loads(texto)
    except ValueError:
        return {"True": True, "False": False}.get(texto, texto)


def mundo(cen: dict) -> dict:
    """O mapa do cenário, para a interface desenhar (sets passam a listas)."""
    def limpo(d):
        return {k: (sorted(v) if isinstance(v, set) else v) for k, v in d.items()}
    return {
        "restaurantes": [limpo(r) for r in cen["restaurantes"]],
        "resgatadores": [limpo(r) for r in cen["resgatadores"]],
        "ongs": [limpo(o) for o in cen["ongs"]],
        "armazens": [{**limpo(a), "operadores": [limpo(o) for o in a["operadores"]]}
                     for a in cen["armazens"]],
        "escala_s": C.ESCALA_S, "fecho_min": C.FECHO_MIN,
    }


def preparar_cenario(nome: str) -> dict:
    """Devolve o mundo do cenário e aplica os parâmetros que ele muda em config.py."""
    if nome == "demo":
        return {"descricao": "Cenário de demonstração (config.py)",
                "restaurantes": [{**r, "lotes": C.LOTES} for r in C.RESTAURANTES],
                "resgatadores": C.RESGATADORES, "ongs": C.ONGS, "armazens": C.ARMAZENS}
    cen = CENARIOS[nome]
    for chave, valor in cen.get("parametros", {}).items():
        mudar_parametro(chave, valor)
    return cen


def sobras(armazens) -> list[dict]:
    """
    O que sobrou no fim da noite: o que, onde, de que tipo, porquê e o que se fez.
      - no restaurante: o que não teve destino ou transporte até ao fecho (04h),
        descartado pelo restaurante;
      - no armazém: o que nenhuma ONG quis até ao fim, fica em estoque.
    """
    categoria = {e["lote"]: e["categoria"] for e in registo.EVENTOS if e["evento"] == "lote_gerado"}
    lista = []
    for e in registo.EVENTOS:
        if e["evento"] == "lote_descartado" and e["motivo"].startswith("sobra do dia"):
            lista.append({"lote": e["lote"], "categoria": categoria.get(e["lote"], "?"),
                          "kg": e["kg"], "onde": "restaurante",
                          "porque": e["motivo"].split(": ", 1)[1],
                          "feito": "descartado pelo restaurante"})
    agora = registo.agora_min()
    for a in armazens:
        for item_id, item in a.inventario.items():
            if item["kg"] <= 0:
                continue
            resta_h = (item["criado_min"] + item["validade_min"] - agora) / 60
            lista.append({"lote": item_id, "categoria": item["categoria"], "kg": item["kg"],
                          "onde": a.nome, "porque": "não saiu até ao fecho (sem ONG com espaço ou sem resgatador livre)",
                          "feito": f"fica em estoque (vence daqui a {resta_h:.0f} h)"})
    return lista


async def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")   # acentos corretos na consola do Windows
    except Exception:
        pass
    args = ler_argumentos()
    consola.MODO[0] = "detalhe" if args.detalhe else "silencioso" if args.silencioso else "resumido"
    cen = preparar_cenario(args.cenario)
    mudados = {}
    for item in args.param:
        nome, _, texto = item.partition("=")
        mudados[nome.strip()] = ler_valor(texto.strip())
        mudar_parametro(nome.strip(), mudados[nome.strip()])
    C.SEED = args.seed
    print(f"Cenário {args.cenario} (seed {args.seed}): {cen['descricao']}", flush=True)
    if mudados:
        print("Parâmetros mudados: " + ", ".join(f"{k}={v}" for k, v in mudados.items()), flush=True)
    restaurantes_ativos = [len(cen["restaurantes"])]

    def contar_restaurante():
        restaurantes_ativos[0] -= 1

    # --- criar os agentes ----------------------------------------------------
    ongs = [OngAgent(jid(d["nome"]), C.SENHA, d["pos"], d["categorias"], d["necessidade_kg"],
                     d.get("consumo_kg_h", 0))
            for d in cen["ongs"]]
    resgatadores = [ResgatadorAgent(jid(d["nome"]), C.SENHA, d["pos"], d["capacidade_kg"],
                                    d["caixa_termica"], d["velocidade_km_min"],
                                    {k: v for k, v in d.items() if k.startswith("prob_")})
                    for d in cen["resgatadores"]]

    # Cada agente só conhece os pares que lhe passamos aqui (não há diretório
    # central). Numa cidade todos se conhecem; o que limita é a viabilidade de
    # cada viagem, que o resgatador avalia (ver resgatador.py).
    resgatadores_conhecidos = [str(r.jid) for r in resgatadores]
    todas_ongs = [(str(o.jid), o.pos) for o in ongs]
    armazens = [ArmazemAgent(jid(d["nome"]), C.SENHA, d["pos"], d["zonas"], d["operadores"],
                             todas_ongs, resgatadores_conhecidos)
                for d in cen["armazens"]]
    armazens_conhecidos = [(str(a.jid), a.pos) for a in armazens]

    restaurantes = [RestauranteAgent(jid(d["nome"]), C.SENHA, d["pos"], todas_ongs,
                                     resgatadores_conhecidos, armazens_conhecidos,
                                     d["lotes"], contar_restaurante,
                                     d.get("pausa_s", C.PAUSA_ENTRE_LOTES_S))
                    for d in cen["restaurantes"]]

    # v2: quem conhece quem para AnunciarNecessidade e TrocarTestemunho.
    jids_armazens = [str(a.jid) for a in armazens]
    for o in ongs:
        o.armazens = jids_armazens
    doadores = restaurantes + armazens
    for d in doadores:
        d.outros_doadores = [str(x.jid) for x in doadores if x is not d]

    # --- arrancar: primeiro quem responde, por fim quem inicia ---------------
    # v2: os armazéns antes das ONGs. O AnunciarNecessidade das ONGs corre de
    # hora a hora (3 s reais) e o arranque de todos os agentes pode demorar mais
    # do que isso: com as ONGs primeiro, os anúncios chegavam ao armazém antes de
    # ele estar a ouvir ("No behaviour matched") e perdiam-se.
    todos = armazens + ongs + resgatadores + restaurantes
    for a in todos:
        await a.start(auto_register=True)
    registo.reiniciar_relogio()          # o tempo simulado começa agora
    print(f"{len(todos)} agentes a correr.\n", flush=True)

    # --- esperar o fim ------------------------------------------------------
    # A corrida acaba quando todos os restaurantes resolveram os seus lotes (no
    # máximo até ao fecho, às 04h) E nenhum armazém tem receções ou envios em
    # curso. Antes do fecho, espera-se também que o armazém esvazie (ainda há
    # noite para distribuir); depois do fecho, o que estiver em estoque fica para
    # o dia seguinte. O teto de 24 h é só uma rede de segurança.
    # Entretanto, amostra a ocupação das zonas (só instrumentação, para o §1.7).
    amostras = {}                        # "armazem/zona" -> lista de frações ocupadas

    async def fim():
        def armazens_terminaram():
            fechou = registo.agora_min() >= C.FECHO_MIN
            return all(a.tarefas_ativas == 0 and (fechou or not a.inventario) for a in armazens)

        while registo.agora_min() < C.TETO_SIMULACAO_MIN and not (
                restaurantes_ativos[0] == 0 and armazens_terminaram()):
            for a in armazens:
                for zona, cap in a.capacidades_kg.items():
                    if cap > 0:
                        amostras.setdefault(f"{a.nome}/{zona}", []).append(
                            a.armazenado_kg[zona] / cap)
            await asyncio.sleep(0.5)
    try:
        await asyncio.wait_for(fim(), timeout=TEMPO_MAXIMO_S)
    except asyncio.TimeoutError:
        print("\nAVISO: tempo máximo atingido; algum lote ficou preso.", flush=True)
    if registo.agora_min() >= C.TETO_SIMULACAO_MIN:
        print("\nAVISO: teto de 24 h atingido; há lotes por resolver.", flush=True)

    # Último controlo no fim da corrida: o controlo corre de hora a hora, por isso
    # um lote que venceu depois do último ficaria contado como estoque para o dia
    # seguinte (e como não desperdiçado). Assim conta como descartado.
    for a in armazens:
        a.descartar_vencidos()
    estoque = sum(i["kg"] for a in armazens for i in a.inventario.values())
    gerados = [lote for d in cen["restaurantes"] for lote in d["lotes"]]
    resumo = registo.resumo(
        gerados, estoque, receptores=[o.nome for o in ongs],
        n_operadores=sum(len(a.operadores) for a in armazens),
        ocupacao_zonas={z: round(sum(v) / len(v), 3) for z, v in amostras.items()})
    resumo["sobras"] = sobras(armazens)
    resumo["kg_descartados_no_fecho"] = sum(s["kg"] for s in resumo["sobras"]
                                            if s["onde"] == "restaurante")
    # Não desperdiçado = chegou a um receptor OU ficou em estoque para o dia seguinte.
    resumo["taxa_sem_desperdicio"] = round(
        1 - (resumo["kg_descartados"] + resumo["kg_perdidos"]) / resumo["kg_gerados"], 3)
    consola.imprimir_resumo(resumo, args.cenario, args.seed, cen["descricao"])
    if args.detalhe:
        print("\nResumo (JSON):", json.dumps(resumo, ensure_ascii=False, indent=2), flush=True)
    if args.eventos:
        Path(args.eventos).write_text(json.dumps(
            {"cenario": args.cenario, "seed": args.seed, "descricao": cen["descricao"],
             "parametros_mudados": mudados, "mundo": mundo(cen),
             "eventos": registo.EVENTOS, "resumo": resumo},
            ensure_ascii=False, default=str), encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps(
            {"cenario": args.cenario, "seed": args.seed, **resumo},
            ensure_ascii=False, indent=2), encoding="utf-8")

    for a in todos:                      # parar com limite de tempo (no Windows pode ficar pendurado)
        try:
            await asyncio.wait_for(a.stop(), timeout=3)
        except Exception:
            pass


def sair(codigo: int) -> None:
    """Termina o processo E o servidor XMPP embutido (senão fica a ocupar a porta 5222)."""
    for filho in multiprocessing.active_children():
        filho.kill()
    sys.stdout.flush()
    os._exit(codigo)


async def seguro():
    # O spade.run esconde exceções do main; por isso mostramo-las aqui.
    try:
        await main()
    except Exception:
        traceback.print_exc()
        sair(1)
    sair(0)


if __name__ == "__main__":
    spade.run(seguro(), embedded_xmpp_server=True)
