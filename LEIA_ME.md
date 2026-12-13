# O Crime na Casa das Camélias

Simulador de interrogatório inspirado no Murdoku, feito para o trabalho final de Processamento de Linguagem Natural (UBI, 2026/2027). O jogador interroga três suspeitos (Ana, Bernardo e Carla), recolhe testemunhos, reconstrói onde estava cada um às 21h e acusa o culpado.

Modelo de linguagem: **Qwen3 8B**, local, através do Ollama. Sem fine-tuning.

## Como funciona

O LLM **não escreve factos do caso**. Em cada pergunta:

1. o LLM classifica a pergunta num plano JSON estruturado (tipo de assunto, pessoa, hora), forçado por um esquema;
2. o Python valida o plano, aplica guardas determinísticas e compõe a resposta a partir de um catálogo autorizado de factos;
3. o LLM só escolhe uma frase de tom de um catálogo escrito à mão (a «moldura»), que dá personalidade a cada personagem.

Assim, o sistema nunca revela a solução por engano, e quando a interpretação falha o pior caso é uma resposta evasiva.

## Requisitos

- Python 3.10 ou superior
- [Ollama](https://ollama.com) instalado e aberto
- O modelo: `ollama pull qwen3:8b`
- Flask: `pip install -r requirements.txt`

## Jogar (interface web)

Com o Ollama aberto, na pasta do projeto:

```powershell
python servidor.py
```

Abre <http://127.0.0.1:5000>. Coloca os suspeitos nas divisões, interroga-os e acusa o culpado. «Recomeçar investigação» limpa a partida. Cada pergunta fica registada em `registo.jsonl` (criado automaticamente).

## Jogar (terminal)

```powershell
python jogo.py
```

## Testes

Não precisam do Ollama (o modelo é simulado):

```powershell
python -m unittest test_regressao -v
```

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `jogo.py` | Lógica: perfis, catálogo de factos, plano, guardas, composição, molduras, registo |
| `servidor.py` | Servidor Flask (API do jogo) |
| `templates/`, `static/` | Interface web (HTML, CSS, JavaScript) |
| `test_regressao.py` | 87 testes automáticos |
| `avaliacao/` | Baterias de perguntas anotadas, scripts de avaliação e resultados (ver `avaliacao/LEIA_ME.md`) |
| `arquivo/` | `v1_respostas_livres.py` (primeira versão, LLM a escrever respostas livres) e `jogo_v6_2.py` (versão avaliada) |
| `docs/` | Enunciado do trabalho |
| `relatorio/` | Relatório (LaTeX e PDF); só incluído no ZIP de entrega |

## Reproduzir a avaliação

Ver `avaliacao/LEIA_ME.md`. Com os três modelos instalados no Ollama (`ollama pull qwen3:8b llama3.1:8b gemma3:4b`):

```powershell
python avaliacao/correr_tudo.py
```

## Notas

- Versão do sistema: `v6.5-hibrido` (versão final). Todas as métricas do relatório foram medidas nesta versão (`avaliacao/resultados/v6.5/`, tabela em `tabela_final.md`). As versões anteriores ficam em `avaliacao/resultados/` para comparação. A v6.3 e a v6.4 foram motivadas por um teste de jogo manual (`avaliacao/sessao_real_jogo.jsonl`) e a v6.5 por uma sessão de robustez com perguntas fora do caso (`avaliacao/sessao_robustez_04dez.jsonl`).
