"""Decompoe a latencia de uma chamada de interpretacao por modelo.

Para cada modelo mede, com o prompt real do jogo (1 aquecimento + N repeticoes):
  - tempo total medido no cliente (wall clock);
  - os tempos que o proprio Ollama devolve: carregamento, avaliacao do prompt e geracao;
  - quantos tokens de prompt e de resposta houve.
Compara tres cenarios: com o esquema JSON do plano (o que o jogo usa), sem esquema, e com um
prompt curto + esquema. Assim se ve se o custo fixo vem do esquema, do prompt ou do modelo.

Uso: python avaliacao/medir_latencia.py qwen3:8b llama3.1:8b gemma3:4b [--repeticoes 5]
"""
import json
import statistics as st
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jogo  # noqa: E402

PERGUNTA = "Onde estavas às 21h?"


def chamar(modelo, mensagens, esquema):
    dados = {
        "model": modelo, "messages": mensagens, "stream": False,
        "options": {"temperature": 0, "num_ctx": jogo.TAMANHO_CONTEXTO, "num_predict": 420},
    }
    if esquema is not None:
        dados["format"] = esquema
    if modelo.startswith("qwen3"):
        dados["think"] = False
    pedido = Request(jogo.URL_OLLAMA, data=json.dumps(dados).encode("utf-8"),
                     headers={"Content-Type": "application/json"}, method="POST")
    inicio = time.perf_counter()
    with urlopen(pedido, timeout=180) as r:
        res = json.loads(r.read().decode("utf-8"))
    res["_wall"] = time.perf_counter() - inicio
    return res


def mediana(valores):
    return st.median(valores) if valores else float("nan")


def medir(modelo, nome, mensagens, esquema, repeticoes):
    chamar(modelo, mensagens, esquema)  # aquecimento (carrega o modelo, enche a cache do prompt)
    r = [chamar(modelo, mensagens, esquema) for _ in range(repeticoes)]
    s = lambda k: mediana([x.get(k, 0) / 1e9 for x in r])
    n = lambda k: mediana([x.get(k, 0) for x in r])
    print(f"  {nome:<22} wall {mediana([x['_wall'] for x in r]):5.2f}s | total_ollama {s('total_duration'):5.2f}s | "
          f"carga {s('load_duration'):4.2f}s | prompt {s('prompt_eval_duration'):5.2f}s ({n('prompt_eval_count'):.0f} tok) | "
          f"geracao {s('eval_duration'):5.2f}s ({n('eval_count'):.0f} tok)")


def principal(argv):
    repeticoes = 5
    if "--repeticoes" in argv:
        i = argv.index("--repeticoes")
        repeticoes = int(argv[i + 1])
        del argv[i:i + 2]
    modelos = argv or ["qwen3:8b"]
    longo = [{"role": "system", "content": jogo.criar_instrucao("Ana") + '\n\nREFERÊNCIA ANTERIOR (só para elipses):\nnull'},
             {"role": "user", "content": PERGUNTA}]
    curto = [{"role": "system", "content": 'Classifica a pergunta. Devolve JSON com a chave "assuntos".'},
             {"role": "user", "content": PERGUNTA}]
    esquema = jogo.criar_esquema_plano()
    for modelo in modelos:
        print(f"== {modelo} ({repeticoes} repeticoes, mediana)")
        medir(modelo, "prompt real + esquema", longo, esquema, repeticoes)
        medir(modelo, "prompt real, sem esquema", longo, None, repeticoes)
        medir(modelo, "prompt curto + esquema", curto, esquema, repeticoes)


if __name__ == "__main__":
    principal(sys.argv[1:])
