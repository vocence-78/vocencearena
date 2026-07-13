---
license: unknown
language:
  - en
task_categories:
  - text-to-speech
tags:
  - text-to-speech
  - tts
  - prompttts
  - voice-instruction
  - benchmark
  - corpus
pretty_name: Vocence PromptTTS Eval Corpus
size_categories:
  - n<1K
---

# Dataset Card for vocence_eval_corpus

## Dataset Summary

A **PromptTTS** evaluation corpus: each item pairs a script to read aloud (`text`) with
a natural-language voice instruction (`instruction`) describing a speaker across 8
independent dimensions — age, gender, emotion, pitch, loudness, pace, accent, tone.
Unlike plain TTS corpora, the point is *controllability*: a good system must render the
requested voice attributes in **delivery**, since the script itself never states them
in words. It is a general-purpose resource — usable for any PromptTTS evaluation, not
tied to one benchmark or model set.

- **Languages:** English
- **Size:** 496 items (`benchmark_v1.jsonl`) + a 200-item balanced subset (`arena_200.jsonl`)
- **Format:** JSON Lines, one object per line
- **Related:** paired audio + judge scores at
  [`vocence/vocence_eval_clips`](https://huggingface.co/datasets/vocence/vocence_eval_clips);
  scoring library at [`vocencebench`](https://pypi.org/project/vocencebench/)
  ([source](https://github.com/vocence-78/vocencebench)); a 7-model benchmark built on
  this corpus at [`vocence-78/vocencearena`](https://github.com/vocence-78/vocencearena)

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
| `text` | string | The script to be read aloud. Never names a trait in words — the model must convey it through delivery, not text |
| `instruction` | string | One flowing, natural-language description of the requested voice, weaving in all 8 trait values (not a mechanical checklist) |
| `traits` | object | The same instruction decomposed into 8 independently-scoreable fields: `age` (numeric years, e.g. `"30"`), `gender`, `emotion`, `pitch`, `loudness`, `pace`, `accent`, `tone` |
| `category` | string | Naturalness stress category (see below) |
| `difficulty` | int | `0` easy / `1` normal / `2` hard (spoken numbers, dates, currency, URLs, tongue-twisters, code-switching, deeply nested clauses) |
| `language` | string | BCP-47 language code (`en`) |

### Data Splits

| File | Rows | What it is |
|---|---|---|
| `benchmark_v1.jsonl` | 496 | The full generated pool |
| `arena_200.jsonl` | 200 | A balanced subset of the pool above (50/50 gender, ~1/3 each difficulty tier, ~1/3 each age band, traits/emotion/accent/tone/pitch/loudness/pace as even as the pool allows) selected by a deterministic greedy-balance sampler — repeatedly picks whichever remaining item most reduces the current max/min imbalance across all tracked dimensions. This is the exact 200 items scored in the `vocencearena` benchmark. |

## Dataset Creation

### Curation Rationale

Evaluating PromptTTS requires prompts that (a) genuinely stress every controllable
dimension, (b) cover a spread of difficulty so intelligibility failures actually surface,
and (c) never leak the answer — a script that says "she said angrily" would let a model
"pass" the emotion check on text alone, without the voice actually sounding angry. This
corpus is built specifically to avoid that shortcut.

### Generation Process

Built in two deterministic-then-generative stages (see `vocencebench.corpus_llm`):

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

Because the LLM's wording is stochastic, the specific generated text is **frozen**: the
496-item result is written to `benchmark_v1.jsonl` once and pinned by content hash
(`sha256`, in `vocencebench.corpus_llm.corpus_hash`), so it is the reproducible
artifact — regenerating from scratch would reproduce the same trait *combinations* but
different wording, and is not how this specific corpus is meant to be reproduced.

### Source Data

Trait value vocabularies (accent, emotion, tone, etc.) and the scoring semantics they
map to are defined in `vocencebench.traits`. No personal or scraped data is involved —
every script and instruction is generated text, not sourced from real speech or text
corpora.

## Considerations for Using the Data

- The 200-item `arena_200.jsonl` subset is what's actually scored in the published
  `vocencearena` results — use `benchmark_v1.jsonl` directly if you want the full pool
  or a different sampling.
- `age` values are numeric (regression-scored against a target ± tolerance), not
  free-text buckets — a system should be evaluated on closeness, not exact string match.

## Licensing Information

Prompt text and instructions were LLM-generated for this corpus. License placeholder —
**needs to be filled in before publishing**.
