---
license: unknown
tags:
  - text-to-speech
  - tts
  - benchmark
  - audio
  - promptTTS
---

# vocence_eval_clips

Raw audio + per-clip judge outputs from the **vocencearena** PromptTTS benchmark —
7 text-to-speech systems (gemini, voxcpm, qwen3, maya1, openai, parler-tts,
elevenlabs) scored on 200 instruction-controlled prompts.

- Code, aggregated results, and full methodology:
  [concil859856/vocencearena](https://github.com/concil859856/vocencearena)
- The prompt corpus alone (no audio):
  [concil859856/vocence_eval_corpus](https://huggingface.co/datasets/concil859856/vocence_eval_corpus)
- Scoring library (probes, judge, aggregation math) used to produce the manifests below:
  [`vocencebench`](https://pypi.org/project/vocencebench/) on PyPI
  ([source](https://github.com/vocence-78/vocencebench))

## Contents

```
datasets/arena_200.jsonl       # the 200-prompt corpus (text + voice instruction + traits)
clips/<model>/<id>.wav          # generated audio, one dir per model (200 clips each,
                                # except elevenlabs: 51/200, plan-capped voice-design quota)
manifests/<model>.json          # per-model generation manifest (id, ok, path, ...)
manifests/adherence/<model>.json      # per-clip trait-probe + tone + intelligibility scores
manifests/naturalness/<a>_vs_<b>.json # pairwise naturalness judgments, one file per model pair
```

## Corpus

Each row in `datasets/arena_200.jsonl`:

```json
{"id": "vb-00001", "text": "...", "instruction": "...",
 "traits": {"age": "20", "gender": "female", "emotion": "surprised", ...},
 "category": "general", "difficulty": 1}
```

## Adherence manifest (per clip)

```json
{"id": "vb-00001", "ok": true,
 "objective": {"pace": {"score": 1.0, "measured": "moderate", "requested": "moderate"}, ...},
 "tone": {"score": 1.0, "raw_score": 3, "reason": "..."},
 "wer": 0.0, "gate": 1, "transcript": "..."}
```

## Naturalness manifest (per pair, per item)

```json
{"id": "vb-00001", "ok": true, "winner": "a", "consistent": true,
 "score_a": 3, "score_b": 1, "reasoning_a": "...", "reasoning_b": "...", "comparison": "..."}
```

## License / usage note

Audio clips were generated via each provider's TTS API/model (OpenAI, Google Gemini,
ElevenLabs, and the open-weight models). Check each provider's terms before reusing
generated audio commercially — **this needs to be filled in before publishing**;
license above is a placeholder.
