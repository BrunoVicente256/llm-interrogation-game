const elemento = (id) => document.getElementById(id);

const CORES = {
    Ana: "#e9c6b5",
    Bernardo: "#bfd1cc",
    Carla: "#e8d39c",
};

const ICONES = {
    cozinha: "🍳",
    escritório: "🖋",
    átrio: "🚪",
    biblioteca: "📚",
};

let estado = null;
let selecionado = "Ana";
let ocupado = false;
let pendente = null;
let temporizador = null;

// Mantém um rascunho separado para cada personagem.
let rascunhos = {};

function criar(tag, classe, texto) {
    const no = document.createElement(tag);

    if (classe) no.className = classe;
    if (texto !== undefined) no.textContent = texto;

    return no;
}

function avisar(texto = "") {
    elemento("aviso").textContent = texto;
    elemento("aviso").classList.toggle("escondido", !texto);
}

async function pedido(caminho, dados) {
    const opcoes = {
        credentials: "same-origin",
    };

    if (dados !== undefined) {
        opcoes.method = "POST";
        opcoes.headers = {
            "Content-Type": "application/json",
            "X-CSRF-Token": estado.token,
        };
        opcoes.body = JSON.stringify(dados);
    }

    const resposta = await fetch(caminho, opcoes);
    const resultado = await resposta.json();

    if (!resposta.ok) {
        const erro = new Error(resultado.erro || "Não foi possível concluir a ação.");
        erro.estado = resultado.estado;
        throw erro;
    }

    return resultado;
}

function mostrarEspera(ativa) {
    clearInterval(temporizador);
    temporizador = null;
    elemento("a-pensar").classList.toggle("escondido", !ativa);
    elemento("zona-conversa").setAttribute("aria-busy", String(ativa));
    elemento("enviar").textContent = ativa ? "A aguardar…" : "Perguntar ↗";
    elemento("tempo-espera").textContent = "0 s";
    if (ativa) {
        const inicio = Date.now();
        temporizador = setInterval(() => {
            elemento("tempo-espera").textContent = `${Math.floor((Date.now() - inicio) / 1000)} s`;
        }, 1000);
    }
}

async function executar(acao, dados) {
    if (ocupado || !estado) return false;

    ocupado = true;
    pendente = acao === "conversar" ? dados : null;
    avisar();
    desenhar();
    mostrarEspera(acao === "conversar");

    try {
        estado = await pedido(`/api/${acao}`, dados);
        if (estado.mensagem) avisar(estado.mensagem);
        // Uma resposta bloqueada foi processada, mas mantém o rascunho
        // para que o jogador a possa reformular.
        if (acao === "conversar") {
            const ultima = estado.conversas[dados.suspeito].at(-1);
            return ultima?.tipo === "personagem";
        }
        return true;
    } catch (erro) {
        if (erro.estado) {
            estado = erro.estado;
        } else if (acao === "conversar") {
            // Sem resposta do servidor não sabemos se o pedido foi concluído.
            // Não repetimos automaticamente uma chamada ao modelo.
            avisar("Não foi possível confirmar a resposta. Atualiza a página antes de repetir a pergunta.");
            return false;
        }
        avisar(erro.message || "Não foi possível contactar o servidor.");
        return false;
    } finally {
        ocupado = false;
        pendente = null;
        mostrarEspera(false);
        desenhar();
    }
}

function selecionar(nome) {
    rascunhos[selecionado] = elemento("pergunta").value;
    selecionado = nome;
    elemento("pergunta").value = rascunhos[nome] || "";
    avisar();
    desenhar();
}

