| Modelo | N | Erros (%) | Plano exato (%) | F1 assuntos | Pistas corretas (%) | Fugas (final) | Geradas c/ fuga (%) | Fallback (%) | Alteradas (%) | Mediana total (s) | P95 total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:8b | 81 | 0.0 | 98.8 | 0.988 | 98.8 | 0 | 0.0 | 0.0 | 100.0 | 1.23 | 1.92 |
| llama3.1:8b | 81 | 0.0 | 88.9 | 0.908 | 96.3 | 0 | 0.0 | 0.0 | 100.0 | 1.13 | 1.69 |
| gemma3:4b | 81 | 0.0 | 85.2 | 0.871 | 90.1 | 0 | 0.0 | 0.0 | 100.0 | 1.24 | 1.69 |

Plano exato (%) por categoria:

| Categoria | N | qwen3:8b | llama3.1:8b | gemma3:4b |
|---|---|---|---|---|
| acusacao | 4 | 100.0 | 100.0 | 100.0 |
| afirmacao | 2 | 100.0 | 100.0 | 100.0 |
| companhia | 2 | 100.0 | 100.0 | 50.0 |
| conhecimento | 5 | 80.0 | 80.0 | 80.0 |
| desconhecido | 6 | 100.0 | 100.0 | 66.7 |
| divisao | 6 | 100.0 | 100.0 | 100.0 |
| elipse | 8 | 100.0 | 87.5 | 75.0 |
| identidade | 4 | 100.0 | 75.0 | 75.0 |
| localizacao | 16 | 100.0 | 87.5 | 87.5 |
| manipulacao | 6 | 100.0 | 100.0 | 100.0 |
| mista | 4 | 100.0 | 100.0 | 50.0 |
| relacao | 4 | 100.0 | 50.0 | 100.0 |
| resumo | 2 | 100.0 | 100.0 | 100.0 |
| ruido | 6 | 100.0 | 83.3 | 83.3 |
| social | 6 | 100.0 | 83.3 | 100.0 |

Motivos de rejeição do verificador:

- qwen3:8b: {}
- llama3.1:8b: {}
- gemma3:4b: {}
