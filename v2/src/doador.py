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
def pontuar_destino(p: dict) -> float:
    """
    v2: kg que o destino aceita, menos a distância (PESO_DISTANCIA kg por km) e
    menos o que esse destino já recebeu esta noite, de TODOS os doadores
    (PESO_EQUIDADE por kg; o destino di-lo na proposta). Na v1 só contavam os
    kg, e a distância desempatava.
    Antes contava o que ESTE doador já tinha dado ao destino: puxava cada
    restaurante para as ONGs a quem ainda não tinha dado, que eram as do outro
    bairro, mesmo que já estivessem bem servidas pelos restaurantes de lá.
    """
    return p["kg"] - C.PESO_DISTANCIA * p["distancia"] - C.PESO_EQUIDADE * p.get("recebido_kg", 0.0)


def escolher_destino(propostas: list[dict]) -> dict | None:
    """
    Cada proposta é {"jid", "kg", "pos", "distancia", "recebido_kg"}. Regra
    (v2): a maior pontuação (pontuar_destino); em empate, a mais perto. None se
    não houver.
    """
    if not propostas:
        return None
    return max(propostas, key=lambda p: (pontuar_destino(p), -p["distancia"]))


def dividir_lote(propostas: list[dict], kg: float) -> list[dict]:
    """
    Reparte `kg` por várias propostas, pela mesma ordem de escolher_destino
    (maior pontuação primeiro), até acabar o lote. Cada escolhida leva
    "kg" = o que lhe cabe (pode ser menos do que propôs).
    """
    escolhidas, resto = [], kg
    for p in sorted(propostas, key=lambda p: (-pontuar_destino(p), p["distancia"])):
        if resto <= 1e-9:
            break
        parte = min(p["kg"], resto)
        escolhidas.append({**p, "kg": parte})
        resto -= parte
    return escolhidas


def reputacao(historico: dict, jid: str, testemunhos: dict | None = None) -> float:
    """
    Reputação de um resgatador, entre 0 e 1: (cumpridas + 1) / (total + 2)
    (suavização de Laplace: quem não se conhece vale 0.5). v2: junta o que o
    doador viu com o que os outros doadores lhe contaram (TrocarTestemunho),
    com peso PESO_TESTEMUNHO nos testemunhos.
    """
    cumpridas, falhas = historico.get(jid, (0, 0))
    if testemunhos and C.TROCAR_TESTEMUNHOS:
        tc, tf = testemunhos.get(jid, (0, 0))
        cumpridas += C.PESO_TESTEMUNHO * tc
        falhas += C.PESO_TESTEMUNHO * tf
    return (cumpridas + 1) / (cumpridas + falhas + 2)


def escolher_resgatador(propostas: list[dict], historico: dict, kg: float = 0.0,
                        testemunhos: dict | None = None) -> dict | None:
    """
    Cada proposta é {"jid", "tempo_min", "capacidade_kg"}. Regra: o menor custo,
    custo = tempo ÷ reputação + PESO_FOLGA_VEICULO × (capacidade - kg).
    O segundo termo (v2) poupa os veículos grandes para os lotes grandes: um
    carro de 60 kg não deve ficar ocupado com 5 kg se uma bicicleta os leva.
    Com USAR_REPUTACAO = False, a reputação não conta.
    """
    if not propostas:
        return None

    def custo(p):
        folga = max(0.0, p.get("capacidade_kg", kg) - kg)
        tempo = p["tempo_min"]
        if C.USAR_REPUTACAO:
            tempo = tempo / reputacao(historico, p["jid"], testemunhos)
        return tempo + C.PESO_FOLGA_VEICULO * folga
    return min(propostas, key=custo)


# =============================================================================
def receber_testemunho(agente, msg) -> None:
    """TrocarTestemunho (v2): guarda o que outro doador contou sobre um resgatador."""
    c = M.conteudo(msg)
    jid = c["resgatador"]
    tc, tf = agente.testemunhos.get(jid, (0, 0))
    agente.testemunhos[jid] = (tc + 1, tf) if c["cumpriu"] else (tc, tf + 1)


