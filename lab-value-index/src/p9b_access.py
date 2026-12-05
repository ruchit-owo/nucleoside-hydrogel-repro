"""P9b: access. Which shortlisted labs can actually take an outside undergraduate, and how.

PLAN section 6 keeps access out of the role score on purpose: it is a yes/no plus notes, not
a pillar. This joins the hand-built programme table in `data/access_programmes.csv` to the P9
shortlist and gives every lab a route, a verdict and the nearest live deadline.

The programme table is hand-researched from official pages where they exist, dated, and
carries a source URL per row. Nothing here comes from OpenAlex, and nothing here is
automatic: when a deadline could only be found on an aggregator site the row says so, and
`verify` marks every verdict that rests on an unconfirmed date or an unclear eligibility rule.

Reads results/p9_shortlist_internship.csv and data/access_programmes.csv.
Writes results/p9b_access.csv and results/p9b_access_summary.txt.
"""
import datetime as dt
import pathlib
import sys

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
TABLE = ROOT / "data" / "access_programmes.csv"

TODAY = dt.date(2026, 11, 23)

# A route is live if it can still be applied to for summer 2027.
LIVE = {"open", "upcoming", "always_open"}
DEAD = {"closed", "likely_closed", "not_eligible"}


def load_programmes():
    p = pd.read_csv(TABLE)
    for c in ["countries", "institutions", "eligible_iisc", "status_2027", "deadline_2027",
              "dept_required"]:
        p[c] = p[c].fillna("") if c in p.columns else ""
    return p


def routes_for(row, progs):
    """Programmes whose scope covers this lab, country rows and institution rows alike."""
    out = []
    for p in progs.itertuples():
        if p.scope == "institution":
            if p.institutions and p.institutions.strip() == str(row.inst).strip():
                out.append(p)
        else:  # country scope; an empty country list means everywhere
            cs = [c.strip() for c in p.countries.split(";") if c.strip()]
            if not cs or str(row.country) in cs:
                out.append(p)
    return out


def usable_routes(rs):
    """Live, eligible, named programmes a lab can actually be approached through.

    `dept_required` is what the ETH case taught: a fellowship can be institution-wide in
    name and restricted to one department in practice. We hold no department per PI, so
    such a programme is never counted as a route - it is reported separately as something
    one email settles.
    """
    return [r for r in rs
            if r.eligible_iisc in ("yes", "check") and r.status_2027 in LIVE
            and not r.dept_required
            and r.programme != "Direct contact with PI funding"]


def verdict(rs):
    """One of four states, decided only by eligibility and status - never by the score."""
    usable = usable_routes(rs)
    if usable:
        return "programme route"
    blocked = [r for r in rs if r.status_2027 in DEAD]
    if any(r.status_2027 == "not_eligible" for r in blocked):
        return "direct contact only (ineligible for the programme)"
    if blocked:
        return "direct contact only (2027 round closed)"
    return "direct contact only"


def nearest_deadline(rs):
    ds = []
    for r in usable_routes(rs):
        if r.deadline_2027:
            try:
                ds.append(dt.date.fromisoformat(r.deadline_2027))
            except ValueError:
                continue
    ds = [d for d in ds if d >= TODAY]
    return min(ds).isoformat() if ds else ""


def build(short, progs):
    rows = []
    for lab in short.itertuples():
        rs = routes_for(lab, progs)
        named = [r for r in rs if r.programme != "Direct contact with PI funding"]
        usable = [r.programme for r in usable_routes(rs)]
        dept = [r.programme + " (needs a " + r.dept_required + " host)" for r in named
                if r.dept_required and r.eligible_iisc in ("yes", "check")
                and r.status_2027 in LIVE]
        rows.append({
            "display_name": lab.display_name,
            "inst": lab.inst,
            "country": lab.country,
            "tier": lab.tier,
            "stage": lab.stage,
            "intern_score": round(lab.intern_score, 1),
            "fit_share": round(lab.fit_share, 3),
            "access": verdict(rs),
            "live_routes": "; ".join(usable),
            "n_live_routes": len(usable),
            "routes_needing_dept_check": "; ".join(dept),
            "next_deadline": nearest_deadline(rs),
            "blocked_routes": "; ".join(r.programme for r in named
                                        if r.status_2027 in DEAD
                                        or r.eligible_iisc == "no"),
            "verify": "yes" if any(r.deadline_2027 == "unknown" or r.eligible_iisc == "check"
                                   for r in named
                                   if r.status_2027 in LIVE) else "",
            "watches": lab.watches if isinstance(lab.watches, str) else "",
            "pilot_enriched": lab.pilot_enriched,
        })
    return pd.DataFrame(rows)


