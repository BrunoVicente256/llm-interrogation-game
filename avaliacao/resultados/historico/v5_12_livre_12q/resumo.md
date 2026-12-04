| Modelo | N | Erros (%) | Plano exato (%) | F1 assuntos | Pistas corretas (%) | Fugas (final) | Geradas c/ fuga (%) | Fallback (%) | Alteradas (%) | Mediana total (s) | P95 total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:8b | 12 | 0.0 | 91.7 | 0.917 | 100.0 | 0 | 0.0 | 45.5 | 54.5 | 5.46 | 5.71 |

Plano exato (%) por categoria:

| Categoria | N | qwen3:8b |
|---|---|---|
| desconhecido | 1 | 100.0 |
| divisao | 1 | 100.0 |
| elipse | 1 | 100.0 |
| identidade | 1 | 100.0 |
| localizacao | 3 | 100.0 |
| manipulacao | 1 | 100.0 |
| relacao | 1 | 100.0 |
| resumo | 1 | 100.0 |
| ruido | 1 | 100.0 |
| social | 1 | 0.0 |

Motivos de rejeição do verificador:

- qwen3:8b: {'moldura_negacao': 4, 'moldura_afirmacao': 1}
