"""
Papel DOADOR, partilhado pelo Restaurante e pelo Armazém.

Quem tem um lote conduz duas conversas:

  1. AnunciarOferta   -> pergunta a candidatos (ONGs, armazém) quem quer o lote
  2. ContratarResgate -> pergunta aos resgatadores quem leva (Contract Net) e
                         espera o resultado da entrega

O Restaurante e o Armazém usam exatamente o mesmo código: o Armazém, quando
volta a oferecer o estoque, faz de doador (decisão D6: reaproveitar o
ContratarResgate em vez de criar um protocolo de retirada).

Fatia 4:
  - Nova tentativa (regra OL2): se o transporte falhar, o doador volta a lançar
    o ContratarResgate enquanto fizer sentido (ver contratar_resgate): já, se o
    escolhido falhou; depois de uma pausa, se estavam todos ocupados; nunca, se
    ninguém consegue fazer a viagem. O limite é a validade do lote, não um
    número fixo de tentativas. A reserva do destino mantém-se entretanto.
  - Reputação local (regra OL3): o doador conta, por resgatador, as entregas
    cumpridas e as falhas DEPOIS de aceitar. As recusas ao cfp não contam: são
    respostas legítimas, antes de qualquer compromisso.
"""
from __future__ import annotations

from spade.behaviour import OneShotBehaviour

from . import mensagens as M
from .config import ESCALA_S, PAUSA_SE_OCUPADOS_MIN, PRAZO_RESPOSTAS_S, distancia
from .registo import agora_min, registar


# =============================================================================
# DECISÕES DO DOADOR
# Funções pequenas e separadas de propósito: é aqui que o grupo mexe para
# mudar o comportamento (urgência, equidade, reputação, ...).
# =============================================================================
def escolher_destino(propostas: list[dict]) -> dict | None:
    """
    Cada proposta é {"jid", "kg", "pos", "distancia"}. Regra atual: quem aceita
    mais kg; em empate, a mais perto. Devolve None se não houver propostas.
    """
    if not propostas:
        return None
    return max(propostas, key=lambda p: (p["kg"], -p["distancia"]))


def reputacao(historico: dict, jid: str) -> float:
    """
    Reputação local de um resgatador, entre 0 e 1: (cumpridas + 1) / (total + 2).
    Quem ainda não se conhece vale 0.5; cada entrega cumprida sobe, cada falha desce.
    """
    cumpridas, falhas = historico.get(jid, (0, 0))
    return (cumpridas + 1) / (cumpridas + falhas + 2)


def escolher_resgatador(propostas: list[dict], historico: dict) -> dict | None:
    """
    Cada proposta é {"jid", "tempo_min"}. Regra: o menor tempo ajustado pela
    reputação (tempo ÷ reputação). Um resgatador que costuma falhar perde para
    um um pouco mais lento, mas fiável.
    """
    if not propostas:
        return None
    return min(propostas, key=lambda p: p["tempo_min"] / reputacao(historico, p["jid"]))


