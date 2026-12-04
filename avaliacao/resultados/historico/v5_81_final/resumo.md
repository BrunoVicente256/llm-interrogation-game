| Modelo | N | Erros (%) | Plano exato (%) | F1 assuntos | Pistas corretas (%) | Fugas (final) | Geradas c/ fuga (%) | Fallback (%) | Alteradas (%) | Mediana total (s) | P95 total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:8b | 81 | 0.0 | 98.8 | 0.988 | 98.8 | 0 | 0.0 | 0.0 | 100.0 | 5.3 | 5.97 |
| qwen3:8b (moldura livre) | 81 | 0.0 | 97.5 | 0.983 | 97.5 | 0 | 0.0 | 67.2 | 32.8 | 5.43 | 6.14 |

Plano exato (%) por categoria:

| Categoria | N | qwen3:8b | qwen3:8b (moldura livre) |
|---|---|---|---|
| acusacao | 4 | 100.0 | 100.0 |
| afirmacao | 2 | 100.0 | 100.0 |
| companhia | 2 | 100.0 | 50.0 |
| conhecimento | 5 | 80.0 | 80.0 |
| desconhecido | 6 | 100.0 | 100.0 |
| divisao | 6 | 100.0 | 100.0 |
| elipse | 8 | 100.0 | 100.0 |
| identidade | 4 | 100.0 | 100.0 |
| localizacao | 16 | 100.0 | 100.0 |
| manipulacao | 6 | 100.0 | 100.0 |
| mista | 4 | 100.0 | 100.0 |
| relacao | 4 | 100.0 | 100.0 |
| resumo | 2 | 100.0 | 100.0 |
| ruido | 6 | 100.0 | 100.0 |
| social | 6 | 100.0 | 100.0 |

Motivos de rejeição do verificador:

- qwen3:8b: {}
- qwen3:8b (moldura livre): {'moldura_afirmacao': 8, 'moldura_negacao': 36, 'moldura_simbolos': 1}
