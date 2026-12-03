"""Compare agent versions over repeated rounds, so a change is judged against run-to-run noise.

    uv run python scripts/compare.py v1r=v1r,v1r-r2,v1r-r3 v2=v2,v2-r2,v2-r3 v3=... v5=...

Each argument is version=label,label,... where each label is one eval round (results/<label>.csv and
runs/<label>-<case>/log.jsonl). Prints, per version:
  - pass rate per round and its mean (the outcome)
  - runs with no estimate and price queries broken by the Phase 2 bug (the fix's target)
  - empty price queries and how the next query went (the feature's target)
and, per case, how many rounds passed it in each version.
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUG = ("'NoneType' object has no attribute 'execute'", "Connection already closed")


def rounds(label):
    rows = list(csv.DictReader((ROOT / "results" / f"{label}.csv").open()))
    return {r["case"]: r for r in rows}


def query_stats(run_ids):
    empty = followed = recovered = broken = 0
    streaks = []
    for rid in run_ids:
        path = ROOT / "runs" / rid / "log.jsonl"
        if not path.exists():
            continue
        qs = [e for e in map(json.loads, path.read_text().splitlines())
              if e["kind"] == "tool_call" and e["name"] == "query_prices"]
        run = 0
        for i, e in enumerate(qs):
            out = e["output"]
            if any(b in str(out.get("error", "")) for b in BUG):
                broken += 1
            is_empty = "rows" in out and not out["rows"]
            if is_empty:
                empty += 1
                run += 1
                if i + 1 < len(qs):
                    followed += 1
                    nxt = qs[i + 1]["output"]
                    recovered += bool(nxt.get("rows"))
            elif run:
                streaks.append(run)
                run = 0
        if run:
            streaks.append(run)
    return {"empty": empty, "next_ok": recovered / followed if followed else 0.0,
            "mean_streak": sum(streaks) / len(streaks) if streaks else 0.0,
            "max_streak": max(streaks, default=0), "broken": broken}


def main(specs):
    versions = {}
    for spec in specs:
        name, labels = spec.split("=")
        versions[name] = [l for l in labels.split(",") if (ROOT / "results" / f"{l}.csv").exists()]

    print("| version | rounds | passed per round | mean pass | no estimate | queries broken by the bug "
          "| empty queries / round | next query has rows | mean / max empty streak |")
    print("|---|---|---|---|---|---|---|---|---|")
    per_case = {}
    for name, labels in versions.items():
        data = [rounds(l) for l in labels]
        passed = [sum(r["passed"] == "True" for r in d.values()) for d in data]
        no_est = sum(r["status"] != "ok" for d in data for r in d.values())
        q = query_stats([r["run_id"] for d in data for r in d.values()])
        n = len(data)
        print(f"| {name} | {n} | {', '.join(map(str, passed))} | {sum(passed) / n:.1f}/29 | {no_est} | {q['broken']} "
              f"| {q['empty'] / n:.0f} | {q['next_ok']:.0%} | {q['mean_streak']:.2f} / {q['max_streak']} |")
        for d in data:
            for case, r in d.items():
                per_case.setdefault(case, {}).setdefault(name, []).append(r["passed"] == "True")

    print("\nper case: rounds passed / rounds run")
    names = list(versions)
    print(f"{'case':26}" + "".join(f"{n:>8}" for n in names))
    for case, by in per_case.items():
        cells = [f"{sum(by.get(n, []))}/{len(by.get(n, []))}" for n in names]
        print(f"{case:26}" + "".join(f"{c:>8}" for c in cells))


if __name__ == "__main__":
    main(sys.argv[1:])
