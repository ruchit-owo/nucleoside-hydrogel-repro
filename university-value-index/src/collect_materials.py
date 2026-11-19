"""Field overlay: materials-science output per university, from OpenAlex.

Keyless OpenAlex cannot page through group-by results, so universities are
queried in batches of 40 IDs; each call returns the 200 largest institution
groups for that batch, which covers every batch member with meaningful output.

Per university it records, for articles whose primary topic is in the field
Materials Science (and separately the Biomaterials + Polymers subfields):
    n          articles 2021-2024
    n_top10    of which in the top 10% most cited of their subfield and year
    n_prev     articles 2015-2018 (for growth)

Usage: python src/collect_materials.py     (resumable; ~390 calls, about USD 0.04 of the free daily budget)
"""
import json
import os
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "openalex"
S = requests.Session()
S.headers["User-Agent"] = "uvi-research-script/0.1 (academic, low-rate)"
if os.environ.get("OPENALEX_API_KEY"):   # optional: a key you created yourself at openalex.org/settings/api
    S.params = {"api_key": os.environ["OPENALEX_API_KEY"]}

QUERIES = {
    "mat_n": "primary_topic.field.id:25,publication_year:2021-2024,type:article",
    "mat_top10": "primary_topic.field.id:25,publication_year:2021-2024,type:article,citation_normalized_percentile.is_in_top_10_percent:true",
    "mat_prev": "primary_topic.field.id:25,publication_year:2015-2018,type:article",
    "soft_n": "primary_topic.subfield.id:2502|2507,publication_year:2021-2024,type:article",
    "soft_top10": "primary_topic.subfield.id:2502|2507,publication_year:2021-2024,type:article,citation_normalized_percentile.is_in_top_10_percent:true",
    # biomaterials alone (subfield 2502), and machine learning for materials: papers tagged with the OpenAlex topic
    # T11948 "Machine Learning in Materials Science" among their top three topics (filters only, no full-text search)
    "bio_n": "primary_topic.subfield.id:2502,publication_year:2021-2024,type:article",
    "bio_top10": "primary_topic.subfield.id:2502,publication_year:2021-2024,type:article,citation_normalized_percentile.is_in_top_10_percent:true",
    "mlmat_n": "topics.id:T11948,publication_year:2021-2024,type:article",
    "mlmat_top10": "topics.id:T11948,publication_year:2021-2024,type:article,citation_normalized_percentile.is_in_top_10_percent:true",
    "bioml_n": "topics.id:T11948,topics.subfield.id:2502,publication_year:2021-2024,type:article",
}
# point-in-time windows for backtesting the materials price: QS subject edition Y is compared with papers from Y-5 .. Y-2
for _a, _b in [(2018, 2021), (2019, 2022), (2020, 2023)]:
    QUERIES[f"mat_n_{_a}_{_b}"] = f"primary_topic.field.id:25,publication_year:{_a}-{_b},type:article"
    QUERIES[f"mat_top10_{_a}_{_b}"] = (f"primary_topic.field.id:25,publication_year:{_a}-{_b},type:article,"
                                       "citation_normalized_percentile.is_in_top_10_percent:true")


def main():
    inst = pd.read_csv(OUT / "institutions.csv", dtype=str)
    ids = inst["openalex_id"].dropna().tolist()
    cache = OUT / "materials_groups.jsonl"
    done = set()
    if cache.exists():
        for line in cache.read_text(encoding="utf-8").splitlines():
            d = json.loads(line)
            done.add((d["q"], d["batch"]))
    n_calls = 0
    with cache.open("a", encoding="utf-8") as fh:
        for q, flt in QUERIES.items():
            for b in range(0, len(ids), 40):
                if (q, b) in done:
                    continue
                batch = ids[b:b + 40]
                params = {"filter": flt + ",authorships.institutions.lineage:" + "|".join(batch),
                          "group_by": "authorships.institutions.lineage", "per-page": 200}
                for attempt in range(4):
                    try:
                        r = S.get("https://api.openalex.org/works", params=params, timeout=(10, 60))
                        if r.status_code == 200:
                            break
                    except requests.RequestException:
                        pass
                    time.sleep(5 * (attempt + 1))
                else:
                    print("failed", q, b, getattr(r, "status_code", None), getattr(r, "text", "")[:200], flush=True)
                    return
                want = set(batch)
                groups = {g["key"].rsplit("/", 1)[-1]: g["count"] for g in r.json().get("group_by", [])}
                fh.write(json.dumps({"q": q, "batch": b, "counts": {k: v for k, v in groups.items() if k in want},
                                     "floor": min(groups.values()) if len(groups) >= 200 else 0}) + "\n")
                fh.flush()
                n_calls += 1
                time.sleep(0.5)
            print(q, "done", flush=True)
    rows = {}
    for line in cache.read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        for k, v in d["counts"].items():
            rows.setdefault(k, {})[d["q"]] = v
    df = pd.DataFrame.from_dict(rows, orient="index").reindex(ids).fillna(0)
    df.index.name = "openalex_id"
    df = df.reset_index().merge(inst[["openalex_id", "ror"]], on="openalex_id")
    df.to_csv(OUT / "materials_by_university.csv", index=False)
    print("calls this run:", n_calls, " universities with materials output:", int((df["mat_n"] > 0).sum()))
    print(df.sort_values("mat_top10", ascending=False).head(10).to_string())


if __name__ == "__main__":
    main()
