"""Combine cached adherence + naturalness round-robin into the final leaderboard.

For every pair (a, b) with cached naturalness results, build each side's per-item
geometric composite from: 7 cached objective-probe desirabilities + cached tone
desirability + this pair's naturalness desirability (score/3), gated by cached WER.
Run vocencebench's own paired-bootstrap decision on the 200 (or fewer) shared items.

Also fits a Bradley-Terry rating on the full naturalness win/tie/loss graph (bootstrap
CI, clustered by item) -- the global comparative ranking that stays correct and cheap
to extend as new pairs (e.g. a future ElevenLabs) are added.

Nothing here calls an API or the GPU -- it is pure aggregation over what's already been
scored, so it's safe to re-run any time to refresh the report as more data lands.

Run: python fit_and_report.py
"""
from __future__ import annotations
import itertools
import json
import sys
from pathlib import Path

import numpy as np

from vocencebench.decide import geometric_composite, dynamic_margin, _paired_lcb, EPS, C_MARGIN, FLOOR_MARGIN

ROOT = Path(__file__).resolve().parent
ARENA = ROOT / "datasets" / "arena_200.jsonl"
ADHERENCE_DIR = ROOT / "manifests" / "adherence"
NATURALNESS_DIR = ROOT / "manifests" / "naturalness"
RESULTS_DIR = ROOT / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

OBJECTIVE_TRAITS = ("pace", "pitch", "loudness", "gender", "emotion", "accent", "age")
BT_SEED = 3151662
BT_BOOT_N = 2000
BT_ALPHA = 0.05


def load_adherence() -> dict:
    """model -> {sample_id -> record}"""
    out = {}
    for f in ADHERENCE_DIR.glob("*.json"):
        model = f.stem
        recs = {r["id"]: r for r in json.load(f.open()) if r.get("ok")}
        out[model] = recs
    return out


def load_naturalness() -> dict:
    """(a, b) -> {sample_id -> record}, a<b lexicographically as stored on disk"""
    out = {}
    for f in NATURALNESS_DIR.glob("*_vs_*.json"):
        a, b = f.stem.split("_vs_")
        recs = {r["id"]: r for r in json.load(f.open()) if r.get("ok")}
        out[(a, b)] = recs
    return out


def clip_dims(adh_rec: dict) -> list:
    """(trait, desirability) pairs for the 7 objective traits + tone, from a cached
    adherence record."""
    dims = []
    for t in OBJECTIVE_TRAITS:
        o = adh_rec.get("objective", {}).get(t)
        if o is not None and o.get("score") is not None:
            dims.append((t, o["score"]))
    tone = adh_rec.get("tone", {})
    if tone.get("score") is not None:
        dims.append(("tone", tone["score"]))
    return dims


# --------------------------------------------------------------------- pairwise decide
def decide_pair(model_a: str, model_b: str, adherence: dict, nat_recs: dict) -> dict:
    """Full geometric-composite -> gate -> paired-bootstrap-LCB -> margin decision for
    one pair, using cached adherence + this pair's naturalness outcomes."""
    adh_a, adh_b = adherence.get(model_a, {}), adherence.get(model_b, {})
    comp_a, comp_b, shared_ids = [], [], []

    for sid, nat in nat_recs.items():
        ra, rb = adh_a.get(sid), adh_b.get(sid)
        if ra is None or rb is None or nat.get("score_a") is None or nat.get("score_b") is None:
            continue
        dims_a = clip_dims(ra) + [("naturalness", nat["score_a"] / 3.0)]
        dims_b = clip_dims(rb) + [("naturalness", nat["score_b"] / 3.0)]
        gate_a, gate_b = ra.get("gate", 1), rb.get("gate", 1)
        comp_a.append(geometric_composite(dims_a, gate_a))
        comp_b.append(geometric_composite(dims_b, gate_b))
        shared_ids.append(sid)

    if not shared_ids:
        return {"model_a": model_a, "model_b": model_b, "n": 0, "winner": "no_data"}

    score_a = round(sum(comp_a) / len(comp_a), 6)
    score_b = round(sum(comp_b) / len(comp_b), 6)
    inc, inc_score = (model_a, score_a) if score_a <= score_b else (model_b, score_b)
    chal = model_b if inc == model_a else model_a
    comps = {model_a: comp_a, model_b: comp_b}
    diff = [x - y for x, y in zip(comps[chal], comps[inc])]
    lcb = round(_paired_lcb(diff, n_boot=BT_BOOT_N, alpha=BT_ALPHA, seed=BT_SEED), 6)
    margin = dynamic_margin(inc_score)
    winner = chal if lcb > margin else "tie"

    return {"model_a": model_a, "model_b": model_b, "n": len(shared_ids),
            "score_a": score_a, "score_b": score_b, "incumbent": inc, "challenger": chal,
            "lcb": lcb, "margin": margin, "winner": winner,
            "per_item": {"ids": shared_ids, "composite_a": comp_a, "composite_b": comp_b}}


