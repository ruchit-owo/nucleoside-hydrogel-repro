"""Run steps 1b-2 to the end after a candidate rebuild (v2 topics added 18 Nov 2026):

  pi_check (new candidates only) -> build_pi_universe -> p2a counts (new IDs only) -> preliminary scores
  -> p2c citation guard (pool members not yet checked) -> final preliminary scores

Each collection step is resumable and tracks progress by ID. When the daily OpenAlex budget runs out it waits
for the reset (00:05 UTC) and carries on. If the user's API key appears while waiting keyless, it resumes within
5 minutes."""
import datetime as dt
import time

import build_pi_universe
import p2a_aggregates
import p2c_citeguard
import p2_scores
import pi_check
from config import openalex_key


def seconds_to_next_reset(margin_min=5):
    now = dt.datetime.now(dt.timezone.utc)
    nxt = (now + dt.timedelta(days=1)).replace(hour=0, minute=margin_min, second=0, microsecond=0)
    return (nxt - now).total_seconds()


def until_done(step):
    while True:
        had_key = bool(openalex_key())
        if step():
            return
        deadline = time.time() + seconds_to_next_reset()
        print(f"waiting up to {(deadline - time.time()) / 3600:.1f} h for the budget reset", flush=True)
        while time.time() < deadline:
            time.sleep(300)
            if openalex_key() and not had_key:
                print("API key found: resuming now", flush=True)
                break


until_done(pi_check.main)
build_pi_universe.main()
until_done(p2a_aggregates.main)
p2_scores.main()
until_done(p2c_citeguard.main)
p2_scores.main()
print("step 2 complete", flush=True)
