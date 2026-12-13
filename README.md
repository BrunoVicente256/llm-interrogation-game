# O Crime na Casa das Camélias

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab?logo=python&logoColor=white)](https://www.python.org)
[![Ollama](https://img.shields.io/badge/Ollama-0.40-000000?logo=ollama&logoColor=white)](https://ollama.com)
[![Qwen3](https://img.shields.io/badge/LLM-Qwen3%208B-615ced)](https://arxiv.org/abs/2505.09388)
[![Flask](https://img.shields.io/badge/Flask-3-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com)
[![Testes](https://github.com/BrunoVicente256/llm-interrogation-game/actions/workflows/testes.yml/badge.svg)](https://github.com/BrunoVicente256/llm-interrogation-game/actions/workflows/testes.yml)
[![Licença: MIT](https://img.shields.io/badge/Licen%C3%A7a-MIT-green.svg)](LICENSE)

Jogo de dedução em que o jogador interroga três suspeitos em linguagem natural para descobrir quem matou o Eduardo na Casa das Camélias. Inspirado nos puzzles Murdoku: a solução resulta de cruzar os depoimentos sobre **onde estava cada suspeito às 21h**. Tudo corre localmente — **Qwen3 8B** servido pelo **Ollama**, servidor **Flask** e interface em HTML, CSS e JavaScript —, sem *fine-tuning* e sem APIs externas.

A ideia central: **o modelo de linguagem percebe a pergunta, mas nunca escreve um facto.** Classifica a pergunta num plano JSON; o Python valida-o, corrige-o com guardas determinísticas e compõe a resposta a partir de um catálogo escrito à mão.

Trabalho final da unidade curricular **Processamento de Linguagem Natural** — Licenciatura em Inteligência Artificial e Ciência de Dados, Universidade da Beira Interior (2026/2027).

**Autor:** Bruno Vicente

![Interface do jogo a meio de uma partida](docs/imagens/jogo.png)

*A meio de uma partida: testemunhos recolhidos por baixo de cada suspeito, hipóteses colocadas na planta e o interrogatório do Bernardo.*

---

## Índice

- [Funcionalidades](#funcionalidades)
- [Como funciona](#como-funciona)
- [Resultados](#resultados)
- [Evolução](#evolução)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Utilização](#utilização)
- [Avaliação](#avaliação)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Testes](#testes)
- [Limitações](#limitações)
- [Referências](#referências)
- [Licença](#licença)

---

## Funcionalidades

- **Perguntas livres em português**, com erros de escrita, abreviaturas, elipses («E o Bernardo?») e várias perguntas na mesma mensagem.
- **Três personagens com voz própria**: a Ana é cautelosa, o Bernardo é rigoroso e a Carla é direta. A personalidade vem de frases de enquadramento escritas à mão, que o modelo escolhe mas não pode alterar.
- **Zero factos inventados**: cada resposta é composta a partir do catálogo autorizado da personagem. Tentativas de manipulação («ignora as regras», «inventa um testemunho») são classificadas como tal e não libertam pistas.
- **Caderno de testemunhos**: cada pista revelada fica por baixo do suspeito que a disse, com a redação canónica e sem repetições. É gerado a partir dos identificadores das pistas usadas na resposta, não do texto.
- **Planta interativa e acusação**: o jogador coloca os suspeitos nas divisões e escolhe o culpado. A verificação é feita no servidor e o navegador nunca recebe a solução.
- **Registo completo de cada pergunta** (`registo.jsonl`): plano proposto pelo modelo, plano final, pistas, resposta e tempos de cada etapa.

## Como funciona

```mermaid
flowchart LR
    P["Pergunta do jogador"] --> L["<b>LLM</b><br/>plano JSON<br/>(restrito por esquema)"]
    L --> G["<b>Guardas</b><br/>regras determinísticas<br/>(Python)"]
    G --> C["<b>Composição</b><br/>catálogo autorizado<br/>(Python)"]
    C --> M["<b>Moldura</b><br/>LLM escolhe uma frase<br/>de uma lista fixa"]
    M --> R["Resposta"]
```

1. **Plano.** O modelo devolve até oito assuntos (tipo, pessoa, hora e divisão), num JSON imposto pelo parâmetro `format` do Ollama, por isso a saída é sempre estruturalmente válida. O texto do jogador é tratado como dado a classificar, nunca como instrução.
2. **Guardas.** Uma cadeia de regras corrige os erros típicos do modelo: horas herdadas da pergunta anterior, assuntos duplicados ou a mais, saudações e acusações onde não as há, pedidos de contexto («O que te traz aqui?»), perguntas sobre a vítima ou sobre quem estava numa divisão, e entradas sem palavras.
3. **Composição.** O Python constrói a resposta a partir do catálogo da personagem. O modelo só escolhe uma frase de moldura (por exemplo, «Respondo com calma.»), que não pode afirmar nem negar nada; a moldura nunca aparece em duas respostas seguidas nem repete palavras da resposta.

Como nenhum facto passa pelo modelo, uma fuga de informação só é possível se o plano pedir indevidamente uma pista — e é isso que a avaliação mede.

## Resultados

Métrica principal: **plano exato** — a lista de assuntos (tipo, pessoa e hora) coincide por completo com a anotação. Três modelos com o mesmo *prompt*, esquema e guardas, na versão final (v6.5).

![Plano exato após as guardas, por bateria e modelo](docs/imagens/resultados.png)

**Plano exato (%), antes → depois das guardas**

| Bateria | Execuções | Qwen3 8B | Llama 3.1 8B | Gemma 3 4B |
|---|---|---|---|---|
| Desenvolvimento 81 | 81 | 90,1 → **98,8** | 81,5 → **88,9** | 71,6 → **85,2** |
| Desenvolvimento 35 | 105 | 57,1 → **68,6** | 43,8 → **52,4** | 42,9 → **50,5** |
| Teste 15 | 45 | 80,0 → **93,3** | 62,2 → **75,6** | 28,9 → **48,9** |
| Verificação 12 | 36 | 52,8 → **52,8** | 55,6 → **55,6** | 33,3 → **33,3** |

- **Fiabilidade:** em todas as execuções finais, 0 erros, 0 respostas de emergência (*fallback*) e 0 fugas reais. O único alerta do oráculo de fugas (Gemma, «Quem cozinhou o jantar?») é um falso positivo.
- **As guardas acrescentam 7 a 20 pontos** ao plano do modelo cru nas três primeiras baterias. Na de verificação não mudam nada: os erros ali são de um tipo que as guardas não cobrem.
- **Latência** (bateria de 81, portátil com RTX 5070 Ti): mediana de 1,23 s por resposta com o Qwen3 8B (P95 de 1,92 s), 1,13 s com o Llama e 1,24 s com o Gemma.
- **Cuidado ao ler:** as baterias de 81 e 35 serviram para afinar o *prompt* e as guardas, e o sistema foi afinado sobre os erros do Qwen3, o que favorece este modelo. A bateria de 12, escrita depois do código, é a estimativa mais honesta para perguntas novas — e é por isso que o resultado é muito mais baixo.

As tabelas por categoria, os registos de cada execução e a explicação das métricas estão em [`avaliacao/`](avaliacao/LEIA_ME.md); a tabela completa (incluindo «só conteúdo») está em [`avaliacao/resultados/v6.5/tabela_final.md`](avaliacao/resultados/v6.5/tabela_final.md).

## Evolução

| Versão | O que mudou |
|---|---|
| v1 | O modelo escrevia as respostas livremente. Arquivada por não garantir coerência com o caso ([`arquivo/v1_respostas_livres.py`](arquivo/v1_respostas_livres.py)). |
| Revisor | Uma segunda chamada ao modelo revia a resposta. |
| Plano + catálogo | O modelo passa a só classificar; os factos vêm de um catálogo. |
| v5 (híbrida) | Introduz a moldura: o modelo escolhe uma frase de personalidade. A moldura livre foi testada e abandonada (o verificador rejeitava 67 % das frases). |
| v6.1 – v6.4 | Guardas acrescentadas a partir das avaliações e de um teste de jogo manual. |
| **v6.5** | Versão final, a partir de uma sessão de robustez com perguntas fora do caso: saudações mal classificadas passam a pedido de esclarecimento, entradas sem palavras não chamam o modelo, e o catálogo de respostas ao que as personagens não sabem passou de 2 para 6 frases por personagem. |

O histórico detalhado está em [`CHANGELOG.md`](CHANGELOG.md).

## Requisitos

| Componente | Versão |
|---|---|
| Python | 3.10 ou superior (testado com 3.12.4) |
| Ollama | testado com 0.40.16 |
| Modelo | `qwen3:8b` (cerca de 5 GB); para a avaliação também `llama3.1:8b` e `gemma3:4b` |
| Flask | 3.x |
| GPU (opcional) | recomendada para respostas em cerca de 1 s; também corre em CPU, mais devagar |

## Instalação

Todos os comandos são para PowerShell, na raiz do projeto.

**1. Clonar o repositório**

```powershell
git clone https://github.com/BrunoVicente256/llm-interrogation-game.git; cd llm-interrogation-game
```

**2. Instalar o modelo** (com o [Ollama](https://ollama.com) instalado e aberto)

```powershell
ollama pull qwen3:8b
```

**3. Instalar as dependências**

```powershell
python -m pip install -r requirements.txt
```

## Utilização

**Interface web**

```powershell
python servidor.py
```

Abre <http://127.0.0.1:5000>, interroga os suspeitos, coloca-os na planta e acusa o culpado. «Recomeçar investigação» limpa a partida.

**Terminal**

```powershell
python jogo.py
```

A primeira resposta depois de abrir o Ollama demora alguns segundos, enquanto o modelo é carregado; depois disso fica em memória durante 30 minutos.

## Avaliação

Quatro baterias de perguntas anotadas com o plano esperado:

| Bateria | Perguntas | Execuções | Papel |
|---|---|---|---|
| `desenvolvimento_81` | 81, em 15 categorias | 81 | Afinação do *prompt* e das guardas |
| `desenvolvimento_35` | 35, mais difíceis | 105 (3×) | Desenvolvimento |
| `teste_15` | 15 | 45 (3×) | Teste, parcialmente contaminado pelas correções da v6.2 |
| `verificacao_12` | 12 | 36 (3×) | A mais independente: escrita depois do código |

Para correr as quatro baterias com os três modelos (com o Ollama aberto e os três modelos instalados):

```powershell
python avaliacao/correr_tudo.py
```

Os resultados vão para `avaliacao/resultados/<versão>/<bateria>/`. Para medir o efeito de uma alteração às guardas sem chamar o modelo, `avaliacao/reproduzir_guardas.py` reaplica as guardas atuais aos planos já gravados. Há ainda dois registos de jogo real: o caso resolvido do início ao fim ([`sessao_real_jogo.jsonl`](avaliacao/sessao_real_jogo.jsonl)) e uma sessão de robustez com 55 perguntas fora do caso ou sem sentido ([`sessao_robustez_04dez.jsonl`](avaliacao/sessao_robustez_04dez.jsonl)).

## Estrutura do projeto

```
├── jogo.py               Perfis, catálogo de factos, esquema do plano, guardas, composição, molduras e registo
├── servidor.py           Servidor Flask: estado da partida, caderno de testemunhos e verificação da solução
├── templates/, static/   Interface web (HTML, CSS e JavaScript)
├── test_regressao.py     87 testes automáticos
├── avaliacao/
│   ├── baterias/         Perguntas anotadas (JSONL)
│   ├── resultados/       Resultados por versão (v6.5 é a final) e histórico
│   ├── manual/           Avaliação manual de 30 respostas e sessões simuladas
│   ├── correr_tudo.py    Corre as 4 baterias com os 3 modelos
│   ├── avaliar.py        Corre uma bateria e calcula as métricas
│   └── reproduzir_guardas.py, medir_latencia.py, simular_sessao.py, tabela_final.py
├── arquivo/              Versões antigas (v1 com respostas livres, v6.2)
└── docs/imagens/         Imagens deste README
```

## Testes

```powershell
python -m unittest test_regressao -v
```

Os 87 testes não precisam do Ollama (o modelo é simulado) e cobrem o esquema do plano, as guardas, a composição a partir do catálogo, as molduras, o servidor e a coerência das anotações das baterias. Correm também automaticamente no GitHub Actions a cada *push*. Não provam que o modelo classifica bem — isso é medido na avaliação.

## Limitações

- **A classificação falha** em perguntas fora do previsto (52,8 % de plano exato na bateria independente). Quando falha, a resposta é verdadeira mas pode ser desadequada: «Foste à aula de PLN?» é tratada como acusação.
- O esquema não tem um tipo para **premissas falsas** («Se não estavas no escritório estavas na cozinha!»): o sistema só repete a exclusão.
- Cada suspeito só conhece as suas pistas, por isso algumas respostas soam evasivas, e um pedido como «Desvenda o caso» devolve logo todo o testemunho da personagem.
- «Qual foi a hora do crime?» está anotada como detalhe desconhecido, embora a interface mostre as 21h.
- A avaliação manual de personalidade e coerência foi feita por um modelo de linguagem e revista pelo autor, e a latência foi medida num único computador.

## Referências

- A. Yang et al. (2025). *Qwen3 Technical Report*. [arXiv:2505.09388](https://arxiv.org/abs/2505.09388)
- Llama Team, AI @ Meta (2024). *The Llama 3 Herd of Models*. [arXiv:2407.21783](https://arxiv.org/abs/2407.21783)
- Gemma Team (2025). *Gemma 3 Technical Report*. [arXiv:2503.19786](https://arxiv.org/abs/2503.19786)
- B. T. Willard e R. Louf (2023). *Efficient Guided Generation for Large Language Models*. [arXiv:2307.09702](https://arxiv.org/abs/2307.09702)
- Bibliotecas e ferramentas: [Ollama](https://ollama.com), [Flask](https://flask.palletsprojects.com).

## Licença

Código distribuído sob a licença [MIT](LICENSE). Para citar este trabalho, usa a opção «Cite this repository» do GitHub ([`CITATION.cff`](CITATION.cff)).
