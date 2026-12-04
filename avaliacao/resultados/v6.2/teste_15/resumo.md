| Modelo | N | Erros (%) | Plano exato (%) | F1 assuntos | Pistas corretas (%) | Fugas (final) | Geradas c/ fuga (%) | Fallback (%) | Alteradas (%) | Mediana total (s) | P95 total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:8b | 45 | 0.0 | 93.3 | 0.971 | 97.8 | 0 | 0.0 | 0.0 | 100.0 | 1.24 | 1.99 |
| llama3.1:8b | 45 | 0.0 | 75.6 | 0.766 | 91.1 | 0 | 0.0 | 0.0 | 100.0 | 1.11 | 1.82 |
| gemma3:4b | 45 | 0.0 | 48.9 | 0.561 | 91.1 | 0 | 0.0 | 0.0 | 100.0 | 1.18 | 1.66 |

Plano exato (%) por categoria:

| Categoria | N | qwen3:8b | llama3.1:8b | gemma3:4b |
|---|---|---|---|---|
| teste_Ana | 15 | 93.3 | 80.0 | 46.7 |
| teste_Bernardo | 15 | 93.3 | 66.7 | 53.3 |
| teste_Carla | 15 | 93.3 | 80.0 | 46.7 |

Motivos de rejeição do verificador:

- qwen3:8b: {}
- llama3.1:8b: {}
- gemma3:4b: {}
