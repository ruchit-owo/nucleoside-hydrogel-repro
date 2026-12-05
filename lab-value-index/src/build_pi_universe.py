"""Step P1c: merge split OpenAlex records by ORCID and keep PIs.

PI = at least 6 corresponding-author articles in 2021-2025 (summed over all OpenAlex records sharing an ORCID).
'Possible PI' = 3-5; these are re-checked with author positions in P2.
The 200-group cap in pi_check.py only cut off members with <= 3 papers (checked), so the >= 6 threshold is exact.
Output: D:/.../interim/pi_universe.parquet and results/pi_universe_summary.csv (counts by country, no names).
"""
import json

import duckdb
import pandas as pd

from config import INTERIM, RESULTS


def main():
    ca = {}
    for line in (INTERIM / "pi_check.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            ca.update(json.loads(line)["counts"])
        except json.JSONDecodeError:          # a line cut off by an interrupted run
            continue
    con = duckdb.connect()
    c = con.execute(f"""SELECT id, display_name, orcid, works_count, cited_by_count, h_index, mean_cite_2y, core_n, ext_n,
        works_22_25, first_year, main_inst.id AS inst_id, main_inst.name AS inst, main_inst.country AS country,
        main_inst.type AS inst_type, main_inst.ror AS inst_ror, main_inst.lineage AS inst_lineage
        FROM read_parquet('{(INTERIM / 'candidates.parquet').as_posix()}')""").df()
    c["aid"] = c["id"].str.rsplit("/", n=1).str[-1]
    c["ca_21_25"] = c["aid"].map(ca).fillna(0).astype(int)
    # merge records that share an ORCID: keep the record with most works as the main one, sum the counts
    c["key"] = c["orcid"].fillna(c["id"])
    c = c.sort_values("works_count", ascending=False)
    agg = c.groupby("key").agg(
        ids=("aid", list), n_records=("aid", "size"), ca_21_25=("ca_21_25", "sum"), works_total=("works_count", "sum"),
        core_n=("core_n", "sum"), ext_n=("ext_n", "sum"))
    main = c.drop_duplicates("key").set_index("key").drop(columns=["ca_21_25", "core_n", "ext_n"])
    u = main.join(agg).reset_index()
    u["status"] = pd.cut(u["ca_21_25"], [-1, 2, 5, 10 ** 6], labels=["not PI", "possible PI", "PI"]).astype(str)
    u["flag_long_span"] = (2025 - u["first_year"]) > 50          # likely several people merged into one record
    out = u[u["status"] != "not PI"]
    out.to_parquet(INTERIM / "pi_universe.parquet", index=False)
    s = out.groupby(["country", "status"]).size().unstack(fill_value=0).sort_values("PI", ascending=False)
    s.to_csv(RESULTS / "pi_universe_summary.csv")
    print(f"candidates {len(c)} records -> {len(u)} people after ORCID merge ({(u.n_records > 1).sum()} merged)")
    print(u["status"].value_counts().to_dict())
    print("PI by country (top 15):", s["PI"].head(15).to_dict())
    print("India:", s.loc["IN"].to_dict() if "IN" in s.index else 0)
    print("long-span flags among PIs:", int(out.loc[out.status == "PI", "flag_long_span"].sum()))


if __name__ == "__main__":
    main()