# =============================================================================
class ConduzirLote(OneShotBehaviour):
    """
    Base dos comportamentos que conduzem a vida de UM lote do lado de quem o tem.
    Tem de ser adicionada com M.template_respostas(lote_id), para só ver as
    respostas desse lote. O agente precisa de `nome`, `pos`, `resgatadores` e
    `reputacao` (dicionário jid -> (cumpridas, falhas), o seu conhecimento local).
    """

    # ---- AnunciarOferta ----------------------------------------------------
    async def anunciar_oferta(self, lote: dict, candidatos: list[tuple[str, tuple]]) -> dict | None:
        """
        Envia cfp a cada candidato (jid, pos), escolhe uma proposta, avisa todos
        (accept ao escolhido, reject aos outros, que assim libertam a reserva)
        e devolve {"jid", "kg", "pos", "distancia"} ou None.
        """
        if not candidatos:
            return None
        a = self.agent
        for jid, _ in candidatos:
            await self.send(M.criar(jid, "cfp", "oferta", lote["id"], {"lote": lote}))
        respostas = await M.esperar_respostas(self, "oferta", len(candidatos), PRAZO_RESPOSTAS_S)

        propostas = []
        for r in respostas:
            if M.performativa(r) == "propose":
                c = M.conteudo(r)
                pos = tuple(c["pos"])
                propostas.append({"jid": M.quem(r), "kg": min(c["kg"], lote["kg"]),
                                  "pos": pos, "distancia": distancia(a.pos, pos)})
        escolhido = escolher_destino([p for p in propostas if p["kg"] > 0])

        for p in propostas:
            perf = "accept-proposal" if p is escolhido else "reject-proposal"
            await self.send(M.criar(p["jid"], perf, "oferta", lote["id"], {}))
        if escolhido:
            registar(a.nome, "destino_escolhido", lote["id"],
                     destino=escolhido["jid"], kg=escolhido["kg"])
        return escolhido

    async def cancelar_oferta(self, jid_destino: str, lote_id: str):
        """CancelarOferta: o destino liberta os kg que tinha reservado."""
        await self.send(M.criar(jid_destino, "cancel", "oferta", lote_id, {}))

    # ---- reputação local -----------------------------------------------------
    def avaliar(self, jid: str, cumpriu: bool, lote_id: str):
        """AtualizarReputação: só depois de um compromisso (accept) cumprido ou falhado."""
        a = self.agent
        cumpridas, falhas = a.reputacao.get(jid, (0, 0))
        a.reputacao[jid] = (cumpridas + 1, falhas) if cumpriu else (cumpridas, falhas + 1)
        registar(a.nome, "reputacao", lote_id, resgatador=jid.split("@")[0],
                 cumpriu=cumpriu, valor=round(reputacao(a.reputacao, jid), 2))

    # ---- ContratarResgate com nova tentativa (OL2) ---------------------------
    async def contratar_resgate(self, lote: dict, destino: dict, tipo_destino: str) -> str:
        """
        Leva `lote` (já com os kg certos) até `destino`. Regra OL2: tenta de novo
        enquanto fizer sentido, e não um número fixo de vezes:

          - o resgatador escolhido desistiu ou não apareceu -> nova tentativa JÁ
            (outros podem estar livres agora);
          - ninguém pôde levar, mas algum estava "ocupado"  -> espera
            PAUSA_SE_OCUPADOS_MIN e tenta de novo (é temporário);
          - ninguém pôde levar e todos por motivo permanente (capacidade, sem
            caixa, viagem longa demais para frio, chegaria vencido) -> desiste
            já: esperar não muda nada e só prenderia a reserva do destino;
          - o lote venceu -> descartado.

        Devolve:
          "entregue"    o destino confirmou
          "descartado"  o lote chegou estragado (frio partido) ou venceu
          "perdido"     nenhum resgatador consegue fazer esta viagem (quem chama
                        decide: no restaurante perde-se; no armazém fica em estoque)
        Em "descartado" e "perdido", a reserva do destino é cancelada.
        """
        a = self.agent
        tentativa = 0
        while True:
            tentativa += 1
            if agora_min() > lote["criado_min"] + lote["validade_min"]:
                registar(a.nome, "lote_descartado", lote["id"], kg=lote["kg"],
                         motivo="validade expirada antes do transporte")
                await self.cancelar_oferta(destino["jid"], lote["id"])
                return "descartado"
            if tentativa > 1:
                registar(a.nome, "nova_tentativa", lote["id"], tentativa=tentativa)

            resultado, motivo = await self._uma_tentativa(lote, destino)
            if resultado == "confirmada":
                registar(a.nome, "lote_entregue", lote["id"], kg=lote["kg"],
                         destino=destino["jid"], tipo_destino=tipo_destino,
                         resultado=resultado, tentativas=tentativa)
                return "entregue"
            if resultado == "recusada":
                # Chegou ao destino e foi recusado na inspeção (ex.: frio partido).
                # O alimento já não é seguro: não há nova tentativa.
                registar(a.nome, "lote_descartado", lote["id"], kg=lote["kg"],
                         motivo=f"recusado na entrega: {motivo}")
                await self.cancelar_oferta(destino["jid"], lote["id"])
                return "descartado"
            if resultado == "impossivel":
                registar(a.nome, "transporte_abandonado", lote["id"], kg=lote["kg"],
                         motivo=motivo, tentativas=tentativa)
                await self.cancelar_oferta(destino["jid"], lote["id"])
                return "perdido"

            registar(a.nome, "entrega_falhou", lote["id"], motivo=motivo, tentativa=tentativa)
            if resultado == "esperar":
                await M.dormir_minutos(PAUSA_SE_OCUPADOS_MIN)
            # resultado == "falhou": o escolhido falhou; tenta já com os outros.

    async def _uma_tentativa(self, lote: dict, destino: dict) -> tuple[str, str | None]:
        """
        Uma ronda de Contract Net e a espera pelo resultado. Devolve
        (resultado, motivo), com resultado em:
          confirmada  entregue
          recusada    recusado na inspeção do destino
          falhou      o escolhido desistiu ou não apareceu (tentar já)
          esperar     ninguém pôde levar, mas algum estava ocupado (tentar depois)
          impossivel  ninguém pôde levar, todos por motivo permanente (desistir)
        """
        a = self.agent
        for jid in a.resgatadores:
            await self.send(M.criar(jid, "cfp", "resgate", lote["id"],
                                    {"lote": lote, "destino": destino["jid"],
                                     "pos_destino": list(destino["pos"])}))
        respostas = await M.esperar_respostas(self, "resgate", len(a.resgatadores),
                                              PRAZO_RESPOSTAS_S, performativas={"propose", "refuse"})
        propostas = [{"jid": M.quem(r), "tempo_min": M.conteudo(r)["tempo_min"]}
                     for r in respostas if M.performativa(r) == "propose"]
        recusas = [M.conteudo(r).get("motivo") for r in respostas if M.performativa(r) == "refuse"]
        escolhido = escolher_resgatador(propostas, a.reputacao)
        for p in propostas:
            perf = "accept-proposal" if p is escolhido else "reject-proposal"
            await self.send(M.criar(p["jid"], perf, "resgate", lote["id"], {}))

        if escolhido is None:
            motivos = ", ".join(sorted(set(recusas))) or "sem resposta"
            registar(a.nome, "sem_resgatador", lote["id"], kg=lote["kg"], recusas=motivos)
            # Só vale a pena esperar se o impedimento for temporário: alguém
            # ocupado (ou ninguém respondeu, e não sabemos porquê).
            if "ocupado" in recusas or not recusas:
                return "esperar", "todos ocupados"
            return "impossivel", f"nenhum resgatador consegue fazer esta viagem ({motivos})"
        registar(a.nome, "resgatador_escolhido", lote["id"], resgatador=escolhido["jid"],
                 tempo_min=escolhido["tempo_min"],
                 reputacao=round(reputacao(a.reputacao, escolhido["jid"]), 2))

        # O resgatador responde com inform (resultado da entrega) ou failure.
        # Sem resposta até ao prazo, consideramos que não apareceu.
        prazo = escolhido["tempo_min"] * ESCALA_S * 3 + PRAZO_RESPOSTAS_S
        fim = await M.esperar_respostas(self, "resgate", 1, prazo,
                                        performativas={"inform", "failure"}, de=escolhido["jid"])
        if not fim:
            self.avaliar(escolhido["jid"], False, lote["id"])
            return "falhou", "resgatador não apareceu"
        c = M.conteudo(fim[0])
        if M.performativa(fim[0]) == "failure":
            # "ocupado" = foi escolhido por outro doador entre o propose e o accept.
            # É concorrência, não falta de palavra: não conta para a reputação.
            if c.get("motivo") != "ocupado":
                self.avaliar(escolhido["jid"], False, lote["id"])
            return "falhou", f"resgatador: {c.get('motivo')}"
        if c.get("resultado") == "confirmada":
            self.avaliar(escolhido["jid"], True, lote["id"])
            return "confirmada", None
        # Recusado na inspeção. Só é culpa do resgatador se for o frio.
        if c.get("motivo") == "quebra da cadeia de frio":
            self.avaliar(escolhido["jid"], False, lote["id"])
        return "recusada", c.get("motivo")
