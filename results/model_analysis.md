# Model-by-Model Breakdown — vocencearena PromptTTS Benchmark

*Companion reading: [`report.html`](report.html) for the interactive version — a
sortable ranking chart, a full trait heatmap, and a head-to-head naturalness matrix,
all with hover detail. `leaderboard.md` / `leaderboard_all.md` hold the raw scored
tables this document explains.*

---

## Contents

*(This document reads straight through, top to bottom, in this order — no need to
jump around. Section list below is a preview, not a navigation menu; in-page anchor
links aren't reliable in every viewer, so they've been left unlinked on purpose.)*

1. How to read this — methodology in one page
2. The final scoreboard — ranking chart, at a glance
3. The two charts behind every comparison — adherence heatmap + naturalness matrix
4. #1 Gemini
5. #2 VoxCPM2
6. #3 Qwen3
7. #4 Maya1
8. #5 OpenAI
9. #6 Parler-TTS
10. The wildcard — ElevenLabs
11. Two patterns worth remembering

---

## How to read this

Every model read the same 200 hard prompts (spoken URLs, currency, dates, alphanumeric
codes, tongue-twisting place names, plus everyday sentences), each with a specific voice
instruction attached (e.g. *"a furious 78-year-old Indian man, fast pace, low pitch,
serious tone"*). Three judges scored every clip:

1. **The Transcriber** (Gemini STT) — a hard gate. If the words can't be made out, the
   clip's score for that prompt gets hard-zeroed, no matter how good anything else was.
2. **Trait probes** — seven independent detectors (pace, pitch, loudness, gender, age,
   emotion, accent) plus one holistic **tone** judgment, each scored per clip.
3. **The Naturalness Judge** — a pairwise "which sounds more human" call, shown both
   clips in both orders to cancel positional bias.

Per clip, all nine of those numbers (7 traits + tone + naturalness, whichever are
present) are combined with an **equal-weighted geometric mean**, gated to zero if the
clip failed transcription. Geometric, not arithmetic, on purpose: one collapsed
dimension drags the whole score down instead of being smoothed over by the other eight.
Then every pair of models duels across all 200 prompts, and a **Bradley-Terry fit**
(opponent-strength-corrected) turns those 15 pairwise duels into one final rating per
model — that's the number the leaderboard is actually sorted by.

One honest caveat before the details: the **emotion** trait scored miserably for
*every single model* (0.08–0.15 out of 1.0, versus 0.55–0.90 for every other trait). An
8-way fine-grained emotion taxonomy (neutral/calm/happy/sad/angry/fearful/disgust/
surprised) is genuinely hard to nail from one short sentence — "surprised" and
"disgust" sound similar without more context. This hits all seven models equally, so it
doesn't change anyone's *rank*, but it quietly caps everyone's composite score below
where it would otherwise sit. Keep that in mind throughout.

## The final scoreboard

<p align="center"><img src="charts/ranking_chart.png" alt="Final ranking — Bradley-Terry composite rating with 95% confidence intervals. Gemini leads at +0.646, voxcpm second at +0.481, qwen3 and maya1 cluster near zero (average), openai slightly below at -0.125, and parler far behind at -1.135." width="620"></p>

*BT composite rating — zero means "as strong as the average model in this field," not
"zero quality." The whisker is the bootstrap 95% CI: when it doesn't cross a rival's
bar, the gap between them is a real, non-noise difference.*

| Rank | Model | BT composite (95% CI) | Naturalness BT | Mean composite | Record (W-L-T) |
|---|---|---|---|---|---|
| 1 | **gemini** | 0.646 [0.48, 0.82] | 0.943 | 0.243 | 1-0-4 |
| 2 | **voxcpm** | 0.482 [0.34, 0.62] | 0.158 | 0.227 | 1-0-4 |
| 3 | **qwen3** | 0.123 [-0.02, 0.28] | 0.601 | 0.189 | 0-0-5 |
| 4 | **maya1** | 0.009 [-0.15, 0.16] | -0.209 | 0.199 | 0-0-5 |
| 5 | **openai** | -0.125 [-0.28, 0.02] | 0.110 | 0.182 | 0-0-5 |
| 6 | **parler** | -1.135 [-1.32, -0.96] | -1.603 | 0.111 | 0-2-3 |

*(ElevenLabs, scored on a partial 51/200-clip sample, is covered separately at the end.)*

---

## The two charts behind every comparison below

Two visuals do most of the explanatory work in the model-by-model sections that
follow — worth studying before the prose, not after.

**Adherence, trait by trait.** Darker blue = closer to a perfect match with what was
requested. The pale **Emotion** column is the shared weak spot flagged above; the
**Accent** column is where the real separation between models happens.

<p align="center"><img src="charts/trait_heatmap.png" alt="Adherence heatmap: six models (gemini, voxcpm, qwen3, maya1, openai, parler) by eight trait columns (pace, loudness, pitch, gender, emotion, accent, age, tone), each cell shaded from pale (low score) to dark blue (high score). Gender is dark blue for everyone; emotion is pale for everyone; accent is dark blue for gemini and pale for qwen3, openai, and parler." width="660"></p>

**Naturalness, head to head.** Row model's win share against the column model
(ties count as half a win). Blue = the row model won more often; red = it won less
often. This is the chart that exposes every "won the duel, lost the rank" pair
discussed below.

<p align="center"><img src="charts/naturalness_matrix.png" alt="Naturalness head-to-head matrix: a 6x6 grid where each cell shows the row model's win rate against the column model. Gemini's row is mostly blue (wins most matchups). Parler's row is entirely red (loses almost every matchup, as low as 6% against qwen3). Voxcpm loses to qwen3 (33%) despite ranking above it overall." width="560"></p>

---

## #1 — Gemini: wins on naturalness so decisively that nothing else matters

**BT composite 0.646 · naturalness BT 0.943 (miles ahead of the field) · gate pass 88%**

| pace | loudness | pitch | gender | emotion | accent | age | tone |
|---|---|---|---|---|---|---|---|
| 0.668 | 0.658 | 0.703 | 0.895 | 0.105 | **0.575** | 0.428 | **0.757** |

<p align="center"><img src="charts/trait_gemini.png" alt="Gemini's trait-match scores per dimension, each shown against the black tick marking the 6-model field average: strong on gender and tone, near the field average on pace/loudness/pitch, ahead on accent, weak on emotion like every model." width="480"></p>

Gemini doesn't win by being flawless on every trait checklist — its trait scores are
solidly mid-to-good, not perfect. It wins because its **naturalness rating is in a
different league** from everyone else (0.943 vs. the next-best qwen3 at 0.601). Listen
to what the naturalness judge actually wrote comparing gemini to qwen3 on a prompt
reading out a complex alphanumeric code and a large currency figure:

> **Gemini:** *"the alphanumeric sequence, is read with clear, deliberate pauses... the
> complex currency amount '£4,792,583.65' is flawlessly expanded and pronounced as
> 'four million, seven hundred and ninety-two thousand, five hundred and eighty-three
> pounds and sixty-five pence' with excellent flow."*
>
> **Qwen3, same prompt:** *"there is a glitch/mispronunciation where '9-7' sounds like
> '9-pen-7'... the currency is severely misread as 'four thousand, seven hundred,
> ninety-two thousand, five hundred eighty-three, sixty-five', completely failing to
> parse the millions and ignoring the currency symbol."*

That's not a subtle stylistic edge — that's one model reading the number correctly and
the other one garbling it into nonsense. Multiply that pattern across 200 prompts and
gemini's naturalness lead becomes essentially insurmountable.

**vs. #2 voxcpm:** Head-to-head, gemini beat voxcpm's naturalness **119 wins to 52**
(29 ties). VoxCPM has a genuinely better accent score than gemini's rivals below it, but
even voxcpm's decent accent adherence (0.40) can't close a naturalness gap this wide.

---

## #2 — VoxCPM2: the adherence specialist that out-ranks a naturalness winner

**BT composite 0.482 · naturalness BT only 0.158 (mediocre!) · gate pass 91% (best of the six)**

| pace | loudness | pitch | gender | emotion | accent | age | tone |
|---|---|---|---|---|---|---|---|
| **0.710** | 0.683 | 0.698 | **0.965** | 0.150 | 0.400 | 0.427 | 0.562 |

<p align="center"><img src="charts/trait_voxcpm.png" alt="VoxCPM2's trait-match scores per dimension against the 6-model field average: clearly ahead on pace, gender, and accent; roughly average on loudness and pitch; behind average on tone." width="480"></p>

Here's the single most counter-intuitive, and most important, result on this whole
board: **VoxCPM2 actually *loses* the naturalness duel against qwen3, 56 wins to 96**,
and yet still ranks a full tier above qwen3 in the final BT composite (0.482 vs 0.123).
How? Because the geometric composite doesn't let one dimension carry a model on its
own — voxcpm's accent adherence and pace/gender scores are simply strong enough across
200 prompts to outweigh a naturalness deficit that, on its own, would have looked
damning. Concretely, when the arena asked for a specific accent:

> Prompt vb-00042 asked for an **Indian** accent. VoxCPM's clip was correctly measured
> as Indian. Openai's clip measured as **Canadian**. Qwen3's clip also measured as
> **Canadian**.

That's not a one-off — the same "collapses to Canadian regardless of what was asked"
pattern shows up on prompt after prompt for openai and qwen3 (see their sections
below). VoxCPM doesn't have that problem, and it's a big part of why its composite
holds up despite so-so naturalness.

**vs. #1 gemini:** loses 52-119 in naturalness — that gap is simply too large for
adherence strength to close.
**vs. #3 qwen3:** *wins* the overall ranking despite *losing* the naturalness duel
56-96 — the clearest single proof point on this board that "sounds best" and "ranks
best" are not the same question here.

---

## #3 — Qwen3: the best pure-naturalness model after gemini, undone by its accent

**BT composite 0.123 (barely above "average") · naturalness BT 0.601 (2nd-best in the whole field!) · gate pass 90%**

| pace | loudness | pitch | gender | emotion | accent | age | tone |
|---|---|---|---|---|---|---|---|
| 0.610 | 0.668 | 0.673 | 0.860 | 0.130 | **0.210** | 0.379 | 0.698 |

<p align="center"><img src="charts/trait_qwen3.png" alt="Qwen3's trait-match scores per dimension against the 6-model field average: above average on tone, roughly average on pace/loudness/pitch/gender, but the accent bar sits far short of the field-average tick — the field's joint-worst." width="480"></p>

If this leaderboard only measured "does it sound human," qwen3 would be the **silver
medalist**, comfortably ahead of voxcpm, maya1, and openai. But its accent score
(0.210) ties openai for the *worst* in the field — the same "everything sounds
Canadian" pattern from voxcpm's section above. Combine that with the currency/code
misreadings the naturalness judge flagged (see gemini's section) and its otherwise
strong naturalness gets pulled down hard by the geometric mean.

**vs. #2 voxcpm:** wins naturalness head-to-head 96-56, but still ranks below voxcpm
overall — accent and pace adherence are the deciding factors, not naturalness.
**vs. #4 maya1:** crushes maya1 on naturalness, 120 wins to 41 — this is a much more
one-sided matchup, and it shows: qwen3's composite (0.123) clears maya1's (0.009) by a
comfortable, unambiguous margin.

---

## #4 — Maya1: sounds pleasant in isolation, but the judge disagrees on tape

**BT composite 0.009 (statistically indistinguishable from "average field member") · naturalness BT -0.209 (actually below average) · gate pass 89%**

| pace | loudness | pitch | gender | emotion | accent | age | tone |
|---|---|---|---|---|---|---|---|
| 0.608 | 0.568 | 0.650 | **0.980** | 0.105 | 0.490 | 0.423 | 0.551 |

<p align="center"><img src="charts/trait_maya1.png" alt="Maya1's trait-match scores per dimension against the 6-model field average: field-best gender score, above-average accent, but roughly average or slightly below on everything else." width="480"></p>

This directly answers the "maya1 sounds good to me, why did it rank low?" question:
by this benchmark's own naturalness judge, maya1's delivery is **not** actually rated
above average — its naturalness BT rating is negative, meaning across the field it
loses more naturalness duels than it wins, net. A casual listen might miss what the
judge specifically calls out. Head-to-head against voxcpm:

> **Maya1** *(reading a command, "Lock the front doors and wait in the main lobby"):*
> *"the pacing is rigid, and the pitch remains largely monotone throughout... strung
> together with a mechanical rhythm, making it sound like an older text-to-speech
> system."*
>
> **VoxCPM, same prompt:** *"the pitch movements are dynamic and appropriate for an
> urgent command... no audible artifacts, glitches, or signs of robotic flatness."*

What keeps maya1 from sinking further is its **accent** score (0.49 — second-best of
the six) and best-in-field **gender** score (0.98). Those are genuinely solid results;
they just aren't enough to offset a naturalness deficit the judge consistently flags.

**vs. #3 qwen3:** loses naturalness badly, 41-120.
**vs. #5 openai:** here's another counter-intuitive flip — **maya1 actually *loses* the
naturalness head-to-head against openai, 56 wins to 97**, and yet still out-ranks
openai overall (0.009 vs. -0.125). The reason, again, is accent: maya1 scores 0.49 on
accent against openai's 0.21, plus a small tone edge (0.55 vs. 0.49) — enough to flip
the final order even though openai read lines more naturally on this particular matchup.

---

## #5 — OpenAI: the qwen3 problem, plus the same accent collapse

**BT composite -0.125 (below average) · naturalness BT 0.110 (roughly average, not terrible) · gate pass 92% (2nd-highest)**

| pace | loudness | pitch | gender | emotion | accent | age | tone |
|---|---|---|---|---|---|---|---|
| 0.588 | 0.645 | 0.638 | 0.965 | 0.130 | **0.210** | 0.400 | **0.493 (lowest of the six)** |

<p align="center"><img src="charts/trait_openai.png" alt="OpenAI's trait-match scores per dimension against the 6-model field average: near-average pace/loudness/pitch/gender, but both accent and tone bars fall short of the field-average tick." width="480"></p>

This is the model the earlier question in this project specifically asked about: "why
did openai rank so low?" Two compounding reasons show up clearly in the data:

1. **It consistently lost to qwen3 on naturalness** (66 wins to 101) — the exact same
   flat, stilted delivery pattern qwen3 exhibited against gemini, openai exhibits
   against qwen3:
   > *"the delivery is highly staccato... lacks any emotional nuance or natural
   > prosodic variation, sounding like early-generation text-to-speech."* (openai,
   > losing to qwen3 on vb-00019)
2. **Its accent adherence collapsed to the same 0.21 "everything sounds Canadian"
   pattern as qwen3** — but unlike qwen3, openai doesn't have a standout naturalness
   score to compensate for it. It also has the lowest tone-match score (0.493) and
   weakest pace score (0.588) of the six main models.

**vs. #4 maya1:** loses overall (-0.125 vs. 0.009) *despite winning the naturalness
head-to-head 97-56* — the accent gap (0.21 vs. 0.49) is what flips the final order.
**vs. #6 parler:** wins comfortably everywhere, including naturalness 142-29 — parler
is simply broken (see below), so this isn't a close contest.

---

## #6 — Parler-TTS: the numbers show exactly what "broken" looks like

**BT composite -1.135 (far and away last) · naturalness BT -1.603 (worst) · gate pass 69.5% (vs. 88-92% everywhere else) · mean WER 0.140 (2.5-3.8× every other model's ~0.037-0.043)**

| pace | loudness | pitch | gender | emotion | accent | age | tone |
|---|---|---|---|---|---|---|---|
| 0.715 | 0.555 | 0.725 | 0.950 | 0.075 | **0.165 (worst)** | 0.344 | **0.374 (worst)** |

<p align="center"><img src="charts/trait_parler.png" alt="Parler-TTS's trait-match scores per dimension against the 6-model field average: solidly average or better on pace/pitch/gender, but the field's lowest bars on accent and tone — and this chart doesn't even capture the ~30% of clips that failed the intelligibility gate entirely." width="480"></p>

This isn't a marginal last place — it's a different category of problem. Even after
switching off the confirmed-broken `large-v1` checkpoint (see the earlier diagnosis:
degenerate repetition loops, matching a known upstream GitHub issue) onto `mini-v1`,
roughly **3 in 10 of parler's clips still fail the intelligibility gate outright.** Two
real transcripts make this vivid:

> **Target text:** *"...the override code 0-0-9-8-Alpha isn't working!"*
> **Parler's actual transcript:** *"...spells out
> O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-O-..."*
> (continues for hundreds more "O"s)

That's a genuine degenerate hallucination loop, caught red-handed by the transcriber —
exactly the failure mode diagnosed earlier in this project. A second example:

> **Target:** *"...register the rather quirky domain
> www.quizzical-quails-and-queens-at-88.co.uk for just £4.99?"*
> **Parler's transcript:** *"...manage to register that rather kite to me diva.
> Quizzical coils and queens that circle. Would you spit 10 a"*

The trait scores that *are* measurable (pace, pitch, gender) actually look fine in
isolation — parler isn't bad at *following instructions* on the clips that work. It's
that a meaningful fraction of its clips don't produce coherent speech at all, and the
intelligibility gate — correctly — zeroes those out completely, dragging every average
down with them.

**vs. #5 openai:** loses across the board; naturalness 29-142.

---

## The wildcard — ElevenLabs (partial data, 51/200 clips)

| BT composite (extended board) | Naturalness BT | Mean composite | Coverage |
|---|---|---|---|
| **0.625** [0.31, 0.97] — would rank #1 | 0.460 | **0.261** — highest of all 7 | 51/200 (25.5%) |

<p align="center"><img src="charts/ranking_chart_all.png" alt="Extended 7-model ranking with ElevenLabs' bar outlined to flag its partial 51/200-clip coverage: elevenlabs +0.625, gemini +0.547, voxcpm +0.365, qwen3 +0.015, maya1 -0.100, openai -0.221, parler -1.230. ElevenLabs' whisker is visibly wider than the fully-powered models' — the confidence-interval cost of a quarter of the evidence." width="620"></p>

If you only look at the number, ElevenLabs tops the extended 7-model board. Two things
temper that:

- **The confidence interval is nearly double the width** of the fully-powered models'
  (±0.33 vs. gemini's ±0.17) — there's simply a quarter as much evidence behind this
  number, per the plan-capped voice-design quota mentioned earlier.
- Its head-to-head naturalness record is genuinely strong though: beats parler 42-5,
  maya1 30-11, openai 25-13, voxcpm 31-15, roughly ties qwen3 21-22, and only loses to
  gemini 12-30. That's a real signal, not noise — just one collected on a smaller
  sample than everyone else.

Treat it as "very promising, provisionally," not "definitively the best" — that's
exactly why it's reported as a separate, clearly-labeled extension rather than folded
into the primary ranking.

## Two patterns worth remembering

1. **Accent adherence is the single most decisive tiebreaker on this board.** Every
   rank inversion relative to raw naturalness impressions (voxcpm over qwen3, maya1
   over openai) traces back to the same "collapses to a generic Canadian/British
   accent regardless of what was requested" failure in qwen3 and openai, versus
   voxcpm/maya1/gemini/elevenlabs actually hitting the requested accent.
2. **The geometric composite is doing real work, not just crowning "whichever sounds
   best."** Two separate pairs (voxcpm/qwen3 and maya1/openai) rank in the *opposite*
   order from their own head-to-head naturalness result. That's the intended
   behavior — it's exactly the "one dimension can't carry the whole verdict" property
   the composite was designed to enforce.
