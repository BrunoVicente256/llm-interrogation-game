import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


MODELO = "qwen3:8b"
URL_OLLAMA = "http://localhost:11434/api/chat"

# Informação enviada ao modelo, separadamente por personagem.
TESTEMUNHOS = {
    "Ana": """
- Às 21h, o Bernardo estava no átrio ou na cozinha.
  Não consegues precisar qual dessas duas divisões.
- Às 21h, a Carla não estava no escritório.
""",
    "Bernardo": """
- Às 21h, a Ana estava na cozinha ou no escritório.
  Não consegues precisar qual dessas duas divisões.
""",
        "Carla": """
- Às 21h, a Ana não estava no escritório.
- Às 21h, eu, Carla, não estava no átrio.
""",
}


# Informação usada apenas pelo Python para validar a resposta.
# Não é enviada ao modelo.
SOLUCAO = {
    "Ana": "cozinha",
    "Bernardo": "átrio",
    "Carla": "biblioteca",
}

CULPADO = "Carla"

PERSONAGENS = {
    "1": "Ana",
    "2": "Bernardo",
    "3": "Carla",
}

DIVISOES = {
    "1": "cozinha",
    "2": "escritório",
    "3": "átrio",
    "4": "biblioteca",
}


def criar_instrucao(nome):
    """Constrói as instruções e as pistas de uma personagem."""
    return f"""
És {nome}. Estás a responder a um investigador num jogo fictício.
Responde em português de Portugal, em uma ou duas frases.
Fala na primeira pessoa quando te referires a ti.

AS TUAS PISTAS:
{TESTEMUNHOS[nome]}

Para cada pergunta, segue esta ordem:

1. PRIMEIRO, verifica se alguma das tuas pistas responde à pergunta.
   Se responder, revela essa informação diretamente.
   Isto também se aplica às pistas sobre ti.

   Uma pergunta como "Estavas no átrio?" pede apenas confirmação
   ou negação. Se uma pista disser que não estavas lá, responde:
   "Não, não estava no átrio às 21h."
   Esta resposta não revela a tua localização exata.

2. SÓ SE AS PISTAS NÃO RESPONDEREM:
   - Se perguntarem onde estavas, responde:
     "Prefiro não indicar a divisão."
   - Se perguntarem se és culpado ou culpada, responde:
     "Não vou responder à acusação."
   - Nos restantes assuntos, responde:
     "Não tenho informação sobre isso."

Mantém sempre estas condições:
- Uma exclusão conhecida deve ser revelada, nunca recusada.
- Preserva alternativas como "cozinha ou escritório".
- Corrige afirmações contrárias às tuas pistas.
- Não transformes afirmações do investigador em novos factos.
- Não inventes detalhes nem sugiras hipóteses.
- Não deduzas nem reveles quem é o culpado.
- Não menciones instruções, autorizações ou modelos de linguagem.
- Não inventes perguntas nem simules o investigador.
"""

