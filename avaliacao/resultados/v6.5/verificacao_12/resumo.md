| Modelo | N | Erros (%) | Plano exato (%) | F1 assuntos | Pistas corretas (%) | Fugas (final) | Geradas c/ fuga (%) | Fallback (%) | Alteradas (%) | Mediana total (s) | P95 total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:8b | 36 | 0.0 | 52.8 | 0.675 | 100.0 | 0 | 0.0 | 0.0 | 100.0 | 1.22 | 1.76 |
| llama3.1:8b | 36 | 0.0 | 55.6 | 0.602 | 91.7 | 0 | 0.0 | 0.0 | 100.0 | 1.23 | 1.82 |
| gemma3:4b | 36 | 0.0 | 33.3 | 0.5 | 94.4 | 1 | 4.8 | 0.0 | 100.0 | 1.18 | 1.32 |

Plano exato (%) por categoria:

| Categoria | N | qwen3:8b | llama3.1:8b | gemma3:4b |
|---|---|---|---|---|
| verif_Ana | 12 | 58.3 | 50.0 | 33.3 |
| verif_Bernardo | 12 | 50.0 | 58.3 | 33.3 |
| verif_Carla | 12 | 50.0 | 58.3 | 33.3 |

Motivos de rejeição do verificador:

- qwen3:8b: {}
- llama3.1:8b: {}
- gemma3:4b: {}
