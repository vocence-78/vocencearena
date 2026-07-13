---
license: mit
language:
  - en
task_categories:
  - text-to-speech
tags:
  - text-to-speech
  - tts
  - prompttts
  - benchmark
  - audio
  - evaluation
pretty_name: Vocence PromptTTS Eval Data
size_categories:
  - 1K<n<10K
configs:
  - config_name: default
    data_files:
      - split: train
        path: arena_200.jsonl
---

# Dataset Card for vocence_eval_corpus

## Dataset Summary

Everything produced by evaluating 7 PromptTTS systems (gemini, voxcpm, qwen3, maya1,
openai, parler-tts, elevenlabs) on the 200-item balanced subset of
[`vocence_corpus`](https://huggingface.co/datasets/vocence/vocence_corpus): the
generated audio, every per-clip judge output, and the aggregated leaderboards/charts.
For the prompt corpus alone (no eval data), see `vocence_corpus`.

- Scoring library: [`vocencebench`](https://pypi.org/project/vocencebench/)
  ([source](https://github.com/vocence-78/vocencebench))
- Benchmark code + full methodology write-up:
  [`vocence-78/vocencearena`](https://github.com/vocence-78/vocencearena)

## Dataset Structure

```
arena_200.jsonl                       # the 200 prompts these clips/scores are for
                                       # (a subset of vocence_corpus/benchmark_v1.jsonl)
clips/<model>/<id>.wav                 # generated audio, one dir per model (200 clips each,
                                       # except elevenlabs: 51/200, plan-capped voice-design quota)
manifests/<model>.json                 # per-model generation manifest (id, ok, path, ...)
manifests/adherence/<model>.json       # per-clip trait-probe + tone + intelligibility scores
manifests/naturalness/<a>_vs_<b>.json  # pairwise naturalness judgments, one file per model pair
results/leaderboard.json, .md          # 6-model leaderboard (BT composite + naturalness ratings)
results/leaderboard_all.json, .md      # extended 7-model leaderboard, incl. elevenlabs
results/full_detail.json, full_detail_all.json   # per-pair decision detail behind the leaderboards
results/model_analysis.md              # full per-model writeup with judge-quote examples
results/report.html                    # interactive version (charts, hover detail)
results/charts/*.png                   # the ranking / trait-heatmap / naturalness-matrix images
```

### Adherence manifest (per clip)

```json
{"id": "vb-00001", "ok": true,
 "objective": {"pace": {"score": 1.0, "measured": "moderate", "requested": "moderate"}, ...},
 "tone": {"score": 1.0, "raw_score": 3, "reason": "..."},
 "wer": 0.0, "gate": 1, "transcript": "..."}
```

### Naturalness manifest (per pair, per item)

```json
{"id": "vb-00001", "ok": true, "winner": "a", "consistent": true,
 "score_a": 3, "score_b": 1, "reasoning_a": "...", "reasoning_b": "...", "comparison": "..."}
```

## Dataset Creation

Every clip was scored by three judges: an intelligibility gate (STT transcript vs.
target text, hard-zeroed on failure), 7 independent trait probes + a holistic tone
judgment (adherence), and a pairwise "which sounds more human" judgment evaluated in
both clip orders (naturalness). Per clip, the scores combine via an equal-weighted
geometric mean (non-compensatory — one collapsed dimension can't be masked by strength
elsewhere), gated to zero on an intelligibility failure. Every model then duels every
other model across all 200 prompts, and a Bradley-Terry fit (opponent-strength
corrected) produces the final per-model rating in `results/leaderboard.json`. Full
methodology, with real examples: `results/model_analysis.md`.

## Considerations for Using the Data

- ElevenLabs is scored on only 51/200 clips (plan-capped voice-design quota) — its
  confidence interval in the leaderboards is correspondingly wider. See
  `results/leaderboard_all.md`'s note before comparing it directly to the other 6.
- `mean_composite` in the leaderboard files is a diagnostic column only — it is *not*
  opponent-strength-corrected and can be inflated by lopsided wins against a
  weak/broken opponent. Rank by `bt_composite_rating`.
- The **dataset viewer** above shows `arena_200.jsonl` (the 200 scored prompts) — the
  audio, judge manifests, and result files are auxiliary data alongside it, not part of
  that table, and are best explored via the Files tab.

## Licensing Information

MIT for the manifests, scores, results, and code that produced them. Audio clips were
generated via each provider's TTS API/model (OpenAI, Google Gemini, ElevenLabs, and the
open-weight models) — the underlying generated audio itself remains subject to each
provider's own usage terms independent of this repo's license.