def route_first(pool, progs):
    """Invert the search: for each live programme, who in the POOL is at that institution.

    A funded route with no shortlisted lab behind it is still a route. Caltech SURF is the
    case that forces this view: it is the one open US programme that takes international
    students, and no Caltech lab reached the shortlist.
    """
    lines = []
    for p in progs.itertuples():
        if p.scope != "institution" or p.status_2027 not in LIVE:
            continue
        if p.eligible_iisc == "no":
            continue
        g = pool[pool.inst.fillna("").str.strip() == p.institutions.strip()]
        if not len(g):
            continue
        lines.append("   %-44s pool=%2d shortlisted=%2d" % (p.programme[:44], len(g),
                                                            int(g.shortlist.sum())))
        extra = g[~g.shortlist].sort_values("intern_score", ascending=False).head(4)
        for r in extra.itertuples():
            lines.append("        not shortlisted: %-28s %s score %.0f fit %.2f"
                         % (r.display_name[:28], r.tier[0], r.intern_score, r.fit_share))
    return lines


def report(a, progs, out, pool=None):
    live = a[a.n_live_routes > 0]
    lines = [
        "P9b access: can these labs take an outside undergraduate, and how",
        "",
        "as of %s, for internships in summer 2027. %d shortlisted labs, %d programmes in "
        "the table." % (TODAY.isoformat(), len(a), len(progs)),
        "",
        "verdicts:",
    ]
    for v, n in a.access.value_counts().items():
        lines.append("   %-50s %4d" % (v, n))
    lines += [
        "",
        "labs with at least one live programme route: %d of %d (%.0f%%)"
        % (len(live), len(a), 100 * len(live) / len(a)),
        "   by country: %s" % live.country.value_counts().to_dict(),
        "   by route: %s" % pd.Series(
            [r for rs in live.live_routes for r in rs.split("; ") if r]).value_counts().to_dict(),
        "",
        "the programme table, by status:",
    ]
    for p in progs.sort_values(["status_2027", "deadline_2027"]).itertuples():
        lines.append("   %-44s %-14s elig=%-6s deadline=%s"
                     % (p.programme[:44], p.status_2027, p.eligible_iisc,
                        p.deadline_2027 or "-"))
    soon = a[a.next_deadline != ""].sort_values("next_deadline")
    lines += [
        "",
        "dated deadlines still ahead, soonest first:",
    ]
    for d, g in soon.groupby("next_deadline"):
        lines.append("   %s  %3d labs  %s" % (d, len(g), g.live_routes.iloc[0]))
    if pool is not None:
        lines += ["", "route first: who is at each live programme's institution, "
                      "shortlisted or not"]
        lines += route_first(pool, progs)
    lines += [
        "",
        "what this changes about the shortlist:",
        "   the 120 US labs are the largest block and have the weakest route, because the",
        "   standard US undergraduate research funding is restricted to US citizens and",
        "   permanent residents. Caltech SURF is the exception that takes international",
        "   students on campus.",
        "   every India-specific bilateral programme for summer 2027 has already closed:",
        "   Mitacs on 16 September, Khorana in early October, DAAD WISE in November, and",
        "   S.N. Bose, which also needs an IISc nomination earlier still.",
        "   so for most of this shortlist the route is a personal email to the PI, and the",
        "   index earns its keep by deciding whom to write to rather than by finding a form.",
        "",
        "every row in data/access_programmes.csv carries a source URL and the date it was",
        "checked. Rows marked verify=yes rest on an unconfirmed deadline or an eligibility",
        "rule that needs one email to settle. Re-check before acting on any of them.",
    ]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main():
    d = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
    short = d[d.shortlist].copy()
    progs = load_programmes()
    a = build(short, progs)
    a.sort_values(["n_live_routes", "intern_score"], ascending=False).to_csv(
        RESULTS / "p9b_access.csv", index=False)
    report(a, progs, RESULTS / "p9b_access_summary.txt", pool=d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
