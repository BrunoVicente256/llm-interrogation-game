from copy import deepcopy
from secrets import token_urlsafe
from threading import RLock
from uuid import uuid4

from flask import Flask, jsonify, render_template, request, session

from jogo import (
    ErroInterrogatorio,
    PERFIS,
    SOLUCAO,
    CULPADO,
    PISTAS_AUTORIZADAS,
    criar_instrucao,
    perguntar,
)


# ============================================================
# CONFIGURAÇÃO
# ============================================================

app = Flask(__name__)

app.config.update(
    SECRET_KEY=token_urlsafe(32),
    MAX_CONTENT_LENGTH=16_384,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Strict",
)

DIVISOES = [
    "cozinha",
    "escritório",
    "átrio",
    "biblioteca",
]

EXPLICACAO = [
    (
        "Ana estava na cozinha: Bernardo indicou cozinha ou "
        "escritório, e Carla excluiu o escritório."
    ),
    (
        "Bernardo estava no átrio: Ana indicou átrio ou cozinha, "
        "mas a cozinha já estava ocupada."
    ),
    (
        "Carla estava na biblioteca: cozinha e átrio estavam "
        "ocupados, e Ana excluiu o escritório."
    ),
    (
        "Pela regra do caso, Carla é a culpada: "
        "estava na biblioteca com Eduardo."
    ),
]

PARTIDAS = {}
BLOQUEIO_PARTIDAS = RLock()


# ============================================================
# GESTÃO DAS PARTIDAS
# ============================================================

def nova_partida():
    return {
        "posicoes": {
            nome: None
            for nome in PERFIS
        },
        "historicos": {
            nome: [
                {
                    "role": "system",
                    "content": criar_instrucao(nome),
                }
            ]
            for nome in PERFIS
        },
        "conversas": {
            nome: []
            for nome in PERFIS
        },
        "pistas": {
            nome: []
            for nome in PERFIS
        },
        "id_registo": uuid4().hex,
        "numero_interacao": 0,
        "tentativas": 0,
        "resolvido": False,
        "token": token_urlsafe(24),
        "bloqueio": RLock(),
    }


def obter_partida():
    with BLOQUEIO_PARTIDAS:
        identificador = session.get("partida")

        if identificador not in PARTIDAS:
            identificador = token_urlsafe(24)
            session["partida"] = identificador
            PARTIDAS[identificador] = nova_partida()

        return PARTIDAS[identificador]


def estado_publico(partida):
    """Devolve apenas os dados que o navegador pode receber."""
    estado = {
        chave: deepcopy(partida[chave])
        for chave in (
            "posicoes",
            "conversas",
            "pistas",
            "tentativas",
            "resolvido",
            "token",
        )
    }

    estado["suspeitos"] = list(PERFIS)
    estado["divisoes"] = DIVISOES

    if partida["resolvido"]:
        estado["explicacao"] = EXPLICACAO

    return estado


def erro(mensagem, codigo=400):
    return jsonify(erro=mensagem), codigo


# ============================================================
# PÁGINA E ESTADO PÚBLICO
# ============================================================

@app.after_request
def configurar_resposta(resposta):
    if request.path.startswith("/api/"):
        resposta.headers["Cache-Control"] = "no-store"

    resposta.headers["X-Content-Type-Options"] = "nosniff"
    resposta.headers["X-Frame-Options"] = "DENY"

    return resposta


@app.get("/")
def pagina():
    return render_template("index.html")


@app.get("/api/estado")
def consultar_estado():
    partida = obter_partida()

    with partida["bloqueio"]:
        return jsonify(estado_publico(partida))


# ============================================================
# AÇÕES DO JOGADOR
# ============================================================

