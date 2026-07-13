"""One-shot uploader for the vocence_eval_clips HuggingFace dataset.

Not run automatically -- requires HF_TOKEN (write access) and HF_REPO_ID set.
Uploads clips/ (minus the throwaway clips/smoke/), manifests/, and datasets/
directly from this working tree -- no local duplication of the ~750MB of audio.

Run: HF_TOKEN=... HF_REPO_ID=vocence/vocence_eval_clips python hf_upload.py
"""
from __future__ import annotations
import os
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parent
REPO_ID = os.environ["HF_REPO_ID"]
TOKEN = os.environ["HF_TOKEN"]

api = HfApi(token=TOKEN)
api.create_repo(repo_id=REPO_ID, repo_type="dataset", private=False, exist_ok=True)

api.upload_file(
    path_or_fileobj=str(ROOT / "hf_dataset_README.md"),
    path_in_repo="README.md",
    repo_id=REPO_ID, repo_type="dataset",
)

for sub in ("clips", "manifests", "datasets"):
    print(f"uploading {sub}/ ...", flush=True)
    api.upload_folder(
        folder_path=str(ROOT / sub),
        path_in_repo=sub,
        repo_id=REPO_ID, repo_type="dataset",
        ignore_patterns=["smoke/**"] if sub == "clips" else None,
    )

print("HF_UPLOAD_DONE", flush=True)
