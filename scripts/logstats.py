"""Read every run log for a label and answer the brief's four questions with numbers.

    uv run python scripts/logstats.py v1            # summary across all runs
    uv run python scripts/logstats.py v1 --case X   # per-resource diff for one case

1. Which step costs most (tokens, time)?
2. Which input type fails most?
3. Which retrievals repeat?
4. Which guards does the data need (tool errors, rejected submissions, empty results)?
"""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tfcost import repo  # noqa: E402


def load(label: str) -> tuple[list[dict], dict[str, list[dict]]]:
    cases = [json.loads(line) for line in (ROOT / "cases" / "cases.jsonl").read_text().splitlines()]
    logs = {}
    for c in cases:
        f = ROOT / "runs" / f"{label}-{c['id']}" / "log.jsonl"
        if f.exists():
            logs[c["id"]] = [json.loads(line) for line in f.read_text().splitlines()]
    return cases, logs


def results(label: str) -> dict[str, dict]:
    import csv
    f = ROOT / "results" / f"{label}.csv"
    return {r["case"]: r for r in csv.DictReader(open(f))} if f.exists() else {}


def input_features(case: dict) -> list[str]:
    root = repo.WORK / "repos" / case["repo"].replace("/", "__") / case["ref"]
    base = root / case["path"] if case["path"] else root
    text = "\n".join(p.read_text(errors="replace") for p in base.glob("*.tf"))
    feats = []
    if re.search(r'source\s*=\s*"(?!\.)[\w-]+/[\w-]+/aws', text):
        feats.append("registry-module")
    if re.search(r'source\s*=\s*"\.', text):
        feats.append("local-module")
    if re.search(r"\bcount\s*=", text):
        feats.append("count")
    if re.search(r"\bfor_each\s*=", text):
        feats.append("for_each")
    if list(base.glob("*.tfvars")):
        feats.append("tfvars")
    return feats or ["plain"]


def summary(label: str) -> None:
    cases, logs = load(label)
    res = results(label)
    by_id = {c["id"]: c for c in cases}

    print(f"## {label}: {len(logs)} runs\n")
    passed = sum(r["passed"] == "True" for r in res.values())
    print(f"passed {passed}/{len(res)}; statuses {dict(Counter(r['status'] for r in res.values()))}\n")

    # 1. cost by step
    tok = Counter()
    ms = Counter()
    calls = Counter()
    for evs in logs.values():
        for e in evs:
            if e["kind"] == "model_call":
                u = e["usage"]
                tok["model input"] += u["input"]
                tok["model output"] += u["output"]
                tok["model thinking"] += u["thinking"]
                ms["model_call"] += e["ms"]
                calls["model_call"] += 1
            elif e["kind"] == "tool_call":
                ms[f"tool:{e['name']}"] += e["ms"]
                calls[f"tool:{e['name']}"] += 1
                tok[f"tool output -> model ({e['name']}), chars"] += len(json.dumps(e["output"]))
            elif e["kind"] == "retry":
                calls["retry"] += 1
                ms["retry sleep"] += e["sleep_s"] * 1000
    print("### 1. Where the cost goes")
    for k, v in tok.most_common():
        print(f"  {k:52} {v:>12,}")
    for k, v in ms.most_common():
        print(f"  time {k:47} {v / 1000:>10,.0f} s  over {calls.get(k, calls.get(k.replace('time ', ''), 0))} calls")
    print()

    # 2. failures by input type
    print("### 2. Pass rate by input feature")
    feat_total, feat_pass = Counter(), Counter()
    for cid, r in res.items():
        for f in input_features(by_id[cid]):
            feat_total[f] += 1
            feat_pass[f] += r["passed"] == "True"
    for f, n in feat_total.most_common():
        print(f"  {f:20} {feat_pass[f]}/{n} pass")
    print()

    # 3. repeated retrievals
    print("### 3. Repeated retrievals")
    within = Counter()
    across = defaultdict(set)
    for cid, evs in logs.items():
        seen = Counter()
        for e in evs:
            if e["kind"] == "tool_call" and e["name"] != "submit_estimate":
                key = (e["name"], json.dumps(e["args"], sort_keys=True))
                seen[key] += 1
                across[key].add(cid)
        for key, n in seen.items():
            if n > 1:
                within[key[0]] += n - 1
    total_calls = Counter()
    for evs in logs.values():
        for e in evs:
            if e["kind"] == "tool_call":
                total_calls[e["name"]] += 1
    for name, n in total_calls.most_common():
        print(f"  {name:16} {n:>5} calls, {within[name]:>4} exact repeats within the same run")
    shared = sorted(((len(v), k) for k, v in across.items() if len(v) > 1), reverse=True)[:8]
    print("  most-shared identical calls across runs:")
    for n, (name, args) in shared:
        print(f"    {n:>2} runs  {name} {args[:110]}")
    print()

    # 4. guards
    print("### 4. Errors and rejections the data produced")
    errs = Counter()
    examples = {}
    for cid, evs in logs.items():
        for e in evs:
            if e["kind"] == "tool_call":
                out = e["output"]
                if isinstance(out, dict) and out.get("error"):
                    k = f"{e['name']}: {re.sub(r'[0-9a-f]{12,}|\\d+', '#', out['error'])[:90]}"
                    errs[k] += 1
                    examples.setdefault(k, f"{cid} step {e['step']}")
                elif e["name"] == "submit_estimate" and not out.get("accepted", True):
                    errs["submit_estimate rejected"] += 1
                    examples.setdefault("submit_estimate rejected", f"{cid} step {e['step']}")
                elif e["name"] == "query_prices" and out.get("rows") == []:
                    errs["query_prices returned 0 rows"] += 1
                    examples.setdefault("query_prices returned 0 rows", f"{cid} step {e['step']}")
            elif e["kind"] == "error":
                errs[f"run crashed: {e['error'][:80]}"] += 1
                examples.setdefault(f"run crashed: {e['error'][:80]}", cid)
    for k, n in errs.most_common():
        print(f"  {n:>4}  {k}   (e.g. {examples[k]})")


def flat(resources: list[dict], prefix="") -> dict[str, float]:
    out = {}
    for r in resources:
        out[r["name"]] = out.get(r["name"], 0) + r["monthly_usd"]
    return out


def norm(addr: str) -> str:
    return re.sub(r'\["?([^"\]]*)"?\]', r"[\1]", addr)


def diff_case(label: str, case_id: str) -> None:
    case = next(c for c in map(json.loads, (ROOT / "cases" / "cases.jsonl").read_text().splitlines())
                if c["id"] == case_id)
    out = json.loads((ROOT / "runs" / f"{label}-{case_id}" / "output.json").read_text())
    ref = {norm(k): v for k, v in flat(case["reference"]["resources"]).items()}
    got = defaultdict(float)
    for line in out.get("lines", []):
        got[norm(line["resource"])] += line["monthly_usd"]
    print(f"{case_id}: agent {out.get('total_monthly_usd')} vs reference {case['reference']['total_monthly_usd']}")
    for k in sorted(set(ref) | set(got)):
        a, b = got.get(k, 0.0), ref.get(k, 0.0)
        if abs(a - b) > 0.01:
            print(f"  {k:70} agent {a:>10.2f}  ref {b:>10.2f}  diff {a - b:>+10.2f}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("label")
    p.add_argument("--case")
    a = p.parse_args()
    diff_case(a.label, a.case) if a.case else summary(a.label)
