"""Step P2h: do the integrity flags fire where an outside study already found something?

Every check in P2 was built from a published method and tuned on our own distributions. None had been tested against
a case where someone else reached a conclusion first, so "141 PIs flagged" was a number without units.

Meho and Akl supply a labelled set. Using SciVal, Scopus and Web of Science over 2019-2023, they looked for
universities whose article output grew by more than 100% against a global average of 20%, and among those, the ones
whose first-authorship rate also fell by more than 15 percentage points. Fourteen universities met both conditions;
across them, authors publishing 40 or more articles a year rose from 23 in 2019 to 177 in 2023. They read the
first-authorship collapse as a possible sign of questionable authorship and affiliation practices, name a control
group of four universities, and frame the work as a starting point for discussion rather than a verdict
("Using bibliometrics to detect questionable authorship and affiliation practices and their impact on global research
metrics: A case study of 14 universities", Quantitative Science Studies 2025, doi:10.1162/qss_a_00339; covered by
Retraction Watch on 10 January 2025, which reports that none of the fourteen responded to a request for comment).

What this is and is not. It is an institution-level label from an outside study, used here to calibrate our own
checks: if our flags cannot separate these institutions from the study's own control group, they are not measuring
what we built them to measure. It is not a finding about any individual at any of these institutions, and nothing
here should be read as one. Our pool holds only the PIs these institutions have in our topics, so the sets are small
and are not a sample of the institutions as a whole.

One comparison is almost direct: `prolific_watch` fires above 40 papers in a calendar year, the same threshold Meho
and Akl use for hyperprolific authorship.

Coverage is reported beside every rate, because a flag defaults to False while its data is missing: the
same-institution, co-corresponding and retraction passes are collected over several daily budgets, so a 0% rate on a
check with 13% coverage is an absence of evidence, not evidence of absence.

Input : interim/pi_scores_prelim.parquet, interim/p2e_cidre.jsonl if present.
Output: results/p2h_control.txt (institution names only; no individuals).
Usage : python src/p2h_positive_control.py
"""
import json

import pandas as pd

from config import INTERIM, RESULTS

# the fourteen universities named in Meho and Akl (2025), spelled as OpenAlex spells them in our pool
LABELLED = ["Future University in Egypt", "Chandigarh University", "GLA University", "Lovely Professional University",
            "Saveetha University", "University of Petroleum and Energy Studies", "Al-Mustaqbal University",
            "Lebanese American University", "Imam Mohammad ibn Saud Islamic University", "King Khalid University",
            "King Saud University", "Prince Sattam Bin Abdulaziz University",
            "Princess Nourah bint Abdulrahman University", "Taif University"]
# their own control group
CONTROL = ["California Institute of Technology", "Massachusetts Institute of Technology", "Princeton University",
           "University of California, Berkeley"]

# the six the screen actually excludes on, then the checks it only reports
HARD = ["flag_cite_ring", "flag_inst_cite", "flag_subgroup", "flag_salami", "flag_hyperprolific", "flag_merged"]
WATCH = ["prolific_watch", "subgroup_watch", "inst_cite_watch", "inst_level_watch", "long_span_watch",
         "flag_retraction", "flag_cidre"]
# the column each check needs before its flag means anything
NEEDS = {"flag_cite_ring": "cite_conc", "flag_inst_cite": "colleague_cite", "inst_cite_watch": "colleague_cite",
         "inst_level_watch": "colleague_cite", "flag_subgroup": "partner_share", "subgroup_watch": "partner_share",
         "flag_retraction": "n_retracted", "prolific_watch": "max_works_year", "flag_cidre": "flag_cidre"}


def rate(d, c):
    """Fire rate and coverage for one check over one group of PIs."""
    if c not in d.columns or d.empty:
        return None
    need = NEEDS.get(c)
    cov = d[need].notna().mean() if need and need in d.columns else 1.0
    f = d[c].fillna(False).astype(bool)
    return f.mean(), int(f.sum()), cov


