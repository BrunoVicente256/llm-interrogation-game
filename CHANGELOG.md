# Histórico de versões

## [6.5] — 2026-12-04 (resultados finais a 2026-12-12)

Versão final, motivada por uma sessão de robustez com perguntas fora do caso ou sem sentido (`avaliacao/sessao_robustez_04dez.jsonl`).

### Adicionado
- Uma entrada sem palavras («.», «c», «21») pede esclarecimento por regra, sem chamar o modelo.
- Catálogo de respostas ao que as personagens não sabem: de 2 para 6 frases por personagem; pedidos de esclarecimento: de 1 para 4 frases.
- O modelo fica carregado no Ollama durante 30 minutos (`keep_alive`), para evitar arranques a frio entre perguntas.
- Resultados das quatro baterias com os três modelos em `avaliacao/resultados/v6.5/`.

### Alterado
- Uma saudação proposta pelo modelo sem palavras de cumprimento na pergunta passa a pedido de esclarecimento, em vez de a personagem responder «Olá.».
- A frase escolhida para cada tipo de resposta passa a ser a menos usada nas últimas respostas.

### Corrigido
- Concordância de género numa frase da Ana («Vou ser a mais clara possível.»).

## [6.4] — 2026-12-03

### Adicionado
- Tipo `contexto` para perguntas como «O que te traz aqui?», com resposta própria de cada personagem.
- Guardas para horas «outra» herdadas da pergunta anterior e para saudações a mais.

### Alterado
- As molduras deixam de repetir palavras da resposta.
- A anotação da pergunta Q53 da bateria de 81 passou de `detalhe_desconhecido` para `contexto`.

## [6.3]

### Alterado
- Catálogo de molduras revisto (menos forçado e repetitivo) e frases de localização na primeira pessoa («Eu não estava…») quando a pergunta nomeia a própria personagem.

## [6.1] – [6.2]

### Adicionado
- Guardas determinísticas a partir das falhas observadas nas baterias de desenvolvimento e de teste.

## [5] — versão híbrida

### Adicionado
- Moldura: o modelo escolhe uma frase de personalidade de um catálogo escrito à mão.

## Correção de latência
- O endereço do Ollama passou de `localhost` para `127.0.0.1`, eliminando cerca de 2 s fixos por chamada (resolução por IPv6). Os resultados anteriores a esta correção estão em `avaliacao/resultados/historico/antes_fix_url_*`.

## Versões anteriores
- **Plano + catálogo:** o modelo passa a só classificar a pergunta, e os factos vêm de um catálogo.
- **Revisor:** uma segunda chamada ao modelo revia a resposta.
- **v1:** o modelo escrevia as respostas livremente (`arquivo/v1_respostas_livres.py`).
