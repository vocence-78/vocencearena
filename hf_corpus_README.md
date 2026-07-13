---
license: unknown
tags:
  - text-to-speech
  - tts
  - benchmark
  - promptTTS
  - corpus
---

# vocence_eval_corpus

The PromptTTS prompt corpus used by the **vocencearena** benchmark (and shared as the
canonical eval corpus for the vocence KOTH subnet). Text-only — no audio, no model
scores.

- Paired audio + judge outputs:
  [concil859856/vocence_eval_clips](https://huggingface.co/datasets/concil859856/vocence_eval_clips)
- Scoring code and full methodology:
  [concil859856/vocencearena](https://github.com/concil859856/vocencearena)
- The schema below matches `vocencebench.Sample`
  ([`pip install vocencebench`](https://pypi.org/project/vocencebench/) ·
  [source](https://github.com/vocence-78/vocencebench)) — the eval library the
  scoring code is built on, and the same format the vocence KOTH subnet consumes.

## Files

| File | Rows | Description |
|---|---|---|
| `benchmark_v1.jsonl` | 496 | Full prompt pool |
| `arena_200.jsonl` | 200 | Balanced subset actually scored in vocencearena (derived from the pool above by a deterministic greedy-balance sampler over gender/difficulty/age-group/emotion/accent/tone/pitch/loudness/pace) |

## Schema

One JSON object per line:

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

- `text` — the script to be read aloud
- `instruction` — the natural-language voice/delivery instruction given to the TTS system
- `traits` — the same instruction, decomposed into the 8 independently-scoreable dimensions
- `difficulty` — 0 (easy) / 1 (normal) / 2 (hard, e.g. spoken URLs, currency, alphanumeric codes)

## License / usage note

Prompt text and instructions were authored for this benchmark. License placeholder —
**needs to be filled in before publishing**.
