"""Pairwise naturalness for ONE model-pair, round-robin unit of work.

Naturalness is inherently comparative, so unlike adherence it must be scored per pair.
Every item is judged in BOTH audio orders (order-swap) -- the standard defence against
audio-LLM position bias -- and kept as a tie if the two orders disagree.

Results are cached per pair (`manifests/naturalness/<a>_vs_<b>.json`) so the round-robin
is trivially extensible: adding a 7th model later only requires new pairs, never
touching the ones already computed.

Run: python eval_naturalness.py <model_a> <model_b> [N]
"""
from __future__ import annotations
import json, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import vocencebench as vb

ROOT = Path(__file__).resolve().parent
ARENA = ROOT / "datasets" / "arena_200.jsonl"
MANIFEST_DIR = ROOT / "manifests" / "naturalness"
MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

MODEL_A = sys.argv[1] if len(sys.argv) > 1 else None
MODEL_B = sys.argv[2] if len(sys.argv) > 2 else None
LIMIT = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
WORKERS = 20
if not MODEL_A or not MODEL_B:
    print("usage: eval_naturalness.py <model_a> <model_b> [N]"); sys.exit(1)

PAIR_KEY = f"{MODEL_A}_vs_{MODEL_B}"
OUT = MANIFEST_DIR / f"{PAIR_KEY}.json"
DIR_A = ROOT / "clips" / MODEL_A
DIR_B = ROOT / "clips" / MODEL_B

SAMPLES = [json.loads(l) for l in ARENA.read_text().splitlines() if l.strip()]
results = {r["id"]: r for r in json.load(OUT.open())} if OUT.exists() else {}

available = [s for s in SAMPLES
            if (DIR_A / f"{s['id']}.wav").exists() and (DIR_B / f"{s['id']}.wav").exists()]
todo = [s for s in available if not results.get(s["id"], {}).get("ok")][:LIMIT]
print(f"[{PAIR_KEY}] {len(available)} items available (both clips present), "
      f"{len(results)} already judged, {len(todo)} to do now", flush=True)
if not todo:
    print("nothing to do", flush=True); sys.exit(0)

# Each thread gets its own Judge/client -- the google-genai client is not guaranteed
# thread-safe for concurrent calls, and per-thread clients also spread rate limits better.
def _judge_one(s: dict) -> dict:
    sid = s["id"]
    t1 = time.time()
    try:
        judge = vb.Judge.gemini(model="gemini-3.1-pro-preview", swap=True)
        wav_a = (DIR_A / f"{sid}.wav").read_bytes()
        wav_b = (DIR_B / f"{sid}.wav").read_bytes()
        v = judge.naturalness(s["text"], wav_a, wav_b, category=s.get("category", "general"))
        return {
            "id": sid, "ok": True, "winner": v.winner, "consistent": v.consistent,
            "score_a": v.score_a, "score_b": v.score_b,
            "reasoning_a": v.reasoning_a, "reasoning_b": v.reasoning_b,
            "comparison": v.reasoning, "gen_seconds": round(time.time() - t1, 2),
        }
    except Exception as e:
        return {"id": sid, "ok": False, "error": str(e)[:300]}


t0 = time.time()
done = 0
with ThreadPoolExecutor(max_workers=WORKERS) as ex:
    futs = {ex.submit(_judge_one, s): s["id"] for s in todo}
    for fut in as_completed(futs):
        r = fut.result()
        results[r["id"]] = r
        done += 1
        tag = f"{r['winner']} (a={r.get('score_a')} b={r.get('score_b')} consistent={r.get('consistent')})" \
              if r.get("ok") else f"FAIL {r.get('error','')[:80]}"
        if done % 10 == 0 or not r.get("ok"):
            print(f"[{PAIR_KEY}] {done}/{len(todo)}  {r['id']}: {tag}  ({time.time()-t0:.0f}s elapsed)", flush=True)
        json.dump(list(results.values()), OUT.open("w"), indent=2)   # checkpoint every item

ok = sum(1 for r in results.values() if r.get("ok"))
print(f"DONE this run: {len(todo)} attempted. total so far: {ok}/{len(available)} ok "
      f"({time.time()-t0:.0f}s)", flush=True)
print("EVAL_NATURALNESS_DONE", flush=True)
