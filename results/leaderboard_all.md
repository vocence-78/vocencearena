# vocencearena leaderboard (extended, incl. ElevenLabs)

*Companion reading: [`model_analysis.md`](model_analysis.md) for the full per-model
narrative with judge quotes (see the "wildcard" section for ElevenLabs specifically),
or `report.html` for the interactive version with charts.*

---

## The ElevenLabs caveat, up front

**ElevenLabs is scored on its available 51/200 clips only** (plan-capped voice-design
quota) — its confidence interval is correspondingly wider (±0.33) than the other six
models' (±0.15–0.22), which each have full 200-item coverage. Comparable on the same
scale, but with roughly a quarter of the evidence behind the number. Read its #1
placement as "very promising, provisionally" rather than a settled result — that's
exactly why it's reported here as a labeled extension rather than folded into the
primary 6-model board (`leaderboard.md`).

## Ranking rule

Ranked by **BT composite rating** — a Bradley-Terry fit over per-item
adherence+naturalness composite wins, corrected for opponent strength. `Mean
composite` and `BT naturalness` are **diagnostic columns only** — `mean_composite`
is *not* opponent-strength-corrected and can be inflated by lopsided wins against a
weak/broken opponent; do not rank by it. A rating of **0** means "as strong as the
average model in this 7-model field," not "zero quality."

## At a glance

<p align="center"><img src="charts/ranking_chart_all.png" alt="Bar chart of BT composite rating per model, extended board incl. ElevenLabs, with 95% confidence intervals: elevenlabs +0.625 (outlined, partial coverage), gemini +0.547, voxcpm +0.365, qwen3 +0.015, maya1 -0.100, openai -0.221, parler -1.230." width="620"></p>

## Full table

| Rank | Model | BT composite (95% CI) | W-L-T | Mean composite | BT naturalness (95% CI) |
|---|---|---|---|---|---|
| 1 | elevenlabs | 0.6251 [0.306, 0.9684] | 1-0-5 | 0.261496 | 0.4601 [0.1553, 0.7719] |
| 2 | gemini | 0.5468 [0.3813, 0.7251] | 1-0-5 | 0.242775 | 0.8809 [0.7049, 1.0725] |
| 3 | voxcpm | 0.3647 [0.2152, 0.513] | 1-0-5 | 0.22717 | 0.0682 [-0.0629, 0.2069] |
| 4 | qwen3 | 0.0151 [-0.1516, 0.1879] | 0-0-6 | 0.189708 | 0.5184 [0.3663, 0.6738] |
| 5 | maya1 | -0.1002 [-0.2591, 0.0611] | 0-0-6 | 0.198449 | -0.2879 [-0.4347, -0.1413] |
| 6 | openai | -0.2211 [-0.3899, -0.066] | 0-0-6 | 0.182318 | 0.0302 [-0.1344, 0.189] |
| 7 | parler | -1.2304 [-1.4345, -1.0447] | 0-3-3 | 0.110654 | -1.6698 [-1.9069, -1.461] |
