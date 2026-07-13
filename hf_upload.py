"""One-shot uploader for the vocence_eval_corpus HuggingFace dataset -- all eval data:
generated audio, per-clip judge manifests, and aggregated results/charts. Uploads
directly from this working tree -- no local duplication of the ~750MB of audio.

clips/ is gated behind a separate confirmation (provider ToS on redistributing
generated audio) -- pass --with-clips once that's resolved; otherwise this uploads
everything except the audio itself.

Run: HF_TOKEN=... HF_REPO_ID=vocence/vocence_eval_corpus python hf_upload.py [--with-clips]
"""
from __future__ import annotations
import os
import sys
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parent
REPO_ID = os.environ["HF_REPO_ID"]
TOKEN = os.environ["HF_TOKEN"]
WITH_CLIPS = "--with-clips" in sys.argv

api = HfApi(token=TOKEN)
api.create_repo(repo_id=REPO_ID, repo_type="dataset", private=False, exist_ok=True)

api.upload_file(
    path_or_fileobj=str(ROOT / "hf_eval_corpus_README.md"),
    path_in_repo="README.md",
    repo_id=REPO_ID, repo_type="dataset",
)
api.upload_file(
    path_or_fileobj=str(ROOT / "datasets" / "arena_200.jsonl"),
    path_in_repo="arena_200.jsonl",
    repo_id=REPO_ID, repo_type="dataset",
)

subs = ["manifests", "results"] + (["clips"] if WITH_CLIPS else [])
for sub in subs:
    print(f"uploading {sub}/ ...", flush=True)
    api.upload_folder(
        folder_path=str(ROOT / sub),
        path_in_repo=sub,
        repo_id=REPO_ID, repo_type="dataset",
        ignore_patterns=["smoke/**"] if sub == "clips" else None,
    )

print("HF_UPLOAD_DONE" + (" (clips included)" if WITH_CLIPS else " (clips NOT included -- pending ToS confirmation)"), flush=True)
