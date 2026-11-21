"""
Armazém: papéis ARMAZENADOR e OPERADOR (Gaia: um agente pode desempenhar
vários papéis).

O armazém é um SERVIÇO de armazenagem, não um coordenador: não decide destinos
por ninguém, só decide o que entra (conforme o espaço da zona) e o que volta a
oferecer. Se o armazém falhar, os restaurantes continuam a oferecer direto às ONGs.
O seu valor é no TEMPO: guarda o excedente de agora e oferece-o quando as ONGs
voltarem a ter espaço (a necessidade delas renova-se à medida que distribuem).

Ciclo de um lote no armazém:
  1. AnunciarOferta (respondente) -> propõe os kg que cabem na zona e RESERVA-os
  2. EntregarLote                  -> inspeciona; aceite, o lote fica na doca
  3. tarefa "receber" (operador)   -> da doca para a zona. Um lote de frio só pode
                                      esperar LIMITE_FORA_DO_FRIO_MIN na doca: passado
                                      esse prazo sem operador, o armazém descarta-o
  4. tarefa "controlar" (operador) -> em cada ciclo, descarta o que passou da validade
  5. AnunciarOferta (doador)       -> em cada ciclo, oferece o estoque às ONGs, um item
                                      de cada vez, o que vence primeiro primeiro (FEFO)
  6. tarefa "preparar" (operador)  -> separa o pedido
  7. ContratarResgate (doador)     -> mesmo código do restaurante (doador.py)

Operadores: não são agentes separados (decisão do grupo). São um recurso
interno: cada um tem um nome e as funções que sabe fazer, e só faz uma tarefa
de cada vez. As tarefas à espera formam uma fila por prioridade: um operador
livre pega sempre a mais urgente que sabe fazer (a de prazo mais próximo).
É isto que limita a vazão do armazém.
"""
from __future__ import annotations

import asyncio
import itertools

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour, OneShotBehaviour, PeriodicBehaviour

from . import config as C
from . import mensagens as M
from .config import (FECHO_MIN, CICLO_ESTOQUE_MIN, DURACAO_TAREFAS_MIN, ESCALA_S, LIMITE_FORA_DO_FRIO_MIN,
                     PRAZO_RESPOSTAS_S, TEMP_MAX_CONGELADO_C, TEMP_MAX_REFRIGERADO_C)
from .doador import ConduzirLote, receber_testemunho
from .registo import agora_min, registar

CATEGORIAS_DE_FRIO = ("refrigerado", "congelado")


def vencimento(lote: dict) -> float:
    """Minuto simulado em que o lote deixa de ser seguro."""
    return lote["criado_min"] + lote["validade_min"]


