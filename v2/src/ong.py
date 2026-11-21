"""
ONG: papel RECEPTOR.

Responde às ofertas dos restaurantes e do armazém e recebe as entregas. Um abrigo seria o
mesmo código com outros parâmetros (categorias aceites e necessidade).

Regra de segurança do guia: "não declara necessidade acima do que consegue
guardar". Aqui: kg reservados + kg em mãos nunca passam da necessidade.

A necessidade renova-se: a ONG distribui `consumo_kg_h` por hora, e esse espaço
volta a ficar livre. É por isso que o estoque do armazém pode sair mais tarde.
"""
from __future__ import annotations

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour, PeriodicBehaviour

from . import config as C
from . import mensagens as M
from .config import ESCALA_S, TEMP_MAX_CONGELADO_C, TEMP_MAX_REFRIGERADO_C
from .registo import registar


class OngAgent(Agent):
    def __init__(self, jid, senha, pos, categorias, necessidade_kg, consumo_kg_h=0.0):
        super().__init__(jid, senha)
        self.pos = pos
        self.categorias = categorias            # o que aceita (ex.: {"seco", "refrigerado"})
        self.necessidade_kg = necessidade_kg    # quanto quer receber no total
        self.reservado_kg = 0.0                 # prometido a lotes que ainda não chegaram
        self.recebido_kg = 0.0                  # em mãos (recebido e ainda não distribuído)
        self.consumo_kg_h = consumo_kg_h        # quanto distribui por hora
        self.reservas: dict[str, float] = {}    # lote -> kg reservados
        self.recebido_total_kg = 0.0            # v2: tudo o que recebeu esta noite (equidade)
        self.nome = str(jid).split("@")[0]

    @property
    def livre_kg(self) -> float:
        return self.necessidade_kg - self.reservado_kg - self.recebido_kg

    async def setup(self):
        # A Inbox só vê PEDIDOS (ver mensagens.py).
        self.add_behaviour(self.Inbox(), M.template_pedidos())
        if self.consumo_kg_h > 0:
            self.add_behaviour(self.Distribuir(period=60 * ESCALA_S))   # uma vez por hora simulada

    class Distribuir(PeriodicBehaviour):
        """A ONG entrega comida às pessoas; o espaço volta a ficar livre."""

        async def run(self):
            a = self.agent
            kg = min(a.consumo_kg_h, a.recebido_kg)
            if kg > 0:
                a.recebido_kg -= kg
                registar(a.nome, "distribuiu", "", kg=kg, livre_kg=a.livre_kg)
            # v2, AnunciarNecessidade (P1): diz aos armazéns quanto espaço tem.
            # Não no primeiro ciclo: corre no arranque, antes de o armazém estar a
            # ouvir (e, até ao primeiro anúncio, o armazém já a trata como "com espaço").
            primeiro = not getattr(self, "ja_correu", False)
            self.ja_correu = True
            if C.ANUNCIAR_NECESSIDADE and not primeiro:
                for armazem in getattr(a, "armazens", []):
                    await M.enviar(self, M.criar(armazem, "inform", "necessidade", "",
                                                 {"livre_kg": a.livre_kg, "categorias": sorted(a.categorias)}))

    class Inbox(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=1)
            if msg is None:
                return
            a = self.agent
            proto, perf, lote_id = M.protocolo(msg), M.performativa(msg), M.lote(msg)

            # ------------------ AnunciarOferta (somos o respondente) -------
            if proto == "oferta" and perf == "cfp":
                lote = M.conteudo(msg)["lote"]
                aceita = lote["categoria"] in a.categorias and a.livre_kg > 0
                if not aceita:
                    registar(a.nome, "oferta_recusada", lote_id, categoria=lote["categoria"])
                    await M.enviar(self, M.responder(msg, "refuse", {"motivo": "não preciso"}))
                    return
                kg = min(lote["kg"], a.livre_kg)
                a.reservas[lote_id] = kg            # reserva JÁ na proposta, para não prometer em duplicado
                a.reservado_kg += kg
                registar(a.nome, "oferta_proposta", lote_id, kg=kg)
                # v2: diz também quanto já recebeu esta noite (o doador pesa a equidade).
                await M.enviar(self, M.responder(msg, "propose", {"kg": kg, "pos": list(a.pos),
                                                                 "recebido_kg": a.recebido_total_kg}))

            # reject-proposal = não fomos escolhidos; cancel = o restaurante desistiu depois.
            # Nos dois casos libertamos a reserva (senão os kg ficavam presos para sempre).
            # v2: um cancel com "kg" liberta só esses kg (uma parte do lote falhou;
            # as outras partes ainda vêm).
            elif proto == "oferta" and perf in ("reject-proposal", "cancel"):
                tinha = a.reservas.get(lote_id, 0)
                kg = M.conteudo(msg).get("kg") if perf == "cancel" else None
                solta = tinha if kg is None else min(kg, tinha)
                a.reservado_kg -= solta
                if tinha - solta <= 1e-9:
                    a.reservas.pop(lote_id, None)
                else:
                    a.reservas[lote_id] = tinha - solta
                registar(a.nome, "reserva_libertada", lote_id, motivo=perf, kg=round(solta, 2))

            elif proto == "oferta" and perf == "accept-proposal":
                # O lote pode ter sido repartido: ficamos só com os kg aceites.
                kg = M.conteudo(msg).get("kg")
                if kg is not None and lote_id in a.reservas:
                    a.reservado_kg -= a.reservas[lote_id] - kg
                    a.reservas[lote_id] = kg
                registar(a.nome, "destino_confirmado", lote_id, kg=kg)

            # ------------------ EntregarLote (somos o destino) -------------
            elif proto == "entrega" and perf == "inform":
                c = M.conteudo(msg)
                lote = c["lote"]
                # v2: um lote pode chegar em várias partes (dividido entre
                # resgatadores): cada entrega aceite só gasta a sua parte da
                # reserva. Se for recusada, a reserva fica até o doador a
                # cancelar (cancel com os kg dessa parte), para não a libertar
                # duas vezes e deixar as outras partes sem reserva.
                kg_reservado = a.reservas.get(lote_id, 0)
                motivo = self.inspecionar(lote, c["temperatura_c"], kg_reservado)
                if motivo:
                    registar(a.nome, "entrega_recusada", lote_id, motivo=motivo)
                    await M.enviar(self, M.responder(msg, "inform", {"resultado": "recusada", "motivo": motivo}))
                else:
                    usado = min(kg_reservado, lote["kg"])
                    a.reservado_kg -= usado
                    if kg_reservado - usado <= 1e-9:
                        a.reservas.pop(lote_id, None)
                    else:
                        a.reservas[lote_id] = kg_reservado - usado
                    a.recebido_kg += lote["kg"]
                    a.recebido_total_kg += lote["kg"]
                    registar(a.nome, "entrega_aceita", lote_id, kg=lote["kg"],
                             total_recebido=a.recebido_kg)
                    await M.enviar(self, M.responder(msg, "inform", {"resultado": "confirmada"}))

        def inspecionar(self, lote: dict, temperatura_c: float, kg_reservado: float) -> str | None:
            """InspecionarLote. Devolve o motivo da recusa, ou None se estiver tudo bem."""
            if lote["kg"] > kg_reservado + 1e-9:
                return "kg acima do reservado"
            if lote["categoria"] == "refrigerado" and temperatura_c > TEMP_MAX_REFRIGERADO_C:
                return "quebra da cadeia de frio"
            if lote["categoria"] == "congelado" and temperatura_c > TEMP_MAX_CONGELADO_C:
                return "quebra da cadeia de frio"
            return None
