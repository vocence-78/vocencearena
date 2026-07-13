"""Batch-generate all 200 arena prompts on the 3 closed APIs, threaded per-API.

  - ElevenLabs (eleven_ttv_v3 design -> save -> eleven_v3 TTS -> delete)
  - OpenAI     (gpt-4o-mini-tts, `instructions` steering, gender-matched preset voice)
  - Gemini     (gemini-3.1-flash-tts-preview, style in-prompt, gender-matched preset voice)

Each API runs its own thread pool (network-bound, not GPU-bound) so all three proceed
concurrently. Every clip is normalised to 16-bit mono WAV via vocencebench.audio so
downstream probes/judge see one consistent format regardless of source codec/rate.
Per-item failures are logged and skipped -- one bad item never kills the batch.
"""
from __future__ import annotations
import json, os, random, struct, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx

from vocencebench.audio import to_wav_bytes

ROOT = Path(__file__).resolve().parent
ARENA = ROOT / "datasets" / "arena_200.jsonl"
CLIPS = ROOT / "clips"
MANIFEST_DIR = ROOT / "manifests"
for d in (CLIPS / "elevenlabs", CLIPS / "openai", CLIPS / "gemini", MANIFEST_DIR):
    d.mkdir(parents=True, exist_ok=True)

SEED = 20260711
SAMPLES = [json.loads(l) for l in ARENA.read_text().splitlines() if l.strip()]
print(f"loaded {len(SAMPLES)} arena prompts", flush=True)


def log(msg: str):
    print(msg, flush=True)


# ============================================================== ElevenLabs
ELEVEN_KEYS = [k.strip() for k in os.environ.get("ELEVEN_KEYS", "").split(",") if k.strip()]
ELEVEN_KEY_NAMES = json.loads(os.environ.get("ELEVEN_KEY_NAMES", "[]")) or \
    [f"key{i}" for i in range(len(ELEVEN_KEYS))]
ELEVEN_WORKERS = 4       # creator-tier concurrency is limited; keep this modest


def elevenlabs_one(s: dict) -> dict:
    sid = s["id"]
    out = CLIPS / "elevenlabs" / f"{sid}.wav"
    last_err = None
    for ki, key in enumerate(ELEVEN_KEYS):
        name = ELEVEN_KEY_NAMES[ki] if ki < len(ELEVEN_KEY_NAMES) else f"key{ki}"
        h = {"xi-api-key": key}
        try:
            with httpx.Client(timeout=180) as c:
                r = None
                for backoff in (0, 3, 8, 15):     # 429 is transient rate-limiting, not auth failure
                    if backoff:
                        time.sleep(backoff)
                    r = c.post("https://api.elevenlabs.io/v1/text-to-voice/design", headers=h,
                               json={"voice_description": s["instruction"], "model_id": "eleven_ttv_v3",
                                     "auto_generate_text": True})
                    if r.status_code != 429:
                        break
                if r.status_code in (401, 402, 429):
                    last_err = f"{name}: design {r.status_code}"; continue
                if r.status_code != 200:
                    r = c.post("https://api.elevenlabs.io/v1/text-to-voice/design", headers=h,
                               json={"voice_description": s["instruction"],
                                     "model_id": "eleven_multilingual_ttv_v2", "auto_generate_text": True})
                if r.status_code != 200:
                    last_err = f"{name}: design {r.status_code} {r.text[:200]}"; continue
                gen_id = r.json()["previews"][0]["generated_voice_id"]

                r = c.post("https://api.elevenlabs.io/v1/text-to-voice", headers=h,
                           json={"voice_name": f"arena-{sid}-{int(time.time())}",
                                 "voice_description": s["instruction"], "generated_voice_id": gen_id})
                if r.status_code != 200:
                    last_err = f"{name}: save {r.status_code} {r.text[:200]}"; continue
                voice_id = r.json()["voice_id"]

                try:
                    audio = None
                    tts_model = None
                    for model_id in ("eleven_v3", "eleven_multilingual_v2"):
                        r = c.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}", headers=h,
                                   json={"text": s["text"], "model_id": model_id})
                        if r.status_code == 200:
                            audio, tts_model = r.content, model_id
                            break
                    if audio is None:
                        last_err = f"{name}: tts {r.status_code} {r.text[:200]}"; continue
                    open(out, "wb").write(to_wav_bytes(audio))
                    return {"id": sid, "ok": True, "key": name, "tts_model": tts_model,
                           "bytes": len(audio), "path": str(out)}
                finally:
                    c.delete(f"https://api.elevenlabs.io/v1/voices/{voice_id}", headers=h)
        except Exception as e:
            last_err = f"{name}: {e}"
            continue
    return {"id": sid, "ok": False, "error": last_err}


