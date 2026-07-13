# Vocence

Vocence builds infrastructure for evaluating **prompt-controllable text-to-speech**
(PromptTTS) — systems that take two inputs, a script to read and a natural-language
voice instruction (*"a furious 78-year-old Indian man, fast pace, low pitch"*), not
just plain text. Reliable evaluation here means answering two very different
questions at once — did it follow the instruction, and does it sound human — without
letting either one hide a failure in the other.

## The three pieces

- **[`vocencebench`](https://pypi.org/project/vocencebench/)** (`pip install vocencebench`,
  [source](https://github.com/vocence-78/vocencebench)) — the open eval library: acoustic
  and classifier trait probes, an audio-LLM judge abstraction (hosted or self-hosted),
  and the aggregation math (non-compensatory geometric composite, dynamic margin,
  paired-bootstrap decision rule) that everything below is built on.

- **[`vocencearena`](https://github.com/vocence-78/vocencearena)** — a standalone
  7-model PromptTTS benchmark (gemini, voxcpm, qwen3, maya1, openai, parler-tts,
  elevenlabs) on 200 instruction-controlled prompts, ranked by a Bradley-Terry fit
  over vocencebench's composite scores. Results, code, and raw data
  ([`vocence_eval_clips`](https://huggingface.co/datasets/vocence/vocence_eval_clips),
  [`vocence_eval_corpus`](https://huggingface.co/datasets/vocence/vocence_eval_corpus))
  all live here.

- **[`vocence`](https://github.com/vocence-78/vocence)** — a Bittensor subnet applying
  the same evaluation approach as a decentralized incentive mechanism: miners submit
  fine-tuned voice-design models, and a King-of-the-Hill duel (challenger vs. reigning
  model, scored by vocencebench, decided by a statistically-conservative margin) decides
  who actually earns emissions — so a model has to be *measurably* better, not just
  claimed to be.

## Why this design

A voice can nail every requested trait and still sound robotic, or sound wonderful and
completely ignore what was asked. Treating these as one blended average lets either
failure hide behind the other's strength — so adherence and naturalness are scored
independently, combined non-compensatorily (a collapsed dimension can't be papered
over), and a result only counts as a real win once a paired bootstrap confirms the
margin isn't noise. The same math runs identically whether it's ranking 7 API/local
models in a benchmark or deciding who takes the hill on-chain.
