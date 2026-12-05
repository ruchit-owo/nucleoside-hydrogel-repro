"""Download one OpenAlex bulk entity (parquet) to D:, resumable.

Usage: python src/download_bulk.py authors      (about 51 GB, about 2.5 h at 45 Mbit/s)
       python src/download_bulk.py institutions (0.1 GB)
Files already present with the right size are skipped, so the script can be rerun after an interruption.
"""
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import BULK, S3, UA


def fetch(url, dest, size):
    """Download url to dest, resuming a partial .part file with an HTTP Range request after each drop."""
    tmp = dest.with_suffix(".part")
    for attempt in range(600):   # keep going through repeated connection outages
        have = tmp.stat().st_size if tmp.exists() else 0
        if have > size:          # corrupt partial: start over
            tmp.unlink()
            have = 0
        if have == size:
            tmp.replace(dest)
            return True
        try:
            headers = {"User-Agent": UA}
            if have:
                headers["Range"] = f"bytes={have}-"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=60) as r:
                if have and r.status != 206:   # server ignored the range: restart cleanly
                    have = 0
                with open(tmp, "ab" if have else "wb") as fh:
                    while True:
                        chunk = r.read(1 << 20)
                        if not chunk:
                            break
                        fh.write(chunk)
            if tmp.stat().st_size == size:
                tmp.replace(dest)
                return True
        except Exception as e:  # connection dropped: wait, then resume from the bytes already on disk
            if attempt % 20 == 0:
                print("  waiting/resuming", dest.name, type(e).__name__, f"{have / 1e6:.0f} MB kept", flush=True)
        time.sleep(min(30, 5 * (attempt + 1)))
    return False


WORKERS = 6


def main(entity):
    out = BULK / entity
    out.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(f"{S3}data/parquet/{entity}/manifest.json", headers={"User-Agent": UA})
    man = json.loads(urllib.request.urlopen(req).read())
    (out / "manifest.json").write_text(json.dumps(man))
    files = man["files"]
    total = sum(f["meta"]["content_length"] for f in files)
    t0 = time.time()
    jobs, done_bytes = [], 0
    for f in files:
        key = f["url"].replace("s3://openalex/", "")
        dest = out / key.split(f"{entity}/", 1)[1].replace("/", "__")
        size = f["meta"]["content_length"]
        if dest.exists() and dest.stat().st_size == size:
            done_bytes += size
        else:
            jobs.append((key, dest, size))
    print(f"{len(files) - len(jobs)} files already present ({done_bytes / 1e9:.1f} GB); {len(jobs)} to fetch with {WORKERS} parallel downloads", flush=True)
    jobs.sort(key=lambda j: -j[2])            # biggest first, so the long tail is small files
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(fetch, S3 + k, d, s): (k, s) for k, d, s in jobs}
        for i, fu in enumerate(as_completed(futs)):
            k, s = futs[fu]
            if fu.result():
                done_bytes += s
            else:
                print("FAILED", k, flush=True)
            if i % 5 == 0:
                el = time.time() - t0
                print(f"{i + 1}/{len(jobs)} fetched, {done_bytes / 1e9:.1f}/{total / 1e9:.1f} GB, {el / 60:.0f} min", flush=True)
    print("done", entity, f"{done_bytes / 1e9:.1f} GB", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "authors")