# --------------------------------------------------------------------- Bradley-Terry
def fit_bradley_terry(models: list, nat_by_pair: dict, *, n_iter: int = 200) -> dict:
    """MM (Zermelo) algorithm on aggregated win/tie/loss counts, plus an item-clustered
    bootstrap CI: each bootstrap replicate resamples ITEMS (not raw comparisons) with
    replacement, consistently across every pair, then refits."""
    idx = {m: i for i, m in enumerate(models)}
    n = len(models)

    def build_wins(pair_items: dict) -> np.ndarray:
        """W[i,j] = wins of i over j (ties split 0.5/0.5) over the given per-pair items."""
        W = np.zeros((n, n))
        for (a, b), items in pair_items.items():
            if a not in idx or b not in idx:
                continue
            ia, ib = idx[a], idx[b]
            for sid, rec in items.items():
                w = rec.get("winner")
                if w == "a":
                    W[ia, ib] += 1
                elif w == "b":
                    W[ib, ia] += 1
                elif w == "tie":
                    W[ia, ib] += 0.5
                    W[ib, ia] += 0.5
        return W

    def mm_fit(W: np.ndarray) -> np.ndarray:
        w = np.ones(n)
        wins_total = W.sum(axis=1)
        for _ in range(n_iter):
            denom = np.zeros(n)
            for i in range(n):
                for j in range(n):
                    if i == j:
                        continue
                    nij = W[i, j] + W[j, i]
                    if nij > 0:
                        denom[i] += nij / (w[i] + w[j])
            denom = np.where(denom <= 0, 1e-9, denom)
            w_new = np.where(wins_total > 0, wins_total / denom, w)
            w_new = w_new / np.exp(np.mean(np.log(np.clip(w_new, 1e-9, None))))  # normalise geo-mean=1
            if np.allclose(w_new, w, rtol=1e-6):
                w = w_new
                break
            w = w_new
        return w

    W_point = build_wins(nat_by_pair)
    w_point = mm_fit(W_point)
    rating_point = {m: float(np.log(max(w_point[idx[m]], 1e-9))) for m in models}

    # item-clustered bootstrap: resample the id list per pair consistently by index pool
    all_ids = sorted({sid for items in nat_by_pair.values() for sid in items})
    rng = np.random.default_rng(BT_SEED)
    boot_ratings = {m: [] for m in models}
    for _ in range(BT_BOOT_N):
        # weight resampled ids by their multiplicity for a faithful item-clustered resample
        counts = {}
        for sid in rng.choice(all_ids, size=len(all_ids), replace=True):
            counts[sid] = counts.get(sid, 0) + 1
        Wb = np.zeros((n, n))
        for (a, b), items in nat_by_pair.items():
            if a not in idx or b not in idx:
                continue
            ia, ib = idx[a], idx[b]
            for sid, rec in items.items():
                c = counts.get(sid, 0)
                if not c:
                    continue
                w_ = rec.get("winner")
                if w_ == "a":
                    Wb[ia, ib] += c
                elif w_ == "b":
                    Wb[ib, ia] += c
                elif w_ == "tie":
                    Wb[ia, ib] += 0.5 * c
                    Wb[ib, ia] += 0.5 * c
        wb = mm_fit(Wb)
        for m in models:
            boot_ratings[m].append(float(np.log(max(wb[idx[m]], 1e-9))))

    ci = {}
    for m in models:
        arr = np.asarray(boot_ratings[m])
        ci[m] = (float(np.percentile(arr, 100 * BT_ALPHA / 2)),
                 float(np.percentile(arr, 100 * (1 - BT_ALPHA / 2))))

    return {"rating": rating_point, "ci95": ci, "win_matrix": W_point.tolist(), "models": models}


