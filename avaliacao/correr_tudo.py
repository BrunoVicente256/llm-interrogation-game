"""Corre as quatro baterias com os três modelos e guarda tudo em resultados/<versão>/<bateria>/.

Uso (com o Ollama aberto, na pasta do projeto):
    python avaliacao/correr_tudo.py                 # salta as baterias já feitas para esta versão
    python avaliacao/correr_tudo.py --refazer       # repete tudo
    python avaliacao/correr_tudo.py --modelos qwen3:8b
"""
import argparse
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import jogo  # noqa: E402

AV = RAIZ / "avaliacao"
BATERIAS = [
    ("desenvolvimento_81", "desenvolvimento_81.jsonl"),
    ("desenvolvimento_35", "desenvolvimento_35_x3.jsonl"),
    ("teste_15", "teste_15_x3.jsonl"),
    ("verificacao_12", "verificacao_12_x3.jsonl"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", nargs="+", default=["qwen3:8b", "llama3.1:8b", "gemma3:4b"])
    ap.add_argument("--refazer", action="store_true")
    args = ap.parse_args()
    versao = jogo.VERSAO_SISTEMA.split("-")[0]
    for nome, ficheiro in BATERIAS:
        saida = AV / "resultados" / versao / nome
        if (saida / "resumo.md").exists() and not args.refazer:
            print(f"== {versao}/{nome}: já existe, a saltar (usa --refazer para repetir)")
            continue
        print(f"\n===== {versao}/{nome} =====")
        subprocess.run([sys.executable, str(AV / "avaliar.py"), "--modelos", *args.modelos,
                        "--perguntas", str(AV / "baterias" / ficheiro), "--saida", str(saida)], check=True)


if __name__ == "__main__":
    main()
