"""Generate arena prompts with VoxCPM2 (local GPU).

VoxCPM's dependencies conflict with some other generators' requirements, so it's
typically run from its own virtualenv: `path/to/voxcpm-venv/bin/python gen_voxcpm.py [N]`
N = how many items this invocation (default 1, for one-clip verification before
scaling). Resumable: skips ids that already have a clip on disk.

Voice description goes in parentheses at the start of `text`:
  "(<instruction>)<script>"
"""
from __future__ import annotations
import json, os, sys, time
from pathlib import Path

import soundfile as sf
from voxcpm import VoxCPM

ROOT = Path(__file__).resolve().parent
ARENA = ROOT / "datasets" / "arena_200.jsonl"
OUT_DIR = ROOT / "clips" / "voxcpm"
MANIFEST = ROOT / "manifests" / "voxcpm.json"
OUT_DIR.mkdir(parents=True, exist_ok=True)
MANIFEST.parent.mkdir(parents=True, exist_ok=True)

LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 1

SAMPLES = [json.loads(l) for l in ARENA.read_text().splitlines() if l.strip()]
results = {r["id"]: r for r in json.load(MANIFEST.open())} if MANIFEST.exists() else {}
for s in SAMPLES:
    clip = OUT_DIR / f"{s['id']}.wav"
    if clip.exists() and clip.stat().st_size > 1000 and not results.get(s["id"], {}).get("ok"):
        results[s["id"]] = {"id": s["id"], "ok": True, "path": str(clip), "note": "backfilled"}

todo = [s for s in SAMPLES if not results.get(s["id"], {}).get("ok")][:LIMIT]
done_count = len([s for s in SAMPLES if results.get(s["id"], {}).get("ok")])
print(f"loaded {len(SAMPLES)} prompts, {done_count} already done, generating {len(todo)} now", flush=True)
if not todo:
    print("nothing to do", flush=True); sys.exit(0)

t0 = time.time()
model = VoxCPM.from_pretrained(os.environ.get("VOXCPM_MODEL_PATH", "voxcpm2"), load_denoiser=False)
print(f"model loaded in {time.time()-t0:.1f}s", flush=True)

for i, s in enumerate(todo):
    sid = s["id"]
    out = OUT_DIR / f"{sid}.wav"
    t1 = time.time()
    try:
        text = f'({s["instruction"]}){s["text"]}'
        wav = model.generate(text=text, cfg_value=2.0, inference_timesteps=20)
        sf.write(str(out), wav, model.tts_model.sample_rate)
        results[sid] = {"id": sid, "ok": True, "path": str(out),
                        "sample_rate": model.tts_model.sample_rate,
                        "gen_seconds": round(time.time() - t1, 2)}
        print(f"[voxcpm] {i+1}/{len(todo)}  {sid}: ok  ({time.time()-t1:.1f}s, "
              f"{len(wav)/model.tts_model.sample_rate:.1f}s audio)", flush=True)
    except Exception as e:
        results[sid] = {"id": sid, "ok": False, "error": str(e)[:300]}
        print(f"[voxcpm] {i+1}/{len(todo)}  {sid}: FAIL {str(e)[:150]}", flush=True)
    json.dump(list(results.values()), MANIFEST.open("w"), indent=2)

ok = sum(1 for r in results.values() if r.get("ok"))
print(f"DONE this run: {len(todo)} attempted. total so far: {ok}/{len(SAMPLES)} ok "
      f"({time.time()-t0:.0f}s)", flush=True)
print("GEN_VOXCPM_DONE", flush=True)