# --------------------------------------------------------------------- main
def main():
    include_elevenlabs = "--with-elevenlabs" in sys.argv
    suffix = "_all" if include_elevenlabs else ""

    adherence = load_adherence()
    naturalness = load_naturalness()
    if not include_elevenlabs:
        adherence = {m: v for m, v in adherence.items() if m != "elevenlabs"}
        naturalness = {(a, b): v for (a, b), v in naturalness.items()
                       if a != "elevenlabs" and b != "elevenlabs"}
    models = sorted(adherence.keys())
    print(f"[{'extended incl. elevenlabs' if include_elevenlabs else 'main'}] "
          f"models with adherence data: {models}")
    print(f"pairs with naturalness data: {sorted(naturalness.keys())}")

    pairwise_decisions = []
    for (a, b), items in naturalness.items():
        d = decide_pair(a, b, adherence, items)
        pairwise_decisions.append(d)
        n_line = d.get("n", 0)
        print(f"  {a} vs {b}: n={n_line} winner={d.get('winner')} "
              f"({a}={d.get('score_a')}, {b}={d.get('score_b')})")

    bt = fit_bradley_terry(models, naturalness) if naturalness else None

    # A second Bradley-Terry fit on the COMBINED (adherence+naturalness) per-item
    # composite -- this is the true headline ranking. Averaging mean_composite across
    # opponents is NOT opponent-strength-corrected: a model that trounces one broken
    # opponent (e.g. a badly-gated model) has that blowout diluting a real loss to a
    # strong opponent in the raw average. Bradley-Terry fixes exactly this by fitting one
    # rating consistent with the whole win/loss graph at once, so beating a weak opponent
    # counts for less than beating a strong one, per item (composite_a vs composite_b).
    composite_by_pair = {}
    for d in pairwise_decisions:
        a, b = d["model_a"], d["model_b"]
        if d.get("n", 0) == 0:
            continue
        ids, ca, cb = d["per_item"]["ids"], d["per_item"]["composite_a"], d["per_item"]["composite_b"]
        composite_by_pair[(a, b)] = {
            sid: {"winner": "a" if x > y else "b" if y > x else "tie"}
            for sid, x, y in zip(ids, ca, cb)
        }
    bt_composite = fit_bradley_terry(models, composite_by_pair) if composite_by_pair else None

    # per-model summary: mean composite across every pairing it appears in, win/loss/tie record
    summary = {m: {"composites": [], "wins": 0, "losses": 0, "ties": 0, "opponents": 0} for m in models}
    for d in pairwise_decisions:
        a, b = d["model_a"], d["model_b"]
        if d.get("n", 0) == 0:
            continue
        summary[a]["composites"].extend(d["per_item"]["composite_a"])
        summary[b]["composites"].extend(d["per_item"]["composite_b"])
        summary[a]["opponents"] += 1
        summary[b]["opponents"] += 1
        if d["winner"] == a:
            summary[a]["wins"] += 1; summary[b]["losses"] += 1
        elif d["winner"] == b:
            summary[b]["wins"] += 1; summary[a]["losses"] += 1
        else:
            summary[a]["ties"] += 1; summary[b]["ties"] += 1

    leaderboard = []
    for m in models:
        s = summary[m]
        mean_composite = round(sum(s["composites"]) / len(s["composites"]), 6) if s["composites"] else None
        bt_rating = bt["rating"].get(m) if bt else None
        bt_ci = bt["ci95"].get(m) if bt else None
        bt_c_rating = bt_composite["rating"].get(m) if bt_composite else None
        bt_c_ci = bt_composite["ci95"].get(m) if bt_composite else None
        leaderboard.append({
            "model": m,
            "bt_composite_rating": round(bt_c_rating, 4) if bt_c_rating is not None else None,
            "bt_composite_ci95": [round(x, 4) for x in bt_c_ci] if bt_c_ci else None,
            "mean_composite": mean_composite,
            "wins": s["wins"], "losses": s["losses"], "ties": s["ties"], "opponents": s["opponents"],
            "bt_naturalness_rating": round(bt_rating, 4) if bt_rating is not None else None,
            "bt_ci95": [round(x, 4) for x in bt_ci] if bt_ci else None,
        })
    # rank by the opponent-strength-corrected composite BT rating, NOT the raw
    # opponent-mix-sensitive mean_composite (see comment above).
    leaderboard.sort(key=lambda r: (-(r["bt_composite_rating"] if r["bt_composite_rating"] is not None else -999)))

    out = {
        "models": models,
        "leaderboard": leaderboard,
        "pairwise_decisions": [{k: v for k, v in d.items() if k != "per_item"} for d in pairwise_decisions],
        "bradley_terry_naturalness": bt,
        "bradley_terry_composite": bt_composite,
    }
    (RESULTS_DIR / f"leaderboard{suffix}.json").write_text(json.dumps(out, indent=2))

    # full detail incl. per-item composites and judge reasoning, for auditability
    full_detail = {"pairwise_decisions": pairwise_decisions}
    (RESULTS_DIR / f"full_detail{suffix}.json").write_text(json.dumps(full_detail, indent=2))

    title = "vocencearena leaderboard" + (" (extended, incl. ElevenLabs)" if include_elevenlabs else "")
    md = [f"# {title}", ""]
    if include_elevenlabs:
        md.append("**ElevenLabs is scored on its available 51/200 clips only** (plan-capped "
                  "voice-design quota) -- its confidence interval is correspondingly wider than "
                  "the other 6 models, which each have full 200-item coverage. Comparable on the "
                  "same scale, but with less evidence behind it.")
        md.append("")
    md += ["Ranked by **BT composite rating** (Bradley-Terry over per-item adherence+naturalness"
          " composite wins, opponent-strength-corrected). `mean_composite` and `BT naturalness`"
          " are diagnostic columns only -- `mean_composite` is NOT opponent-strength-corrected"
          " and can be inflated by lopsided wins against a weak/broken opponent; do not rank by it.",
          "",
          "| Rank | Model | BT composite (95% CI) | W-L-T | Mean composite | BT naturalness (95% CI) |",
          "|---|---|---|---|---|---|"]
    for i, r in enumerate(leaderboard, 1):
        cci = f"[{r['bt_composite_ci95'][0]}, {r['bt_composite_ci95'][1]}]" if r["bt_composite_ci95"] else "n/a"
        nci = f"[{r['bt_ci95'][0]}, {r['bt_ci95'][1]}]" if r["bt_ci95"] else "n/a"
        md.append(f"| {i} | {r['model']} | {r['bt_composite_rating']} {cci} | "
                  f"{r['wins']}-{r['losses']}-{r['ties']} | {r['mean_composite']} | "
                  f"{r['bt_naturalness_rating']} {nci} |")
    (RESULTS_DIR / f"leaderboard{suffix}.md").write_text("\n".join(md) + "\n")

    print("\n" + "\n".join(md))
    print(f"\nwritten: {RESULTS_DIR/f'leaderboard{suffix}.json'}, {RESULTS_DIR/f'leaderboard{suffix}.md'}, "
          f"{RESULTS_DIR/f'full_detail{suffix}.json'}")
    print(f"FIT_AND_REPORT_DONE{suffix}", flush=True)


if __name__ == "__main__":
    main()