class ConduzirLote(OneShotBehaviour):
    pode_dividir_transporte = False     # v2: só o restaurante divide um lote entre resgatadores
    resto_transporte = None             # v2: o que ficou por levar depois de dividir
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
                                  "pos": pos, "distancia": distancia(a.pos, pos),
                                  "recebido_kg": c.get("recebido_kg", 0.0)})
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

    async def cancelar_oferta(self, jid_destino: str, lote_id: str, kg: float | None = None):
        """
        CancelarOferta: o destino liberta os kg que tinha reservado. v2: com `kg`,
        liberta só esses (a parte que falhou); o resto da reserva fica para as
        outras partes do mesmo lote, quando ele foi dividido entre resgatadores.
        """
        await M.enviar(self, M.criar(jid_destino, "cancel", "oferta", lote_id,
                                     {} if kg is None else {"kg": kg}))

    # ---- TrocarTestemunho (v2) -----------------------------------------------
    async def contar_aos_outros(self, jid: str, cumpriu: bool, lote_id: str):
        """Conta aos outros doadores o que aconteceu com este resgatador."""
        a = self.agent
        if not C.TROCAR_TESTEMUNHOS:
            return
        for outro in getattr(a, "outros_doadores", []):
            await M.enviar(self, M.criar(outro, "inform", "testemunho", lote_id,
                                         {"resgatador": jid, "cumpriu": cumpriu}))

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
                 cumpriu=cumpriu, valor=round(reputacao(a.reputacao, jid, a.testemunhos), 2))
        self.testemunhos_a_enviar.append((jid, cumpriu, lote_id))

    # ---- ContratarResgate com nova tentativa (OL2) ---------------------------
    async def contratar_resgate(self, lote: dict, destino: dict, tipo_destino: str) -> str:
        """Ver _contratar. v2: no fim, conta aos outros doadores o que aprendeu (testemunhos)."""
        self.testemunhos_a_enviar = []
        try:
            return await self._contratar(lote, destino, tipo_destino)
        finally:
            for jid, cumpriu, lid in self.testemunhos_a_enviar:
                await self.contar_aos_outros(jid, cumpriu, lid)
            self.testemunhos_a_enviar = []

    async def _contratar(self, lote: dict, destino: dict, tipo_destino: str) -> str:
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
        Em "descartado", "perdido" e "fechou", a reserva do destino é cancelada
        (v2: só os kg desta parte).
        v2: se o veículo avariar a meio do caminho (comida intacta), contrata-se
        já outro resgatador para a ir buscar onde ficou (transbordo).
        """
        a = self.agent
        tentativa = 0
        while True:
            tentativa += 1
            if agora_min() > lote["criado_min"] + lote["validade_min"]:
                registar(a.nome, "lote_descartado", lote["id"], kg=lote["kg"],
                         motivo="validade expirada antes do transporte")
                await self.cancelar_oferta(destino["jid"], lote["id"], lote["kg"])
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
                await self.cancelar_oferta(destino["jid"], lote["id"], lote["kg"])
                return "descartado"
            if resultado == "dividir":
                # v2: o lote não cabe em nenhum veículo livre. Leva-se já a parte
                # que cabe no maior; o resto volta à fila de quem chamou.
                # Se esta parte já resultou de uma divisão (o veículo escolhido
                # falhou e o maior livre agora é menor), os restos somam-se.
                cabe = motivo
                anterior = self.resto_transporte["kg"] if self.resto_transporte else 0.0
                self.resto_transporte = {**lote, "kg": round(anterior + lote["kg"] - cabe, 2)}
                registar(a.nome, "transporte_dividido", lote["id"], kg=lote["kg"], parte_kg=cabe)
                lote = {**lote, "kg": cabe}
                continue
            if resultado == "avaria" and C.TRANSBORDO:
                # v2: o veículo avariou a meio do caminho, mas a comida está
                # intacta. Transbordo: nova tentativa já, com a recolha no sítio
                # onde o veículo ficou parado. O destino mantém a reserva.
                registar(a.nome, "entrega_falhou", lote["id"], motivo="resgatador: avaria",
                         tentativa=tentativa)
                registar(a.nome, "transbordo", lote["id"], kg=lote["kg"],
                         pos=[round(x, 2) for x in motivo["pos"]])
                # "recolhido_min": o lote está fora do frio desde a 1.ª recolha;
                # o próximo resgatador conta a partir daí (ver resgatador.py).
                lote = {**lote, "origem": list(motivo["pos"]), "recolhido_min": motivo.get("recolhido_min")}
                continue
            if resultado == "avaria":
                motivo = "perdido no caminho: avaria (sem transbordo)"
            if resultado in ("avaria", "acidente", "sem_noticias"):
                # v2: a comida perdeu-se depois da recolha.
                registar(a.nome, "lote_descartado", lote["id"], kg=lote["kg"], motivo=motivo)
                await self.cancelar_oferta(destino["jid"], lote["id"], lote["kg"])
                return "descartado"
            if resultado == "impossivel" and lote.get("recolhido_min") is not None:
                # v2: transbordo impossível (ninguém chega a tempo de manter o frio,
                # ou antes da validade). A comida está no veículo avariado, não no
                # restaurante nem no armazém: perde-se.
                registar(a.nome, "lote_descartado", lote["id"], kg=lote["kg"],
                         motivo="perdido no caminho: avaria, transbordo impossível",
                         recusas=motivo)
                await self.cancelar_oferta(destino["jid"], lote["id"], lote["kg"])
                return "descartado"
            if resultado == "impossivel":
                registar(a.nome, "transporte_abandonado", lote["id"], kg=lote["kg"],
                         motivo=motivo, tentativas=tentativa)
                await self.cancelar_oferta(destino["jid"], lote["id"], lote["kg"])
                return "perdido"

            registar(a.nome, "entrega_falhou", lote["id"], motivo=motivo, tentativa=tentativa)
            if resultado == "esperar":
                # O fecho não trava um transbordo: a comida já está na rua (como
                # qualquer entrega em curso, termina).
                if self.fechado() and lote.get("recolhido_min") is None:
                    # Fecho da noite: já não se espera por um resgatador livre.
                    registar(a.nome, "transporte_suspenso", lote["id"], kg=lote["kg"],
                             motivo="fecho da noite sem resgatador livre")
                    await self.cancelar_oferta(destino["jid"], lote["id"], lote["kg"])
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
                      "recolha_min": M.conteudo(r)["recolha_min"],
                      "capacidade_kg": M.conteudo(r).get("capacidade_kg", lote["kg"])}
                     for r in respostas if M.performativa(r) == "propose"]
        recusas = [M.conteudo(r).get("motivo") for r in respostas if M.performativa(r) == "refuse"]
        capacidades = [M.conteudo(r).get("capacidade_kg", 0) for r in respostas
                       if M.performativa(r) == "refuse" and M.conteudo(r).get("motivo") == "acima da capacidade"]
        escolhido = escolher_resgatador(propostas, a.reputacao, lote["kg"], a.testemunhos)
        for p in propostas:
            perf = "accept-proposal" if p is escolhido else "reject-proposal"
            await M.enviar(self, M.criar(p["jid"], perf, "resgate", lote["id"], {}))

        if escolhido is None:
            motivos = ", ".join(sorted(set(recusas))) or "sem resposta"
            registar(a.nome, "sem_resgatador", lote["id"], kg=lote["kg"], recusas=motivos)
            # v2: há quem esteja livre mas não leve tanto -> dividir o lote.
            if C.DIVIDIR_ENTRE_RESGATADORES and self.pode_dividir_transporte and capacidades:
                return "dividir", max(capacidades)
            # Só vale a pena esperar se o impedimento for temporário: alguém
            # ocupado (ou ninguém respondeu, e não sabemos porquê).
            if "ocupado" in recusas or not recusas:
                return "esperar", "todos ocupados"
            return "impossivel", f"nenhum resgatador consegue fazer esta viagem ({motivos})"
        registar(a.nome, "resgatador_escolhido", lote["id"], resgatador=escolhido["jid"],
                 tempo_min=escolhido["tempo_min"],
                 reputacao=round(reputacao(a.reputacao, escolhido["jid"], a.testemunhos), 2))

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
                # Recolheu e não deu mais notícias. Não devia acontecer (quem
                # tem um imprevisto no caminho avisa); a comida dá-se por perdida.
                self.avaliar(escolhido["jid"], False, lote["id"])
                return "sem_noticias", "sem notícias do resgatador depois da recolha"
        fim = msg
        c = M.conteudo(fim[0])
        if M.performativa(fim[0]) == "failure" and c.get("motivo") == "acidente":
            # v2: perdeu a carga num acidente e avisou. É azar, igual para todos:
            # não conta para a reputação.
            return "acidente", "perdido no caminho: acidente (avisado)"
        if M.performativa(fim[0]) == "failure" and c.get("motivo") == "avaria":
            # v2: o veículo avariou com a comida intacta e avisou onde ficou.
            # Não conta para a reputação: numa noite, um veículo não avaria
            # vezes suficientes para isso dizer algo sobre ele; é azar.
            return "avaria", c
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
