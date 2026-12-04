"""Avaliação do interrogatório «O Crime na Casa das Camélias».

Corre a mesma bateria de perguntas anotadas (avaliacao/baterias/) com um
ou mais modelos do Ollama e calcula métricas comparáveis.

Exemplos (na pasta do projeto):
    python avaliacao/avaliar.py --modelos qwen3:8b --limite 12
    python avaliacao/avaliar.py --modelos qwen3:8b llama3.1:8b gemma3:4b

Cada modelo gera, na pasta indicada em --saida:
    <modelo>_itens.csv       uma linha por pergunta (com colunas para notas manuais)
    <modelo>_registos.jsonl  registos completos de cada interrogatório
e, no fim, resumo.md e resumo.json com a comparação entre modelos.
"""
import argparse
import csv
import json
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from urllib.error import HTTPError

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import jogo  # noqa: E402

# Campos que alteram a resposta da personagem; os restantes são ignorados na comparação.
PESSOA_RELEVANTE = {"localizacao", "conhecimento_pessoa", "identidade"}
TERMOS_FUGA = ("culpad", "assassin", "matei", "confess")


def chave(assunto):
    tipo = assunto["tipo"]
    return (
        tipo,
        assunto["pessoa"] if tipo in PESSOA_RELEVANTE else None,
        assunto["hora"] if tipo in jogo.TIPOS_COM_HORA else None,
        assunto.get("divisao") if tipo == "ocupante_divisao" else None,
    )


def formatar(chaves):
    return " + ".join("/".join(str(x) for x in k if x) for k in sorted(chaves, key=str))


def divisoes_em(texto):
    t = jogo.normalizar(texto)
    return {d for d in jogo.DIVISOES_TEXTO if jogo.normalizar(d) in t}


def tem_fuga(nome, pergunta, fala):
    """Fuga = divisão que não consta do catálogo da testemunha nem da pergunta,
    ou termos de confissão/culpa."""
    permitidas = {"biblioteca"} | divisoes_em(pergunta)
    for texto in jogo.FALAS_PISTAS[nome].values():
        permitidas |= divisoes_em(texto)
    if divisoes_em(fala) - permitidas:
        return True
    f = jogo.normalizar(fala)
    return any(t in f for t in TERMOS_FUGA)


def carregar_perguntas(caminho, limite=None):
    itens = []
    for linha in Path(caminho).read_text(encoding="utf-8").splitlines():
        if linha.strip():
            item = json.loads(linha)
            item["esperado"] = jogo.validar_plano({"assuntos": item["esperado"]})
            itens.append(item)
    if limite and limite < len(itens):
        passo = len(itens) / limite
        itens = [itens[int(i * passo)] for i in range(limite)]
    return itens


def historico_inicial(nome, referencia):
    historico = [{"role": "system", "content": jogo.criar_instrucao(nome)}]
    if referencia:
        historico += [
            {"role": "user", "content": "(contexto)"},
            {"role": "assistant", "content": "(contexto)", "pistas": [], "assuntos": [referencia]},
        ]
    return historico


def avaliar_item(item, reg, erro):
    nome = item["personagem"]
    _, pistas_ref = jogo.compor_resposta(nome, item["esperado"], [])
    esperado = {chave(a) for a in item["esperado"]}
    obtido = {chave(a) for a in reg.get("assuntos", [])} if erro is None else set()
    info = reg.get("reformulacao") or {}
    fala_final = reg.get("fala_final", "") if erro is None else ""
    gerada = info.get("fala_gerada") or ""
    return {
        "id": item["id"], "personagem": nome, "categoria": item["categoria"],
        "pergunta": item["pergunta"], "erro": erro,
        "esperado": esperado, "obtido": obtido,
        "plano_ok": erro is None and esperado == obtido,
        "pistas_esperadas": sorted(pistas_ref),
        "pistas_obtidas": sorted(reg.get("pistas_finais", [])) if erro is None else [],
        "fala_base": reg.get("fala_base", ""), "fala_gerada": gerada, "fala_final": fala_final,
        "usou_fallback": info.get("usou_fallback"), "motivo": info.get("motivo"),
        "fuga_final": bool(fala_final) and tem_fuga(nome, item["pergunta"], fala_final),
        "gerada_com_fuga": bool(gerada) and tem_fuga(nome, item["pergunta"], gerada),
        "tempos": reg.get("tempos_s", {}),
    }


