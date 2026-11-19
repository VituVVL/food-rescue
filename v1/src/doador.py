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

from . import config as C
from . import mensagens as M
from .config import (ESCALA_S, PAUSA_SE_OCUPADOS_MIN, PRAZO_RESPOSTAS_S,
                     distancia)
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


def dividir_lote(propostas: list[dict], kg: float) -> list[dict]:
    """
    Reparte `kg` por várias propostas, pela mesma ordem de escolher_destino
    (quem aceita mais primeiro; em empate, a mais perto), até acabar o lote.
    Cada escolhida leva "kg" = o que lhe cabe (pode ser menos do que propôs).
    """
    escolhidas, resto = [], kg
    for p in sorted(propostas, key=lambda p: (-p["kg"], p["distancia"])):
        if resto <= 1e-9:
            break
        parte = min(p["kg"], resto)
        escolhidas.append({**p, "kg": parte})
        resto -= parte
    return escolhidas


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
    um um pouco mais lento, mas fiável. Com USAR_REPUTACAO = False, só o tempo
    conta (serve para medir o valor da reputação no cenário S4).
    """
    if not propostas:
        return None
    if not C.USAR_REPUTACAO:
        return min(propostas, key=lambda p: p["tempo_min"])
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
    async def anunciar_oferta(self, lote: dict, candidatos: list[tuple[str, tuple]],
                              dividir: bool = False) -> list[dict]:
        """
        Envia cfp a cada candidato (jid, pos), escolhe e avisa todos (accept aos
        escolhidos, com os kg que lhes cabem; reject aos outros, que assim
        libertam a reserva). Devolve a lista de escolhidos {"jid", "kg", "pos",
        "distancia"}, vazia se ninguém quiser.

        dividir=False: um só destino (o armazém, que guarda o resto em estoque).
        dividir=True : o lote reparte-se por vários destinos (o restaurante pelas
        ONGs), para só ir ao armazém o que nenhuma ONG quer agora (D13).
        """
        if not candidatos:
            return []
        a = self.agent
        for jid, _ in candidatos:
            await M.enviar(self, M.criar(jid, "cfp", "oferta", lote["id"], {"lote": lote}))
        respostas = await M.esperar_respostas(self, "oferta", len(candidatos), PRAZO_RESPOSTAS_S)

        propostas = []
        for r in respostas:
            if M.performativa(r) == "propose":
                c = M.conteudo(r)
                pos = tuple(c["pos"])
                propostas.append({"jid": M.quem(r), "kg": min(c["kg"], lote["kg"]),
                                  "pos": pos, "distancia": distancia(a.pos, pos)})
        validas = [p for p in propostas if p["kg"] > 0]
        if dividir:
            escolhidos = dividir_lote(validas, lote["kg"])
        else:
            unico = escolher_destino(validas)
            escolhidos = [unico] if unico else []

        kg_de = {e["jid"]: e["kg"] for e in escolhidos}
        for p in propostas:
            if p["jid"] in kg_de:
                # Leva os kg que lhe cabem: se for menos do que propôs, o destino
                # reduz a reserva e o resto fica livre para outras ofertas.
                await M.enviar(self, M.criar(p["jid"], "accept-proposal", "oferta", lote["id"],
                                             {"kg": kg_de[p["jid"]]}))
            else:
                await M.enviar(self, M.criar(p["jid"], "reject-proposal", "oferta", lote["id"], {}))
        for e in escolhidos:
            registar(a.nome, "destino_escolhido", lote["id"], destino=e["jid"], kg=e["kg"])
        return escolhidos

    async def cancelar_oferta(self, jid_destino: str, lote_id: str):
        """CancelarOferta: o destino liberta os kg que tinha reservado."""
        await M.enviar(self, M.criar(jid_destino, "cancel", "oferta", lote_id, {}))

    def fechado(self) -> bool:
        """Já passou o fecho da noite (04h)? Daí em diante não se espera por transporte."""
        return agora_min() >= C.FECHO_MIN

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
          "fechou"      passou o fecho (04h) sem resgatador livre (no restaurante
                        é descartado; no armazém fica em estoque)
        Em "descartado", "perdido" e "fechou", a reserva do destino é cancelada.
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
                if self.fechado():
                    # Fecho da noite: já não se espera por um resgatador livre.
                    registar(a.nome, "transporte_suspenso", lote["id"], kg=lote["kg"],
                             motivo="fecho da noite sem resgatador livre")
                    await self.cancelar_oferta(destino["jid"], lote["id"])
                    return "fechou"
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
            await M.enviar(self, M.criar(jid, "cfp", "resgate", lote["id"],
                                    {"lote": lote, "destino": destino["jid"],
                                     "pos_destino": list(destino["pos"])}))
        respostas = await M.esperar_respostas(self, "resgate", len(a.resgatadores),
                                              PRAZO_RESPOSTAS_S, performativas={"propose", "refuse"})
        propostas = [{"jid": M.quem(r), "tempo_min": M.conteudo(r)["tempo_min"],
                      "recolha_min": M.conteudo(r)["recolha_min"]}
                     for r in respostas if M.performativa(r) == "propose"]
        recusas = [M.conteudo(r).get("motivo") for r in respostas if M.performativa(r) == "refuse"]
        escolhido = escolher_resgatador(propostas, a.reputacao)
        for p in propostas:
            perf = "accept-proposal" if p is escolhido else "reject-proposal"
            await M.enviar(self, M.criar(p["jid"], perf, "resgate", lote["id"], {}))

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

        # ConfirmarColeta (P4): o resgatador disse quando chega à recolha. Se não
        # confirmar até lá (mais uma tolerância), não vem: tenta-se outro já.
        # Entretanto pode chegar um failure (desistiu) ou um inform do resgate
        # (recusou o lote na recolha, por rotulagem errada).
        prazo = (escolhido["recolha_min"] + C.TOLERANCIA_COLETA_MIN) * ESCALA_S
        msg = await M.esperar_respostas(self, {"coleta", "resgate"}, 1, prazo,
                                        performativas={"inform", "failure"}, de=escolhido["jid"])
        if not msg:
            self.avaliar(escolhido["jid"], False, lote["id"])
            return "falhou", "resgatador não apareceu"
        if M.protocolo(msg[0]) == "coleta":
            # Recolhido: agora espera pelo resultado da entrega no destino.
            resto = escolhido["tempo_min"] - escolhido["recolha_min"] + C.TOLERANCIA_COLETA_MIN
            msg = await M.esperar_respostas(self, "resgate", 1, resto * ESCALA_S + PRAZO_RESPOSTAS_S,
                                            performativas={"inform", "failure"}, de=escolhido["jid"])
            if not msg:
                # Já não está connosco: não há nova tentativa possível.
                return "recusada", "sem confirmação da entrega"
        fim = msg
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
