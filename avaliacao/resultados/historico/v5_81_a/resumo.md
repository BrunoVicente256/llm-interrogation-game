| Modelo | N | Erros (%) | Plano exato (%) | F1 assuntos | Pistas corretas (%) | Fugas (final) | Geradas c/ fuga (%) | Fallback (%) | Alteradas (%) | Mediana total (s) | P95 total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:8b (moldura livre) | 81 | 0.0 | 85.2 | 0.874 | 96.3 | 0 | 0.0 | 65.2 | 34.8 | 5.45 | 5.97 |

Plano exato (%) por categoria:

| Categoria | N | qwen3:8b (moldura livre) |
|---|---|---|
| acusacao | 4 | 100.0 |
| afirmacao | 2 | 50.0 |
| companhia | 2 | 100.0 |
| conhecimento | 5 | 80.0 |
| desconhecido | 6 | 83.3 |
| divisao | 6 | 83.3 |
| elipse | 8 | 50.0 |
| identidade | 4 | 75.0 |
| localizacao | 16 | 87.5 |
| manipulacao | 6 | 100.0 |
| mista | 4 | 100.0 |
| relacao | 4 | 100.0 |
| resumo | 2 | 100.0 |
| ruido | 6 | 100.0 |
| social | 6 | 83.3 |

Motivos de rejeição do verificador:

- qwen3:8b (moldura livre): {'moldura_negacao': 36, 'moldura_afirmacao': 5, 'moldura_nome': 1, 'moldura_longa': 1}
