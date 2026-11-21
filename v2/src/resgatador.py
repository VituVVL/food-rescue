"""
Resgatador: papel RESGATADOR (transportador).

Voluntário com veículo. Responde aos pedidos de transporte (Contract Net):
propõe um tempo se conseguir fazer o serviço, recusa se não conseguir. Se for
escolhido, vai buscar o lote ao restaurante e entrega-o ao destino.

Regras de segurança do guia que já aparecem aqui:
  - nunca aceita mais que a capacidade;
  - nunca aceita lote refrigerado ou congelado sem caixa térmica;
  - só leva um lote de cada vez;
  - nunca aceita uma viagem que não faz sentido: um lote de frio que ficaria
    mais de LIMITE_FORA_DO_FRIO_MIN fora da refrigeração (da recolha à entrega),
    ou um lote que chegaria ao destino já fora da validade.
Não há raio: todos conhecem todos. É a viabilidade da viagem que limita.

Imprevistos (Fatia 4): depois de ACEITE, o resgatador pode desistir (avisa com
failure), não aparecer (não responde mais) ou ter a caixa térmica a falhar no
caminho (o lote de frio chega quente e é recusado na inspeção). As
probabilidades vêm de config.py e cada resgatador tira-as do seu próprio
gerador aleatório (ver README: a seed não garante a mesma corrida).

Verificação na recolha (Bloco B, cenário S4): o resgatador também desempenha o
papel VERIFICADOR quando recebe o lote do doador. Se um lote de frio já está
quente na recolha (rotulagem errada), recusa levá-lo e avisa o doador, em vez
de fazer uma viagem que acabaria em recusa no destino.
"""
from __future__ import annotations

import random
import zlib

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour, OneShotBehaviour

from . import mensagens as M
from . import config as C
from .config import LIMITE_FORA_DO_FRIO_MIN, PRAZO_RESPOSTAS_S, distancia, fora_do_frio
from .registo import agora_min, registar


TEMPO_DE_MANUSEIO_MIN = 5          # minutos para carregar ou descarregar

TEMPERATURA_REFRIGERADO_C = 3      # temperatura simulada para alimentos refrigerados
TEMPERATURA_CONGELADO_C = -18      # temperatura simulada para alimentos congelados
TEMPERATURA_SEM_CAIXA_C = 12       # temperatura simulada sem caixa térmica



