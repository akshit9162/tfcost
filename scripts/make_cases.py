"""Build the evaluation set: pin each candidate to a commit and record Infracost's estimate.

    uv run python scripts/make_cases.py            # writes cases/cases.jsonl + cases/infracost/*.json

Candidates are chosen by hand (CANDIDATES below). A candidate is kept only if Infracost can
price it and finds a non-zero fixed monthly cost; the reason for every dropped one is printed.
This script never runs the agent, so the cases cannot be tuned to its results.
"""

import json
import shutil
import subprocess
import tempfile
import time
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tfcost import repo  # noqa: E402

# (case id, repo, path inside the repo)
CANDIDATES = [
    ("infracost-example", "infracost/example-terraform", "aws"),
    ("ec2-complete", "terraform-aws-modules/terraform-aws-ec2-instance", "examples/complete"),
    ("rds-postgres", "terraform-aws-modules/terraform-aws-rds", "examples/complete-postgres"),
    ("rds-mysql", "terraform-aws-modules/terraform-aws-rds", "examples/complete-mysql"),
    ("rds-mssql", "terraform-aws-modules/terraform-aws-rds", "examples/complete-mssql"),
    ("rds-replica-postgres", "terraform-aws-modules/terraform-aws-rds", "examples/replica-postgres"),
    ("vpc-complete", "terraform-aws-modules/terraform-aws-vpc", "examples/complete"),
    ("vpc-simple", "terraform-aws-modules/terraform-aws-vpc", "examples/simple"),
    ("alb-complete", "terraform-aws-modules/terraform-aws-alb", "examples/complete-alb"),
    ("nlb-complete", "terraform-aws-modules/terraform-aws-alb", "examples/complete-nlb"),
    ("eks-managed-ng", "terraform-aws-modules/terraform-aws-eks", "examples/eks-managed-node-group"),
    ("eks-self-managed-ng", "terraform-aws-modules/terraform-aws-eks", "examples/self-managed-node-group"),
    ("redis-cluster", "terraform-aws-modules/terraform-aws-elasticache", "examples/redis-cluster"),
    ("memcached-cluster", "terraform-aws-modules/terraform-aws-elasticache", "examples/memcached-cluster"),
    ("redis-replication", "terraform-aws-modules/terraform-aws-elasticache", "examples/redis-replication-group"),
    ("asg-complete", "terraform-aws-modules/terraform-aws-autoscaling", "examples/complete"),
    ("dynamodb-basic", "terraform-aws-modules/terraform-aws-dynamodb-table", "examples/basic"),
    ("dynamodb-autoscaling", "terraform-aws-modules/terraform-aws-dynamodb-table", "examples/autoscaling"),
    ("aurora-postgres", "terraform-aws-modules/terraform-aws-rds-aurora", "examples/postgresql"),
    ("aurora-multi-az", "terraform-aws-modules/terraform-aws-rds-aurora", "examples/multi-az"),
    ("learn-eks", "hashicorp-education/learn-terraform-provision-eks-cluster", ""),
    ("learn-variables", "hashicorp-education/learn-terraform-variables", ""),
    ("learn-count", "hashicorp-education/learn-terraform-count", ""),
    ("learn-for-each", "hashicorp-education/learn-terraform-for-each", ""),
    ("learn-rds", "hashicorp-education/learn-terraform-rds", ""),
    ("learn-asg", "hashicorp-education/learn-terraform-aws-asg", ""),
    ("learn-modules", "hashicorp-education/learn-terraform-modules-use", ""),
    ("cloudposse-ec2", "cloudposse/terraform-aws-ec2-instance", "examples/complete"),
    ("rds-enhanced-monitoring", "terraform-aws-modules/terraform-aws-rds", "examples/enhanced-monitoring"),
    ("valkey-replication", "terraform-aws-modules/terraform-aws-elasticache", "examples/valkey-replication-group"),
    ("aurora-mysql", "terraform-aws-modules/terraform-aws-rds-aurora", "examples/mysql"),
    ("aurora-autoscaling", "terraform-aws-modules/terraform-aws-rds-aurora", "examples/autoscaling"),
]


def head_sha(name: str) -> str:
    req = urllib.request.Request(f"https://api.github.com/repos/{name}/commits/HEAD",
                                 headers={"User-Agent": "tfcost", "Accept": "application/vnd.github.sha"})
    for attempt in range(4):
        try:
            return urllib.request.urlopen(req, timeout=30).read().decode().strip()
        except OSError:
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))


def pinned() -> dict[str, str]:
    """Commits already chosen for each repo, so rebuilding never moves a case to a newer commit."""
    path = ROOT / "cases" / "cases.jsonl"
    if not path.exists():
        return {}
    return {c["repo"]: c["ref"] for c in map(json.loads, path.read_text().splitlines())}


def resources(items: list) -> list[dict]:
    out = []
    for r in items or []:
        out.append({"name": r["name"], "monthly_usd": float(r.get("monthlyCost") or 0),
                    "components": [{"name": c["name"], "unit": c.get("unit"), "price": c.get("price"),
                                    "quantity": c.get("monthlyQuantity"), "monthly_usd": c.get("monthlyCost")}
                                   for c in r.get("costComponents") or []],
                    "subresources": resources(r.get("subresources"))})
    return out


def main() -> None:
    out_dir = ROOT / "cases"
    (out_dir / "infracost").mkdir(parents=True, exist_ok=True)
    kept = []
    pins = pinned()
    for case_id, name, path in CANDIDATES:
        sha = pins.get(name) or head_sha(name)
        pins[name] = sha
        root, _ = repo.fetch_repo(name, sha)
        with tempfile.TemporaryDirectory() as tmp:
            # Infracost writes a module cache (.infracost/) next to the code; keep it out of the
            # snapshot the agent reads by running on a copy.
            copy = Path(tmp) / "repo"
            shutil.copytree(root, copy)
            target = copy / path if path else copy
            proc = subprocess.run(["infracost", "breakdown", "--path", str(target), "--format", "json",
                                   "--log-level", "error", "--no-color"], capture_output=True, text=True)
        if proc.returncode != 0:
            print(f"DROP {case_id}: infracost failed: {proc.stderr.strip()[:200]}")
            continue
        raw = json.loads(proc.stdout)
        (out_dir / "infracost" / f"{case_id}.json").write_text(json.dumps(raw, indent=1))
        total = float(raw.get("totalMonthlyCost") or 0)
        if total <= 0:
            print(f"DROP {case_id}: Infracost finds no fixed monthly cost")
            continue
        project = raw["projects"][0]
        kept.append({
            "id": case_id, "repo": name, "ref": sha, "path": path,
            "reference": {
                "total_monthly_usd": round(total, 2),
                "resources": resources(project["breakdown"].get("resources")),
                "unsupported": project.get("summary", {}).get("unsupportedResourceCounts", {}),
                "infracost_version": raw.get("version"),
            },
        })
        print(f"KEEP {case_id}: ${total:,.2f}/month at {sha[:12]}")
    with open(out_dir / "cases.jsonl", "w") as f:
        for c in kept:
            f.write(json.dumps(c) + "\n")
    print(f"{len(kept)} cases written")


if __name__ == "__main__":
    main()
