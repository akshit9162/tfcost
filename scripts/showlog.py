"""Print one view of a run log, short enough to read on screen.

    uv run python scripts/showlog.py plan    <run id>
    uv run python scripts/showlog.py calls   <run id> [tool name] [max lines]
    uv run python scripts/showlog.py empty   <run id>     # first empty price query and its hint
    uv run python scripts/showlog.py summary <run id>
"""

import json
import sys
from collections import Counter
from pathlib import Path

RUNS = Path(__file__).resolve().parents[1] / "runs"


def events(run_id):
    return [json.loads(line) for line in (RUNS / run_id / "log.jsonl").read_text().splitlines()]


def short(x, n=90):
    s = x if isinstance(x, str) else json.dumps(x)
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1] + "…"


def result(out):
    if "error" in out:
        return "ERROR " + short(out["error"], 70)
    if "rows" in out:
        return f"rows={len(out['rows'])}" + ("  (empty_result hint)" if "empty_result" in out else "")
    if "accepted" in out:
        return f"accepted={out['accepted']} total=${out.get('total_monthly_usd')}"
    if "files" in out:
        return f"{out['total']} files"
    if "content" in out:
        return f"{len(out['content'])} chars"
    return short(out, 60)


def plan(ev):
    text = next(e["text"] for e in ev if e["kind"] == "model_call" and e.get("text"))
    print(text.strip())


def calls(ev, tool=None, limit=40):
    rows = [e for e in ev if e["kind"] == "tool_call" and (tool is None or e["name"] == tool)]
    for e in rows[:limit]:
        args = e["args"].get("region", "") + " " + short(e["args"].get("sql") or e["args"].get("path") or "", 60)
        print(f"step {e['step']:>3}  {e['name']:<15} {args:<66} → {result(e['output'])}")
    if len(rows) > limit:
        print(f"... {len(rows) - limit} more")
        tally = Counter(result(e["output"]).split(" (")[0] if "ERROR" in result(e["output"]) else "ok"
                        for e in rows[limit:])
        for k, n in tally.most_common():
            print(f"    {n:>3} × {k}")


def empty(ev):
    hits = [e for e in ev if e["kind"] == "tool_call" and "empty_result" in e["output"]]
    e = next((e for e in hits if e["output"]["empty_result"]["filters_matching_nothing"]), hits[0])
    print(f"step {e['step']}  query_prices  region={e['args']['region']}")
    print("SQL:", " ".join(e["args"]["sql"].split()))
    print("returned:", json.dumps(e["output"]["empty_result"], indent=2))
    nxt = next((x for x in ev if x["kind"] == "tool_call" and x["name"] == "query_prices" and x["step"] > e["step"]), None)
    if nxt:
        print(f"\nnext query (step {nxt['step']}):", " ".join(nxt["args"]["sql"].split()))
        print("→", result(nxt["output"]))


def summary(ev):
    f = next((e["output"] for e in ev if e["kind"] == "final"), {})
    s = next((e for e in ev if e["kind"] == "summary"), {})
    print(f"status {f.get('status')}   total ${f.get('total_monthly_usd')}   "
          f"{s.get('seconds')} s   {s.get('tokens')} tokens   {'$' + str(s['usd']) if s.get('usd') is not None else 'cost n/a'}   "
          f"{s.get('model_calls')} model calls, {s.get('tool_calls')} tool calls"
          + (f"\nerror: {f['error']}" if f.get("error") else ""))


if __name__ == "__main__":
    view, run_id, *rest = sys.argv[1:]
    ev = events(run_id)
    if view == "calls":
        calls(ev, (rest[0] or None) if rest else None, int(rest[1]) if len(rest) > 1 else 40)
    else:
        {"plan": plan, "empty": empty, "summary": summary}[view](ev)
