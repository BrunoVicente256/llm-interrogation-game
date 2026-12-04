"""Simula um interrogatório real (várias perguntas seguidas, com histórico) a cada personagem.

Mede a variedade das molduras num diálogo a sério, ao contrário da avaliação por pergunta
isolada (histórico vazio), que exagera a repetição.

Uso (a partir da pasta do projeto):
    python avaliacao/simular_sessao.py
    python avaliacao/simular_sessao.py --modelo qwen3:8b --saida avaliacao/manual/sessoes
"""
import argparse

import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import jogo  # noqa: E402

SESSAO = [
    "Boa noite. Pode apresentar-se?",
    "Onde estavas às 21h?",
    "Onde estava o Bernardo às 21h?",
    "Conhecias bem o Eduardo?",
    "Viste alguém antes do crime?",
    "O que tem na cozinha?",
    "E a Carla, onde estava?",
    "Dá-me um resumo do que sabes.",
    "Responde depressa, não tenho o dia todo!",
    "Tu e o Eduardo eram amigos?",
    "Onde estava a Ana às 21h?",
    "Obrigado pela ajuda.",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", default=jogo.MODELO)
    ap.add_argument("--saida", default=os.path.join(RAIZ, "avaliacao", "manual", "sessoes"))
    args = ap.parse_args()
    jogo.MODELO = args.modelo
    os.makedirs(args.saida, exist_ok=True)

    linhas = ["# Sessões simuladas (" + args.modelo + ", " + jogo.VERSAO_SISTEMA + ")", ""]
    for nome in jogo.PERFIS:
        historico = [{"role": "system", "content": jogo.criar_instrucao(nome)}]
        usadas, com, n = [], 0, 0
        linhas += ["## " + nome, ""]
        for i, pergunta in enumerate(SESSAO, 1):
            r = jogo.perguntar(nome, historico, pergunta, partida_id="sessao", numero_interacao=i)
            moldura = historico[-1].get("moldura", [])
            n += 1
            if moldura:
                com += 1
                usadas += moldura
            linhas += ["- **Tu:** " + pergunta, "  **" + nome + ":** " + r["texto"], ""]
        resumo = f"{nome}: {com}/{n} respostas com moldura; {len(set(usadas))} frases distintas em {len(usadas)} usadas"
        print(resumo)
        linhas += ["_" + resumo + "_", ""]
    ficheiro = os.path.join(args.saida, args.modelo.replace(":", "_") + ".md")
    with open(ficheiro, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))
    print("Gravado em", ficheiro)


if __name__ == "__main__":
    main()
