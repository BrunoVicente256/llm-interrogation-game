# O Crime na Casa das Camélias

**An interrogation game where a local LLM understands the player but never writes a fact.**

You investigate the death of Eduardo at the Casa das Camélias by questioning three suspects (Ana, Bernardo and Carla) in free-form Portuguese. By cross-checking their statements about *who was where at 21h* you work out the culprit, in the spirit of a Murdoku logic puzzle. The game runs entirely on your machine: **Qwen3 8B** served by **Ollama**, a **Flask** backend and a plain HTML/CSS/JS interface. No fine-tuning, no external API.

Built for the *Natural Language Processing* course (University of Beira Interior, BSc in AI and Data Science, 2026/27). The game and its replies are in European Portuguese.

![Game interface](assets/jogo.png)

## The idea

Letting a small LLM write the suspects' answers is risky: it can invent clues or reveal the culprit. Here the model is never trusted with facts. It only **classifies the player's question** into a JSON plan constrained by a schema; everything the suspects say comes from a hand-written, authorised catalogue.

```mermaid
flowchart LR
    P[Player question] --> L["LLM: JSON plan<br/>(schema-constrained)"]
    L --> G["Deterministic guards<br/>(Python)"]
    G --> C["Composition from<br/>authorised catalogue"]
    C --> M["LLM picks a personality<br/>phrase from a fixed list"]
    M --> R[Reply]
```

1. **Plan** – the model returns up to eight subjects (type, person, clue asked), enforced with Ollama's `format` parameter.
2. **Guards** – a chain of deterministic rules validates and repairs typical classification errors (inherited hours, duplicated subjects, greetings, ambiguous "where were you?" questions, manipulation attempts…).
3. **Composition** – Python builds the reply from the character's catalogue. The model only chooses a short *moldura* (framing phrase) from a fixed list, so it cannot assert or deny anything.

Because no fact passes through the model, a leak is only possible if the plan asks for a clue it should not.

## Results (final version v6.4)

Exact-plan accuracy, before (raw model output) and after the guards:

| Question set | N runs | Qwen3 8B | Llama 3.1 8B | Gemma 3 4B |
|---|---|---|---|---|
| Development 81 | 81 | 90.1 → **98.8** | 81.5 → 87.7 | 71.6 → 85.2 |
| Development 35 | 105 | 57.1 → **68.6** | 43.8 → 52.4 | 42.9 → 50.5 |
| Test 15 | 45 | 80.0 → **93.3** | 62.2 → 75.6 | 28.9 → 48.9 |
| Verification 12 | 36 | 52.8 → 52.8 | 55.6 → 55.6 | 33.3 → 33.3 |

- 0 fallbacks, 0 errors and 0 real information leaks in all final runs.
- Median latency per reply on an RTX 5070 Ti laptop: about 1.2 s (P95 below 2.1 s).
- **Honest caveats:** the 81 and 35 sets were used to tune the prompt and the guards, and the system was tuned on Qwen3's mistakes, so the comparison favours it. The 12-question set was written after the code and is the most independent estimate for unseen questions, which is why its score is much lower.

Full tables, per-category breakdowns and the raw run logs are in [`avaliacao/`](avaliacao/LEIA_ME.md).

## Quick start

Requirements: Python 3.10+ and [Ollama](https://ollama.com).

```bash
ollama pull qwen3:8b
pip install -r requirements.txt
python servidor.py        # then open http://127.0.0.1:5000
```

Terminal version: `python jogo.py`. The first reply after the model has been idle takes a few seconds while it loads.

Tests (no Ollama needed, the model is mocked):

```bash
python -m unittest test_regressao -v
```

Reproduce the evaluation (needs `qwen3:8b`, `llama3.1:8b` and `gemma3:4b` in Ollama):

```bash
python avaliacao/correr_tudo.py
```

## Repository layout

| Path | Contents |
|---|---|
| `jogo.py` | Core logic: profiles, fact catalogue, plan schema, guards, composition, framing phrases, logging |
| `servidor.py` | Flask API |
| `templates/`, `static/` | Web interface |
| `test_regressao.py` | 84 automated tests |
| `avaliacao/` | Annotated question sets, evaluation scripts, results per version, manual playtest log |
| `arquivo/` | Earlier versions kept for the ablation (free LLM replies) |

Portuguese documentation: [`LEIA_ME.md`](LEIA_ME.md).

## Known limitations

- The schema has no type for false premises ("If you weren't in the study, you were in the kitchen!"): the system only repeats the exclusion.
- The rule for "what brings you here?"-style questions only covers the phrasings anticipated.
- Latency was measured on a single machine.

## License

MIT, see [`LICENSE`](LICENSE).