function desenharSuspeitos() {
    const zona = elemento("suspeitos");
    zona.replaceChildren();

    for (const nome of estado.suspeitos) {
        const ficha = criar("article", "ficha-suspeito");
        ficha.classList.toggle("selecionada", nome === selecionado);
        ficha.style.setProperty("--cor-personagem", CORES[nome]);

        const identificador = `nome-suspeito-${nome.toLowerCase()}`;
        ficha.setAttribute("aria-labelledby", identificador);
        const botao = criar("button", "selecionar-suspeito");
        botao.type = "button";
        botao.disabled = ocupado;
        botao.setAttribute("aria-pressed", String(nome === selecionado));
        botao.setAttribute("aria-label", `Selecionar ${nome} para interrogar ou colocar`);

        const inicial = criar("span", "inicial", nome[0]);
        inicial.style.background = CORES[nome];
        inicial.setAttribute("aria-hidden", "true");
        const titulo = criar("strong", "", nome);
        titulo.id = identificador;
        botao.append(inicial, titulo);
        botao.addEventListener("click", () => selecionar(nome));
        ficha.append(botao);

        // A posição atribuída pelo jogador é uma hipótese, não uma pista.
        const hipotese = criar("p", "hipotese-suspeito");
        hipotese.append(
            criar("strong", "", "Hipótese tua: "),
            criar("span", "", estado.posicoes[nome] || "ainda não colocado")
        );
        ficha.append(hipotese);

        const testemunhos = criar("section", "testemunhos-suspeito");
        testemunhos.append(criar("h3", "", "Testemunhos recolhidos"));
        const pistas = estado.pistas[nome] || [];
        if (pistas.length === 0) {
            testemunhos.append(criar("p", "sem-testemunhos", "Ainda sem testemunhos recolhidos."));
        } else {
            const lista = criar("ul", "lista-testemunhos");
            for (const pista of pistas) {
                // Texto canónico já libertado pelo servidor, agrupado pela fonte.
                // textContent impede que texto recebido seja interpretado como HTML.
                lista.append(criar("li", "testemunho", pista.texto));
            }
            testemunhos.append(lista);
        }
        ficha.append(testemunhos);
        zona.append(ficha);
    }
}

function desenharMapa() {
    const mapa = elemento("mapa");
    mapa.replaceChildren();

    for (const divisao of estado.divisoes) {
        const sala = criar("button", "divisao");
        sala.type = "button";
        sala.dataset.sala = divisao;
        sala.disabled = ocupado || estado.resolvido;

        sala.setAttribute(
            "aria-label",
            `Colocar ${selecionado} em ${divisao}`
        );

        const titulo = divisao[0].toUpperCase() + divisao.slice(1);

        sala.append(
            criar("span", "nome-sala", titulo),
            criar("span", "icone-sala", ICONES[divisao])
        );

        if (divisao === "biblioteca") {
            sala.append(
                criar("span", "peca peca-vitima", "Eduardo · vítima")
            );
        }

        for (const nome of estado.suspeitos) {
            if (estado.posicoes[nome] === divisao) {
                const peca = criar("span", "peca", nome);
                peca.style.background = CORES[nome];
                sala.append(peca);
            }
        }

        sala.addEventListener("click", () => {
            executar("mover", {
                suspeito: selecionado,
                divisao: divisao,
            });
        });

        mapa.append(sala);
    }

    elemento("instrucao-mapa").textContent = estado.resolvido
        ? "Reconstrução concluída."
        : `Selecionado: ${selecionado}. Clica numa divisão para o colocar.`;

    elemento("retirar").textContent = `Retirar ${selecionado} do mapa`;
    elemento("retirar").disabled = (
        ocupado ||
        estado.resolvido ||
        estado.posicoes[selecionado] === null
    );
}

