"""
Phase 0 - Raw data acquisition.

Downloads every input this project depends on into data/raw/, computes a
SHA-256 for each file, and writes a provenance manifest. Nothing downstream
of this script is allowed to touch the network: every later stage reads from
data/raw/ only, so the whole analysis is reproducible from the manifest.

Sources
  1. Upstream authors' repository  github.com/leescu/NHGPM  (Apache-2.0)
  2. Springer supplementary files for doi:10.1038/s41467-024-46866-9
  3. The article PDF (copied from a local download; not redistributed)

Re-running is safe: files already present with a matching size are skipped.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

REPO = "leescu/NHGPM"
REPO_REF = "main"
TREE_API = f"https://api.github.com/repos/{REPO}/git/trees/{REPO_REF}?recursive=1"
RAW_BASE = f"https://raw.githubusercontent.com/{REPO}/{REPO_REF}/"

DOI = "10.1038/s41467-024-46866-9"
ESM_BASE = (
    "https://static-content.springer.com/esm/"
    "art%3A10.1038%2Fs41467-024-46866-9/MediaObjects/41467_2024_46866_"
)

# Springer numbers its supplementary files MOESM1..12 with no public index of
# what each one is; these labels were established by opening each in turn.
SUPPLEMENTARY = {
    1: ("pdf", "Supplementary Information (Figs S1-S23, Tables S1-S8, Methods)"),
    2: ("pdf", "Peer review file"),
    3: ("pdf", "Reporting summary"),
    4: ("pdf", "Supplementary Data 1 - structures of the 71 nucleoside derivatives"),
    5: ("xlsx", "Supplementary Data 2 - SMILES + source DOI for the 71 molecules"),
    6: ("xlsx", "Supplementary Data 3 - descriptor dictionary (name/description/class)"),
    7: ("xlsx", "Supplementary Data 4 - optimal descriptor set per algorithm after RFE"),
    8: ("xlsx", "Supplementary Data 5 - the 24 optimal-model descriptors + importances"),
    9: ("xlsx", "Supplementary Data 6 - LASSO coefficients for 70 descriptors"),
    10: ("xlsx", "Supplementary Data 7 - optimal-model predictions for 7257 PubChem structures"),
    11: ("docx", "Supplementary Data 8 - experimental results for the 24 tested molecules"),
    12: ("docx", "Supplementary Data 9 - literature search strategy"),
}

ARTICLE_PDF_SOURCE = Path.home() / "Downloads" / "s41467-024-46866-9.pdf"

USER_AGENT = "nucleoside-hydrogel-repro/0.1 (academic reproduction study)"


def fetch(url: str, retries: int = 4) -> bytes:
    """GET with a short backoff. Raises on final failure."""
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as resp:
                return resp.read()
        except (urllib.error.URLError, TimeoutError) as exc:
            last = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"failed to fetch {url}: {last}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def record(entries: list[dict], path: Path, source: str, note: str) -> None:
    entries.append(
        {
            "path": path.relative_to(RAW).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
            "source": source,
            "note": note,
        }
    )


def acquire_repo(entries: list[dict]) -> str:
    """Mirror the upstream repository. Returns the commit SHA of the tree."""
    dest_root = RAW / "upstream_repo"
    tree = json.loads(fetch(TREE_API))
    if "tree" not in tree:
        raise RuntimeError(f"unexpected GitHub API response: {str(tree)[:300]}")
    commit = tree.get("sha", "unknown")

    blobs = [t for t in tree["tree"] if t["type"] == "blob"]
    print(f"  upstream repo: {len(blobs)} files, tree {commit[:10]}")
    for i, blob in enumerate(blobs, 1):
        rel = blob["path"]
        dest = dest_root / rel
        if dest.exists() and dest.stat().st_size == blob.get("size", -1):
            record(entries, dest, RAW_BASE + rel, "upstream repo file (cached)")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        # Path segments may contain spaces and '&'; encode per-segment so that
        # the directory separators survive.
        quoted = "/".join(urllib.parse.quote(seg) for seg in rel.split("/"))
        dest.write_bytes(fetch(RAW_BASE + quoted))
        record(entries, dest, RAW_BASE + quoted, "upstream repo file")
        print(f"    [{i:3d}/{len(blobs)}] {rel}")
    return commit


def acquire_supplementary(entries: list[dict]) -> None:
    dest_root = RAW / "supplementary"
    dest_root.mkdir(parents=True, exist_ok=True)
    for n, (ext, note) in SUPPLEMENTARY.items():
        url = f"{ESM_BASE}MOESM{n}_ESM.{ext}"
        dest = dest_root / f"MOESM{n}_ESM.{ext}"
        if not dest.exists():
            dest.write_bytes(fetch(url))
            print(f"    MOESM{n:<2d} {ext:<4s} {note}")
        record(entries, dest, url, note)


def acquire_article(entries: list[dict]) -> None:
    dest = RAW / "paper" / "s41467-024-46866-9.pdf"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        if not ARTICLE_PDF_SOURCE.exists():
            print(f"    !! article PDF not found at {ARTICLE_PDF_SOURCE} - skipping")
            return
        shutil.copy2(ARTICLE_PDF_SOURCE, dest)
    record(entries, dest, f"https://doi.org/{DOI}", "article PDF (open access, CC BY 4.0)")


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []

    print("[1/3] upstream repository")
    commit = acquire_repo(entries)
    print("[2/3] Springer supplementary files")
    acquire_supplementary(entries)
    print("[3/3] article PDF")
    acquire_article(entries)

    manifest = {
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "article": {
            "title": (
                "Developing a machine learning model for accurate nucleoside "
                "hydrogels prediction based on descriptors"
            ),
            "authors": "Li, W. et al.",
            "journal": "Nature Communications 15, 2603 (2024)",
            "doi": DOI,
            "licence": "CC BY 4.0",
        },
        "upstream_repo": {
            "url": f"https://github.com/{REPO}",
            "ref": REPO_REF,
            "tree_sha": commit,
            "licence": "Apache-2.0",
            "zenodo_code": "10.5281/zenodo.10723747",
            "zenodo_data": "10.5281/zenodo.10723552",
        },
        "files": sorted(entries, key=lambda e: e["path"]),
    }
    out = RAW / "PROVENANCE.json"
    out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    total = sum(e["bytes"] for e in entries)
    print(f"\nwrote {out.relative_to(ROOT)}")
    print(f"{len(entries)} files, {total / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
