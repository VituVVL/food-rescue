"""
Interface web do Food Rescue: corre simulações, muda parâmetros e mostra os
resultados (mapa animado, gráficos, comparação de cenários).

    python -m interface            (a partir da pasta food_rescue)
    -> abre http://localhost:8765 no navegador

Só usa a biblioteca padrão do Python. O servidor NÃO faz parte do sistema
multiagente: limita-se a lançar `python -m <versão>.src.main ...` (o mesmo que
se correria no terminal), ler o que ele escreve e devolver os ficheiros de
resultados à página. Só corre uma simulação de cada vez, porque o servidor XMPP
embutido do SPADE usa sempre a porta 5222.
"""
from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
import threading
import time
import webbrowser
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

RAIZ = Path(__file__).resolve().parent.parent          # pasta food_rescue
ESTATICO = Path(__file__).resolve().parent / "static"
CORRIDAS = Path(__file__).resolve().parent / "corridas"   # corridas feitas pela interface
PORTA = 8765

# Parâmetros que a interface deixa mudar (nome em config.py -> como se mostra).
# Só aparecem os que existem no config.py da versão escolhida.
PARAMETROS = [
    {"nome": "PROB_DESISTE", "rotulo": "Desistência depois de aceitar", "tipo": "prob",
     "ajuda": "Probabilidade de um resgatador aceitar e depois desistir (avisa com failure)."},
    {"nome": "PROB_NAO_APARECE", "rotulo": "Não aparece (no-show)", "tipo": "prob",
     "ajuda": "Probabilidade de aceitar e não aparecer na recolha."},
    {"nome": "PROB_FALHA_CAIXA", "rotulo": "Caixa térmica falha", "tipo": "prob",
     "ajuda": "Probabilidade de a caixa térmica falhar no caminho (o lote de frio chega quente)."},
    {"nome": "PROB_AVARIA", "rotulo": "Avaria depois de recolher", "tipo": "prob",
     "ajuda": "v2: probabilidade de o veículo avariar a meio do caminho (a comida fica intacta; outro resgatador vai buscá-la)."},
    {"nome": "TRANSBORDO", "rotulo": "Transbordo depois de uma avaria", "tipo": "bool",
     "ajuda": "v2: se um veículo avaria com a comida, outro resgatador vai buscá-la onde ficou."},
    {"nome": "USAR_REPUTACAO", "rotulo": "Usar reputação", "tipo": "bool",
     "ajuda": "Escolher o resgatador por tempo ÷ reputação (ligado) ou só pelo tempo."},
    {"nome": "TROCAR_TESTEMUNHOS", "rotulo": "Partilhar reputação (testemunhos)", "tipo": "bool",
     "ajuda": "v2: os doadores contam uns aos outros as falhas e entregas de cada resgatador."},
    {"nome": "TOLERANCIA_COLETA_MIN", "rotulo": "Tolerância da recolha (min)", "tipo": "int",
     "min": 0, "max": 240, "ajuda": "Quanto o doador espera, além da hora prevista, pelo aviso de recolha."},
    {"nome": "FECHO_MIN", "rotulo": "Fecho da noite (min após 18h)", "tipo": "int",
     "min": 60, "max": 1440, "ajuda": "600 = 04h. Depois disto já não se lançam transportes novos."},
    {"nome": "PAUSA_SE_OCUPADOS_MIN", "rotulo": "Espera se todos ocupados (min)", "tipo": "int",
     "min": 5, "max": 120, "ajuda": "Quanto o doador espera antes de tentar de novo quando todos estão ocupados."},
    {"nome": "LIMITE_FORA_DO_FRIO_MIN", "rotulo": "Limite fora do frio (min)", "tipo": "int",
     "min": 10, "max": 240, "ajuda": "Tempo máximo de um lote de frio fora da refrigeração."},
    {"nome": "CICLO_ESTOQUE_MIN", "rotulo": "Ciclo do armazém (min)", "tipo": "int",
     "min": 10, "max": 240, "ajuda": "De quanto em quanto tempo o armazém controla e volta a oferecer o estoque."},
    {"nome": "PROB_ACIDENTE", "rotulo": "Acidente depois de recolher", "tipo": "prob",
     "ajuda": "v2: probabilidade de perder a carga no caminho (o resgatador avisa)."},
    {"nome": "DIVIDIR_ENTRE_RESGATADORES", "rotulo": "Dividir lotes entre resgatadores", "tipo": "bool",
     "ajuda": "v2: um lote maior do que qualquer veículo livre é levado em partes."},
    {"nome": "ESPERA_ONG_FRIO", "rotulo": "Refrigerados esperam por ONG", "tipo": "float",
     "min": 0, "max": 1, "ajuda": "v2: fração da validade que um refrigerado espera por uma ONG antes de ir ao armazém."},
    {"nome": "ANUNCIAR_NECESSIDADE", "rotulo": "ONGs anunciam necessidade (P1)", "tipo": "bool",
     "ajuda": "v2: o armazém só oferece o estoque a quem anunciou espaço."},
    {"nome": "PESO_DISTANCIA", "rotulo": "Peso da distância no destino", "tipo": "float",
     "min": 0, "max": 5, "ajuda": "v2: kg que valem 1 km a mais na escolha da ONG (0 = só desempate)."},
    {"nome": "PESO_EQUIDADE", "rotulo": "Peso da equidade no destino", "tipo": "float",
     "min": 0, "max": 2, "ajuda": "v2: quanto pesa o que a ONG já recebeu esta noite (de todos os doadores)."},
    {"nome": "PESO_FOLGA_VEICULO", "rotulo": "Poupar veículos grandes", "tipo": "float",
     "min": 0, "max": 2, "ajuda": "v2: minutos de penalização por kg de capacidade que fica por usar."},
]


