# vocencearena leaderboard

*Companion reading: [`model_analysis.md`](model_analysis.md) for the full per-model
narrative with judge quotes, or `report.html` for the interactive version with charts.*

---

## Ranking rule

Ranked by **BT composite rating** — a Bradley-Terry fit over per-item
adherence+naturalness composite wins, corrected for opponent strength (beating a
weak model counts for less than beating a strong one). `Mean composite` and
`BT naturalness` are **diagnostic columns only**: `mean_composite` is *not*
opponent-strength-corrected and can be inflated by lopsided wins against a
weak/broken opponent — do not rank by it.

A rating of **0** means "exactly as strong as the average model in this field," not
"zero quality" — the scale is zero-centered, so roughly half the field necessarily
lands below it.

## At a glance

<p align="center"><img src="charts/ranking_chart.png" alt="Bar chart of BT composite rating per model with 95% confidence intervals: gemini +0.646, voxcpm +0.481, qwen3 +0.123, maya1 +0.009, openai -0.125, parler -1.135." width="620"></p>

## Full table

| Rank | Model | BT composite (95% CI) | W-L-T | Mean composite | BT naturalness (95% CI) |
|---|---|---|---|---|---|
| 1 | gemini | 0.646 [0.4832, 0.8248] | 1-0-4 | 0.242757 | 0.9425 [0.7622, 1.1382] |
| 2 | voxcpm | 0.4815 [0.3417, 0.6218] | 1-0-4 | 0.22708 | 0.1578 [0.0377, 0.2769] |
| 3 | qwen3 | 0.1232 [-0.0213, 0.2801] | 0-0-5 | 0.189321 | 0.6011 [0.4587, 0.7541] |
| 4 | maya1 | 0.0085 [-0.1481, 0.1639] | 0-0-5 | 0.198894 | -0.2085 [-0.3536, -0.0703] |
| 5 | openai | -0.1246 [-0.2817, 0.022] | 0-0-5 | 0.181869 | 0.1104 [-0.0491, 0.2633] |
| 6 | parler | -1.1347 [-1.3229, -0.964] | 0-2-3 | 0.111009 | -1.6034 [-1.8196, -1.4005] |
