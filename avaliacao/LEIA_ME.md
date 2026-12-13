# Avaliação

Todos os resultados foram obtidos com o Ollama local, com os modelos `qwen3:8b`, `llama3.1:8b` e `gemma3:4b`. A métrica principal é o **plano exato** (a interpretação da pergunta coincide por inteiro com a anotação manual). O `resumo.md` de cada pasta tem todas as métricas (F1 de assuntos, pistas corretas, fugas, fallback, latência).

## Estrutura

```
avaliacao/
├── baterias/                 perguntas anotadas (JSONL)
├── resultados/
│   ├── v6.5/<bateria>/       versão entregue (tabela_final.md)
│   ├── v6.4/<bateria>/       versão anterior (comparação com a v6.5)
│   ├── v6.2/<bateria>/       versão em que se mediram os primeiros resultados
│   ├── v6.1/<bateria>/       versão anterior
│   └── historico/            versões antigas (v5) e execuções antes da correção do URL
├── manual/                   avaliação manual e sessões simuladas
├── correr_tudo.py            corre as 4 baterias com os 3 modelos
├── avaliar.py                corre uma bateria e calcula as métricas
├── reproduzir_guardas.py     reaplica as guardas a planos já guardados (sem Ollama)
├── medir_latencia.py         decompõe a latência
└── simular_sessao.py         sessão de 12 perguntas seguidas a cada personagem
```

## Baterias (`baterias/`)

| Ficheiro | Perguntas | Papel |
|---|---|---|
| `desenvolvimento_81.jsonl` | 81 | Desenvolvimento (uma personagem por pergunta). A anotação da Q53 («O que fazes aqui?») passou de `detalhe_desconhecido` para `contexto` na v6.4; os resultados da v6.1 e v6.2 foram medidos com a anotação anterior |
| `desenvolvimento_35.jsonl` / `_x3` | 35 | Desenvolvimento (escritas pelo autor); `_x3` = cada pergunta às 3 personagens (105 execuções) |
| `teste_15.jsonl` / `_x3` | 15 | Teste, parcialmente contaminado pelas correções da v6.2 (45 execuções) |
| `verificacao_12.jsonl` / `_x3` | 12 | Verificação, a mais independente (36 execuções) |

Os ficheiros `_x3` são os que se executam; os outros são a bateria-base.

## Resultados (`resultados/<versão>/<bateria>/`)

Cada pasta tem, por modelo (`qwen3_8b`, `llama3.1_8b`, `gemma3_4b`): `_itens.csv` (uma linha por pergunta), `_registos.jsonl` (registo completo, com o plano cru do modelo) e `resumo.md` / `resumo.json`.

`resultados/historico/`: `v5_*` são versões antigas (incluem as comparações moldura de catálogo vs. moldura livre), `antes_fix_url_*` são execuções anteriores à correção `localhost` → `127.0.0.1` (a causa dos ~2 s fixos de latência).

## Como repetir

Com o Ollama aberto, na pasta do projeto:

```powershell
python avaliacao/correr_tudo.py
```

Cria `resultados/<versão atual>/…` e salta o que já existe (`--refazer` repete). Outros comandos:

```powershell
python avaliacao/avaliar.py --modelos qwen3:8b --perguntas avaliacao/baterias/verificacao_12_x3.jsonl --saida avaliacao/resultados/teste
python avaliacao/reproduzir_guardas.py avaliacao/baterias/desenvolvimento_81.jsonl avaliacao/resultados/v6.2/desenvolvimento_81/qwen3_8b_registos.jsonl --detalhe
python avaliacao/medir_latencia.py qwen3:8b llama3.1:8b gemma3:4b
python avaliacao/simular_sessao.py
```

`avaliar.py` aceita `--sem-reformulacao`, `--moldura catalogo|livre` e `--limite N`. `reproduzir_guardas.py` não precisa do Ollama.

## Avaliação manual (`manual/`)

`avaliacao_manual_sessoes.csv`: 30 respostas da sessão simulada (`sessoes_v63/qwen3_8b.md`), avaliadas de 1 a 5 em personalidade e coerência. É uma análise qualitativa de 30 itens, não uma medida independente. As notas refletem o texto anterior à correção de três respostas em que a personagem não se reconhecia quando a pergunta a nomeava (linhas 11, 13 e 27).