# ============================================================== OpenAI
OPENAI_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_VOICES = {
    "female": ["nova", "shimmer", "coral", "sage", "marin"],
    "male":   ["onyx", "echo", "ash", "cedar", "verse", "ballad"],
}
OPENAI_WORKERS = 8

def openai_one(s: dict) -> dict:
    sid = s["id"]
    out = CLIPS / "openai" / f"{sid}.wav"
    rng = random.Random(SEED + hash(sid) % 1_000_000)
    voice = rng.choice(OPENAI_VOICES[s["traits"]["gender"]])
    try:
        with httpx.Client(timeout=120) as c:
            r = c.post("https://api.openai.com/v1/audio/speech",
                       headers={"Authorization": f"Bearer {OPENAI_KEY}"},
                       json={"model": "gpt-4o-mini-tts", "input": s["text"], "voice": voice,
                             "instructions": s["instruction"], "response_format": "wav"})
            if r.status_code != 200:
                return {"id": sid, "ok": False, "error": f"{r.status_code} {r.text[:200]}"}
            open(out, "wb").write(to_wav_bytes(r.content))
            return {"id": sid, "ok": True, "voice": voice, "bytes": len(r.content), "path": str(out)}
    except Exception as e:
        return {"id": sid, "ok": False, "error": str(e)}


# ============================================================== Gemini TTS
GEMINI_TTS_KEY = os.environ.get("GEMINI_TTS_KEY") or os.environ.get("GEMINI_API_KEY", "")
GEMINI_FALLBACK_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_VOICES = {
    "female": ["Kore", "Leda", "Aoede", "Zephyr", "Autonoe", "Callirrhoe", "Despina",
               "Erinome", "Laomedeia", "Achernar", "Pulcherrima", "Vindemiatrix", "Sulafat", "Gacrux"],
    "male":   ["Puck", "Charon", "Fenrir", "Orus", "Enceladus", "Iapetus", "Umbriel",
               "Algieba", "Algenib", "Rasalgethi", "Alnilam", "Schedar", "Achird",
               "Zubenelgenubi", "Sadachbia", "Sadaltager"],
}
GEMINI_WORKERS = 8
GEMINI_RETRIES = 4

def _wav_from_pcm(pcm: bytes, rate=24000) -> bytes:
    hdr = (b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " +
           struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16) + b"data" + struct.pack("<I", len(pcm)))
    return hdr + pcm

def gemini_one(s: dict) -> dict:
    from google import genai
    from google.genai import types
    sid = s["id"]
    out = CLIPS / "gemini" / f"{sid}.wav"
    rng = random.Random(SEED + 1 + hash(sid) % 1_000_000)
    voice = rng.choice(GEMINI_VOICES[s["traits"]["gender"]])
    prompt = f"{s['instruction']} Say the following: {s['text']}"
    last = None
    for model in ("gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"):
        for ki, k in enumerate([GEMINI_TTS_KEY, GEMINI_FALLBACK_KEY]):
            if not k:
                continue
            client = genai.Client(api_key=k)
            for retry in range(GEMINI_RETRIES):
                try:
                    resp = client.models.generate_content(
                        model=model, contents=[prompt],
                        config=types.GenerateContentConfig(
                            response_modalities=["AUDIO"],
                            speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)))))
                    cand = resp.candidates[0] if resp.candidates else None
                    parts = cand.content.parts if (cand and cand.content) else None
                    pcm = parts[0].inline_data.data if (parts and parts[0].inline_data) else None
                    if not pcm:
                        last = f"{model} key#{ki} retry#{retry}: empty audio"; continue
                    mt = parts[0].inline_data.mime_type or ""
                    rate = int(mt.split("rate=")[1].split(";")[0]) if "rate=" in mt else 24000
                    open(out, "wb").write(_wav_from_pcm(pcm, rate=rate))
                    return {"id": sid, "ok": True, "model": model, "voice": voice,
                           "retries": retry, "bytes": len(pcm), "path": str(out)}
                except Exception as e:
                    last = f"{model} key#{ki} retry#{retry}: {str(e)[:150]}"
    return {"id": sid, "ok": False, "error": last}