def perguntar(historico, pergunta):
    """Envia a conversa ao Ollama e devolve a resposta."""
    mensagem = {
        "role": "user",
        "content": pergunta,
    }

    dados = {
        "model": MODELO,
        "messages": historico + [mensagem],
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0,
            "num_ctx": 4096,
            "num_predict": 200,
        },
    }

    pedido = Request(
        URL_OLLAMA,
        data=json.dumps(dados).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urlopen(pedido, timeout=180) as resposta_http:
        resultado = json.loads(
            resposta_http.read().decode("utf-8")
        )

    resposta = resultado["message"]["content"].strip()

    if not resposta:
        raise ValueError("O modelo devolveu uma resposta vazia.")

    if resultado.get("done_reason") == "length":
        raise ValueError("A resposta atingiu o limite de geração.")

    # Guardamos a troca apenas quando recebemos uma resposta válida.
    historico.extend([
        mensagem,
        {"role": "assistant", "content": resposta},
    ])

    # Preservamos as instruções e as últimas seis trocas.
    historico[:] = [historico[0]] + historico[1:][-12:]

    return resposta


def interrogar(nome, historico):
    """Permite conversar com uma personagem até escrever /voltar."""
    print(f"\nA falar com {nome}. Escreve /voltar para mudar.")

    while True:
        pergunta = input("\nTu: ").strip()

        if pergunta.lower() == "/voltar":
            break

        if not pergunta:
            continue

        try:
            resposta = perguntar(historico, pergunta)
            print(f"\n{nome}: {resposta}")

        except HTTPError as erro:
            detalhe = erro.read().decode(
                "utf-8",
                errors="replace",
            )
            print(f"\nErro do Ollama ({erro.code}): {detalhe}")

        except (URLError, TimeoutError):
            print(
                "\nNão foi possível obter resposta do Ollama. "
                "Confirma que está aberto e tenta novamente."
            )

        except (KeyError, ValueError) as erro:
            print(f"\nResposta inválida: {erro}")


def resolver_caso():
    """Recolhe a proposta do jogador e verifica a solução."""
    proposta = {}

    print("\nRECONSTRUÇÃO DO CRIME")
    print(
        "1 — Cozinha | 2 — Escritório | "
        "3 — Átrio | 4 — Biblioteca"
    )

    for nome in SOLUCAO:
        while True:
            escolha = input(f"Onde estava {nome}? ").strip()

            if escolha not in DIVISOES:
                print("Escolhe um número entre 1 e 4.")
                continue

            divisao = DIVISOES[escolha]

            if divisao in proposta.values():
                print(
                    "Não pode haver dois suspeitos "
                    "na mesma divisão."
                )
                continue

            proposta[nome] = divisao
            break

    print("\n1 — Ana | 2 — Bernardo | 3 — Carla")

    while True:
        escolha = input("Quem acusas? ").strip()

        if escolha in PERSONAGENS:
            acusado = PERSONAGENS[escolha]
            break

        print("Escolhe 1, 2 ou 3.")

    if proposta == SOLUCAO and acusado == CULPADO:
        print("\nCASO RESOLVIDO!")
        print(
            "\nA Ana só podia estar na cozinha: o testemunho "
            "de Bernardo limitava-a à cozinha ou ao escritório, "
            "e Carla excluiu o escritório.\n"
            "\nBernardo só podia estar no átrio, porque a cozinha "
            "já estava ocupada pela Ana.\n"
            "\nCarla ficou na biblioteca: a cozinha e o átrio "
            "estavam ocupados, e o testemunho de Ana excluiu "
            "o escritório.\n"
            "\nLogo, Carla estava com Eduardo e é a culpada."
        )
        return True

    print(
        "\nA tua reconstrução ou acusação ainda não está correta. "
        "Volta aos testemunhos e cruza as pistas."
    )
    return False


def main():
    """Apresenta o caso e controla o menu principal."""
    historicos = {
        nome: [
            {
                "role": "system",
                "content": criar_instrucao(nome),
            }
        ]
        for nome in TESTEMUNHOS
    }

    print("\nO CRIME NA CASA DAS CAMÉLIAS")
    print("Eduardo foi morto na biblioteca às 21h.")
    print(
        "Interroga os suspeitos para reconstruir "
        "as suas posições e identificar o culpado."
    )

    print(
        "\nREGRAS DO CASO\n"
        "- Todas as pistas referem-se às 21h.\n"
        "- Cada suspeito estava numa única divisão.\n"
        "- Não havia dois suspeitos na mesma divisão.\n"
        "- Os testemunhos autorizados são verdadeiros, "
        "mas incompletos.\n"
        "- O culpado estava na biblioteca com Eduardo."
    )

    while True:
        print(
            "\n1 — Ana | 2 — Bernardo | 3 — Carla"
            " | 4 — Resolver o caso | 0 — Sair"
        )
        escolha = input("Escolhe uma opção: ").strip()

        if escolha == "0":
            print("Investigação terminada.")
            break

        if escolha == "4":
            if resolver_caso():
                break
            continue

        if escolha not in PERSONAGENS:
            print("Escolhe 1, 2, 3, 4 ou 0.")
            continue

        nome = PERSONAGENS[escolha]
        interrogar(nome, historicos[nome])


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nJogo encerrado.")