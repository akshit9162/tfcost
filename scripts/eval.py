"""Run the agent on every case and grade it against Infracost.

    uv run python scripts/eval.py --label v1 [--workers 3] [--only id1,id2]

Writes runs/<label>-<case>/ (one log per run) and results/<label>.csv + results/<label>.md.
A case passes when the agent's total is within 5% of Infracost's.
"""

import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tfcost import agent  # noqa: E402

TOLERANCE = 0.05


def grade(case: dict, out: dict) -> dict:
    ref = case["reference"]["total_monthly_usd"]
    row = {"case": case["id"], "status": out["status"], "reference_usd": ref, "agent_usd": None,
           "error_pct": None, "passed": False, "run_id": out["run_id"], "error": out.get("error", "")}
    if out["status"] == "ok":
        got = out["total_monthly_usd"]
        row["agent_usd"] = got
        row["error_pct"] = round(100 * (got - ref) / ref, 1)
        row["passed"] = abs(got - ref) <= TOLERANCE * ref
    return row


def summary(run_dir: Path) -> dict:
    s = {}
    log = run_dir / "log.jsonl"
    if log.exists():
        for line in log.read_text().splitlines():
            e = json.loads(line)
            if e["kind"] == "summary":
                s = e
    return {"seconds": s.get("seconds"), "tokens": s.get("tokens"), "model_calls": s.get("model_calls"),
            "tool_calls": s.get("tool_calls")}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--label", required=True)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--only", default="")
    p.add_argument("--merge", action="store_true",
                   help="replace only the re-run cases' rows in an existing results/<label>.csv")
    args = p.parse_args()

    cases = [json.loads(line) for line in (ROOT / "cases" / "cases.jsonl").read_text().splitlines()]
    if args.only:
        wanted = set(args.only.split(","))
        cases = [c for c in cases if c["id"] in wanted]

    def one(case):
        run_id = f"{args.label}-{case['id']}"
        out = agent.run(case["repo"], case["ref"], case["path"], run_id=run_id)
        row = grade(case, out) | summary(agent.RUNS / run_id)
        mark = "PASS" if row["passed"] else "FAIL"
        print(f"{mark} {case['id']}: agent {row['agent_usd']} vs ref {row['reference_usd']} "
              f"({row['error_pct']}%) {row['status']} {row['error'][:80]}", flush=True)
        return row

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(one, cases))

    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    if args.merge and (out_dir / f"{args.label}.csv").exists():
        fresh = {r["case"]: r for r in rows}
        with open(out_dir / f"{args.label}.csv") as f:
            old = list(csv.DictReader(f))
        for r in old:  # csv gives strings; restore the types grade() produced
            r["passed"] = r["passed"] == "True"
        rows = [fresh.pop(r["case"], r) for r in old] + list(fresh.values())
    with open(out_dir / f"{args.label}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    passed = sum(r["passed"] for r in rows)
    lines = [f"# {args.label}: {passed}/{len(rows)} within {int(TOLERANCE * 100)}% of Infracost", "",
             "| case | status | reference $ | agent $ | error % | pass | seconds | tokens |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['case']} | {r['status']} | {r['reference_usd']} | {r['agent_usd']} | {r['error_pct']} "
                     f"| {'yes' if r['passed'] else 'no'} | {r['seconds']} | {r['tokens']} |")
    (out_dir / f"{args.label}.md").write_text("\n".join(lines) + "\n")
    print(f"\n{passed}/{len(rows)} passed -> results/{args.label}.md")


if __name__ == "__main__":
    main()