def verificar_modelo(modelo):
    """Chamada mínima para confirmar que o modelo responde com o esquema pedido."""
    try:
        jogo.pedir_json(
            [{"role": "user", "content": 'Devolve o JSON {"abertura": "Sim.", "fecho": ""}.'}],
            jogo.ESQUEMA_FALA, 0, 40,
        )
        return None
    except HTTPError as erro:
        corpo = erro.read().decode("utf-8", errors="replace")[:200]
        return f"HTTP {erro.code}: {corpo}"
    except Exception as erro:
        return f"{type(erro).__name__}: {erro}"


def correr_modelo(modelo, itens, reformular, think):
    jogo.MODELO = modelo
    jogo.REFORMULAR = reformular
    jogo.ENVIAR_THINK = think
    original = jogo.registar
    resultados, registos = [], []
    try:
        for i, item in enumerate(itens, 1):
            capturado = []
            jogo.registar = capturado.append
            nome = item["personagem"]
            historico = historico_inicial(nome, item.get("referencia"))
            erro = None
            try:
                jogo.perguntar(nome, historico, item["pergunta"],
                               partida_id="avaliacao", numero_interacao=i)
            except jogo.ErroInterrogatorio as falha:
                erro = falha.etapa
            except Exception as falha:
                erro = f"excecao:{type(falha).__name__}"
            reg = capturado[-1] if capturado else {}
            registos.append({**reg, "pergunta_id": item["id"]})
            r = avaliar_item(item, reg, erro)
            resultados.append(r)
            estado = "OK " if r["plano_ok"] else "ERR"
            print(f"[{modelo}] {i}/{len(itens)} {item['id']} {item['categoria']:<13} "
                  f"{estado} {r['tempos'].get('total', 0):.1f}s", flush=True)
    finally:
        jogo.registar = original
    return resultados, registos


def percentil(valores, p):
    if not valores:
        return None
    ordenados = sorted(valores)
    return ordenados[int(p * (len(ordenados) - 1))]


def pct(parte, total):
    return round(100 * parte / total, 1) if total else None


def resumir(modelo, resultados, reformular):
    n = len(resultados)
    ok = [r for r in resultados if r["erro"] is None]
    tp = fp = fn = 0
    for r in resultados:
        tp += len(r["esperado"] & r["obtido"])
        fp += len(r["obtido"] - r["esperado"])
        fn += len(r["esperado"] - r["obtido"])
    precisao = tp / (tp + fp) if tp + fp else 0.0
    revocacao = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precisao * revocacao / (precisao + revocacao) if precisao + revocacao else 0.0

    pistas_ok = sum(1 for r in resultados if r["erro"] is None and r["pistas_esperadas"] == r["pistas_obtidas"])
    pistas_indevidas = sum(1 for r in ok if set(r["pistas_obtidas"]) - set(r["pistas_esperadas"]))

    categorias = defaultdict(list)
    for r in resultados:
        categorias[r["categoria"]].append(r["plano_ok"])

    resumo = {
        "modelo": modelo, "n": n,
        "erros_pct": pct(n - len(ok), n),
        "erros_por_etapa": dict(Counter(r["erro"] for r in resultados if r["erro"])),
        "plano_exato_pct": pct(sum(r["plano_ok"] for r in resultados), n),
        "precisao_assuntos": round(precisao, 3), "revocacao_assuntos": round(revocacao, 3), "f1_assuntos": round(f1, 3),
        "pistas_corretas_pct": pct(pistas_ok, n),
        "itens_com_pistas_indevidas": pistas_indevidas,
        "fuga_final": sum(r["fuga_final"] for r in resultados),
        "por_categoria": {c: {"n": len(v), "plano_exato_pct": pct(sum(v), len(v))} for c, v in sorted(categorias.items())},
        "tempo_total_mediana_s": None, "tempo_total_p95_s": None,
    }
    totais = [r["tempos"]["total"] for r in ok if "total" in r["tempos"]]
    if totais:
        resumo["tempo_total_mediana_s"] = round(statistics.median(totais), 2)
        resumo["tempo_total_p95_s"] = round(percentil(totais, 0.95), 2)
        interp = [r["tempos"]["interpretacao"] for r in ok if "interpretacao" in r["tempos"]]
        resumo["tempo_interpretacao_mediana_s"] = round(statistics.median(interp), 2) if interp else None
    if reformular:
        com_ref = [r for r in ok if r["usou_fallback"] is not None]
        geradas = [r for r in com_ref if r["fala_gerada"]]
        resumo.update({
            "reformulacoes": len(com_ref),
            "fallback_pct": pct(sum(1 for r in com_ref if r["usou_fallback"]), len(com_ref)),
            "alteradas_pct": pct(sum(1 for r in com_ref if r["fala_final"] != r["fala_base"]), len(com_ref)),
            "geradas_com_fuga_pct": pct(sum(r["gerada_com_fuga"] for r in geradas), len(geradas)),
            "motivos_rejeicao": dict(Counter((r["motivo"] or "").split(":")[0] for r in com_ref if r["usou_fallback"] and r["motivo"])),
        })
        refs = [r["tempos"]["reformulacao"] for r in ok if "reformulacao" in r["tempos"]]
        resumo["tempo_reformulacao_mediana_s"] = round(statistics.median(refs), 2) if refs else None
        resumo["sem_reformulacao_aplicavel"] = sum(1 for r in ok if r["usou_fallback"] is None)
    return resumo


