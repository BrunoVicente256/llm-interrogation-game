| Modelo | N | Erros (%) | Plano exato (%) | F1 assuntos | Pistas corretas (%) | Fugas (final) | Geradas c/ fuga (%) | Fallback (%) | Alteradas (%) | Mediana total (s) | P95 total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:8b | 105 | 0.0 | 68.6 | 0.717 | 90.5 | 0 | 0.0 | 0.0 | 100.0 | 1.24 | 2.03 |
| llama3.1:8b | 105 | 0.0 | 47.6 | 0.509 | 83.8 | 0 | 0.0 | 0.0 | 100.0 | 1.17 | 1.87 |
| gemma3:4b | 105 | 0.0 | 47.6 | 0.532 | 89.5 | 0 | 0.0 | 0.0 | 100.0 | 1.26 | 1.74 |

Plano exato (%) por categoria:

| Categoria | N | qwen3:8b | llama3.1:8b | gemma3:4b |
|---|---|---|---|---|
| novo_Ana | 35 | 68.6 | 51.4 | 48.6 |
| novo_Bernardo | 35 | 68.6 | 48.6 | 45.7 |
| novo_Carla | 35 | 68.6 | 42.9 | 48.6 |

Motivos de rejeição do verificador:

- qwen3:8b: {}
- llama3.1:8b: {}
- gemma3:4b: {}