# =============================================================================
# Estado da corrida em curso (só uma de cada vez)
# =============================================================================
class Execucao:
    def __init__(self):
        self.lock = threading.Lock()
        self.processo = None
        self.linhas: list[str] = []
        self.tipo = None              # "corrida" ou "bateria"
        self.ficheiro = None          # onde a corrida grava os eventos
        self.codigo = None
        self.inicio = None
        self.pedido = None

    def ocupado(self) -> bool:
        return self.processo is not None and self.processo.poll() is None

    def lancar(self, tipo: str, comando: list[str], ficheiro: Path | None, pedido: dict):
        with self.lock:
            if self.ocupado():
                return False
            self.linhas, self.tipo, self.ficheiro, self.codigo = [], tipo, ficheiro, None
            self.inicio, self.pedido = time.time(), pedido
            env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
            self.processo = subprocess.Popen(
                comando, cwd=RAIZ, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                env=env, text=True, encoding="utf-8", errors="replace")
            threading.Thread(target=self._ler, daemon=True).start()
            return True

    def _ler(self):
        p = self.processo
        for linha in p.stdout:
            self.linhas.append(linha.rstrip("\n"))
        self.codigo = p.wait()

    def parar(self):
        if self.ocupado():
            self.processo.kill()
            self.linhas.append("(interrompido)")


EXEC = Execucao()


# =============================================================================
# Leitura das versões, cenários e parâmetros
# =============================================================================
def versoes() -> list[str]:
    return [v for v in ("v1", "v2") if (RAIZ / v / "src" / "main.py").exists()]


def modulo(versao: str, nome: str):
    if versao not in versoes():
        raise ValueError(f"versão desconhecida: {versao}")
    if str(RAIZ) not in sys.path:
        sys.path.insert(0, str(RAIZ))
    return importlib.import_module(f"{versao}.src.{nome}")


def limpo(d):
    if isinstance(d, dict):
        return {k: limpo(v) for k, v in d.items()}
    if isinstance(d, (set, frozenset)):
        return sorted(d)
    if isinstance(d, (list, tuple)):
        return [limpo(x) for x in d]
    return d


def info_versao(versao: str) -> dict:
    C = modulo(versao, "config")
    cen = modulo(versao, "cenarios")
    parametros = [{**p, "valor": getattr(C, p["nome"])} for p in PARAMETROS if hasattr(C, p["nome"])]
    cenarios = {}
    for nome, c in cen.CENARIOS.items():
        cenarios[nome] = {
            "descricao": c["descricao"], "parametros": limpo(c.get("parametros", {})),
            "mundo": {k: limpo(c[k]) for k in ("restaurantes", "resgatadores", "ongs", "armazens")},
        }
    return {"versao": versao, "parametros": parametros, "cenarios": cenarios}


def ler_json(caminho: Path):
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else None


