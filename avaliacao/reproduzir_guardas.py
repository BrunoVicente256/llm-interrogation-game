"""Reaplica as guardas deterministicas aos planos JA propostos pelo modelo (sem chamar o Ollama).

Serve para medir o efeito de uma alteracao as guardas de forma exata e sem custo:
o plano do modelo esta guardado nos registos (campo plano_proposto) e as guardas sao
funcoes puras. Mostra o plano exato do modelo cru, com as guardas atuais e as diferencas.

Uso: python avaliacao/reproduzir_guardas.py baterias/desenvolvimento_81.jsonl resultados/v6.2/desenvolvimento_81/qwen3_8b_registos.jsonl [--detalhe]
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import jogo  # noqa: E402
from avaliar import chave  # noqa: E402


# Assuntos de "tom": mudam a moldura mas não o conteúdo factual da resposta.
TIPOS_TOM = {"pressao", "saudacao", "estado_emocional", "agradecimento", "despedida"}


def sem_tom(chaves):
    return {k for k in chaves if k[0] not in TIPOS_TOM}


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return [json.loads(linha) for linha in f if linha.strip()]


def principal(argv):
    detalhe = "--detalhe" in argv
    args = [a for a in argv if not a.startswith("--")]
    itens = {d["id"]: d for d in ler(args[0])}
    registos = ler(args[1])
    n = cru = com = conteudo = 0
    estragadas, corrigidas, erradas = [], [], []
    for r in registos:
        item = itens.get(r["pergunta_id"])
        if item is None:
            continue
        gold = {chave(a) for a in item["esperado"]}
        proposto = r.get("plano_proposto")
        if r.get("interpretacao_por_regra") or not proposto:
            final = {chave(a) for a in r["assuntos"]}
            bruto = final
        else:
            assuntos = jogo.validar_plano(proposto)
            bruto = {chave(a) for a in assuntos}
            pergunta = jogo.limpar_pergunta(item["pergunta"].strip())
            final = {chave(a) for a in jogo.aplicar_guardas(assuntos, pergunta, item.get("referencia"))}
        n += 1
        cru += bruto == gold
        com += final == gold
        conteudo += sem_tom(final) == sem_tom(gold)
        if bruto == gold and final != gold:
            estragadas.append(item["id"])
        elif final == gold and bruto != gold:
            corrigidas.append(item["id"])
        elif final != gold:
            erradas.append(item["id"])
    print(f"{n} perguntas | modelo cru: {cru} ({100*cru/n:.1f}%) | com guardas: {com} ({100*com/n:.1f}%) | "
          f"só conteúdo (ignora pressão/saudação/estado emocional): {conteudo} ({100*conteudo/n:.1f}%)")
    print("guardas estragaram:", estragadas)
    print("guardas corrigiram:", corrigidas)
    if detalhe:
        print("erradas nos dois:", erradas)


if __name__ == "__main__":
    principal(sys.argv[1:])
