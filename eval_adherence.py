"""One-time per-clip adherence scoring: 7 objective traits (free probes) + tone
(single-clip absolute judge call) + intelligibility gate (Gemini STT WER).

Uses Gemini for the intelligibility gate rather than Whisper: Whisper transcribes
spoken URLs/currency/phone numbers phonetically ("https slash slash...") rather than
normalizing them, which inflates WER on corpus items with such content even when the
audio itself is correct. Gemini normalizes back to written form.

Absolute scoring needs no comparison, so every clip is scored EXACTLY ONCE regardless
of how many round-robin pairings it appears in later -- this is the cost optimisation
the eval design depends on. Resumable: checkpoints after every clip.

Run: python eval_adherence.py <model> [N]
  <model>  one of: openai gemini qwen3 voxcpm parler maya1 elevenlabs
  N        how many (unscored) clips to do this invocation (default: all remaining)
"""
from __future__ import annotations
import json, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import vocencebench as vb
from vocencebench.schema import Sample
from vocencebench.pair import _wer
from vocencebench.judge.base import extract_json
from vocencebench import traits as T

ROOT = Path(__file__).resolve().parent
ARENA = ROOT / "datasets" / "arena_200.jsonl"
MANIFEST_DIR = ROOT / "manifests" / "adherence"
MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

WER_TAU = 0.15
OBJECTIVE_TRAITS = ("pace", "pitch", "loudness", "gender", "emotion", "accent", "age")

MODEL = sys.argv[1] if len(sys.argv) > 1 else None
LIMIT = int(sys.argv[2]) if len(sys.argv) > 2 else 10**9
if MODEL is None:
    print("usage: eval_adherence.py <model> [N]"); sys.exit(1)

CLIP_DIR = ROOT / "clips" / MODEL
OUT = MANIFEST_DIR / f"{MODEL}.json"

SAMPLES = [json.loads(l) for l in ARENA.read_text().splitlines() if l.strip()]
results = {r["id"]: r for r in json.load(OUT.open())} if OUT.exists() else {}

available = [s for s in SAMPLES if (CLIP_DIR / f"{s['id']}.wav").exists()]
todo = [s for s in available if not results.get(s["id"], {}).get("ok")][:LIMIT]
print(f"[{MODEL}] {len(available)} clips available, {len(results)} already scored, "
      f"{len(todo)} to do now", flush=True)
if not todo:
    print("nothing to do", flush=True); sys.exit(0)

print("loading probes (acoustic + classifiers)...", flush=True)
probes = vb.with_classifiers(gender=True, emotion=True, accent=True, age=True, device=0)
print("probes ready (STT + tone clients are created per-call -- not shared across threads)", flush=True)

# -- single-clip absolute tone scorer (holistic trait; not covered by any probe) -----
from google import genai
from google.genai import types
import os

_GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
_TONE_MODEL = "gemini-3.1-pro-preview"
_TONE_SYS = ("You are an expert speech-quality evaluator. You will hear ONE audio clip "
             "from a text-to-speech system. Rate ONLY how well the clip matches the ONE "
             "requested attribute described, on a 0-3 scale: 3 = clearly matches, "
             "2 = mostly, 1 = weak, 0 = absent or wrong. Return strict JSON: "
             '{"score": <0-3>, "reason": "<one sentence>"}.')


