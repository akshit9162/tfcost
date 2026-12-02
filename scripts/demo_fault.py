"""Replay the v1 bug on demand: make the first price download fail, then run the agent.

    uv run python scripts/demo_fault.py <run id> [case id]      # default case: learn-count

In v1 a real connection reset did this by chance (runs v1-learn-count, v1-learn-variables,
v1-learn-eks). Injecting it makes the before/after repeatable: on the v1 commit every later
price query fails; on the fixed commit the next query retries the download.
"""

import json
import sys
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tfcost import agent, tools  # noqa: E402

real_connect = tools.prices.connect
state = {"failed": False}


def flaky_connect(regions):
    if not state["failed"]:
        state["failed"] = True
        raise urllib.error.URLError("[Errno 54] Connection reset by peer (injected)")
    return real_connect(regions)


tools.prices.connect = flaky_connect

run_id = sys.argv[1]
case_id = sys.argv[2] if len(sys.argv) > 2 else "learn-count"
case = next(c for c in map(json.loads, (ROOT / "cases" / "cases.jsonl").read_text().splitlines())
            if c["id"] == case_id)
out = agent.run(case["repo"], case["ref"], case["path"], run_id=run_id)
print(json.dumps({k: out.get(k) for k in ("status", "total_monthly_usd", "error")}),
      f"reference {case['reference']['total_monthly_usd']}")
print(f"log: runs/{run_id}/log.md")
