"""The tools the model can call. Each returns a JSON-serialisable dict.

Paths the model sees are virtual: `repo/...` is the input repository at its pinned commit,
`modules/...` holds registry modules fetched during the run. Prices come only from the local
DuckDB table; the model's SQL runs on a connection with file and network access switched off.
"""

import posixpath
import re
from pathlib import Path

import duckdb

from . import prices, repo
from .privacy import redact

HOURS_PER_MONTH = 730
MAX_ROWS = 40
REGION_RE = re.compile(r"^[a-z]{2}(-gov)?-[a-z]+-\d$")


class ToolError(Exception):
    pass


class Tools:
    def __init__(self, repo_root: Path):
        self.repo_root = repo_root
        self.modules_root = repo.WORK / "repos"
        self.regions: list[str] = []
        self.con: duckdb.DuckDBPyConnection | None = None
        self.final: dict | None = None

    # -- paths -----------------------------------------------------------------
    def _resolve(self, vpath: str) -> Path:
        v = posixpath.normpath(vpath.strip().lstrip("/"))
        if v == "repo" or v.startswith("repo/"):
            base, rest = self.repo_root, v[len("repo"):].lstrip("/")
        elif v.startswith("modules/"):
            base, rest = self.modules_root, v[len("modules/"):]
        else:
            raise ToolError("paths start with repo/ or modules/")
        p = (base / rest).resolve()
        if not str(p).startswith(str(base.resolve())):
            raise ToolError("path escapes the snapshot")
        if not p.exists():
            raise ToolError(f"no such path: {vpath}")
        return p

    # -- tools -----------------------------------------------------------------
    def list_files(self, path: str = "repo") -> dict:
        base = self._resolve(path)
        if base.is_file():
            raise ToolError(f"{path} is a file; use read_file")
        files = repo.list_files(base)
        return {"path": path, "files": files[:300], "total": len(files)}

    def read_file(self, path: str) -> dict:
        p = self._resolve(path)
        if p.is_dir():
            raise ToolError(f"{path} is a directory; use list_files")
        return {"path": path, "content": redact(repo.read_file(p))}

    def fetch_module(self, source: str, version: str = "") -> dict:
        out = repo.fetch_registry_module(source, version or None)
        if "path" in out:
            out["path"] = "modules/" + str(Path(out["path"]).relative_to(self.modules_root))
        return out

    def query_prices(self, region: str, sql: str) -> dict:
        if not REGION_RE.match(region):
            raise ToolError(f"not an AWS region code: {region!r}")
        fetched = []
        if region not in self.regions:
            # Build the new connection first and change state only once it exists: if the download
            # fails, the next call retries it instead of finding a region marked loaded with no
            # connection behind it.
            con, fetched = prices.connect(self.regions + [region])
            if self.con:
                self.con.close()
            self.con = con
            self.regions.append(region)
        statements = duckdb.extract_statements(sql)
        if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
            raise ToolError("one SELECT statement only")
        try:
            cur = self.con.execute(sql)
        except duckdb.Error as e:
            raise ToolError(f"SQL error: {e}") from None
        cols = [d[0] for d in cur.description]
        rows = cur.fetchmany(MAX_ROWS + 1)
        out = {"columns": cols, "rows": [list(r) for r in rows[:MAX_ROWS]],
               "truncated": len(rows) > MAX_ROWS}
        if fetched:
            out["downloaded_price_files"] = fetched
        return out

    def submit_estimate(self, region: str, lines: list, usage_based: list | None = None,
                        assumptions: list | None = None) -> dict:
        """Price each line from its SKU. Errors are returned so the model can correct them."""
        if region not in self.regions:
            raise ToolError(f"query prices for {region} before submitting")
        priced, errors = [], []
        for i, line in enumerate(lines):
            sku = str(line.get("sku", ""))
            qty = float(line.get("quantity", 0))
            tiers = self.con.execute(
                "SELECT price_per_unit, unit, start_range, end_range, price_description FROM prices "
                "WHERE sku = ? AND region = ? ORDER BY TRY_CAST(start_range AS DOUBLE)", [sku, region]).fetchall()
            if not tiers:
                errors.append(f"line {i} ({line.get('resource')}): SKU {sku} not found in {region}")
                continue
            cost = _tiered_cost(qty, tiers)
            priced.append({
                "resource": line.get("resource"),
                "description": line.get("description"),
                "sku": sku,
                "unit": tiers[0][1],
                "unit_price": tiers[0][0] if len(tiers) == 1 else [t[0] for t in tiers],
                "price_description": tiers[0][4],
                "quantity": qty,
                "monthly_usd": round(cost, 4),
            })
        if errors:
            return {"accepted": False, "errors": errors}
        self.final = {
            "region": region,
            "lines": priced,
            "total_monthly_usd": round(sum(p["monthly_usd"] for p in priced), 2),
            "usage_based": usage_based or [],
            "assumptions": assumptions or [],
        }
        return {"accepted": True, "total_monthly_usd": self.final["total_monthly_usd"], "lines": len(priced)}


