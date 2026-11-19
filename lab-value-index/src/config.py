"""Paths and shared settings. Large data lives on the D: drive (C: has little free space)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]                      # code, plan, small outputs (in the repo)
DATA = Path(os.environ.get("LVI_DATA", "D:/lab-value-index-data"))  # raw bulk files, caches, intermediate tables
RAW = DATA / "raw"
BULK = RAW / "openalex_bulk"
INTERIM = DATA / "interim"
RESULTS = ROOT / "results"                                      # small, shareable lab-level outputs only
for p in (RAW, BULK, INTERIM, RESULTS):
    p.mkdir(parents=True, exist_ok=True)

S3 = "https://openalex.s3.amazonaws.com/"
UA = "lvi-research-script/0.1 (academic, low-rate)"           # generic client name; no personal details


def openalex_key():
    """The user's own OpenAlex API key: env var OPENALEX_API_KEY, else the first line of
    D:/lab-value-index-data/openalex_key.txt (kept outside the repo so it is never committed). None = keyless."""
    k = os.environ.get("OPENALEX_API_KEY")
    if not k:
        f = DATA / "openalex_key.txt"
        if f.exists():
            k = f.read_text(encoding="utf-8").strip().splitlines()[0].strip() if f.read_text(encoding="utf-8").strip() else None
    return k or None


def read_jsonl(path):
    """Parsed lines of a cache file; skips a line cut off by an interrupted run. Missing file -> []."""
    import json
    out = []
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out