# ============================================================== driver
def run_batch(name: str, fn, workers: int):
    """Full-batch runner (used for models we've already validated at scale)."""
    t0 = time.time()
    results = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fn, s): s["id"] for s in SAMPLES}
        done = 0
        for fut in as_completed(futs):
            r = fut.result()
            results.append(r)
            done += 1
            tag = "ok" if r.get("ok") else f"FAIL({r.get('error','')[:60]})"
            if done % 10 == 0 or not r.get("ok"):
                log(f"[{name}] {done}/{len(SAMPLES)}  {r['id']}: {tag}  ({time.time()-t0:.0f}s)")
    ok = sum(1 for r in results if r.get("ok"))
    log(f"[{name}] DONE: {ok}/{len(results)} ok  ({time.time()-t0:.0f}s total)")
    json.dump(results, open(MANIFEST_DIR / f"{name}.json", "w"), indent=2)
    return results


def run_chunked(name: str, fn, chunk_size: int = 5):
    """Resumable, chunked runner: process `chunk_size` items at a time, checkpoint the
    manifest after every chunk, skip items whose clip already exists on disk. Only
    surfaces output when a chunk contains a failure -- silent progress otherwise."""
    t0 = time.time()
    mf_path = MANIFEST_DIR / f"{name}.json"
    results = {r["id"]: r for r in json.load(mf_path.open())} if mf_path.exists() else {}
    out_dir = CLIPS / name

    # A clip FILE ON DISK is the ground truth for "already done" -- the manifest json is
    # only a checkpoint and can be stale/missing if a prior run was killed mid-batch.
    # Backfill a manifest entry for any file that exists but isn't tracked yet, so we
    # never waste API/GPU cost regenerating something we already have.
    for s in SAMPLES:
        sid = s["id"]
        clip = out_dir / f"{sid}.wav"
        if clip.exists() and clip.stat().st_size > 1000 and not results.get(sid, {}).get("ok"):
            results[sid] = {"id": sid, "ok": True, "path": str(clip), "note": "backfilled (pre-existing file)"}
    json.dump(list(results.values()), mf_path.open("w"), indent=2)

    todo = [s for s in SAMPLES if not results.get(s["id"], {}).get("ok")]
    log(f"[{name}] resuming: {len(SAMPLES) - len(todo)} already done, {len(todo)} remaining")

    for i in range(0, len(todo), chunk_size):
        chunk = todo[i:i + chunk_size]
        with ThreadPoolExecutor(max_workers=chunk_size) as ex:
            chunk_results = list(ex.map(fn, chunk))
        for r in chunk_results:
            results[r["id"]] = r
        json.dump(list(results.values()), mf_path.open("w"), indent=2)   # checkpoint every chunk
        fails = [r for r in chunk_results if not r.get("ok")]
        n_done = sum(1 for r in results.values() if r.get("ok"))
        if fails:
            log(f"[{name}] chunk {i//chunk_size+1}: {len(fails)} FAILED of {len(chunk)} "
                f"-- {[(r['id'], r.get('error','')[:80]) for r in fails]}  "
                f"(total {n_done}/{len(SAMPLES)} ok, {time.time()-t0:.0f}s)")
        # silent on success, per instruction -- no per-chunk log line

    ok = sum(1 for r in results.values() if r.get("ok"))
    log(f"[{name}] DONE: {ok}/{len(SAMPLES)} ok  ({time.time()-t0:.0f}s total)")
    return list(results.values())


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    chunk_size = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    if which in ("all", "elevenlabs"):
        run_chunked("elevenlabs", elevenlabs_one, chunk_size)
    if which in ("all", "openai"):
        run_chunked("openai", openai_one, chunk_size)
    if which in ("all", "gemini"):
        run_chunked("gemini", gemini_one, chunk_size)
    print("GEN_CLOSED_DONE", flush=True)
