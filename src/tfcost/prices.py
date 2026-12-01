"""AWS on-demand prices, fetched from the public Price List bulk API and kept as Parquet.

Each (service, region) price file is downloaded once, trimmed to on-demand rows and the
columns the agent needs, and written to data/prices/<service>/<region>.parquet. The agent
queries all of them through one DuckDB view, `prices`. A per-file lock makes concurrent runs
wait for a download in progress instead of starting a second one.
"""

import fcntl
import os
import tempfile
import urllib.request
from contextlib import contextmanager
from pathlib import Path

import duckdb

BULK = "https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/{service}/current/{region}/index.csv"
SERVICES = ("AmazonEC2", "AmazonRDS", "AWSELB", "AmazonEKS", "AmazonElastiCache", "AmazonDynamoDB")
DATA = Path(os.environ.get("TFCOST_DATA", Path(__file__).resolve().parents[2] / "data"))

# CSV header -> column name in the `prices` view. Headers a service lacks become NULL.
COLUMNS = {
    "SKU": "sku",
    "serviceCode": "service",
    "Region Code": "region",
    "Product Family": "product_family",
    "PriceDescription": "price_description",
    "Unit": "unit",
    "PricePerUnit": "price_per_unit",
    "StartingRange": "start_range",
    "EndingRange": "end_range",
    "usageType": "usage_type",
    "operation": "operation",
    "Instance Type": "instance_type",
    "InstanceType": "instance_type",
    "vCPU": "vcpu",
    "Memory": "memory",
    "Tenancy": "tenancy",
    "Operating System": "operating_system",
    "License Model": "license_model",
    "Pre Installed S/W": "pre_installed_sw",
    "CapacityStatus": "capacity_status",
    "Volume API Name": "volume_api_name",
    "Volume Type": "volume_type",
    "Storage Media": "storage_media",
    "Database Engine": "database_engine",
    "Database Edition": "database_edition",
    "Deployment Option": "deployment_option",
    "Cache Engine": "cache_engine",
    "Group": "group_name",
    "Group Description": "group_description",
    "Transfer Type": "transfer_type",
}
VIEW_COLUMNS = list(dict.fromkeys(COLUMNS.values()))


def parquet_path(service: str, region: str) -> Path:
    return DATA / "prices" / service / f"{region}.parquet"


@contextmanager
def _lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_suffix(".lock"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def ensure(service: str, region: str) -> tuple[Path, bool]:
    """Return the Parquet file for (service, region) and whether this call downloaded it."""
    out = parquet_path(service, region)
    if out.exists():
        return out, False
    with _lock(out):
        if out.exists():  # another run finished the download while we waited
            return out, False
        _download(service, region, out)
        return out, True


def _download(service: str, region: str, out: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = Path(tmp) / "index.csv"
        urllib.request.urlretrieve(BULK.format(service=service, region=region), csv_path)
        con = duckdb.connect()
        header = [r[0] for r in con.execute(
            "DESCRIBE SELECT * FROM read_csv(?, skip=5, header=true, all_varchar=true)", [str(csv_path)]).fetchall()]
        picks = {}
        for src, dst in COLUMNS.items():
            if src in header and dst not in picks:
                picks[dst] = f'"{src}"'
        select = []
        for col in VIEW_COLUMNS:
            expr = picks.get(col, "NULL::VARCHAR")
            if col == "price_per_unit":
                expr = f"TRY_CAST({expr} AS DOUBLE)"
            select.append(f"{expr} AS {col}")
        tmp_out = out.with_suffix(".tmp")
        con.execute(
            f"COPY (SELECT {', '.join(select)} FROM read_csv(?, skip=5, header=true, all_varchar=true) "
            f"WHERE TermType = 'OnDemand') TO '{tmp_out}' (FORMAT parquet, COMPRESSION zstd)",
            [str(csv_path)])
        con.close()
        tmp_out.rename(out)


def connect(regions: list[str]) -> tuple[duckdb.DuckDBPyConnection, list[str]]:
    """An in-memory connection holding a `prices` table for every service in the given regions.

    After loading, file and network access are switched off and the configuration is locked,
    so SQL from the model can read the table but cannot reach the filesystem or the web.
    Returns the connection and the (service/region) files this call had to download.
    """
    files, fetched = [], []
    for region in regions:
        for service in SERVICES:
            path, downloaded = ensure(service, region)
            files.append(str(path))
            if downloaded:
                fetched.append(f"{service}/{region}")
    con = duckdb.connect()
    listing = ", ".join(f"'{f}'" for f in files)
    con.execute(f"CREATE TABLE prices AS SELECT * FROM read_parquet([{listing}])")
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")
    return con, fetched


if __name__ == "__main__":
    import sys

    for r in sys.argv[1:] or ["us-east-1"]:
        for s in SERVICES:
            p, d = ensure(s, r)
            print(f"{'downloaded' if d else 'cached'} {p} ({p.stat().st_size // 1024} KB)")
