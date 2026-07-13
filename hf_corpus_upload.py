"""One-shot uploader for the vocence_corpus HuggingFace dataset -- the raw 496-item
prompt pool only (no eval data; see hf_eval_corpus_upload.py for that).

Run: HF_TOKEN=... HF_REPO_ID=vocence/vocence_corpus python hf_corpus_upload.py
"""
from __future__ import annotations
import os
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parent
BENCHMARK_V1 = Path(os.environ.get(
    "BENCHMARK_V1_PATH",
    str(ROOT.parent / "vocencebench" / "vocencebench" / "datasets" / "benchmark_v1.jsonl"),
))
REPO_ID = os.environ["HF_REPO_ID"]
TOKEN = os.environ["HF_TOKEN"]

api = HfApi(token=TOKEN)
api.create_repo(repo_id=REPO_ID, repo_type="dataset", private=False, exist_ok=True)

api.upload_file(
    path_or_fileobj=str(ROOT / "hf_vocence_corpus_README.md"),
    path_in_repo="README.md",
    repo_id=REPO_ID, repo_type="dataset",
)
api.upload_file(
    path_or_fileobj=str(BENCHMARK_V1),
    path_in_repo="benchmark_v1.jsonl",
    repo_id=REPO_ID, repo_type="dataset",
)

print("HF_CORPUS_UPLOAD_DONE", flush=True)
