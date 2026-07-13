---
license: other
language:
  - en
task_categories:
  - text-to-speech
tags:
  - text-to-speech
  - tts
  - prompttts
  - voice-instruction
  - corpus
pretty_name: Vocence PromptTTS Corpus
size_categories:
  - n<1K
configs:
  - config_name: default
    data_files:
      - split: train
        path: benchmark_v1.jsonl
---

# Dataset Card for vocence_corpus

## Dataset Summary

The canonical **PromptTTS** prompt corpus behind the Vocence ecosystem: 496 items, each
pairing a script to read aloud (`text`) with a natural-language voice instruction
(`instruction`) that specifies a speaker across 8 independent, scoreable dimensions —
age, gender, emotion, pitch, loudness, pace, accent, tone. A script never states a
trait in words, so a TTS system must render the requested attributes in delivery, not
just satisfy them in the text itself.

This is the standalone, general-purpose corpus — one JSONL file, no audio, no
benchmark-specific subsetting. Downstream consumers (the `vocencearena` 7-model
benchmark, the `vocence` KOTH subnet's validator duels) select their own subsets from
this pool as needed.

- **Languages:** English
- **Size:** 496 items
- **Format:** JSON Lines, one object per line
- **File:** `benchmark_v1.jsonl`

## Dataset Structure

### Data Instance

```json
{
  "id": "vb-00001",
  "text": "Oh my gosh, you actually brought the puppy to the dorm room? I completely thought you were joking about that!",
  "instruction": "Generate a voice for a playful twenty-year-old woman with an Indian accent who is loudly expressing her surprise. Her voice should have a high pitch and maintain a steady, moderate pacing.",
  "traits": {"age": "20", "gender": "female", "emotion": "surprised", "pitch": "high",
             "loudness": "loud", "pace": "moderate", "accent": "Indian", "tone": "playful"},
  "category": "general",
  "difficulty": 1,
  "language": "en"
}
```

### Data Fields

| Field | Type | Description |
|---|---|---|
| `id` | string | Stable item id (`vb-#####`) |
| `text` | string | The script to be read aloud. Never names a trait in words — the model must convey it through delivery |
| `instruction` | string | One flowing, natural-language description of the requested voice, weaving in all 8 trait values (not a mechanical checklist) |
| `traits` | object | The same instruction decomposed into 8 independently-scoreable fields: `age` (numeric years, e.g. `"30"`), `gender`, `emotion`, `pitch`, `loudness`, `pace`, `accent`, `tone` |
| `category` | string | Naturalness stress category the script targets (general / emotion / questions / paralinguistics / syntax / pronunciation) |
| `difficulty` | int | `0` easy / `1` normal / `2` hard (spoken numbers, dates, currency, URLs, tongue-twisters, code-switching, deeply nested clauses) |
| `language` | string | BCP-47 language code (`en`) |

## Dataset Creation

### Curation Rationale

Evaluating PromptTTS requires prompts that genuinely stress every controllable
dimension, cover a spread of difficulty so intelligibility failures actually surface,
and never leak the answer — a script that says "she said angrily" would let a model
"pass" the emotion check on text alone, without the voice actually sounding angry. This
corpus is built specifically to avoid that shortcut.

### Generation Process

Built in two deterministic-then-generative stages (see `vocencebench.corpus_llm` in the
[`vocencebench`](https://pypi.org/project/vocencebench/) library):

1. **Trait-combination sampling** (fully deterministic, seeded): each of the 8 traits is
   drawn from its own independently-shuffled "balanced deck" so every value gets
   near-equal coverage across the corpus, while combinations across traits stay varied
   and uncorrelated. Difficulty is similarly sampled from a fixed mix (35% easy / 40%
   normal / 25% hard — hard items are deliberately rarer, as stress tests rather than
   the norm).
2. **LLM authoring** (Gemini): for each sampled trait combination, the model is prompted
   to write *one* natural-language voice instruction that weaves in all 8 attributes as
   a real person would request them — explicitly instructed **not** to list them
   mechanically — plus a script matching the target difficulty tier that never names any
   attribute in words.

Because the LLM's wording is stochastic, the specific generated text is **frozen**: this
496-item result was written to `benchmark_v1.jsonl` once and pinned by content hash
(`sha256`, via `vocencebench.corpus_llm.corpus_hash`), so it is the reproducible
artifact — regenerating from scratch would reproduce the same trait *combinations* but
different wording.

### Source Data

Trait value vocabularies (accent, emotion, tone, etc.) and the scoring semantics they
map to are defined in `vocencebench.traits`. No personal or scraped data is involved —
every script and instruction is generated text, not sourced from real speech or text
corpora.

## Considerations for Using the Data

`age` values are numeric (regression-scored against a target ± tolerance), not
free-text buckets — evaluate on closeness, not exact string match.

## Related

- [`vocencebench`](https://pypi.org/project/vocencebench/) — the eval library this
  corpus ships with ([source](https://github.com/vocence-78/vocencebench))
- [`vocence_eval_corpus`](https://huggingface.co/datasets/vocence/vocence_eval_corpus) —
  the 200-item balanced subset of this pool actually scored in the `vocencearena`
  benchmark, plus the generated audio, every per-clip judge manifest, and the
  aggregated leaderboards/charts
- [`vocencearena`](https://github.com/vocence-78/vocencearena) — the 7-model benchmark
  built on this corpus
- [`vocence`](https://github.com/vocence-78/vocence) — the Bittensor subnet using this
  corpus for validator duels

## Licensing Information

Prompt text and instructions were LLM-generated for this corpus. License placeholder —
**needs to be filled in before publishing**.
