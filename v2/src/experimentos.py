"""
Corre cada cenário várias vezes e faz a média das métricas (Fatia 4, Bloco B).

    python -m v2.src.experimentos                      todos os cenários, 5 corridas cada
    python -m v2.src.experimentos S1 S3 --corridas 3

Porquê várias corridas? A seed fixa a sequência de sorteios de cada resgatador,
mas qual lote apanha qual sorteio depende da ordem das mensagens, que muda de
corrida para corrida (ver README). Uma corrida só não chega para comparar.

Cada corrida é um processo à parte (o servidor XMPP embutido só deixa uma de cada
vez). O resultado de cada uma fica em v2/resultados/<cenario>_seed<n>.json e a
média de tudo em v2/resultados/resumo.json, com a tabela também na consola.
"""
from __future__ import annotations

import argparse
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PASTA = RAIZ / "v2" / "resultados"

# Colunas da tabela do relatório: (chave no resumo, título, casas decimais)
COLUNAS = [
    ("taxa_de_resgate", "Resgate", 2),
    ("taxa_sem_desperdicio", "Sem desperdício", 2),
    ("taxa_entrega_direta", "Direto", 2),
    ("kg_descartados", "Descart. kg", 0),
    ("kg_perdidos", "Perdidos kg", 0),
    ("kg_em_estoque_no_fim", "Estoque kg", 0),
    ("kg_descartados_no_fecho", "Fecho kg", 0),
    ("kg_por_resolver_no_fim", "Por resolver kg", 0),
    ("tempo_oferta_entrega_min", "Oferta→entrega min", 0),
    ("violacoes_cadeia_frio", "Viol. frio", 1),
    ("mal_rotulados_detetados", "Mal rotul.", 1),
    ("taxa_de_recuperacao", "Recuperação", 2),
    ("km_por_kg_entregue", "km/kg", 2),
    ("equidade_jain", "Jain", 2),
    ("mensagens_por_entrega", "Msg/entrega", 0),
    ("espera_armazem_min", "Espera arm. min", 0),
    ("utilizacao_operadores", "Util. oper.", 2),
]


def porta_livre(porta: int = 5222) -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", porta)) != 0


def correr(cenario: str, seed: int) -> dict | None:
    for _ in range(30):                      # a corrida anterior pode ainda estar a fechar
        if porta_livre():
            break
        time.sleep(1)
    saida = PASTA / f"{cenario}_seed{seed}.json"
    log = PASTA / "logs" / f"{cenario}_seed{seed}.log"
    with open(log, "w", encoding="utf-8") as f:
        subprocess.run([sys.executable, "-m", "v2.src.main", cenario, "--seed", str(seed),
                        "--json", str(saida), "--detalhe"], cwd=RAIZ, stdout=f, stderr=subprocess.STDOUT,
                       timeout=300)
    if not saida.exists():
        print(f"  {cenario} seed {seed}: FALHOU (ver {log})", flush=True)
        return None
    return json.loads(saida.read_text(encoding="utf-8"))


def media(corridas: list[dict]) -> dict:
    """Média de cada métrica numérica (ignora as corridas em que ela não existe)."""
    m = {"corridas": len(corridas)}
    for chave in corridas[0]:
        valores = [c[chave] for c in corridas if isinstance(c.get(chave), (int, float))
                   and not isinstance(c.get(chave), bool)]
        if valores and chave != "seed":
            m[chave] = round(sum(valores) / len(valores), 3)
            m[chave + "_min_max"] = [min(valores), max(valores)]
    # Desperdício por motivo: kg médios por corrida.
    motivos: dict[str, float] = {}
    for c in corridas:
        for k, v in c.get("desperdicio_por_motivo", {}).items():
            motivos[k] = motivos.get(k, 0) + v / len(corridas)
    m["desperdicio_por_motivo"] = {k: round(v, 1) for k, v in sorted(motivos.items())}
    return m


def tabela(resumo: dict) -> str:
    cab = "| Cenário | " + " | ".join(t for _, t, _ in COLUNAS) + " |"
    sep = "|---|" + "---|" * len(COLUNAS)
    linhas = [cab, sep]
    for cen, m in resumo.items():
        celulas = []
        for chave, _, casas in COLUNAS:
            v = m.get(chave)
            celulas.append("—" if v is None else f"{v:.{casas}f}")
        linhas.append(f"| {cen} | " + " | ".join(celulas) + " |")
    return "\n".join(linhas)


def main():
    from .cenarios import CENARIOS
    p = argparse.ArgumentParser(description="Corre os cenários várias vezes e faz a média")
    p.add_argument("cenarios", nargs="*", default=list(CENARIOS))
    p.add_argument("--corridas", type=int, default=5)
    p.add_argument("--seed-inicial", type=int, default=1)
    args = p.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    (PASTA / "logs").mkdir(parents=True, exist_ok=True)
    ficheiro = PASTA / "resumo.json"
    resumo = json.loads(ficheiro.read_text(encoding="utf-8")) if ficheiro.exists() else {}
    for cen in args.cenarios:
        corridas = []
        for seed in range(args.seed_inicial, args.seed_inicial + args.corridas):
            inicio = time.monotonic()
            r = correr(cen, seed)
            if r:
                corridas.append(r)
                print(f"  {cen} seed {seed}: resgate {r['taxa_de_resgate']:.2f} "
                      f"({time.monotonic() - inicio:.0f} s)", flush=True)
        if corridas:
            descricao = CENARIOS[cen]["descricao"] if cen in CENARIOS else "demonstração"
            resumo[cen] = {"descricao": descricao, **media(corridas)}
            ficheiro.write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")

    ordem = {c: i for i, c in enumerate(CENARIOS)}
    resumo = dict(sorted(resumo.items(), key=lambda kv: ordem.get(kv[0], 99)))
    print("\nMédia por cenário:\n")
    print(tabela(resumo))
    print("\nDesperdício médio por motivo (kg por corrida):")
    for cen, m in resumo.items():
        print(f"  {cen}: {m['desperdicio_por_motivo'] or 'nenhum'}")


if __name__ == "__main__":
    main()
