"""Calcula, a partir dos registos guardados, a tabela de resultados de uma versão.

Para cada bateria e modelo: plano exato do modelo cru, plano exato final (o do sistema), e as duas
medidas «só conteúdo» (ignoram assuntos de tom: pressão, saudação, estado emocional, agradecimento,
despedida). As percentagens do sistema final coincidem com o `resumo.md` de cada pasta.

Uso: python avaliacao/tabela_final.py [versao]      (por omissão, a versão atual do jogo)
Grava avaliacao/resultados/<versao>/tabela_final.md
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import jogo  # noqa: E402
from avaliar import chave  # noqa: E402

TOM = {"pressao", "saudacao", "estado_emocional", "agradecimento", "despedida"}
MODELOS = ["qwen3_8b", "llama3.1_8b", "gemma3_4b"]
BATERIAS = [("desenvolvimento_81", "desenvolvimento_81.jsonl"), ("desenvolvimento_35", "desenvolvimento_35_x3.jsonl"),
            ("teste_15", "teste_15_x3.jsonl"), ("verificacao_12", "verificacao_12_x3.jsonl")]


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def sem_tom(chaves):
    return {k for k in chaves if k[0] not in TOM}


def medir(itens, registos):
    n = cru = fin = cru_c = fin_c = 0
    for r in registos:
        item = itens[r["pergunta_id"]]
        gold = {chave(a) for a in item["esperado"]}
        final = {chave(a) for a in r["assuntos"]}
        proposto = r.get("plano_proposto")
        bruto = {chave(a) for a in jogo.validar_plano(proposto)} if proposto else final
        n += 1
        cru += bruto == gold
        fin += final == gold
        cru_c += sem_tom(bruto) == sem_tom(gold)
        fin_c += sem_tom(final) == sem_tom(gold)
    return n, cru, fin, cru_c, fin_c


def main():
    versao = sys.argv[1] if len(sys.argv) > 1 else jogo.VERSAO_SISTEMA.split("-")[0]
    pasta = RAIZ / "avaliacao" / "resultados" / versao
    linhas = [f"# Tabela final ({versao})", "",
              "| Bateria | N | Modelo | Cru (%) | Final (%) | Cru só conteúdo (%) | Final só conteúdo (%) |",
              "|---|---|---|---|---|---|---|"]
    for nome, ficheiro in BATERIAS:
        itens = {d["id"]: d for d in ler(RAIZ / "avaliacao" / "baterias" / ficheiro)}
        for modelo in MODELOS:
            caminho = pasta / nome / f"{modelo}_registos.jsonl"
            if not caminho.exists():
                continue
            n, a, b, c, d = medir(itens, ler(caminho))
            p = lambda x: f"{100 * x / n:.1f}"
            linhas.append(f"| {nome} | {n} | {modelo} | {p(a)} | {p(b)} | {p(c)} | {p(d)} |")
    texto = "\n".join(linhas) + "\n"
    (pasta / "tabela_final.md").write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
