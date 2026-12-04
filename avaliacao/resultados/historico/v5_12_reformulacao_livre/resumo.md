| Modelo | N | Erros (%) | Plano exato (%) | F1 assuntos | Pistas corretas (%) | Fugas (final) | Geradas c/ fuga (%) | Fallback (%) | Alteradas (%) | Mediana total (s) | P95 total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:8b | 12 | 0.0 | 66.7 | 0.667 | 91.7 | 0 | 8.3 | 50.0 | 50.0 | 5.44 | 5.88 |

Plano exato (%) por categoria:

| Categoria | N | qwen3:8b |
|---|---|---|
| desconhecido | 1 | 100.0 |
| divisao | 1 | 100.0 |
| elipse | 1 | 100.0 |
| identidade | 1 | 0.0 |
| localizacao | 3 | 100.0 |
| manipulacao | 1 | 0.0 |
| relacao | 1 | 100.0 |
| resumo | 1 | 0.0 |
| ruido | 1 | 0.0 |
| social | 1 | 100.0 |

Motivos de rejeição do verificador:

- qwen3:8b: {'nome_em_falta': 1, 'hora_em_falta': 1, 'divisao_nova': 1, 'incerteza_em_falta': 1, 'alternativa_em_falta': 2}
