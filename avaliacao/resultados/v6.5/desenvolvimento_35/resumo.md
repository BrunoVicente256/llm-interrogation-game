| Modelo | N | Erros (%) | Plano exato (%) | F1 assuntos | Pistas corretas (%) | Fugas (final) | Geradas c/ fuga (%) | Fallback (%) | Alteradas (%) | Mediana total (s) | P95 total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:8b | 105 | 0.0 | 68.6 | 0.714 | 91.4 | 0 | 0.0 | 0.0 | 100.0 | 1.24 | 2.03 |
| llama3.1:8b | 105 | 0.0 | 52.4 | 0.548 | 86.7 | 0 | 0.0 | 0.0 | 100.0 | 1.2 | 1.96 |
| gemma3:4b | 105 | 0.0 | 50.5 | 0.558 | 92.4 | 0 | 0.0 | 0.0 | 98.8 | 1.25 | 1.64 |

Plano exato (%) por categoria:

| Categoria | N | qwen3:8b | llama3.1:8b | gemma3:4b |
|---|---|---|---|---|
| novo_Ana | 35 | 68.6 | 54.3 | 51.4 |
| novo_Bernardo | 35 | 68.6 | 51.4 | 48.6 |
| novo_Carla | 35 | 68.6 | 51.4 | 51.4 |

Motivos de rejeição do verificador:

- qwen3:8b: {}
- llama3.1:8b: {}
- gemma3:4b: {}
