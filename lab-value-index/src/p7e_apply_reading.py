"""P7b step 2: fold the hand-read notes into the due-diligence sheet and the alumni rows.

The reading itself is done by a person (or by me, in a browser, with the user present) and
written to `interim/p7e_reading.json`, one object per finalist. This script is the only thing
that writes the derived files, so a re-read is reproducible and every number can be traced to
the page it came from.

`p7e_reading.json` schema, per lab:

    {"pi": "...", "inst": "...", "read_on": "2026-12-05", "reader": "claude+ruchit",
     "pages": ["url", ...],                 # what was read, so a grade can be checked
     "news": ["url", ...], "other": ["url", ...],
     "n_current": 20, "n_senior": 5,        # roster counted by hand, PI excluded
     "n_undergrad_listed": 3,
     "grades": {"g_credit": 2, ...},        # 0-3, or omitted for "nothing found"
     "note": "...",
     "alumni": [{"role": "PhD", "left": 2024, "category": "A1",
                 "destination": "...", "confidence": "high"}, ...]}

Alumni are stored exactly as `p7_alumni_rows.csv` already stores them: role, year left,
category, destination organisation and position, source, confidence. No name, no profile link,
no OpenAlex id - the rule from PLAN 14c, unchanged.

Output
- `interim/p7e_profiles.csv`   the sheet, grades and roster filled in
- `interim/p7_alumni_rows.csv` hand-read alumni appended with source "lab page (P7b)"
- `results/p7e_hand_read.csv`  how much was readable per lab: counts off the lab's own pages and
                               which grades had evidence. The grade VALUES are judgements about
                               named people and are deliberately not in it.

Idempotent: re-running replaces each read lab's rows rather than duplicating them.
"""
import json
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import INTERIM, RESULTS  # noqa: E402

SRC = "lab page (P7b)"
ACAD = ("A1", "A2", "A3")


def main():
    f = INTERIM / "p7e_reading.json"
    if not f.exists():
        print("no %s yet - nothing to apply" % f)
        return 0
    recs = json.loads(f.read_text(encoding="utf-8"))

    # --- the sheet -------------------------------------------------------------------------
    sheet = pd.read_csv(INTERIM / "p7e_profiles.csv")
    sheet = sheet.set_index("display_name")
    # An untouched sheet reads back as all-NaN float columns, which refuse a URL or a note.
    for c in ("src_pages", "src_news", "src_other", "note", "read_on", "reader",
              "eligibility", "elig_quote"):
        if c in sheet:
            sheet[c] = sheet[c].astype(object)
    for r in recs:
        pi = r["pi"]
        if pi not in sheet.index:
            print("  ! %s is not in the finalist sheet; skipped" % pi)
            continue
        for g, v in (r.get("grades") or {}).items():
            sheet.loc[pi, g] = v
        sheet.loc[pi, "src_pages"] = " ".join(r.get("pages") or [])
        sheet.loc[pi, "src_news"] = " ".join(r.get("news") or [])
        sheet.loc[pi, "src_other"] = " ".join(r.get("other") or [])
        sheet.loc[pi, "identified"] = r.get("identified")
        sheet.loc[pi, "eligibility"] = r.get("eligibility")
        sheet.loc[pi, "elig_quote"] = r.get("elig_quote")
        sheet.loc[pi, "note"] = r.get("note")
        sheet.loc[pi, "read_on"] = r.get("read_on")
        sheet.loc[pi, "reader"] = r.get("reader")
        for k in ("n_current", "n_senior", "n_undergrad_listed"):
            if k in r:
                sheet.loc[pi, k] = r[k]
    sheet.reset_index().to_csv(INTERIM / "p7e_profiles.csv", index=False)

    # --- alumni rows, in the existing anonymous schema -------------------------------------
    rows = []
    for r in recs:
        for a in r.get("alumni") or []:
            rows.append({"pi": r["pi"], "institution": r.get("inst"), "role": a.get("role"),
                         "left": a.get("left"), "category": a.get("category"),
                         "destination": a.get("destination"), "source": SRC,
                         "confidence": a.get("confidence", "high")})
    new = pd.DataFrame(rows)
    path = INTERIM / "p7_alumni_rows.csv"
    old = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=new.columns)
    if len(new):
        # Drop this script's own earlier rows for the labs being applied, so a re-read
        # replaces them; rows from other sources (OpenAlex, ORCID, the pilot) are untouched.
        drop = old.pi.isin(new.pi.unique()) & (old.source == SRC)
        old = old[~drop]
        pd.concat([old, new], ignore_index=True).to_csv(path, index=False)

    # --- lab-level aggregates, the only part that may go in the repo -----------------------
    # The grade VALUES are judgements about how a named person treats their students, so they
    # stay in interim/p7e_profiles.csv. What goes in the repo is how much was readable:
    # counts off the lab's own pages, and how many of the seven grades had any evidence.
    agg = []
    for r in recs:
        al = pd.DataFrame(r.get("alumni") or [])
        g = r.get("grades") or {}
        row = {"display_name": r["pi"], "inst": r.get("inst"),
               "eligibility": r.get("eligibility"),
               # False when no page at the shortlist's institution carries this name at all.
               # Not a judgement about a person: a defect in the universe build, and the
               # strongest thing the hand read found.
               "identified": r.get("identified"),
               "n_current": r.get("n_current"), "n_senior": r.get("n_senior"),
               "n_undergrad_listed": r.get("n_undergrad_listed"),
               "hand_alumni": len(al), "read_on": r.get("read_on"),
               "n_pages_read": len((r.get("pages") or []) + (r.get("news") or [])
                                   + (r.get("other") or []))}
        if len(al):
            found = al[al.category != "U"]
            row["hand_found"] = len(found)
            row["hand_faculty"] = int((found.category == "A1").sum())
            row["hand_faculty_rate"] = round((found.category == "A1").mean(), 3)
            row["hand_share_academia"] = round(found.category.isin(ACAD).mean(), 3)
            yr = pd.to_numeric(found.left, errors="coerce").dropna()
            if len(yr):
                row["hand_left_min"] = int(yr.min())
                row["hand_left_max"] = int(yr.max())
        for k in ("g_credit", "g_celebrate", "g_curiosity", "g_tone", "g_interns",
                  "g_time", "g_flags"):
            row["had_" + k[2:]] = g.get(k) is not None       # evidence existed, not the grade
        row["g_known"] = sum(1 for k in g.values() if k is not None)
        agg.append(row)
    out = pd.DataFrame(agg)
    out.to_csv(RESULTS / "p7e_hand_read.csv", index=False)

    print("applied %d hand-read labs" % len(recs))
    print("  %d alumni rows written with source %r" % (len(new), SRC))
    if "identified" in out:
        print("  could not be matched to a person at the institution the shortlist assigns: "
              "%d of %d" % (int((out.identified == False).sum()), len(out)))  # noqa: E712
    if "eligibility" in out:
        print("  eligibility for an external undergraduate needing a visa: %s"
              % ", ".join("%s %d" % (k, v) for k, v in
                          out.eligibility.fillna("not read").value_counts().items()))
    print("  grades with evidence: %s"
          % ", ".join("%s %d" % (c[4:], int(out["had_" + c[4:]].sum()))
                      for c in ("had_credit", "had_celebrate", "had_curiosity", "had_tone",
                                "had_interns", "had_time", "had_flags")))
    print("  grade VALUES stay in %s and are not written to results/"
          % (INTERIM / "p7e_profiles.csv"))
    print("  wrote %s and %s" % (INTERIM / "p7e_profiles.csv", RESULTS / "p7e_hand_read.csv"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
