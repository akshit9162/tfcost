"""The agent loop: Gemini plans, reads Terraform, looks up prices, and submits an estimate."""

import json
import os
import threading
import time
import uuid
from pathlib import Path

from google import genai
from google.genai import errors, types

from . import repo
from .runlog import RunLog
from .tools import DECLARATIONS, ToolError, Tools

def _load_dotenv() -> None:
    """Read KEY=value lines from the project's .env into the environment, without overriding."""
    env = Path(__file__).resolve().parents[2] / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and not key.startswith("#"):
                os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()
MODEL = os.environ.get("TFCOST_MODEL", "gemini-3.5-flash-lite")
CALL_TIMEOUT_MS = 90_000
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
- Load balancers, NAT gateways, EKS clusters, ElastiCache nodes: their hourly charge.
- Check every SKU you choose: the WHERE clause must narrow to exactly the right row. If a query returns
  several candidate rows, look at the columns that differ and decide which one applies.

Use the Terraform resource address as the line's resource (e.g. module.vpc.aws_nat_gateway.this[0]).
State every assumption you make (unresolved variables, defaults you relied on) in assumptions."""


class RateLimiter:
    """Spaces model calls across threads to stay under the provider's requests-per-minute limit."""

    def __init__(self, rpm: float):
        self.interval = 60.0 / rpm
        self.lock = threading.Lock()
        self.next_at = 0.0

    def wait(self) -> None:
        with self.lock:
            now = time.monotonic()
            delay = max(0.0, self.next_at - now)
            self.next_at = max(now, self.next_at) + self.interval
        if delay:
            time.sleep(delay)


LIMITER = RateLimiter(float(os.environ.get("TFCOST_RPM", "10")))


def _retryable(e: Exception) -> str | None:
    """A short label if the error is worth retrying: rate limits, server errors, dropped connections."""
    if isinstance(e, errors.APIError):
        return str(e.code) if e.code in (429, 500, 503, 504) else None
    names = {cls.__name__ for cls in type(e).__mro__}  # the SDK's HTTP library raises *TransportError
    return type(e).__name__ if names & {"TransportError", "TimeoutException", "ConnectionError"} else None


def _call_model(client, contents, config, log: RunLog) -> tuple[types.GenerateContentResponse, int]:
    for attempt in range(6):
        LIMITER.wait()
        try:
            return client.models.generate_content(model=MODEL, contents=contents, config=config), attempt
        except Exception as e:
            label = _retryable(e)
            if label is None or attempt == 5:
                raise
            backoff = min(60, 5 * 2 ** attempt)
            log.event("retry", error=label, attempt=attempt + 1, sleep_s=backoff)
            time.sleep(backoff)
    raise RuntimeError("unreachable")


def run(repo_name: str, ref: str, path: str = "", run_id: str | None = None) -> dict:
    run_id = run_id or time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    log = RunLog(RUNS, run_id)
    log.event("input", repo=repo_name, ref=ref, path=path, model=MODEL)
    totals = {"input": 0, "output": 0, "thinking": 0, "model_calls": 0, "tool_calls": 0}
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

        client = genai.Client()
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM,
            tools=[types.Tool(function_declarations=[
                types.FunctionDeclaration(name=d["name"], description=d["description"],
                                          parameters_json_schema=d["parameters"]) for d in DECLARATIONS])],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            http_options=types.HttpOptions(timeout=CALL_TIMEOUT_MS),
        )
        contents = [types.Content(role="user", parts=[types.Part.from_text(
            text=f"Estimate the monthly cost of the Terraform configuration in {start}.")])]

        for _turn in range(MAX_TURNS):
            t = time.monotonic()
            resp, retries = _call_model(client, contents, config, log)
            um = resp.usage_metadata
            usage = {"input": um.prompt_token_count or 0, "output": um.candidates_token_count or 0,
                     "thinking": um.thoughts_token_count or 0}
            for k in usage:
                totals[k] += usage[k]
            totals["model_calls"] += 1
            content = resp.candidates[0].content
            text = "".join(p.text for p in (content.parts or []) if p.text and not p.thought)
            calls = resp.function_calls or []
            log.event("model_call", usage=usage, ms=int((time.monotonic() - t) * 1000), text=text,
                      calls=[c.name for c in calls], retries=retries,
                      finish_reason=str(resp.candidates[0].finish_reason))
            contents.append(content)
            if not calls:
                contents.append(types.Content(role="user", parts=[types.Part.from_text(
                    text="Continue with tool calls. Finish by calling submit_estimate.")]))
                continue
            parts = []
            for c in calls:
                args = dict(c.args or {})
                t = time.monotonic()
                try:
                    out = getattr(tools, c.name)(**args)
                except ToolError as e:
                    out = {"error": str(e)}
                except TypeError as e:
                    out = {"error": f"bad arguments: {e}"}
                except Exception as e:  # e.g. a network error while fetching a module
                    out = {"error": f"{type(e).__name__}: {e}"}
                totals["tool_calls"] += 1
                log.event("tool_call", name=c.name, args=args, output=out, ms=int((time.monotonic() - t) * 1000))
                parts.append(types.Part.from_function_response(name=c.name, response={"result": out}))
            contents.append(types.Content(role="user", parts=parts))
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
        log.event("summary", seconds=round(time.monotonic() - t0, 1), tokens=totals["input"] + totals["output"]
                  + totals["thinking"], **totals)
        log.close()
    (log.dir / "output.json").write_text(json.dumps(result, indent=2))
    return result
