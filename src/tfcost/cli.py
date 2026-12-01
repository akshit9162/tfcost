"""tfcost OWNER/REPO@REF[:PATH] — price the Terraform at that commit and print the estimate."""

import argparse
import json
import re
import sys

from . import agent


def parse_target(target: str) -> tuple[str, str, str]:
    m = re.fullmatch(r"([\w.-]+/[\w.-]+)@([\w.-]+)(?::(.*))?", target)
    if not m:
        raise SystemExit("target must look like owner/repo@ref or owner/repo@ref:path/to/dir")
    return m.group(1), m.group(2), m.group(3) or ""


def main() -> None:
    p = argparse.ArgumentParser(prog="tfcost", description=__doc__)
    p.add_argument("target")
    p.add_argument("--json", action="store_true", help="print the raw JSON output")
    args = p.parse_args()
    repo, ref, path = parse_target(args.target)
    out = agent.run(repo, ref, path)
    if args.json:
        print(json.dumps(out, indent=2))
    elif out["status"] != "ok":
        print(f"{out['status']}: {out.get('error')}", file=sys.stderr)
    else:
        print(f"{'resource':58} {'quantity':>10} {'unit':>8} {'monthly USD':>12}")
        for line in out["lines"]:
            print(f"{line['resource'][:58]:58} {line['quantity']:>10g} {line['unit'][:8]:>8} {line['monthly_usd']:>12.2f}")
        print(f"{'TOTAL (' + out['region'] + ')':58} {'':>10} {'':>8} {out['total_monthly_usd']:>12.2f}")
        for u in out["usage_based"]:
            print(f"  usage-based, not priced: {u}")
        for a in out["assumptions"]:
            print(f"  assumption: {a}")
    print(f"log: runs/{out['run_id']}/log.md", file=sys.stderr)
    sys.exit(0 if out["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
