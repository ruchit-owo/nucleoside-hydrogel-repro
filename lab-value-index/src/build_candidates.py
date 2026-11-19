"""Step P1a: candidate researchers from the OpenAlex bulk author file (no API calls).

Reads D:/lab-value-index-data/raw/openalex_bulk/authors/*.parquet with DuckDB and keeps authors who are
  - on topic:      >= 8 works in CORE topics, or >= 3 core and >= 15 core+extended (src/topics.py)
  - active:        >= 6 works in 2022-2025
  - established:   first affiliation year <= 2019 and >= 25 works in total
  - affiliated:    has a non-company, non-funder institution in 2022-2025; main_inst = the one with most recent years
                   (OpenAlex's own last_known_institutions is often wrong, e.g. funders or one-off affiliations)
Output: D:/.../interim/candidates.parquet (one row per author, with topic, yearly-count and affiliation lists kept
for later steps) and a short summary printed to the console.
Usage: python src/build_candidates.py [--sample PATTERN]   (only files whose name contains PATTERN, for testing)
"""
import sys
import time

import duckdb

from config import BULK, INTERIM
from topics import CORE, EXTENDED


def main():
    files = sorted((BULK / "authors").glob("*.parquet"))
    if "--sample" in sys.argv:   # --sample PATTERN: only files whose name contains PATTERN (for testing)
        pat = sys.argv[sys.argv.index("--sample") + 1]
        files = [f for f in files if pat in f.name]
    core = [f"https://openalex.org/{k}" for k in CORE]
    ext = [f"https://openalex.org/{k}" for k in EXTENDED]
    con = duckdb.connect()
    con.execute("SET threads TO 4")
    flist = "[" + ",".join(f"'{f.as_posix()}'" for f in files) + "]"
    t0 = time.time()
    sql = f"""
    WITH a AS (
      SELECT id, display_name, orcid, works_count, cited_by_count,
             summary_stats.h_index AS h_index, summary_stats."2yr_mean_citedness" AS mean_cite_2y,
             coalesce(list_sum(list_transform(list_filter(topics, lambda x: list_contains({core}, x.id)), lambda x: x.count)), 0) AS core_n,
             coalesce(list_sum(list_transform(list_filter(topics, lambda x: list_contains({ext}, x.id)), lambda x: x.count)), 0) AS ext_n,
             coalesce(list_sum(list_transform(list_filter(counts_by_year, lambda x: x.year BETWEEN 2022 AND 2025), lambda x: x.works_count)), 0) AS works_22_25,
             list_min(flatten(list_transform(affiliations, lambda x: x.years))) AS first_year,
             last_known_institutions[1].id AS inst_id, last_known_institutions[1].display_name AS inst_name,
             last_known_institutions[1].country_code AS country, last_known_institutions[1].type AS inst_type,
             last_known_institutions[1].ror AS inst_ror,
             list_reverse_sort(list_filter(list_transform(affiliations, lambda x: {{
                 'n_recent': len(list_filter(x.years, lambda y: y >= 2022)), 'last_year': list_max(x.years), 'depth': len(x.institution.lineage),
                 'id': x.institution.id, 'name': x.institution.display_name, 'country': x.institution.country_code,
                 'type': x.institution.type, 'ror': x.institution.ror, 'lineage': x.institution.lineage}}),
               lambda s: s.n_recent > 0 AND coalesce(s.type, '') NOT IN ('funder', 'company')))[1] AS main_inst,
             topics, counts_by_year, affiliations, updated_date
      FROM read_parquet({flist}, union_by_name=true)
      WHERE works_count >= 25
    )
    SELECT * FROM a
    WHERE (core_n >= 8 OR (core_n >= 3 AND core_n + ext_n >= 15))
      AND works_22_25 >= 6 AND first_year <= 2019
      AND main_inst IS NOT NULL
    QUALIFY row_number() OVER (PARTITION BY id ORDER BY updated_date DESC) = 1
    """
    out = INTERIM / ("candidates_sample.parquet" if "--sample" in sys.argv else "candidates.parquet")
    con.execute(f"COPY ({sql}) TO '{out.as_posix()}' (FORMAT parquet)")
    n = con.execute(f"SELECT count(*) FROM read_parquet('{out.as_posix()}')").fetchone()[0]
    print(f"{len(files)} files -> {n} candidates in {time.time() - t0:.0f}s -> {out}")
    print(con.execute(f"""SELECT main_inst.country, count(*) c FROM read_parquet('{out.as_posix()}') GROUP BY 1 ORDER BY c DESC LIMIT 12""").fetchall())
    print("India:", con.execute(f"SELECT count(*) FROM read_parquet('{out.as_posix()}') WHERE main_inst.country='IN'").fetchone()[0])


if __name__ == "__main__":
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
    main()
