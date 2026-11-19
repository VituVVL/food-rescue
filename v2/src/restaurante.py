"""
Restaurante: papel DOADOR.

É quem tem o lote, por isso é quem conduz a conversa (é o "gestor" do Contract
Net). Para cada lote faz, em ordem:

  1. AnunciarOferta às ONGs que conhece    -> o lote reparte-se pelas ONGs, cada
                                              uma com o que precisa (D13)
  2. AnunciarOferta do excedente ao armazém -> o armazém guarda o que nenhuma ONG quer
  3. ContratarResgate para cada parte       -> um resgatador leva cada parte
  4. Se sobrou alguma parte sem destino, espera e volta ao passo 1 (OL1)

Não há ninguém a mandar: o restaurante só fala com quem conhece
(todos os receptores e armazéns), e cada um responde ou recusa por conta própria.
O código das conversas está em doador.py (é o mesmo que o armazém usa).
"""
from __future__ import annotations

import asyncio
from collections import deque

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour, OneShotBehaviour

from . import mensagens as M
from . import config as C
from .config import PAUSA_ENTRE_LOTES_S, PAUSA_SE_OCUPADOS_MIN
from .doador import ConduzirLote, receber_testemunho
from .registo import agora_min, registar


class RestauranteAgent(Agent):
    def __init__(self, jid, senha, pos, ongs, resgatadores, armazens, lotes, ao_terminar,
                 pausa_s: float = PAUSA_ENTRE_LOTES_S):
        """
        ongs         : lista de (jid, pos) das ONGs que este restaurante conhece
        resgatadores : lista de jids dos resgatadores que conhece
        armazens     : lista de (jid, pos) dos armazéns que conhece
        lotes        : lista de dicionários (categoria, kg, validade_min)
        ao_terminar  : função chamada quando todos os lotes tiverem acabado
        pausa_s      : segundos reais entre dois lotes (o cenário S2 usa menos)
        """
        super().__init__(jid, senha)
        self.pos = pos
        self.ongs = ongs
        self.resgatadores = resgatadores
        self.armazens = armazens
        self.lotes = lotes
        self.ao_terminar = ao_terminar
        self.pausa_s = pausa_s
        self.nome = str(jid).split("@")[0]
        self.lotes_pendentes = len(lotes)
        self.reputacao: dict[str, tuple[int, int]] = {}   # resgatador -> (cumpridas, falhas)
        self.testemunhos: dict[str, tuple[int, int]] = {} # v2: o que os outros doadores contaram
        self.excluidos: set[str] = set()                  # v2: resgatadores que sumiram com comida
        self.doado: dict[str, float] = {}                 # v2: kg já doados a cada ONG (equidade)
        self.outros_doadores: list[str] = []              # v2: a quem contar testemunhos

    async def setup(self):
        self.add_behaviour(self.GerarLotes())
        self.add_behaviour(self.Testemunhos(), M.template_pedidos())

    class Testemunhos(CyclicBehaviour):
        """v2: ouve o que os outros doadores contam sobre os resgatadores."""

        async def run(self):
            msg = await self.receive(timeout=1)
            if msg is not None and M.protocolo(msg) == "testemunho":
                receber_testemunho(self.agent, msg)

    # -------------------------------------------------------------------------
    class GerarLotes(OneShotBehaviour):
        """Gera os lotes um a um e lança uma GerirLote para cada um."""

        async def run(self):
            a = self.agent
            for i, dados in enumerate(a.lotes, start=1):
                await asyncio.sleep(a.pausa_s)
                lote = {"id": f"{a.nome}-L{i}", "doador": str(a.jid), "origem": list(a.pos),
                        "criado_min": round(agora_min(), 1), **dados}
                registar(a.nome, "lote_gerado", lote["id"],
                         categoria=lote["categoria"], kg=lote["kg"])
                # Cada lote tem o seu comportamento, que só vê as RESPOSTAS desse lote.
                a.add_behaviour(a.GerirLote(lote), M.template_respostas(lote["id"]))

    # -------------------------------------------------------------------------
    class GerirLote(ConduzirLote):
        """A vida de um lote, do ponto de vista do restaurante."""

        pode_dividir_transporte = True

        def __init__(self, lote: dict):
            super().__init__()
            self.lote = lote

        async def run(self):
            try:
                await self.conduzir()
            finally:
                self.agent.lotes_pendentes -= 1
                if self.agent.lotes_pendentes == 0:
                    self.agent.ao_terminar()

        async def conduzir(self):
            """
            Regra OL1 (nenhum lote esquecido): enquanto sobrar alguma parte do lote
            sem destino, o restaurante volta a oferecê-la, de PAUSA_SE_OCUPADOS_MIN
            em PAUSA_SE_OCUPADOS_MIN, até o lote vencer. Os destinos podem estar só
            momentaneamente cheios: reservas de outras ofertas ao mesmo tempo, ou
            ONGs que ainda não distribuíram.
            """
            a, lote = self.agent, self.lote
            restante = lote["kg"]
            while restante > 0:
                if agora_min() > lote["criado_min"] + lote["validade_min"]:
                    registar(a.nome, "lote_descartado", lote["id"], kg=restante,
                             motivo="validade expirada sem destino")
                    return
                partes = await self.procurar_destinos({**lote, "kg": restante})
                if not partes:
                    if self.fechado():
                        registar(a.nome, "lote_descartado", lote["id"], kg=restante,
                                 motivo="sobra do dia: restaurante fechou sem destino")
                        return
                    registar(a.nome, "sem_destino", lote["id"], kg=restante,
                             motivo="nenhum destino com capacidade; volta a oferecer")
                    await M.dormir_minutos(PAUSA_SE_OCUPADOS_MIN)
                    continue

                # Um resgatador para cada parte. Em sequência: com poucos
                # resgatadores, em paralelo daria "ocupado". v2: se uma parte não
                # cabe em nenhum veículo livre, divide-se e o resto entra na fila.
                fila = deque(partes)
                while fila:
                    parte, destino, tipo = fila.popleft()
                    restante -= parte["kg"]
                    self.resto_transporte = None
                    resultado = await self.contratar_resgate(parte, destino, tipo)
                    kg_feito = parte["kg"]
                    if self.resto_transporte:
                        kg_feito -= self.resto_transporte["kg"]
                        restante += self.resto_transporte["kg"]
                        fila.append((self.resto_transporte, destino, tipo))
                    if resultado == "perdido":
                        registar(a.nome, "lote_perdido", parte["id"], kg=kg_feito,
                                 motivo="nenhum resgatador consegue levar; fica no restaurante e estraga")
                    elif resultado == "fechou":
                        registar(a.nome, "lote_descartado", parte["id"], kg=kg_feito,
                                 motivo="sobra do dia: restaurante fechou sem transporte")
                    elif resultado == "entregue" and tipo == "ong":
                        a.doado[destino["jid"]] = a.doado.get(destino["jid"], 0.0) + kg_feito

        def espera_por_ong(self, lote: dict) -> bool:
            """
            v2: um refrigerado ainda novo espera por uma ONG em vez de ir para o
            armazém (a doca e a 2.ª viagem gastam-lhe validade). Espera até
            ESPERA_ONG_FRIO da validade; depois disso, ou no fecho, vai para o armazém.
            """
            if lote["categoria"] != "refrigerado" or self.fechado():
                return False
            idade = agora_min() - lote["criado_min"]
            return idade < C.ESPERA_ONG_FRIO * lote["validade_min"]

        async def procurar_destinos(self, lote: dict) -> list[tuple[dict, dict, str]]:
            """AnunciarOferta: primeiro às ONGs (entrega direta a quem precisa),
            repartindo o lote por várias se nenhuma o quiser todo (D13); o excedente
            ao armazém (serviço de armazenagem). Devolve as partes como
            (lote com os kg da parte, destino, tipo)."""
            a = self.agent
            partes = []
            for ong in await self.anunciar_oferta(lote, a.ongs, dividir=True):
                partes.append(({**lote, "kg": ong["kg"]}, ong, "ong"))
            excedente = lote["kg"] - sum(p["kg"] for p, _, _ in partes)
            if excedente > 1e-9 and self.espera_por_ong(lote):
                registar(a.nome, "espera_por_ong", lote["id"], kg=round(excedente, 2))
                excedente = 0          # v2: o refrigerado ainda espera por uma ONG (OL1 volta a oferecer)
            if excedente > 1e-9:
                for armazem in await self.anunciar_oferta({**lote, "kg": excedente}, a.armazens):
                    partes.append(({**lote, "kg": armazem["kg"]}, armazem, "armazem"))
            return partes
