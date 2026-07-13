"""Generate arena prompts with Maya1 (local GPU).

Maya1's dependencies conflict with some other generators' requirements, so it's
typically run from its own virtualenv: `path/to/maya1-venv/bin/python gen_maya1.py [N]`
N = how many items this invocation (default 1, for one-clip verification before
scaling). Resumable: skips ids that already have a clip on disk.

Voice description is passed via the model's XML-attribute prompt convention:
  <description="..."> text
Inline emotion tags (<laugh>, <sigh>, ...) are NOT injected -- corpus scripts are
plain text by design (traits must come through in delivery, never spelled out).
"""
from __future__ import annotations
import json, os, sys, time
from pathlib import Path

import torch
import soundfile as sf
from transformers import AutoModelForCausalLM, AutoTokenizer
from snac import SNAC

ROOT = Path(__file__).resolve().parent
ARENA = ROOT / "datasets" / "arena_200.jsonl"
OUT_DIR = ROOT / "clips" / "maya1"
MANIFEST = ROOT / "manifests" / "maya1.json"
OUT_DIR.mkdir(parents=True, exist_ok=True)
MANIFEST.parent.mkdir(parents=True, exist_ok=True)

LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 1

CODE_START_TOKEN_ID, CODE_END_TOKEN_ID = 128257, 128258
CODE_TOKEN_OFFSET = 128266
SNAC_MIN_ID, SNAC_MAX_ID = 128266, 156937
SNAC_TOKENS_PER_FRAME = 7
SOH_ID, EOH_ID, SOA_ID = 128259, 128260, 128261
TEXT_EOT_ID = 128009


def build_prompt(tokenizer, description: str, text: str) -> str:
    soh = tokenizer.decode([SOH_ID]); eoh = tokenizer.decode([EOH_ID])
    soa = tokenizer.decode([SOA_ID]); sos = tokenizer.decode([CODE_START_TOKEN_ID])
    eot = tokenizer.decode([TEXT_EOT_ID]); bos = tokenizer.bos_token
    formatted = f'<description="{description}"> {text}'
    return soh + bos + formatted + eot + eoh + soa + sos


def extract_snac_codes(token_ids: list) -> list:
    try:
        eos_idx = token_ids.index(CODE_END_TOKEN_ID)
    except ValueError:
        eos_idx = len(token_ids)
    return [t for t in token_ids[:eos_idx] if SNAC_MIN_ID <= t <= SNAC_MAX_ID]


def unpack_snac_from_7(snac_tokens: list) -> list:
    if snac_tokens and snac_tokens[-1] == CODE_END_TOKEN_ID:
        snac_tokens = snac_tokens[:-1]
    frames = len(snac_tokens) // SNAC_TOKENS_PER_FRAME
    snac_tokens = snac_tokens[:frames * SNAC_TOKENS_PER_FRAME]
    if frames == 0:
        return [[], [], []]
    l1, l2, l3 = [], [], []
    for i in range(frames):
        slots = snac_tokens[i*7:(i+1)*7]
        l1.append((slots[0] - CODE_TOKEN_OFFSET) % 4096)
        l2.extend([(slots[1]-CODE_TOKEN_OFFSET) % 4096, (slots[4]-CODE_TOKEN_OFFSET) % 4096])
        l3.extend([(slots[2]-CODE_TOKEN_OFFSET) % 4096, (slots[3]-CODE_TOKEN_OFFSET) % 4096,
                   (slots[5]-CODE_TOKEN_OFFSET) % 4096, (slots[6]-CODE_TOKEN_OFFSET) % 4096])
    return [l1, l2, l3]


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
_MODEL_PATH = os.environ.get("MAYA1_MODEL_PATH", "maya-research/maya1")
model = AutoModelForCausalLM.from_pretrained(_MODEL_PATH, torch_dtype=torch.bfloat16, device_map="auto")
tokenizer = AutoTokenizer.from_pretrained(_MODEL_PATH)
snac_model = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval().to("cuda")
print(f"models loaded in {time.time()-t0:.1f}s", flush=True)

for i, s in enumerate(todo):
    sid = s["id"]
    out = OUT_DIR / f"{sid}.wav"
    t1 = time.time()
    try:
        prompt = build_prompt(tokenizer, s["instruction"], s["text"])
        inputs = tokenizer(prompt, return_tensors="pt")
        inputs = {k: v.to("cuda") for k, v in inputs.items()}
        with torch.inference_mode():
            outputs = model.generate(
                **inputs, max_new_tokens=2048, min_new_tokens=28, temperature=0.4,
                top_p=0.9, repetition_penalty=1.1, do_sample=True,
                eos_token_id=CODE_END_TOKEN_ID, pad_token_id=tokenizer.pad_token_id)
        generated_ids = outputs[0, inputs["input_ids"].shape[1]:].tolist()
        snac_tokens = extract_snac_codes(generated_ids)
        if len(snac_tokens) < 7:
            raise RuntimeError(f"not enough SNAC tokens generated ({len(snac_tokens)})")
        levels = unpack_snac_from_7(snac_tokens)
        codes_tensor = [torch.tensor(level, dtype=torch.long, device="cuda").unsqueeze(0) for level in levels]
        with torch.inference_mode():
            z_q = snac_model.quantizer.from_codes(codes_tensor)
            audio = snac_model.decoder(z_q)[0, 0].cpu().numpy()
        if len(audio) > 2048:
            audio = audio[2048:]
        sf.write(str(out), audio, 24000)
        results[sid] = {"id": sid, "ok": True, "path": str(out), "sample_rate": 24000,
                        "gen_seconds": round(time.time() - t1, 2)}
        print(f"[maya1] {i+1}/{len(todo)}  {sid}: ok  ({time.time()-t1:.1f}s, "
              f"{len(audio)/24000:.1f}s audio)", flush=True)
    except Exception as e:
        results[sid] = {"id": sid, "ok": False, "error": str(e)[:300]}
        print(f"[maya1] {i+1}/{len(todo)}  {sid}: FAIL {str(e)[:150]}", flush=True)
    json.dump(list(results.values()), MANIFEST.open("w"), indent=2)

ok = sum(1 for r in results.values() if r.get("ok"))
print(f"DONE this run: {len(todo)} attempted. total so far: {ok}/{len(SAMPLES)} ok "
      f"({time.time()-t0:.0f}s)", flush=True)
print("GEN_MAYA1_DONE", flush=True)
