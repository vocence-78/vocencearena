# vocencearena

A PromptTTS benchmark comparing 7 text-to-speech systems (gemini, voxcpm, qwen3,
maya1, openai, parler-tts, elevenlabs) on 200 instruction-controlled prompts —
matching a specific gender, age, pace, pitch, loudness, emotion, accent, and tone,
not just reading text aloud.

See [Results](#results) below for the leaderboard and charts, or jump straight to the
[full per-model writeup](results/model_analysis.md) / [interactive report](results/report.html).

**Raw data**, published on HuggingFace:
[`vocence/vocence_corpus`](https://huggingface.co/datasets/vocence/vocence_corpus)
(the raw 496-prompt pool, no eval data) and
[`vocence/vocence_eval_corpus`](https://huggingface.co/datasets/vocence/vocence_eval_corpus)
(the 200-item subset actually scored here, the 1,400 generated audio clips, every
per-clip judge manifest, and the aggregated results/charts). This repo holds the code.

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

## Results

Ranked by **BT composite** — a Bradley-Terry fit over per-item adherence+naturalness
wins, corrected for opponent strength. Zero means "as strong as the average model in
this field," not "zero quality"; `mean_composite` is a diagnostic column only (it can
be inflated by lopsided wins against a weak opponent) — don't rank by it.

| Rank | Model | BT composite (95% CI) | Naturalness BT |
|---|---|---|---|
| 1 | **gemini** | 0.646 [0.48, 0.82] | 0.943 |
| 2 | **voxcpm** | 0.482 [0.34, 0.62] | 0.158 |
| 3 | **qwen3** | 0.123 [-0.02, 0.28] | 0.601 |
| 4 | **maya1** | 0.009 [-0.15, 0.16] | -0.209 |
| 5 | **openai** | -0.125 [-0.28, 0.02] | 0.110 |
| 6 | **parler** | -1.135 [-1.32, -0.96] | -1.603 |

<p align="center"><img src="results/charts/ranking_chart.png" alt="Final ranking — Bradley-Terry composite rating with 95% confidence intervals" width="620"></p>

**Adherence, trait by trait** — darker blue = closer match to what was requested. The
pale Emotion column is a shared weak spot across every model (an 8-way emotion
taxonomy is hard to nail from one sentence); Accent is where the real separation
between models happens.

<p align="center"><img src="results/charts/trait_heatmap.png" alt="Adherence heatmap: six models by eight trait columns" width="660"></p>

**Naturalness head-to-head** — row model's win share against the column model. This is
the chart that exposes the "won the duel, lost the rank" pairs below: voxcpm loses its
naturalness duel to qwen3 (33%) but still outranks it overall, on the strength of its
adherence.

<p align="center"><img src="results/charts/naturalness_matrix.png" alt="Naturalness head-to-head matrix, row model's win share vs. column model" width="560"></p>

**Two patterns worth knowing:**

1. **Accent is the single most decisive tiebreaker.** Every rank inversion relative to
   raw naturalness (voxcpm over qwen3, maya1 over openai) traces back to qwen3/openai
   collapsing to a generic accent regardless of what was requested, versus
   voxcpm/maya1/gemini actually hitting it.
2. **The geometric composite does real work.** Two pairs (voxcpm/qwen3, maya1/openai)
   rank in the *opposite* order from their own head-to-head naturalness result — proof
   one dimension can't carry the whole verdict.

**ElevenLabs** is scored on a partial 51/200-clip sample (plan-capped voice-design
quota) and reported as a separate extended board rather than folded into the primary
ranking — its confidence interval is correspondingly wider:

<p align="center"><img src="results/charts/ranking_chart_all.png" alt="Extended 7-model ranking including ElevenLabs, with wider confidence interval reflecting partial coverage" width="620"></p>

Full per-model breakdown with judge-quote examples: [`results/model_analysis.md`](results/model_analysis.md).
Raw tables: [`results/leaderboard.md`](results/leaderboard.md) ·
[`results/leaderboard_all.md`](results/leaderboard_all.md). Interactive version with
hover detail: `results/report.html`.