@app.post("/api/<acao>")
def executar_acao(acao):
    partida = obter_partida()

    with partida["bloqueio"]:
        if request.headers.get("X-CSRF-Token") != partida["token"]:
            return erro(
                "A sessão mudou. Atualiza a página.",
                403,
            )

        dados = request.get_json(silent=True)

        if not isinstance(dados, dict):
            return erro("Pedido inválido.")

        # ----------------------------------------------------
        # Reiniciar
        # ----------------------------------------------------

        if acao == "reiniciar":
            nova = nova_partida()
            nova["bloqueio"] = partida["bloqueio"]

            partida.clear()
            partida.update(nova)

            return jsonify(estado_publico(partida))

        if partida["resolvido"]:
            return erro("O caso já está resolvido.", 409)

        nome = dados.get("suspeito")

        if not isinstance(nome, str) or nome not in PERFIS:
            return erro("Seleciona um suspeito válido.")

        # ----------------------------------------------------
        # Colocar ou retirar uma personagem
        # ----------------------------------------------------

        if acao == "mover":
            divisao = dados.get("divisao")

            if divisao is not None and (
                not isinstance(divisao, str)
                or divisao not in DIVISOES
            ):
                return erro("Divisão inválida.")

            if divisao is not None:
                ocupado = any(
                    pessoa != nome and local == divisao
                    for pessoa, local in partida["posicoes"].items()
                )

                if ocupado:
                    return erro(
                        "Já existe um suspeito nessa divisão. "
                        "Move-o ou retira-o primeiro.",
                        409,
                    )

            partida["posicoes"][nome] = divisao

        # ----------------------------------------------------
        # Conversar com a personagem
        # ----------------------------------------------------

        elif acao == "conversar":
            pergunta = dados.get("pergunta")

            if (
                not isinstance(pergunta, str)
                or not 1 <= len(pergunta.strip()) <= 1000
            ):
                return erro(
                    "Escreve uma pergunta entre 1 e 1000 caracteres."
                )

            pergunta = pergunta.strip()

            historico = deepcopy(partida["historicos"][nome])
            partida["numero_interacao"] += 1

            try:
                resultado = perguntar(
                    nome, historico, pergunta,
                    partida_id=partida["id_registo"],
                    numero_interacao=partida["numero_interacao"],
                )
            except ErroInterrogatorio as falha:
                # O erro aparece no ecrã, mas nunca no contexto do modelo.
                partida["conversas"][nome].extend([
                    {"autor": "Tu", "texto": pergunta, "tipo": "jogador"},
                    {
                        "autor": "Sistema", "texto": str(falha),
                        "tipo": "erro", "referencia": falha.identificador[:8],
                    },
                ])
                return jsonify(
                    erro=str(falha),
                    estado=estado_publico(partida),
                ), falha.codigo_http

            aprovada = resultado["status"] == "aprovada"
            pistas_reveladas = resultado["pistas"] if aprovada else []
            if aprovada:
                partida["historicos"][nome] = historico

            partida["conversas"][nome].extend([
                {"autor": "Tu", "texto": pergunta, "tipo": "jogador"},
                {
                    "autor": nome if aprovada else "Sistema",
                    "texto": resultado["texto"],
                    "tipo": "personagem" if aprovada else "bloqueio",
                    "referencia": resultado["id"][:8],
                },
            ])

            # O caderno usa o texto canónico de cada pista.
            pistas_guardadas = partida["pistas"][nome]

            for identificador in pistas_reveladas:
                ja_existe = any(
                    pista["id"] == identificador
                    for pista in pistas_guardadas
                )

                if not ja_existe:
                    pistas_guardadas.append({
                        "id": identificador,
                        "texto": PISTAS_AUTORIZADAS[nome][identificador],
                    })

        # ----------------------------------------------------
        # Apresentar a solução
        # ----------------------------------------------------

        elif acao == "acusar":
            if any(
                local is None
                for local in partida["posicoes"].values()
            ):
                return erro(
                    "Coloca os três suspeitos primeiro."
                )

            partida["tentativas"] += 1

            partida["resolvido"] = (
                partida["posicoes"] == SOLUCAO
                and nome == CULPADO
            )

            estado = estado_publico(partida)

            estado["mensagem"] = (
                "Caso resolvido!"
                if partida["resolvido"]
                else (
                    "A reconstrução ou a acusação "
                    "ainda não está correta."
                )
            )

            return jsonify(estado)

        else:
            return erro("Ação desconhecida.", 404)

        return jsonify(estado_publico(partida))


# ============================================================
# INICIAR O SERVIDOR LOCAL
# ============================================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
    )