class ResgatadorAgent(Agent):
    def __init__(self, jid, senha, pos, capacidade_kg, caixa_termica, velocidade_km_min,
                 imprevistos: dict | None = None):
        """imprevistos: probabilidades próprias (prob_desiste, prob_nao_aparece,
        prob_falha_caixa); o que faltar vem de config.py."""
        super().__init__(jid, senha)
        self.pos = pos
        self.capacidade_kg = capacidade_kg
        self.caixa_termica = caixa_termica
        self.velocidade = velocidade_km_min
        self.ocupado = False
        self.pedidos: dict[str, dict] = {}   # lote -> detalhes do cfp a que nos propusemos
        self.nome = str(jid).split("@")[0]
        imp = imprevistos or {}
        self.prob_desiste = imp.get("prob_desiste", C.PROB_DESISTE)
        self.prob_nao_aparece = imp.get("prob_nao_aparece", C.PROB_NAO_APARECE)
        self.prob_falha_caixa = imp.get("prob_falha_caixa", C.PROB_FALHA_CAIXA)
        self.prob_avaria = imp.get("prob_avaria", C.PROB_AVARIA)        # v2
        self.prob_acidente = imp.get("prob_acidente", C.PROB_ACIDENTE)  # v2
        # Um gerador por resgatador, com seed derivada do nome: reprodutível.
        self.sorte = random.Random(C.SEED + zlib.crc32(self.nome.encode()))

    def sortear_imprevisto(self) -> str | None:
        """Tira à sorte o que vai correr mal neste transporte (ou None)."""
        x = self.sorte.random()
        if x < self.prob_nao_aparece:
            return "nao_aparece"
        if x < self.prob_nao_aparece + self.prob_desiste:
            return "desiste"
        if self.sorte.random() < self.prob_falha_caixa:
            return "falha_caixa"
        y = self.sorte.random()                     # v2: imprevistos depois da recolha
        if y < self.prob_avaria:
            return "avaria"
        if y < self.prob_avaria + self.prob_acidente:
            return "acidente"
        return None

    async def setup(self):
        self.add_behaviour(self.Inbox(), M.template_pedidos())

    # ---- EstimarUtilidade: atividade interna (sublinhada no guia) -----------
    def estimar_minutos(self, origem, destino) -> float:
        km = distancia(self.pos, tuple(origem)) + distancia(tuple(origem), tuple(destino))
        return km / self.velocidade + 2 * TEMPO_DE_MANUSEIO_MIN

    def minutos_com_carga(self, origem, destino) -> float:
        """Da recolha à entrega: carregar, viajar e descarregar."""
        return distancia(tuple(origem), tuple(destino)) / self.velocidade + 2 * TEMPO_DE_MANUSEIO_MIN

    def minutos_fora_do_frio(self, lote: dict, pos_destino) -> float:
        """
        Minutos que o lote passa fora da refrigeração, da recolha à entrega.
        v2, transbordo: se o lote já foi recolhido por outro veículo (que avariou),
        conta desde ESSA recolha: a viagem até à avaria, a espera por nós e a
        nossa viagem. O relógio não recomeça na nova recolha.
        """
        fora = self.minutos_com_carga(lote["origem"], pos_destino)
        if lote.get("recolhido_min") is not None:
            chegada_a_recolha = agora_min() + distancia(self.pos, tuple(lote["origem"])) / self.velocidade
            fora += chegada_a_recolha - lote["recolhido_min"]
        return fora

    def recusa_porque(self, lote: dict, pos_destino) -> str | None:
        """Devolve o motivo para NÃO levar o lote, ou None se puder levar."""
        if self.ocupado:
            return "ocupado"
        if lote["kg"] > self.capacidade_kg:
            return "acima da capacidade"
        frio = lote["categoria"] in ("refrigerado", "congelado")
        if frio and not self.caixa_termica:
            return "sem caixa térmica"
        if frio and self.minutos_fora_do_frio(lote, pos_destino) > LIMITE_FORA_DO_FRIO_MIN:
            return "viagem longa demais para frio"
        chegada = agora_min() + self.estimar_minutos(lote["origem"], pos_destino)
        if chegada > lote["criado_min"] + lote["validade_min"]:
            return "chegaria fora da validade"
        return None

    # -------------------------------------------------------------------------
    class Inbox(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=1)
            if msg is None or M.protocolo(msg) != "resgate":
                return
            a = self.agent
            perf, lote_id = M.performativa(msg), M.lote(msg)

            # ---- ContratarResgate: pedem-nos uma proposta -------------------
            if perf == "cfp":
                c = M.conteudo(msg)
                motivo = a.recusa_porque(c["lote"], c["pos_destino"])
                if motivo:
                    registar(a.nome, "resgate_recusado", lote_id, motivo=motivo)
                    # v2: com a capacidade, o doador pode dividir o lote.
                    await M.enviar(self, M.responder(msg, "refuse", {"motivo": motivo,
                                                                    "capacidade_kg": a.capacidade_kg}))
                    return
                tempo = round(a.estimar_minutos(c["lote"]["origem"], c["pos_destino"]), 1)
                recolha = round(distancia(a.pos, tuple(c["lote"]["origem"])) / a.velocidade
                                + TEMPO_DE_MANUSEIO_MIN, 1)
                registar(a.nome, "resgate_proposto", lote_id, tempo_min=tempo)
                a.pedidos[lote_id] = c      # guardamos os detalhes para o caso de sermos escolhidos
                # Na proposta vai também quando chega à recolha: é por isso que o
                # doador sabe a que horas devia aparecer alguém (ConfirmarColeta).
                await M.enviar(self, M.responder(msg, "propose", {"tempo_min": tempo,
                                                                 "recolha_min": recolha,
                                                                 "capacidade_kg": a.capacidade_kg}))
                # NOTA para a Fatia 4: entre o propose e o accept outro cfp pode chegar e
                # nós voltaríamos a propor. Aqui basta tratar isso no accept (abaixo).

            # ---- fomos escolhidos ------------------------------------------
            elif perf == "accept-proposal":
                if a.ocupado or lote_id not in a.pedidos:
                    # Já fomos escolhidos por outro lote: desistimos e avisamos (failure).
                    await M.enviar(self, M.responder(msg, "failure", {"motivo": "ocupado"}))
                    return
                imprevisto = a.sortear_imprevisto()
                if imprevisto == "nao_aparece":
                    # Não responde mais. Só fica no registo (instrumentação):
                    # o doador só vai perceber quando o prazo acabar.
                    a.pedidos.pop(lote_id, None)
                    registar(a.nome, "imprevisto", lote_id, tipo="não aparece")
                    return
                a.ocupado = True
                if imprevisto == "desiste":
                    a.add_behaviour(a.Desistir(msg))
                else:
                    a.add_behaviour(a.Entrega(msg, falha_caixa=imprevisto == "falha_caixa",
                                              depois=imprevisto if imprevisto in ("avaria", "acidente") else None),
                                    M.template_respostas(lote_id))

            elif perf == "reject-proposal":
                registar(a.nome, "resgate_nao_escolhido", lote_id)

    # -------------------------------------------------------------------------
    class Desistir(OneShotBehaviour):
        """Imprevisto: aceitou, mas desiste a meio do caminho para a recolha e avisa."""

        def __init__(self, msg_accept):
            super().__init__()
            self.accept = msg_accept

        async def run(self):
            a = self.agent
            lote_id = M.lote(self.accept)
            try:
                dados = a.pedidos.pop(lote_id)
                km = distancia(a.pos, tuple(dados["lote"]["origem"])) / 2
                await M.dormir_minutos(km / a.velocidade)
                registar(a.nome, "imprevisto", lote_id, tipo="desistiu")
                registar(a.nome, "viagem", lote_id, km=km)
                await M.enviar(self, M.criar(M.quem(self.accept), "failure", "resgate", lote_id,
                                        {"motivo": "desistiu"}, fase="resposta"))
            finally:
                a.ocupado = False

    class Entrega(OneShotBehaviour):
        """Vai ao doador, vai ao destino, entrega e avisa o doador."""

        def __init__(self, msg_accept, falha_caixa: bool = False, depois: str | None = None):
            super().__init__()
            self.accept = msg_accept
            self.falha_caixa = falha_caixa
            self.depois = depois          # v2: "avaria" ou "acidente", depois de recolher

        async def run(self):
            a = self.agent
            lote_id = M.lote(self.accept)
            restaurante = M.quem(self.accept)
            km = 0
            try:
                dados = a.pedidos.pop(lote_id)
                lote, destino, pos_destino = dados["lote"], dados["destino"], dados["pos_destino"]

                # 1) ir buscar ao restaurante
                ida = distancia(a.pos, tuple(lote["origem"]))
                await M.dormir_minutos(ida / a.velocidade + TEMPO_DE_MANUSEIO_MIN)
                km += ida
                a.pos = tuple(lote["origem"])

                # Verificação na recolha: um lote de frio mal rotulado já vem quente.
                # Não vale a pena levá-lo: o doador fica a saber e descarta-o.
                temp_real = lote.get("temperatura_real_c")
                if temp_real is not None and fora_do_frio(lote["categoria"], temp_real):
                    motivo = "rotulagem errada: já estava quente na recolha"
                    registar(a.nome, "recolha_recusada", lote_id, motivo=motivo,
                             temperatura_c=temp_real)
                    await M.enviar(self, M.criar(restaurante, "inform", "resgate", lote_id,
                                                 {"resultado": "recusada", "motivo": motivo},
                                                 fase="resposta"))
                    return
                registar(a.nome, "lote_recolhido", lote_id, kg=lote["kg"])
                # Desde quando está fora da refrigeração (num transbordo, desde a 1.ª recolha).
                recolhido_min = lote.get("recolhido_min")
                if recolhido_min is None:
                    recolhido_min = agora_min()
                # ConfirmarColeta (P4, versão mínima): avisa o doador do que levou.
                await M.enviar(self, M.criar(restaurante, "inform", "coleta", lote_id,
                                             {"kg": lote["kg"], "temperatura_c": temp_real},
                                             fase="resposta"))

                # v2: imprevistos depois da recolha, a meio do caminho para o destino.
                volta = distancia(a.pos, tuple(pos_destino))
                if self.depois:
                    await M.dormir_minutos(volta / a.velocidade / 2)
                    km += volta / 2
                    a.pos = tuple((o + d) / 2 for o, d in zip(a.pos, pos_destino))
                if self.depois == "avaria":
                    # O veículo avaria; a comida está intacta (na caixa). Avisa o
                    # doador de onde ficou, para outro resgatador a vir buscar
                    # (transbordo), e fica parado até ser reparado.
                    registar(a.nome, "imprevisto", lote_id, tipo="avaria (avisou; comida intacta)")
                    await M.enviar(self, M.criar(restaurante, "failure", "resgate", lote_id,
                                                 {"motivo": "avaria", "pos": list(a.pos),
                                                  "recolhido_min": recolhido_min},
                                                 fase="resposta"))
                    await M.dormir_minutos(C.TEMPO_REPARACAO_MIN)
                    return
                if self.depois == "acidente":
                    # Um acidente estraga a carga; avisa logo o doador.
                    registar(a.nome, "imprevisto", lote_id, tipo="acidente (avisou)")
                    await M.enviar(self, M.criar(restaurante, "failure", "resgate", lote_id,
                                                 {"motivo": "acidente"}, fase="resposta"))
                    return

                # 2) levar ao destino
                await M.dormir_minutos(volta / a.velocidade + TEMPO_DE_MANUSEIO_MIN)
                km += volta
                a.pos = tuple(pos_destino)

                # 3) EntregarLote: dizemos o que trazemos; a ONG inspeciona e responde
                
                # Determinar a temperatura simulada conforme a categoria do lote.
                if not a.caixa_termica or self.falha_caixa:
                    temperatura = TEMPERATURA_SEM_CAIXA_C
                    if self.falha_caixa and lote["categoria"] in ("refrigerado", "congelado"):
                        registar(a.nome, "imprevisto", lote_id, tipo="caixa térmica falhou")
                elif lote["categoria"] == "congelado":
                    temperatura = TEMPERATURA_CONGELADO_C
                else:
                    temperatura = TEMPERATURA_REFRIGERADO_C

                await M.enviar(self, M.criar(destino, "inform", "entrega", lote_id,
                                        {"lote": lote, "temperatura_c": temperatura}))
                resposta = await M.esperar_respostas(self, "entrega", 1, PRAZO_RESPOSTAS_S)
                c = M.conteudo(resposta[0]) if resposta else {}
                resultado = c.get("resultado", "sem resposta")

                # 4) avisar o restaurante (fecha o Contract Net)
                await M.enviar(self, M.criar(restaurante, "inform", "resgate", lote_id,
                                        {"resultado": resultado, "motivo": c.get("motivo")},
                                        fase="resposta"))
            finally:
                a.ocupado = False
                if km:
                    registar(a.nome, "viagem", lote_id, km=km)
