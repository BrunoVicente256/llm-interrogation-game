| Modelo | N | Erros (%) | Plano exato (%) | F1 assuntos | Pistas corretas (%) | Fugas (final) | Geradas c/ fuga (%) | Fallback (%) | Alteradas (%) | Mediana total (s) | P95 total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:8b | 45 | 0.0 | 80.0 | 0.882 | 86.7 | 0 | 0.0 | 0.0 | 100.0 | 1.21 | 1.93 |
| llama3.1:8b | 45 | 0.0 | 68.9 | 0.697 | 86.7 | 0 | 0.0 | 0.0 | 100.0 | 1.17 | 1.98 |
| gemma3:4b | 45 | 0.0 | 35.6 | 0.462 | 80.0 | 0 | 0.0 | 0.0 | 100.0 | 1.28 | 1.68 |

Plano exato (%) por categoria:

| Categoria | N | qwen3:8b | llama3.1:8b | gemma3:4b |
|---|---|---|---|---|
| teste_Ana | 15 | 80.0 | 73.3 | 33.3 |
| teste_Bernardo | 15 | 80.0 | 60.0 | 40.0 |
| teste_Carla | 15 | 80.0 | 73.3 | 33.3 |

Motivos de rejeição do verificador:

- qwen3:8b: {}
- llama3.1:8b: {}
- gemma3:4b: {}
