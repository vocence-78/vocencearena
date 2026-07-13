"""Merge arena_200 prompts + every per-model generation manifest into ONE master file.

Run any time (idempotent, re-run as more models finish) to refresh:
  manifest.jsonl  -- one row per prompt, with every model's clip path/status nested under
                     "clips". Missing models for a row just mean "not generated yet".

Row shape:
{
  "id": "vb-00001", "text": "...", "instruction": "...", "traits": {...},
  "category": "general", "difficulty": 1,
  "clips": {
    "elevenlabs": {"ok": true, "path": "clips/elevenlabs/vb-00001.wav", "voice_or_key": "...", ...},
    "openai":     {"ok": true, "path": "clips/openai/vb-00001.wav", "voice": "sage"},
    "gemini":     {"ok": true, "path": "clips/gemini/vb-00001.wav", "voice": "Aoede", "retries": 0},
    "qwen3":      {"ok": true, "path": "clips/qwen3/vb-00001.wav"},
    ...
  }
}

Every generation script (closed API or open-source) writes its results to
manifests/<model>.json as a JSON list of {"id", "ok", "path", ...anything else worth
keeping}. This script only needs that contract to fold a new model in -- add a new
manifests/<name>.json and re-run.
"""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARENA = ROOT / "datasets" / "arena_200.jsonl"
MANIFEST_DIR = ROOT / "manifests"
OUT = ROOT / "manifest.jsonl"

# Every model we expect to eventually have a manifests/<name>.json for.
MODELS = ["elevenlabs", "openai", "gemini", "qwen3", "parler", "voxcpm", "maya1"]


def relpath(p: str) -> str:
    """Store clip paths relative to the vocencearena root, not absolute."""
    try:
        return str(Path(p).relative_to(ROOT))
    except ValueError:
        return p


def main():
    prompts = [json.loads(l) for l in ARENA.read_text().splitlines() if l.strip()]
    by_id = {p["id"]: {**p, "clips": {}} for p in prompts}

    found_models = []
    for name in MODELS:
        mf = MANIFEST_DIR / f"{name}.json"
        if not mf.exists():
            continue
        found_models.append(name)
        results = json.load(mf.open())
        for r in results:
            sid = r.get("id")
            if sid not in by_id:
                continue                       # stale/unrelated entry, ignore
            entry = {k: v for k, v in r.items() if k != "id"}
            if "path" in entry:
                entry["path"] = relpath(entry["path"])
            by_id[sid]["clips"][name] = entry

    rows = [by_id[p["id"]] for p in prompts]   # preserve arena_200 order
    with OUT.open("w") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"wrote {len(rows)} rows -> {OUT}")
    print(f"models folded in: {found_models}")
    for name in MODELS:
        n_ok = sum(1 for r in rows if r["clips"].get(name, {}).get("ok"))
        status = f"{n_ok}/{len(rows)} ok" if name in found_models else "no manifest yet"
        print(f"  {name:12s} {status}")


if __name__ == "__main__":
    main()
