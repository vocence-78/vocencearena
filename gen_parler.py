"""Generate arena prompts with Parler-TTS mini-v1 (local GPU).

Uses the mini-v1 checkpoint; large-v1 has a known upstream generation bug
(huggingface/parler-tts#186 -- degenerate repetition loops / hallucinated output).
Parler's dependencies conflict with some other generators' requirements, so it's
typically run from its own virtualenv: `path/to/parler-venv/bin/python gen_parler.py [N]`
N = how many items to generate this invocation (default 1, for one-clip verification
before scaling). Resumable: skips ids that already have a clip on disk.
"""
from __future__ import annotations
import json, os, sys, time
from pathlib import Path

import torch
import soundfile as sf
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parent
ARENA = ROOT / "datasets" / "arena_200.jsonl"
OUT_DIR = ROOT / "clips" / "parler"
MANIFEST = ROOT / "manifests" / "parler.json"
OUT_DIR.mkdir(parents=True, exist_ok=True)
MANIFEST.parent.mkdir(parents=True, exist_ok=True)

LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 1

SAMPLES = [json.loads(l) for l in ARENA.read_text().splitlines() if l.strip()]
results = {r["id"]: r for r in json.load(MANIFEST.open())} if MANIFEST.exists() else {}
# file-on-disk is ground truth for "already done" (same lesson as the closed-API runner)
for s in SAMPLES:
    clip = OUT_DIR / f"{s['id']}.wav"
    if clip.exists() and clip.stat().st_size > 1000 and not results.get(s["id"], {}).get("ok"):
        results[s["id"]] = {"id": s["id"], "ok": True, "path": str(clip), "note": "backfilled"}

todo = [s for s in SAMPLES if not results.get(s["id"], {}).get("ok")][:LIMIT]
print(f"loaded {len(SAMPLES)} prompts, {len(SAMPLES)-len([s for s in SAMPLES if not results.get(s['id'],{}).get('ok')])} already done, generating {len(todo)} now", flush=True)

if not todo:
    print("nothing to do", flush=True)
    sys.exit(0)

t0 = time.time()
_MODEL_PATH = os.environ.get("PARLER_MODEL_PATH", "parler-tts/parler-tts-mini-v1")
model = ParlerTTSForConditionalGeneration.from_pretrained(_MODEL_PATH).to("cuda:0")
tok = AutoTokenizer.from_pretrained(_MODEL_PATH)
print(f"model loaded in {time.time()-t0:.1f}s", flush=True)

for i, s in enumerate(todo):
    sid = s["id"]
    out = OUT_DIR / f"{sid}.wav"
    t1 = time.time()
    try:
        desc_ids = tok(s["instruction"], return_tensors="pt").input_ids.to("cuda:0")
        prompt_ids = tok(s["text"], return_tensors="pt").input_ids.to("cuda:0")
        gen = model.generate(input_ids=desc_ids, prompt_input_ids=prompt_ids)
        audio = gen.cpu().numpy().squeeze()
        sf.write(str(out), audio, model.config.sampling_rate)
        results[sid] = {"id": sid, "ok": True, "path": str(out),
                        "sample_rate": model.config.sampling_rate,
                        "gen_seconds": round(time.time() - t1, 2)}
        print(f"[parler] {i+1}/{len(todo)}  {sid}: ok  ({time.time()-t1:.1f}s, "
              f"{len(audio)/model.config.sampling_rate:.1f}s audio)", flush=True)
    except Exception as e:
        results[sid] = {"id": sid, "ok": False, "error": str(e)[:300]}
        print(f"[parler] {i+1}/{len(todo)}  {sid}: FAIL {str(e)[:150]}", flush=True)
    json.dump(list(results.values()), MANIFEST.open("w"), indent=2)

ok = sum(1 for r in results.values() if r.get("ok"))
print(f"DONE this run: {len(todo)} attempted. total so far: {ok}/{len(SAMPLES)} ok "
      f"({time.time()-t0:.0f}s)", flush=True)
print("GEN_PARLER_DONE", flush=True)