def _tiered_cost(qty: float, tiers: list) -> float:
    if len(tiers) == 1:
        return qty * tiers[0][0]
    cost, left = 0.0, qty
    for price, _unit, start, end, _desc in tiers:
        lo = float(start or 0)
        hi = float("inf") if end in (None, "Inf") else float(end)
        take = max(0.0, min(qty, hi) - lo)
        cost += take * price
        left -= take
        if left <= 0:
            break
    return cost


DECLARATIONS = [
    {
        "name": "list_files",
        "description": "List Terraform files (.tf, .tfvars, .tf.json) under a directory. "
                       "Paths start with repo/ (the input repository) or modules/ (fetched modules).",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string", "description": "Directory, e.g. repo/examples/complete"}},
            "required": ["path"]},
    },
    {
        "name": "read_file",
        "description": "Read one file. Secrets are redacted.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
    },
    {
        "name": "fetch_module",
        "description": "Download a Terraform Registry module (source like 'terraform-aws-modules/vpc/aws' "
                       "or with a '//subdir'). Returns the modules/ path to read it from.",
        "parameters": {"type": "object", "properties": {
            "source": {"type": "string"},
            "version": {"type": "string", "description": "Version constraint from the module block, if any"}},
            "required": ["source"]},
    },
    {
        "name": "query_prices",
        "description": "Run one read-only DuckDB SELECT over the `prices` table (AWS on-demand prices) for a "
                       "region. Columns: sku, service, region, product_family, price_description, unit, "
                       "price_per_unit (USD), start_range, end_range, usage_type, operation, instance_type, "
                       "vcpu, memory, tenancy, operating_system, license_model, pre_installed_sw, "
                       "capacity_status, volume_api_name, volume_type, storage_media, database_engine, "
                       "database_edition, deployment_option, cache_engine, group_name, group_description, "
                       "transfer_type. At most 40 rows are returned.",
        "parameters": {"type": "object", "properties": {
            "region": {"type": "string", "description": "AWS region code, e.g. us-east-1"},
            "sql": {"type": "string"}}, "required": ["region", "sql"]},
    },
    {
        "name": "submit_estimate",
        "description": "Submit the final estimate. Each line names a resource, the SKU that prices it and the "
                       "monthly quantity in the SKU's unit (e.g. 730 for an instance running all month, GB for "
                       "storage). The tool looks up the price and multiplies; do not compute cost yourself. "
                       "If it returns errors, fix them and submit again.",
        "parameters": {"type": "object", "properties": {
            "region": {"type": "string"},
            "lines": {"type": "array", "items": {"type": "object", "properties": {
                "resource": {"type": "string", "description": "Terraform address, e.g. module.db.aws_db_instance.this[0]"},
                "description": {"type": "string"},
                "sku": {"type": "string"},
                "quantity": {"type": "number"}},
                "required": ["resource", "description", "sku", "quantity"]}},
            "usage_based": {"type": "array", "items": {"type": "string"},
                            "description": "Resources or components whose cost depends on usage; priced at $0"},
            "assumptions": {"type": "array", "items": {"type": "string"}}},
            "required": ["region", "lines"]},
    },
]
