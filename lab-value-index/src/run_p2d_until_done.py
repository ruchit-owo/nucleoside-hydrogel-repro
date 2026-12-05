"""Finish the P2 integrity and robustness checks over several daily OpenAlex budgets, then re-score.

  p2c citation guard (new pool entrants) -> p2d integrity checks (whole pool) -> p2_scores
  -> p2e CIDRE null model (no API calls) -> p2f quality robustness (sampled PIs)
  -> p2g journal capture (one call per distinct main journal) -> p2_scores
  -> the same again, for PIs that entered the pool after re-scoring

Every collection step is resumable by PI key. When the daily budget runs out the runner waits for the reset
(00:05 UTC) and carries on; if the computer sleeps through the reset, it resumes when it wakes.
Usage: python src/run_p2d_until_done.py   (log: logs/p2d_overnight.log)
"""
import datetime as dt
import time

import p2_scores
import p2c_citeguard
import p2d_integrity
import p2e_cidre
import p2f_quality_robustness
import p2g_venue_capture
import p2h_positive_control

P2D = ["--cocorr-n", "100000", "--moved-n", "100000", "--reserve", "40"]
P2F = ["--n-top", "400", "--n-ctrl", "400", "--reserve", "40"]
P2G = ["--reserve", "40"]


def next_reset(margin_min=10):
    """The next 00:10 UTC, as an absolute instant."""
    now = dt.datetime.now(dt.timezone.utc)
    if now.hour == 0 and now.minute < margin_min:
        return now.replace(minute=margin_min, second=0, microsecond=0)
    return (now + dt.timedelta(days=1)).replace(hour=0, minute=margin_min, second=0, microsecond=0)


def until_done(step, name=""):
    """Run step() over as many daily budgets as it needs. Compared against the wall clock on every wake, not against
    an offset computed once: a machine that sleeps through the reset resumes on waking, and a clock that jumps cannot
    end the wait early. A failed step always costs at least a minute, so a step that returns at once cannot spin."""
    while not step():
        target = next_reset()
        print(f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC: {name} waiting for the budget reset at "
              f"{target:%Y-%m-%d %H:%M} UTC", flush=True)
        while True:
            left = (target - dt.datetime.now(dt.timezone.utc)).total_seconds()
            if left <= 0:
                break
            time.sleep(min(300, max(60, left)))
        print(f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC: {name} resuming", flush=True)


def once(step, name):
    """A step that reports progress but need not finish in one budget (it is rerun on the next pass)."""
    try:
        step()
    except Exception as e:                 # a robustness probe must never block the integrity chain
        print(f"{name} failed: {e!r}", flush=True)


if __name__ == "__main__":
    for pass_no in (1, 2):
        print(f"=== pass {pass_no} ===", flush=True)
        until_done(p2c_citeguard.main, "p2c")
        until_done(lambda: p2d_integrity.main(P2D), "p2d")
        p2_scores.main()
        once(p2e_cidre.main, "p2e")                    # no API calls; needs p2d's citing-institution vectors
        once(lambda: p2f_quality_robustness.main(P2F), "p2f")
        once(lambda: p2g_venue_capture.main(P2G), "p2g")    # needs p2f's venue counts
        p2_scores.main()
        once(p2h_positive_control.main, "p2h")                 # no API calls; measures the flags against a label
    print("p2 checks complete", flush=True)
