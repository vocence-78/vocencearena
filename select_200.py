"""Select a balanced 200-item subset from benchmark_v1 for the multi-model arena.

Restricted to adult ages (>= 18) because ElevenLabs' voice-design endpoint
deterministically blocks any voice description implying a minor. All 7 systems then
run on the IDENTICAL 200 items -- no per-model item sets.

Balance targets:
  - gender        : 50 / 50
  - difficulty    : ~1/3 easy, 1/3 normal, 1/3 hard
  - age group     : young (20,25,30) / mid (38,45,55) / older (60,70,78), ~1/3 each
  - emotion, accent, tone, pitch, loudness, pace : as even as the pool allows (secondary)

Selection is a deterministic greedy-balance sampler (fixed seed): repeatedly pick the
remaining item that most reduces the current max/min imbalance across all tracked
dimensions, so the subset is close to jointly balanced without requiring an exact
combinatorial design (406 items over many dimensions has no exact even partition).
"""
from __future__ import annotations
import json, os, random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# points at vocencebench's bundled seed corpus -- override if installed elsewhere
SRC = Path(os.environ.get("BENCHMARK_V1_PATH", "benchmark_v1.jsonl"))
OUT = ROOT / "datasets" / "arena_200.jsonl"
N = 200
SEED = 20260711

AGE_GROUP = {
    "20": "young", "25": "young", "30": "young",
    "38": "mid", "45": "mid", "55": "mid",
    "60": "older", "70": "older", "78": "older",
}
DIMS = ["gender", "difficulty", "age_group", "emotion", "accent", "tone", "pitch", "loudness", "pace"]


def dims_of(row: dict) -> dict:
    t = row["traits"]
    return {
        "gender": t["gender"], "difficulty": str(row["difficulty"]),
        "age_group": AGE_GROUP[t["age"]], "emotion": t["emotion"], "accent": t["accent"],
        "tone": t["tone"], "pitch": t["pitch"], "loudness": t["loudness"], "pace": t["pace"],
    }


def select_balanced(pool: list, n: int, seed: int) -> list:
    rng = random.Random(seed)
    remaining = list(pool)
    rng.shuffle(remaining)         # fixed-seed shuffle -> deterministic tie-breaking order
    counts = {d: Counter() for d in DIMS}
    chosen = []

    for _ in range(n):
        best_row, best_score, best_idx = None, None, None
        for idx, row in enumerate(remaining):
            rd = dims_of(row)
            # score = sum over dims of the post-increment count for this row's value
            # (greedily prefer rows whose values are currently under-represented)
            score = sum(counts[d][rd[d]] for d in DIMS)
            if best_score is None or score < best_score:
                best_score, best_row, best_idx = score, row, idx
        chosen.append(best_row)
        rd = dims_of(best_row)
        for d in DIMS:
            counts[d][rd[d]] += 1
        remaining.pop(best_idx)
    return chosen


def main():
    rows = [json.loads(l) for l in SRC.read_text().splitlines() if l.strip()]
    adult = [r for r in rows if int(r["traits"]["age"]) >= 18]
    print(f"adult pool: {len(adult)} / {len(rows)}")

    chosen = select_balanced(adult, N, SEED)
    chosen.sort(key=lambda r: r["id"])   # stable, readable order in the output file

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w") as f:
        for r in chosen:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"\nselected {len(chosen)} -> {OUT}")
    for d in DIMS:
        c = Counter(dims_of(r)[d] for r in chosen)
        print(f"  {d:10s}", dict(sorted(c.items())))


if __name__ == "__main__":
    main()