def table(groups):
    """One row per check, one column per group."""
    out = [f"{'check':<20}" + "".join(f"{n:>26}" for n in groups),
           f"{'':<20}" + "".join(f"{'fires (n)   data for':>26}" for _ in groups)]
    for c in HARD + WATCH:
        cells = ""
        for d in groups.values():
            r = rate(d, c)
            cells += f"{'-':>26}" if r is None else f"{r[0]:>12.1%} ({r[1]:<3}) {r[2]:>6.0%}"
        out.append(f"{c:<20}" + cells)
    cells = ""
    for d in groups.values():
        cells += f"{'-':>26}" if d.empty else f"{d.screen_ok.mean():>12.1%} ({int(d.screen_ok.sum()):<3})       "
    out.append(f"{'passes the screen':<20}" + cells)
    return out


def main():
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet")
    try:
        rows = [json.loads(l) for l in (INTERIM / "p2e_cidre.jsonl").open(encoding="utf-8")]
        u["flag_cidre"] = u.key.map({r["key"]: r.get("flag_cidre") for r in rows})
    except FileNotFoundError:
        u["flag_cidre"] = None
    m = u[u.evidence == "measured"]
    pos, ctl = m[m.inst.isin(LABELLED)], m[m.inst.isin(CONTROL)]
    rest = m[~m.inst.isin(LABELLED) & ~m.inst.isin(CONTROL)]

    lines = ["P2h: the integrity flags against an externally labelled set",
             "",
             "Labelled set: the 14 universities named by Meho and Akl (Quantitative Science Studies 2025,",
             "doi:10.1162/qss_a_00339) for output growth over 100% together with a first-authorship decline over",
             "15 points, 2019-2023. Control set: the four universities that study uses as its own comparison group.",
             "An institution-level label from an outside study, used to calibrate our checks. Not a finding about",
             "any individual.",
             "",
             f"labelled: {len(pos)} measured PIs across {pos.inst.nunique()} of the 14 institutions; "
             f"control: {len(ctl)} across {ctl.inst.nunique()} of 4; rest of pool: {len(rest)}",
             ""]
    lines += table({"labelled": pos, "control": ctl, "rest of pool": rest})

    lines += ["", "per institution in the labelled set:"]
    for name in LABELLED:
        d = m[m.inst == name]
        if d.empty:
            lines.append(f"   {name:<46} not in the pool")
            continue
        hf = d[HARD].fillna(False).astype(bool).any(axis=1)
        lines.append(f"   {name:<46} n={len(d):<4} any hard flag {int(hf.sum()):<3} "
                     f"passes screen {int(d.screen_ok.sum()):<3}")

    # the verdict, with the coverage caveat in the same breath
    hp = pos[HARD].fillna(False).astype(bool).any(axis=1)
    hc = ctl[HARD].fillna(False).astype(bool).any(axis=1)
    thin = {c: f"{pos[NEEDS[c]].notna().mean():.0%}" for c in NEEDS
            if NEEDS[c] in pos.columns and pos[NEEDS[c]].notna().mean() < 0.80}
    lines += ["",
              f"verdict: any hard flag fires on {hp.mean():.1%} of the labelled set, {hc.mean():.1%} of the control "
              f"set and {rest[HARD].fillna(False).astype(bool).any(axis=1).mean():.1%} of the rest.",
              f"         the screen admits {pos.screen_ok.mean():.1%} of the labelled set against "
              f"{ctl.screen_ok.mean():.1%} of the control set."]
    if thin:
        lines += [f"         NOT yet interpretable for these checks, which have data for under 80% of the labelled "
                  f"PIs: {thin}.",
                  "         Until those passes finish, read a low rate there as missing data, not a clean result."]
    else:
        lines.append("         every check has data for 80%+ of the labelled PIs, so the rates above are comparable.")
    (RESULTS / "p2h_control.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return not thin


if __name__ == "__main__":
    main()
