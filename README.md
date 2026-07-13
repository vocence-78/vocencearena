# vocencearena

A PromptTTS benchmark comparing 7 text-to-speech systems (gemini, voxcpm, qwen3,
maya1, openai, parler-tts, elevenlabs) on 200 instruction-controlled prompts —
matching a specific gender, age, pace, pitch, loudness, emotion, accent, and tone,
not just reading text aloud.

**Results:** [`results/leaderboard.md`](results/leaderboard.md) (6-model board) ·
[`results/leaderboard_all.md`](results/leaderboard_all.md) (extended, +ElevenLabs) ·
[`results/model_analysis.md`](results/model_analysis.md) (full per-model writeup) ·
`results/report.html` (interactive charts — open in a browser)

**Raw data:** the 1,400 generated audio clips + per-clip judge outputs are published as
[`concil859856/vocence_eval_clips`](https://huggingface.co/datasets/concil859856/vocence_eval_clips)
on HuggingFace; the prompt corpus (both the full 496-prompt pool and the 200-item
balanced subset scored here) is published separately as
[`concil859856/vocence_eval_corpus`](https://huggingface.co/datasets/concil859856/vocence_eval_corpus).
This repo holds the code and the aggregated results/reports.

## Methodology

Every model reads the same 200 prompts, each with a specific voice instruction
attached (e.g. *"a furious 78-year-old Indian man, fast pace, low pitch, serious
tone"*). Three judges score every clip:

1. **Intelligibility gate** — an STT transcript is checked against the target text;
   a clip that can't be understood is hard-zeroed regardless of anything else.
2. **Adherence** — 7 independent trait probes (pace, pitch, loudness, gender, age,
   emotion, accent) plus a holistic tone judgment.
3. **Naturalness** — a pairwise "which sounds more human" judgment, evaluated in
   both clip orders to cancel positional bias.

Per clip, the (up to 9) scores combine via an **equal-weighted geometric mean** —
non-compensatory, so one collapsed dimension can't be masked by strength elsewhere —
gated to zero on an intelligibility failure. Every model then duels every other
model across all 200 prompts, and a **Bradley-Terry fit** (opponent-strength
corrected) turns the pairwise results into the final per-model rating.

See `results/model_analysis.md` for the full walkthrough with real examples.

All probes, the judge, and the aggregation math (geometric composite, dynamic margin,
paired bootstrap) come from
[`vocencebench`](https://pypi.org/project/vocencebench/) (`pip install vocencebench`;
source at [vocence-78/vocencebench](https://github.com/vocence-78/vocencebench)),
published separately so the scoring library can be reused outside this benchmark —
see its own repo for the full methodology writeup.

## Reproducing

```
pip install -r requirements.txt
export GEMINI_API_KEY=...          # STT gate + naturalness/tone judge
export OPENAI_API_KEY=...          # openai generator
export ELEVEN_KEYS=...             # elevenlabs generator (comma-separated, rotated on rate limit)
./run_pipeline.sh
```

Each stage is resumable (checkpointed per item), so an interrupted run picks up
where it left off. VoxCPM2, Parler-TTS, and Maya1 typically need their own
virtualenvs due to conflicting dependencies — see `run_pipeline.sh`'s header and
each `gen_*.py`'s docstring for the relevant env vars.

## Scripts

| Script | Role |
|---|---|
| `select_200.py` | Builds the balanced 200-prompt corpus from a larger pool |
| `gen_voxcpm.py`, `gen_parler.py`, `gen_qwen3.py`, `gen_maya1.py` | Local-GPU generators |
| `gen_closed.py` | Threaded generator for the 3 closed APIs (openai, gemini, elevenlabs) |
| `build_manifest.py` | Merges the corpus + per-model generation manifests into one index |
| `eval_adherence.py` | Per-clip trait probes + tone + intelligibility gate |
| `eval_naturalness.py` | Pairwise naturalness judging for one model pair |
| `fit_and_report.py` | Combines cached scores into the geometric composite + Bradley-Terry leaderboard |