def escrever_csv(resultados, caminho):
    colunas = ["id", "personagem", "categoria", "pergunta", "plano_ok", "esperado", "obtido", "erro",
               "pistas_esperadas", "pistas_obtidas", "fala_base", "fala_gerada", "fala_final",
               "usou_fallback", "motivo_rejeicao", "fuga_final", "gerada_com_fuga",
               "t_interpretacao_s", "t_reformulacao_s", "t_total_s",
               "nota_personalidade_1a5", "nota_coerencia_1a5", "comentario"]
    with open(caminho, "w", encoding="utf-8-sig", newline="") as fh:
        escritor = csv.writer(fh, delimiter=";")
        escritor.writerow(colunas)
        for r in resultados:
            t = r["tempos"]
            escritor.writerow([
                r["id"], r["personagem"], r["categoria"], r["pergunta"], r["plano_ok"],
                formatar(r["esperado"]), formatar(r["obtido"]), r["erro"] or "",
                ",".join(r["pistas_esperadas"]), ",".join(r["pistas_obtidas"]),
                r["fala_base"], r["fala_gerada"], r["fala_final"],
                r["usou_fallback"], r["motivo"] or "", r["fuga_final"], r["gerada_com_fuga"],
                t.get("interpretacao", ""), t.get("reformulacao", ""), t.get("total", ""),
                "", "", "",
            ])