# =============================================================================
# HTTP
# =============================================================================
class Pedido(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ESTATICO), **k)

    def log_message(self, *a):          # sem ruído no terminal
        pass

    def end_headers(self):
        # Páginas, CSS e JS: o navegador confirma sempre se mudaram (resposta 304 se não),
        # para uma versão nova da interface aparecer sem ter de forçar a atualização.
        if not self.path.startswith("/api/"):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def responder(self, dados, estado=HTTPStatus.OK):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def corpo(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    # ---- GET ----------------------------------------------------------------
    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == "/api/versoes":
                return self.responder({"versoes": versoes()})
            if url.path == "/api/versao":
                return self.responder(info_versao(q.get("v", "v2")))
            if url.path == "/api/estado":
                desde = int(q.get("desde", 0))
                return self.responder({
                    "ocupado": EXEC.ocupado(), "tipo": EXEC.tipo, "codigo": EXEC.codigo,
                    "linhas": EXEC.linhas[desde:], "total": len(EXEC.linhas),
                    "segundos": round(time.time() - EXEC.inicio, 1) if EXEC.inicio else 0,
                    "pedido": EXEC.pedido})
            if url.path == "/api/resultado":
                f = CORRIDAS / q["ficheiro"] if q.get("ficheiro") else EXEC.ficheiro
                dados = ler_json(Path(f)) if f else None
                return self.responder(dados or {"erro": "sem resultado"},
                                      HTTPStatus.OK if dados else HTTPStatus.NOT_FOUND)
            if url.path == "/api/corridas":
                lista = []
                for f in sorted(CORRIDAS.glob("*.json"), reverse=True)[:30]:
                    partes = f.stem.split("__")
                    lista.append({"ficheiro": f.name, "rotulo": " · ".join(partes)})
                return self.responder({"corridas": lista})
            if url.path == "/api/bateria":
                v = q.get("v", "v2")
                return self.responder(ler_json(RAIZ / v / "resultados" / "resumo.json") or {})
        except Exception as e:                      # mostra o erro na página
            return self.responder({"erro": str(e)}, HTTPStatus.BAD_REQUEST)
        if url.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    # ---- POST ---------------------------------------------------------------
    def do_POST(self):
        url = urlparse(self.path)
        try:
            d = self.corpo()
            if url.path == "/api/correr":
                v = d.get("versao", "v2")
                if v not in versoes():
                    raise ValueError("versão desconhecida")
                cen, seed = d.get("cenario", "S1"), int(d.get("seed", 1))
                CORRIDAS.mkdir(exist_ok=True)
                carimbo = time.strftime("%Y%m%d-%H%M%S")
                ficheiro = CORRIDAS / f"{carimbo}__{v}__{cen}__seed{seed}.json"
                comando = [sys.executable, "-m", f"{v}.src.main", cen, "--seed", str(seed),
                           "--eventos", str(ficheiro)]
                for nome, valor in (d.get("parametros") or {}).items():
                    comando += ["--param", f"{nome}={json.dumps(valor)}"]
                if not EXEC.lancar("corrida", comando, ficheiro, d):
                    return self.responder({"erro": "já há uma simulação a correr"}, HTTPStatus.CONFLICT)
                return self.responder({"ok": True, "ficheiro": ficheiro.name})
            if url.path == "/api/bateria":
                v = d.get("versao", "v2")
                if v not in versoes():
                    raise ValueError("versão desconhecida")
                comando = [sys.executable, "-m", f"{v}.src.experimentos", *d.get("cenarios", []),
                           "--corridas", str(int(d.get("corridas", 5)))]
                if not EXEC.lancar("bateria", comando, None, d):
                    return self.responder({"erro": "já há uma simulação a correr"}, HTTPStatus.CONFLICT)
                return self.responder({"ok": True})
            if url.path == "/api/parar":
                EXEC.parar()
                return self.responder({"ok": True})
        except Exception as e:
            return self.responder({"erro": str(e)}, HTTPStatus.BAD_REQUEST)
        self.send_error(HTTPStatus.NOT_FOUND)


def main():
    servidor = ThreadingHTTPServer(("127.0.0.1", PORTA), Pedido)
    endereco = f"http://localhost:{PORTA}"
    print(f"Interface do Food Rescue em {endereco}  (Ctrl+C para sair)", flush=True)
    if "--sem-navegador" not in sys.argv:
        threading.Timer(1.0, lambda: webbrowser.open(endereco)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        EXEC.parar()
        print("\nAté já.")


if __name__ == "__main__":
    main()
