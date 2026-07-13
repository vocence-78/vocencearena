# Vocence

Vocence builds **open-source voice models** — text-to-speech systems that don't just
read text aloud, but follow a natural-language voice instruction (*"a furious
78-year-old Indian man, fast pace, low pitch"*) as faithfully as any closed API. Getting
there requires a way to actually prove one model is better than another, so alongside
the models we build the evaluation and incentive infrastructure that makes that
provable rather than claimed.

## How it fits together

- **[`vocence`](https://github.com/vocence-78/vocence)** — a Bittensor subnet where
  this actually happens: miners submit open, fine-tuned voice-design models, and a
  King-of-the-Hill duel (challenger vs. the reigning model, judged the same way every
  time, decided by a statistically-conservative margin) decides who takes the hill —
  so a model earns its place by being *measurably* better, not by claim.

- **[`vocencebench`](https://pypi.org/project/vocencebench/)** (`pip install vocencebench`,
  [source](https://github.com/vocence-78/vocencebench)) — the open evaluation library
  behind those duels: acoustic and classifier trait probes, an audio-LLM judge
  abstraction (hosted or self-hosted), and the aggregation math (non-compensatory
  geometric composite, dynamic margin, paired-bootstrap decision rule) that keeps the
  competition fair and hard to game.

- **[`vocencearena`](https://github.com/vocence-78/vocencearena)** — the proof: a
  7-model PromptTTS benchmark (gemini, voxcpm, qwen3, maya1, openai, parler-tts,
  elevenlabs — open and closed models scored side by side) on 200 instruction-controlled
  prompts, ranked by a Bradley-Terry fit over vocencebench's composite scores. Results,
  code, and raw data
  ([`vocence_corpus`](https://huggingface.co/datasets/vocence/vocence_corpus),
  [`vocence_eval_corpus`](https://huggingface.co/datasets/vocence/vocence_eval_corpus))
  all live here.

## Why the evaluation is built this way

A voice can nail every requested trait and still sound robotic, or sound wonderful and
completely ignore what was asked. Averaging those two questions together lets either
failure hide behind the other's strength — so adherence and naturalness are scored
independently, combined non-compensatorily (a collapsed dimension can't be papered
over), and a result only counts as a real win once a paired bootstrap confirms the
margin isn't noise. The same math decides a benchmark leaderboard and a live
on-chain coronation — it's what lets an open model earn the hill on merit.