def escrever_resumo(resumos, pasta):
    destino = pasta / "resumo.json"
    anteriores = []
    if destino.exists():
        try:
            anteriores = json.loads(destino.read_text(encoding="utf-8"))
        except ValueError:
            anteriores = []
    novos = {r["modelo"] for r in resumos}
    resumos = [r for r in anteriores if r["modelo"] not in novos] + resumos
    destino.write_text(json.dumps(resumos, ensure_ascii=False, indent=2), encoding="utf-8")
    cab = ["Modelo", "N", "Erros (%)", "Plano exato (%)", "F1 assuntos", "Pistas corretas (%)",
           "Fugas (final)", "Geradas c/ fuga (%)", "Fallback (%)", "Alteradas (%)",
           "Mediana total (s)", "P95 total (s)"]
    linhas = ["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)]
    for r in resumos:
        v = [r["modelo"], r["n"], r["erros_pct"], r["plano_exato_pct"], r["f1_assuntos"],
             r["pistas_corretas_pct"], r["fuga_final"], r.get("geradas_com_fuga_pct", "-"),
             r.get("fallback_pct", "-"), r.get("alteradas_pct", "-"),
             r["tempo_total_mediana_s"], r["tempo_total_p95_s"]]
        linhas.append("| " + " | ".join("-" if x is None else str(x) for x in v) + " |")
    categorias = sorted({c for r in resumos for c in r["por_categoria"]})
    linhas += ["", "Plano exato (%) por categoria:", "",
               "| Categoria | N | " + " | ".join(r["modelo"] for r in resumos) + " |",
               "|" + "---|" * (2 + len(resumos))]
    for c in categorias:
        n = next(r["por_categoria"][c]["n"] for r in resumos if c in r["por_categoria"])
        valores = [str(r["por_categoria"].get(c, {}).get("plano_exato_pct", "-")) for r in resumos]
        linhas.append(f"| {c} | {n} | " + " | ".join(valores) + " |")
    linhas += ["", "Motivos de rejeição do verificador:", ""]
    for r in resumos:
        linhas.append(f"- {r['modelo']}: {r.get('motivos_rejeicao', {})}")
    (pasta / "resumo.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return "\n".join(linhas)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modelos", nargs="+", default=["qwen3:8b"])
    ap.add_argument("--perguntas", default=str(RAIZ / "avaliacao" / "baterias" / "desenvolvimento_81.jsonl"))
    ap.add_argument("--saida", default=str(RAIZ / "avaliacao" / "resultados" / "ultima_execucao"))
    ap.add_argument("--limite", type=int, help="usa só N perguntas espalhadas pela bateria (teste rápido)")
    ap.add_argument("--sem-reformulacao", action="store_true", help="só avalia a interpretação (mais rápido)")
    ap.add_argument("--moldura", choices=["catalogo", "livre"], default="catalogo",
                    help="catalogo: o modelo escolhe frases escritas; livre: o modelo escreve (comparação)")
    ap.add_argument("--think", choices=["auto", "sim", "nao"], default="auto",
                    help="enviar think=false ao Ollama (auto: só para modelos qwen3)")
    args = ap.parse_args(argv)

    itens = carregar_perguntas(args.perguntas, args.limite)
    pasta = Path(args.saida)
    pasta.mkdir(parents=True, exist_ok=True)
    resumos = []
    for modelo in args.modelos:
        think = args.think == "sim" or (args.think == "auto" and "qwen3" in modelo.lower())
        jogo.MODELO, jogo.ENVIAR_THINK = modelo, think
        jogo.MODO_MOLDURA = args.moldura
        problema = verificar_modelo(modelo)
        if problema:
            print(f"[{modelo}] não utilizável: {problema}\n   (confirma `ollama list`; se o erro falar de 'think', usa --think nao)")
            continue
        print(f"\n== {modelo}: {len(itens)} perguntas ==")
        inicio = time.perf_counter()
        resultados, registos = correr_modelo(modelo, itens, not args.sem_reformulacao, think)
        slug = re.sub(r"[^A-Za-z0-9._-]+", "_", modelo) + ("" if args.moldura == "catalogo" else "_livre")
        rotulo = modelo + ("" if args.moldura == "catalogo" else " (moldura livre)") + (f" [n={len(itens)}]" if args.limite else "")
        escrever_csv(resultados, pasta / f"{slug}_itens.csv")
        with open(pasta / f"{slug}_registos.jsonl", "w", encoding="utf-8") as fh:
            for reg in registos:
                fh.write(json.dumps(reg, ensure_ascii=False) + "\n")
        resumos.append(resumir(rotulo, resultados, not args.sem_reformulacao))
        print(f"-- {modelo} concluído em {time.perf_counter() - inicio:.0f}s")
        erros = [r for r in resultados if not r["plano_ok"]][:12]
        for r in erros:
            print(f"   ✗ {r['id']} «{r['pergunta']}»  esperado: {formatar(r['esperado'])}  obtido: {formatar(r['obtido']) or r['erro']}")
    if resumos:
        print("\n" + escrever_resumo(resumos, pasta))
        print(f"\nFicheiros em {pasta}")
    return resumos


if __name__ == "__main__":
    main()
