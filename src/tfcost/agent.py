"""The agent loop: the model plans, reads Terraform, looks up prices, and submits an estimate."""

import json
import os
import time
import uuid
from pathlib import Path

from . import repo
from .providers import RateLimiter, make_chat
from .runlog import RunLog
from .tools import DECLARATIONS, ToolError, Tools

TOOL_NAMES = {d["name"] for d in DECLARATIONS}

def _load_dotenv() -> None:
    """Read KEY=value lines from the project's .env into the environment, without overriding."""
    env = Path(__file__).resolve().parents[2] / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and not key.startswith("#"):
                os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()
# "gemini-…" goes to the Gemini API, "google/gemini-…" (any id with a slash) to OpenRouter.
MODEL = os.environ.get("TFCOST_MODEL", "gemini-3.5-flash-lite")
MAX_TURNS = 40
RUNS = Path(os.environ.get("TFCOST_RUNS", Path(__file__).resolve().parents[2] / "runs"))

SYSTEM = """You estimate the monthly on-demand AWS cost of what a Terraform configuration deploys.

Work like this:
1. Before your first tool call, write a short plan in plain text.
2. Read the configuration under the directory you are given: resources, variables (defaults, *.tfvars,
   terraform.tfvars), locals, count and for_each, and every module it calls. Local module sources are
   paths relative to the calling file. Registry sources (namespace/name/provider) are fetched with
   fetch_module; read the module's code to see which resources it creates with the inputs passed to it.
3. Find the region from the provider block (resolving variables). If none is set, use us-east-1.
4. For each resource with a fixed monthly cost, find its SKU with query_prices, then submit_estimate.

Pricing conventions (match Infracost's defaults):
- A month is 730 hours. Resources that run continuously get quantity 730 in an hourly SKU.
- Price only fixed costs. Anything that depends on usage (requests, GB transferred or processed, S3
  storage, Lambda invocations, CloudWatch log ingestion, load balancer capacity units, NAT data
  processed, DynamoDB on-demand) goes in usage_based, not in lines. Do not invent usage numbers.
- A resource whose count resolves to 0 is not deployed; leave it out. Do not price data sources.
- EC2 instances: use product_family 'Compute Instance', tenancy 'Shared', capacity_status 'Used',
  pre_installed_sw 'NA', license_model 'No License required', operating_system 'Linux' unless the AMI or
  settings say otherwise. The root volume is priced separately as EBS storage (default 8 GB gp2 if not
  set); extra EBS volumes likewise. gp3 IOPS above 3000 and throughput above 125 MB/s are billed extra.
- Auto Scaling groups and EKS node groups: price desired capacity (or min size if desired is unset)
  instances of the launch template's or node group's instance type.
- RDS: instance hours for the engine and deployment option (Single-AZ or Multi-AZ), plus storage
  GB-months for the storage type (and provisioned IOPS if set).
- RDS Extended Support: an engine major version past AWS standard support is billed extra per vCPU-hour
  (quantity = the instance class's vCPUs x 730, not doubled for Multi-AZ). As of the price snapshot that
  includes RDS MySQL 5.7 and 8.0 and RDS PostgreSQL 11, 12 and 13. Those SKUs have no product_family:
  find them with price_description LIKE '%Extended Support for <engine> <major version> in Year 1%'.
- Load balancers, NAT gateways, EKS clusters, ElastiCache nodes: their hourly charge.
- Count what a module actually creates: evaluate the count or for_each expression in the module's code
  with the inputs passed to it. For example the VPC module creates one NAT gateway per private subnet
  (or per AZ with one_nat_gateway_per_az) unless single_nat_gateway = true.
- Check every SKU you choose: the WHERE clause must narrow to exactly the right row. If a query returns
  several candidate rows, look at the columns that differ and decide which one applies.

Use the Terraform resource address as the line's resource (e.g. module.vpc.aws_nat_gateway.this[0]).
State every assumption you make (unresolved variables, defaults you relied on) in assumptions."""


LIMITER = RateLimiter(float(os.environ.get("TFCOST_RPM", "10")))


def run(repo_name: str, ref: str, path: str = "", run_id: str | None = None) -> dict:
    run_id = run_id or time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    log = RunLog(RUNS, run_id)
    log.event("input", repo=repo_name, ref=ref, path=path, model=MODEL)
    totals = {"input": 0, "output": 0, "thinking": 0, "usd": None, "model_calls": 0, "tool_calls": 0}
    t0 = time.monotonic()
    result: dict = {"run_id": run_id, "status": "error"}
    try:
        t = time.monotonic()
        root, downloaded = repo.fetch_repo(repo_name, ref)
        log.event("retrieval", what="repo snapshot", repo=repo_name, ref=ref, downloaded=downloaded,
                  ms=int((time.monotonic() - t) * 1000))
        tools = Tools(root)
        start = "repo/" + path.strip("/") if path else "repo"
        tools._resolve(start)

        chat = make_chat(MODEL, SYSTEM, DECLARATIONS,
                         f"Estimate the monthly cost of the Terraform configuration in {start}.", LIMITER)

        for _turn in range(MAX_TURNS):
            t = time.monotonic()
            step = chat.step(log)
            for k in ("input", "output", "thinking"):
                totals[k] += step.usage[k]
            if step.usage.get("usd") is not None:  # the Gemini API reports no price; keep that as null, not $0
                totals["usd"] = (totals["usd"] or 0.0) + step.usage["usd"]
            totals["model_calls"] += 1
            log.event("model_call", usage=step.usage, ms=int((time.monotonic() - t) * 1000), text=step.text,
                      calls=[name for _id, name, _a in step.calls], retries=step.retries,
                      finish_reason=step.finish_reason)
            if not step.calls:
                chat.nudge("Continue with tool calls. Finish by calling submit_estimate.")
                continue
            results = []
            for call_id, name, args in step.calls:
                t = time.monotonic()
                try:
                    if name not in TOOL_NAMES:  # never dispatch to private methods like _resolve
                        raise ToolError(f"unknown tool {name}")
                    out = getattr(tools, name)(**args)
                except ToolError as e:
                    out = {"error": str(e)}
                except TypeError as e:
                    out = {"error": f"bad arguments: {e}"}
                except Exception as e:  # e.g. a network error while fetching a module
                    out = {"error": f"{type(e).__name__}: {e}"}
                totals["tool_calls"] += 1
                log.event("tool_call", name=name, args=args, output=out, ms=int((time.monotonic() - t) * 1000))
                results.append((call_id, name, out))
            chat.add_results(results)
            if tools.final:
                break

        if tools.final:
            result = {"run_id": run_id, "status": "ok", **tools.final}
        else:
            result = {"run_id": run_id, "status": "no_estimate", "error": f"no accepted estimate in {MAX_TURNS} turns"}
    except Exception as e:  # the log must say how the run ended, whatever happened
        result = {"run_id": run_id, "status": "error", "error": f"{type(e).__name__}: {e}"}
        log.event("error", error=result["error"])
    finally:
        log.event("final", output=result)
        totals["usd"] = None if totals["usd"] is None else round(totals["usd"], 4)
        log.event("summary", seconds=round(time.monotonic() - t0, 1), tokens=totals["input"] + totals["output"]
                  + totals["thinking"], **totals)
        log.close()
    (log.dir / "output.json").write_text(json.dumps(result, indent=2))
    return result