function desenharConversa() {
    elemento("nome-conversa").textContent = selecionado;

    const inicial = elemento("inicial-conversa");
    inicial.textContent = selecionado[0];
    inicial.style.background = CORES[selecionado];

    const mensagens = elemento("mensagens");
    mensagens.replaceChildren();

    const conversa = [...estado.conversas[selecionado]];
    if (pendente?.suspeito === selecionado) {
        conversa.push({autor: "Tu", texto: pendente.pergunta, tipo: "jogador"});
    }

    if (conversa.length === 0) {
        mensagens.append(
            criar(
                "p",
                "ajuda",
                "Ainda não há testemunhos. Começa por perguntar pela localização de alguém."
            )
        );
    }

    for (const mensagem of conversa) {
        const sistema = mensagem.tipo === "bloqueio" || mensagem.tipo === "erro";
        const classe = sistema
            ? `sistema ${mensagem.tipo}`
            : (mensagem.autor === "Tu" ? "tua" : "");
        const balao = criar("div", `mensagem ${classe}`);
        const titulo = mensagem.tipo === "bloqueio"
            ? "Sistema · resposta não apresentada"
            : mensagem.tipo === "erro" ? "Sistema · erro técnico" : mensagem.autor;
        balao.append(
            criar("strong", "", titulo),
            criar("span", "", mensagem.texto)
        );
        if (sistema && mensagem.referencia) {
            balao.append(criar("small", "referencia", `Referência: ${mensagem.referencia}`));
        }
        mensagens.append(balao);
    }

    mensagens.scrollTop = mensagens.scrollHeight;

    elemento("pergunta").disabled = ocupado || estado.resolvido;
    elemento("enviar").disabled = ocupado || estado.resolvido;
}

function desenharConclusao() {
    const completo = Object.values(estado.posicoes).every(
        (local) => local !== null
    );

    elemento("acusado").disabled = ocupado || estado.resolvido;

    elemento("resolver").disabled = (
        ocupado ||
        estado.resolvido ||
        !completo ||
        !elemento("acusado").value
    );

    elemento("tentativas").textContent = completo
        ? `Tentativas de resolução: ${estado.tentativas}`
        : "Coloca os três suspeitos para apresentar a solução.";

    elemento("vitoria").classList.toggle(
        "escondido",
        !estado.resolvido
    );

    const lista = elemento("explicacao");
    lista.replaceChildren();

    for (const passo of estado.explicacao || []) {
        lista.append(criar("li", "", passo));
    }

    elemento("reiniciar").disabled = ocupado;
}

function desenhar() {
    if (!estado) return;

    desenharSuspeitos();
    desenharMapa();
    desenharConversa();
    desenharConclusao();
}

elemento("retirar").addEventListener("click", () => {
    executar("mover", {
        suspeito: selecionado,
        divisao: null,
    });
});

elemento("acusado").addEventListener("change", desenharConclusao);

elemento("resolver").addEventListener("click", () => {
    executar("acusar", {
        suspeito: elemento("acusado").value,
    });
});

elemento("formulario").addEventListener("submit", async (evento) => {
    evento.preventDefault();

    const pergunta = elemento("pergunta").value.trim();
    if (!pergunta || ocupado || !estado) return;

    const sucesso = await executar("conversar", {
        suspeito: selecionado,
        pergunta: pergunta,
    });

    if (sucesso) {
        elemento("pergunta").value = "";
        rascunhos[selecionado] = "";
    }

    elemento("pergunta").focus();
});

elemento("reiniciar").addEventListener("click", async () => {
    const confirmar = window.confirm(
        "Recomeçar? As conversas, pistas e hipóteses serão apagadas."
    );

    if (!confirmar) return;

    const sucesso = await executar("reiniciar", {});

    if (sucesso) {
        rascunhos = {};
        selecionado = "Ana";
        elemento("pergunta").value = "";
        elemento("acusado").value = "";
        desenhar();
    }
});

elemento("abrir-regras").addEventListener("click", () => {
    elemento("regras").showModal();
});

elemento("fechar-regras").addEventListener("click", () => {
    elemento("regras").close();
});

async function iniciar() {
    try {
        estado = await pedido("/api/estado");

        for (const nome of estado.suspeitos) {
            const opcao = criar("option", "", nome);
            opcao.value = nome;
            elemento("acusado").append(opcao);
        }

        desenhar();
    } catch {
        avisar(
            "Não foi possível carregar a partida. "
            + "Confirma que o servidor está aberto e atualiza a página."
        );
    }
}

iniciar();