class ArmazemAgent(Agent):
    def __init__(self, jid, senha, pos, zonas, operadores, ongs, resgatadores):
        """
        zonas        : {categoria: capacidade em kg}
        operadores   : lista de {"nome", "funcoes"} (funções: receber, controlar, preparar)
        ongs         : lista de (jid, pos) dos receptores a quem oferece o estoque
        resgatadores : lista de jids dos resgatadores que conhece
        """
        super().__init__(jid, senha)
        self.nome = str(jid).split("@")[0]
        self.pos = pos
        self.ongs = ongs
        self.resgatadores = resgatadores
        self.reputacao: dict[str, tuple[int, int]] = {}   # resgatador -> (cumpridas, falhas)
        self.testemunhos: dict[str, tuple[int, int]] = {} # v2: o que os outros doadores contaram
        self.outros_doadores: list[str] = []              # v2: a quem contar testemunhos
        self.necessidades: dict[str, tuple] = {}          # v2: ONG -> (livre_kg, categorias) anunciados

        self.capacidades_kg = dict(zonas)
        self.armazenado_kg = {c: 0.0 for c in zonas}   # inclui o que está na doca
        self.reservado_kg = {c: 0.0 for c in zonas}    # prometido a entregas a caminho
        self.reservas: dict[str, tuple[str, float]] = {}   # lote -> (categoria, kg)

        # Estoque: id do item -> lote (com os kg que ainda há). O id do item é
        # diferente do id do lote original, para as conversas não se misturarem.
        self.inventario: dict[str, dict] = {}
        self.em_curso: set[str] = set()       # itens a ser oferecidos/enviados agora
        self.tarefas_ativas = 0               # receções e envios em andamento

        self.operadores = [{"nome": o["nome"], "funcoes": set(o["funcoes"]), "livre": True}
                           for o in operadores]
        self.fila: list[dict] = []            # tarefas à espera de operador
        self._ordem = itertools.count()       # desempate por ordem de chegada
        self._mudou: asyncio.Condition | None = None

    # ---- capacidade ----------------------------------------------------------
    def livre_kg(self, categoria: str) -> float:
        """Capacidade disponível = capacidade - armazenado - reservado."""
        if categoria not in self.capacidades_kg:
            return 0.0
        return (self.capacidades_kg[categoria]
                - self.armazenado_kg[categoria] - self.reservado_kg[categoria])

    def candidatas(self, categoria: str) -> list:
        """
        v2: a quem vale a pena oferecer. Com AnunciarNecessidade, só às ONGs que
        anunciaram espaço para esta categoria (ou que ainda não disseram nada).
        """
        if not C.ANUNCIAR_NECESSIDADE:
            return self.ongs
        out = []
        for jid, pos in self.ongs:
            info = self.necessidades.get(jid)
            if info is None or (info[0] > 0 and categoria in info[1]):
                out.append((jid, pos))
        return out

    def ocioso(self) -> bool:
        """Sem tarefas em andamento e sem estoque."""
        return self.tarefas_ativas == 0 and not self.inventario

    def descartar_vencidos(self) -> None:
        """Tarefa "controlar": descarta do estoque o que passou da validade
        (menos o que está a ser oferecido ou preparado nesse momento)."""
        agora = agora_min()
        for item_id, item in list(self.inventario.items()):
            if item_id not in self.em_curso and agora > vencimento(item):
                self.tirar_do_estoque(item_id, item["kg"], motivo="validade expirada")

    def tirar_do_estoque(self, item_id: str, kg: float, motivo: str | None = None):
        item = self.inventario.get(item_id)
        if item is None:
            return
        kg = min(kg, item["kg"])
        item["kg"] -= kg
        self.armazenado_kg[item["categoria"]] -= kg
        if motivo:
            registar(self.nome, "lote_descartado", item_id, kg=kg, motivo=motivo)
        if item["kg"] <= 1e-9:
            del self.inventario[item_id]

    # ---- operadores (papel OPERADOR) -----------------------------------------
    async def executar_tarefa(self, funcao: str, item_id: str, prazo_min: float,
                              espera_max_min: float | None = None) -> bool:
        """
        Põe a tarefa na fila e espera que um operador livre que saiba `funcao` a
        pegue. Entre as tarefas à espera da mesma função, o operador pega a de
        `prazo_min` mais próximo (FEFO). Se `espera_max_min` for dado e ninguém
        pegar na tarefa dentro desse prazo, ela sai da fila e devolve False.
        """
        pedido_min = agora_min()
        tarefa = {"funcao": funcao, "prazo": prazo_min, "ordem": next(self._ordem)}

        def e_a_minha_vez() -> bool:
            if not any(o["livre"] and funcao in o["funcoes"] for o in self.operadores):
                return False
            mesma_funcao = [t for t in self.fila if t["funcao"] == funcao]
            return tarefa is min(mesma_funcao, key=lambda t: (t["prazo"], t["ordem"]))

        prazo_s = None if espera_max_min is None else espera_max_min * ESCALA_S
        async with self._mudou:
            self.fila.append(tarefa)
            try:
                await asyncio.wait_for(self._mudou.wait_for(e_a_minha_vez), timeout=prazo_s)
                op = next(o for o in self.operadores if o["livre"] and funcao in o["funcoes"])
                op["livre"] = False
            except asyncio.TimeoutError:
                return False
            finally:
                self.fila.remove(tarefa)
                self._mudou.notify_all()
        try:
            registar(self.nome, "tarefa_iniciada", item_id, operador=op["nome"],
                     funcao=funcao, espera_min=round(agora_min() - pedido_min, 1))
            await M.dormir_minutos(DURACAO_TAREFAS_MIN[funcao])
            return True
        finally:
            async with self._mudou:
                op["livre"] = True
                self._mudou.notify_all()

    # -------------------------------------------------------------------------
    async def setup(self):
        self._mudou = asyncio.Condition()
        self.add_behaviour(self.Inbox(), M.template_pedidos())
        self.add_behaviour(self.CicloEstoque(period=CICLO_ESTOQUE_MIN * ESCALA_S))

    # ---- pedidos que chegam (papel ARMAZENADOR, respondente) ------------------
    class Inbox(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=1)
            if msg is None:
                return
            a = self.agent
            proto, perf, lote_id = M.protocolo(msg), M.performativa(msg), M.lote(msg)

            # ---- v2: AnunciarNecessidade (P1) e TrocarTestemunho --------------
            if proto == "necessidade" and perf == "inform":
                c = M.conteudo(msg)
                a.necessidades[str(msg.sender).split("/")[0]] = (c["livre_kg"], set(c["categorias"]))
                return
            if proto == "testemunho" and perf == "inform":
                receber_testemunho(a, msg)
                return

            # ---- AnunciarOferta: alguém quer guardar um lote ----------------
            if proto == "oferta" and perf == "cfp":
                lote = M.conteudo(msg)["lote"]
                kg = min(lote["kg"], a.livre_kg(lote["categoria"]))
                if kg <= 0:
                    registar(a.nome, "armazem_recusou", lote_id, motivo="sem capacidade na zona")
                    await M.enviar(self, M.responder(msg, "refuse", {"motivo": "sem capacidade na zona"}))
                    return
                # Reservar já, para não prometer o mesmo espaço a dois doadores.
                a.reservas[lote_id] = (lote["categoria"], kg)
                a.reservado_kg[lote["categoria"]] += kg
                registar(a.nome, "armazem_propos", lote_id, kg=kg)
                await M.enviar(self, M.responder(msg, "propose", {"kg": kg, "pos": list(a.pos)}))

            elif proto == "oferta" and perf == "accept-proposal":
                registar(a.nome, "destino_confirmado", lote_id)

            elif proto == "oferta" and perf in ("reject-proposal", "cancel"):
                # v2: um cancel com "kg" liberta só esses kg (uma parte do lote falhou).
                reserva = a.reservas.get(lote_id)
                kg = M.conteudo(msg).get("kg") if perf == "cancel" else None
                if reserva:
                    solta = reserva[1] if kg is None else min(kg, reserva[1])
                    a.reservado_kg[reserva[0]] -= solta
                    if reserva[1] - solta <= 1e-9:
                        a.reservas.pop(lote_id, None)
                    else:
                        a.reservas[lote_id] = (reserva[0], reserva[1] - solta)
                registar(a.nome, "reserva_libertada", lote_id, motivo=perf)

            # ---- EntregarLote: inspeção na passagem de mão -------------------
            elif proto == "entrega" and perf == "inform":
                c = M.conteudo(msg)
                lote = c["lote"]
                # v2: o lote pode chegar em várias partes; cada parte aceite gasta
                # a sua parte da reserva. Se for recusada, a reserva fica até o
                # doador a cancelar (cancel com os kg dessa parte).
                reserva = a.reservas.get(lote_id)
                motivo = self.inspecionar(lote, c["temperatura_c"], reserva)
                if motivo:
                    registar(a.nome, "entrega_recusada", lote_id, motivo=motivo)
                    await M.enviar(self, M.responder(msg, "inform", {"resultado": "recusada", "motivo": motivo}))
                    return
                if reserva:
                    usado = min(reserva[1], lote["kg"])
                    a.reservado_kg[reserva[0]] -= usado
                    if reserva[1] - usado <= 1e-9:
                        a.reservas.pop(lote_id, None)
                    else:
                        a.reservas[lote_id] = (reserva[0], reserva[1] - usado)

                # Aceite: o espaço passa de reservado a ocupado e o lote fica na doca.
                a.armazenado_kg[lote["categoria"]] += lote["kg"]
                registar(a.nome, "entrega_aceita", lote_id, categoria=lote["categoria"],
                         kg=lote["kg"], total_armazenado=a.armazenado_kg[lote["categoria"]])
                await M.enviar(self, M.responder(msg, "inform", {"resultado": "confirmada"}))
                a.tarefas_ativas += 1
                a.add_behaviour(a.Receber(lote))

        @staticmethod
        def inspecionar(lote: dict, temperatura_c: float, reserva) -> str | None:
            """InspecionarLote. Devolve o motivo da recusa, ou None se estiver tudo bem."""
            if reserva is None:
                return "lote sem reserva"
            categoria, kg = reserva
            if lote["categoria"] != categoria:
                return "categoria diferente da reserva"
            if lote["kg"] > kg + 1e-9:
                return "kg acima do reservado"
            if categoria == "refrigerado" and temperatura_c > TEMP_MAX_REFRIGERADO_C:
                return "quebra da cadeia de frio"
            if categoria == "congelado" and temperatura_c > TEMP_MAX_CONGELADO_C:
                return "quebra da cadeia de frio"
            return None

    # ---- tarefa "receber": da doca para a zona --------------------------------
    class Receber(OneShotBehaviour):
        def __init__(self, lote: dict):
            super().__init__()
            self.lote = lote

        async def run(self):
            a, lote = self.agent, self.lote
            item_id = f"{lote['id']}-A"          # nova identidade dentro do armazém
            n = 2
            while item_id in a.inventario:       # v2: o mesmo lote pode chegar em várias partes
                item_id = f"{lote['id']}#{n}-A"
                n += 1
            a.inventario[item_id] = {**lote, "id": item_id}
            a.em_curso.add(item_id)              # ainda na doca: não se oferece
            try:
                # Um lote de frio só pode esperar na doca até LIMITE_FORA_DO_FRIO_MIN.
                # O armazém vigia a doca (MonitorarTemperatura): passado o limite sem
                # operador, descarta-o logo, sem esperar que alguém fique livre.
                prazo = vencimento(lote)
                limite = None
                if lote["categoria"] in CATEGORIAS_DE_FRIO:
                    limite = LIMITE_FORA_DO_FRIO_MIN
                    prazo = min(prazo, agora_min() + limite)
                if await a.executar_tarefa("receber", item_id, prazo, espera_max_min=limite):
                    registar(a.nome, "lote_armazenado", item_id, categoria=lote["categoria"],
                             kg=lote["kg"])
                else:
                    a.tirar_do_estoque(item_id, lote["kg"],
                                       motivo=f"mais de {LIMITE_FORA_DO_FRIO_MIN} min fora do frio na doca")
            finally:
                a.em_curso.discard(item_id)
                a.tarefas_ativas -= 1

    # ---- ciclo: "controlar" e voltar a oferecer o estoque ----------------------
    class CicloEstoque(PeriodicBehaviour):
        async def run(self):
            a = self.agent
            if not [i for i in a.inventario if i not in a.em_curso]:
                return

            # Controlar estoque: descartar o que passou da validade.
            await a.executar_tarefa("controlar", a.nome, agora_min() + CICLO_ESTOQUE_MIN)
            a.descartar_vencidos()

            # Depois do fecho da noite não se lançam envios novos: o estoque fica
            # para o dia seguinte (os envios já em curso terminam).
            if agora_min() >= FECHO_MIN:
                return

            # Oferecer o estoque, um item de cada vez, o que vence primeiro primeiro
            # (FEFO). Assim o espaço livre das ONGs vai para o mais urgente.
            livres = [i for i in a.inventario if i not in a.em_curso]
            for item_id in sorted(livres, key=lambda i: vencimento(a.inventario[i])):
                if item_id not in a.inventario:
                    continue
                anunciado = asyncio.Event()
                a.em_curso.add(item_id)
                a.tarefas_ativas += 1
                a.add_behaviour(a.OferecerEstoque(item_id, anunciado), M.template_respostas(item_id))
                try:   # só passa ao próximo item quando este já tiver destino (ou não)
                    await asyncio.wait_for(anunciado.wait(), timeout=PRAZO_RESPOSTAS_S + 1)
                except asyncio.TimeoutError:
                    pass

    # ---- o armazém como DOADOR do seu estoque ----------------------------------
    class OferecerEstoque(ConduzirLote):
        def __init__(self, item_id: str, anunciado: asyncio.Event):
            super().__init__()
            self.item_id = item_id
            self.anunciado = anunciado

        async def run(self):
            a, item_id = self.agent, self.item_id
            try:
                item = a.inventario[item_id]
                oferta = {**item, "doador": str(a.jid), "origem": list(a.pos)}
                # Como o restaurante (D13): o item reparte-se pelas ONGs que o querem.
                escolhidos = await self.anunciar_oferta(oferta, a.candidatas(item["categoria"]), dividir=True)
                self.anunciado.set()
                if not escolhidos:
                    return          # fica em estoque; volta a ser oferecido no próximo ciclo

                await a.executar_tarefa("preparar", item_id, vencimento(item))
                for destino in escolhidos:
                    resultado = await self.contratar_resgate({**oferta, "kg": destino["kg"]},
                                                             destino, "ong")
                    # "entregue" ou "descartado": os kg saíram do armazém (o descarte
                    # já ficou registado em doador.py). "perdido": nenhum resgatador
                    # consegue fazer esta viagem; essa parte fica e volta a ser
                    # oferecida no próximo ciclo (talvez a uma ONG mais perto).
                    if resultado in ("entregue", "descartado"):
                        a.tirar_do_estoque(item_id, destino["kg"])
            finally:
                self.anunciado.set()
                a.em_curso.discard(item_id)
                a.tarefas_ativas -= 1