def score_tone(sample: dict, wav_bytes: bytes) -> dict:
    # fresh client per call -- google-genai's Client is not guaranteed thread-safe for
    # concurrent generate_content calls (same lesson as eval_naturalness.py).
    client = genai.Client(api_key=_GEMINI_KEY)
    tone_val = sample["traits"]["tone"]
    focus = T.get("tone").dimension
    prompt = (f'Script being read: "{sample["text"]}"\n'
              f'Full voice instruction (context only): "{sample["instruction"]}"\n'
              f'Evaluate ONLY this attribute -> {focus}. Requested tone: {tone_val}.\n'
              "Rate the clip 0-3 for THIS attribute and give a one-sentence reason.")
    for attempt in range(4):
        resp = client.models.generate_content(
            model=_TONE_MODEL,
            contents=[prompt, types.Part.from_bytes(data=wav_bytes, mime_type="audio/wav")],
            config=types.GenerateContentConfig(system_instruction=_TONE_SYS, temperature=0.0,
                                                response_mime_type="application/json"))
        o = extract_json(resp.text or "")
        if o and o.get("score") is not None:
            return {"score": o["score"] / 3.0, "raw_score": o["score"], "reason": o.get("reason", "")}
    return {"score": None, "raw_score": None, "reason": "judge failed after retries"}


# -------------------------------------------------------------------------------------
# Phase 1: objective probes, sequential (GPU-bound, fast, ~1-2s/item -- not thread-safe
# to parallelize across a shared model instance).
t0 = time.time()
objective_by_id = {}
for i, s in enumerate(todo):
    sid = s["id"]
    sample = Sample(id=sid, text=s["text"], instruction=s["instruction"],
                    traits=s["traits"], category=s.get("category", "general"),
                    difficulty=s.get("difficulty", 0))
    wav_bytes = (CLIP_DIR / f"{sid}.wav").read_bytes()
    objective = {}
    for p in probes:
        r = p.score(sample, wav_bytes)
        if r is not None:
            objective[r.trait] = {"score": r.score, "measured": r.measured, "requested": r.requested}
    objective_by_id[sid] = objective
    if (i + 1) % 25 == 0 or i == len(todo) - 1:
        print(f"[{MODEL}] probes {i+1}/{len(todo)}  ({time.time()-t0:.0f}s)", flush=True)

# Phase 2: STT (gate) + tone judge, threaded across items -- both are independent network
# calls per item, so this is the part worth parallelizing.
def _score_item(s: dict) -> dict:
    sid = s["id"]
    wav_bytes = (CLIP_DIR / f"{sid}.wav").read_bytes()
    t1 = time.time()
    try:
        transcriber = vb.gemini_transcriber(api_key=_GEMINI_KEY)   # fresh client per call
        hyp = transcriber(wav_bytes)
        wer = _wer(hyp, s["text"])
        gate = 1 if wer <= WER_TAU else 0
        tone = score_tone(s, wav_bytes)
        return {"id": sid, "ok": True, "objective": objective_by_id[sid], "tone": tone,
               "wer": wer, "gate": gate, "transcript": hyp,
               "gen_seconds": round(time.time() - t1, 2)}
    except Exception as e:
        return {"id": sid, "ok": False, "error": str(e)[:300]}

WORKERS = 8
done = 0
with ThreadPoolExecutor(max_workers=WORKERS) as ex:
    futs = {ex.submit(_score_item, s): s["id"] for s in todo}
    for fut in as_completed(futs):
        r = fut.result()
        results[r["id"]] = r
        done += 1
        tag = (f"wer={r.get('wer',0):.2f} gate={r.get('gate')} tone={r.get('tone',{}).get('raw_score')}"
               if r.get("ok") else f"FAIL {r.get('error','')[:80]}")
        if done % 10 == 0 or not r.get("ok"):
            print(f"[{MODEL}] {done}/{len(todo)}  {r['id']}: {tag}  ({time.time()-t0:.0f}s elapsed)", flush=True)
        json.dump(list(results.values()), OUT.open("w"), indent=2)   # checkpoint every item
    json.dump(list(results.values()), OUT.open("w"), indent=2)

ok = sum(1 for r in results.values() if r.get("ok"))
print(f"DONE this run: {len(todo)} attempted. total so far: {ok}/{len(available)} ok "
      f"({time.time()-t0:.0f}s)", flush=True)
print("EVAL_ADHERENCE_DONE", flush=True)
