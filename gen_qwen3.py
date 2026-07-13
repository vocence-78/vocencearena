"""Generate arena prompts with Qwen3-TTS-12Hz-1.7B-VoiceDesign (local GPU).

Run with: python gen_qwen3.py [N]
N = how many items this invocation (default 1, for one-clip verification before
scaling). Resumable: skips ids that already have a clip on disk, checkpoints the
manifest after every item.
"""
from __future__ import annotations
import json, os, sys, time
from pathlib import Path

import torch
import soundfile as sf
from qwen_tts import Qwen3TTSModel

ROOT = Path(__file__).resolve().parent
ARENA = ROOT / "datasets" / "arena_200.jsonl"
OUT_DIR = ROOT / "clips" / "qwen3"
MANIFEST = ROOT / "manifests" / "qwen3.json"
OUT_DIR.mkdir(parents=True, exist_ok=True)
MANIFEST.parent.mkdir(parents=True, exist_ok=True)

LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 1

SAMPLES = [json.loads(l) for l in ARENA.read_text().splitlines() if l.strip()]
results = {r["id"]: r for r in json.load(MANIFEST.open())} if MANIFEST.exists() else {}
# file-on-disk is ground truth for "already done" -- a killed run may predate its manifest
for s in SAMPLES:
    clip = OUT_DIR / f"{s['id']}.wav"
    if clip.exists() and clip.stat().st_size > 1000 and not results.get(s["id"], {}).get("ok"):
        results[s["id"]] = {"id": s["id"], "ok": True, "path": str(clip), "note": "backfilled"}
json.dump(list(results.values()), MANIFEST.open("w"), indent=2)

todo = [s for s in SAMPLES if not results.get(s["id"], {}).get("ok")][:LIMIT]
done_count = len([s for s in SAMPLES if results.get(s["id"], {}).get("ok")])
print(f"loaded {len(SAMPLES)} prompts, {done_count} already done, generating {len(todo)} now", flush=True)
if not todo:
    print("nothing to do", flush=True); sys.exit(0)

t0 = time.time()
# set QWEN3_MODEL_PATH to a local checkpoint dir or the correct HF repo id for your setup
model = Qwen3TTSModel.from_pretrained(
    os.environ.get("QWEN3_MODEL_PATH", "Qwen3-TTS-12Hz-1.7B-VoiceDesign"),
    device_map="cuda:0", dtype=torch.bfloat16)
print(f"model loaded in {time.time()-t0:.1f}s", flush=True)

for i, s in enumerate(todo):
    sid = s["id"]
    out = OUT_DIR / f"{sid}.wav"
    t1 = time.time()
    try:
        wavs, sr = model.generate_voice_design(text=s["text"], instruct=s["instruction"], language="English")
        sf.write(str(out), wavs[0], sr)
        results[sid] = {"id": sid, "ok": True, "path": str(out), "sample_rate": sr,
                        "gen_seconds": round(time.time() - t1, 2)}
        print(f"[qwen3] {i+1}/{len(todo)}  {sid}: ok  ({time.time()-t1:.1f}s, "
              f"{len(wavs[0])/sr:.1f}s audio)", flush=True)
    except Exception as e:
        results[sid] = {"id": sid, "ok": False, "error": str(e)[:300]}
        print(f"[qwen3] {i+1}/{len(todo)}  {sid}: FAIL {str(e)[:150]}", flush=True)
    json.dump(list(results.values()), MANIFEST.open("w"), indent=2)

ok = sum(1 for r in results.values() if r.get("ok"))
print(f"DONE this run: {len(todo)} attempted. total so far: {ok}/{len(SAMPLES)} ok "
      f"({time.time()-t0:.0f}s)", flush=True)
print("GEN_QWEN3_DONE", flush=True)
