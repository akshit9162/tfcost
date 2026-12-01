from pathlib import Path

import pytest

from tfcost.privacy import redact
from tfcost.repo import _pick_version
from tfcost.tools import ToolError, Tools, _tiered_cost


@pytest.fixture
def tools(tmp_path: Path) -> Tools:
    (tmp_path / "main.tf").write_text('resource "aws_instance" "a" { instance_type = "m5.large" }\n')
    return Tools(tmp_path)


def test_sql_guard_rejects_writes_and_file_reads(tools):
    with pytest.raises(ToolError):
        tools.query_prices("us-east-1", "DROP TABLE prices")
    with pytest.raises(ToolError):
        tools.query_prices("us-east-1", "SELECT 1; SELECT 2")


def test_external_access_disabled(tools):
    with pytest.raises(ToolError, match="SQL error"):
        tools.query_prices("us-east-1", "SELECT * FROM read_csv('/etc/passwd')")


def test_rejects_bad_region(tools):
    with pytest.raises(ToolError):
        tools.query_prices("us-east-1'; --", "SELECT 1")


def test_paths_cannot_escape(tools):
    with pytest.raises(ToolError):
        tools.read_file("repo/../../etc/passwd")
    with pytest.raises(ToolError):
        tools.read_file("/etc/passwd")
    assert "aws_instance" in tools.read_file("repo/main.tf")["content"]


def test_submit_prices_from_sku_not_from_model(tools):
    row = tools.query_prices("us-east-1", "SELECT sku, price_per_unit FROM prices WHERE instance_type='m5.large' "
                             "AND operating_system='Linux' AND tenancy='Shared' AND capacity_status='Used' "
                             "AND pre_installed_sw='NA' AND product_family='Compute Instance'")["rows"]
    assert len(row) == 1
    sku, price = row[0]
    out = tools.submit_estimate("us-east-1", [{"resource": "aws_instance.a", "description": "x", "sku": sku,
                                               "quantity": 730, "unit_price": 999}])
    assert out["accepted"]
    assert tools.final["total_monthly_usd"] == round(730 * price, 2)


def test_submit_unknown_sku_is_returned_as_error(tools):
    tools.query_prices("us-east-1", "SELECT 1")
    out = tools.submit_estimate("us-east-1", [{"resource": "r", "description": "x", "sku": "NOPE", "quantity": 1}])
    assert not out["accepted"] and "NOPE" in out["errors"][0]
    assert tools.final is None


def test_tiered_cost():
    tiers = [(0.09, "GB", "0", "10240", ""), (0.085, "GB", "10240", "51200", ""), (0.07, "GB", "51200", "Inf", "")]
    assert _tiered_cost(100, tiers) == pytest.approx(9.0)
    assert _tiered_cost(20480, tiers) == pytest.approx(10240 * 0.09 + 10240 * 0.085)


def test_redact():
    text = 'access_key = "AKIAABCDEFGHIJKLMNOP"\npassword = "hunter22"\nname = "ok"'
    out = redact(text)
    assert "AKIA" not in out and "hunter22" not in out and '"ok"' in out


def test_version_constraints():
    av = ["5.2.0", "5.1.3", "5.0.0", "4.9.9", "6.0.0-beta"]
    assert _pick_version(av, "~> 5.0") == "5.2.0"
    assert _pick_version(av, "~> 5.1.0") == "5.1.3"
    assert _pick_version(av, ">= 4.0, < 5.0") == "4.9.9"
    assert _pick_version(av, "5.0.0") == "5.0.0"
    assert _pick_version(av, None) == "5.2.0"


def test_failed_price_download_does_not_poison_later_queries(tools, monkeypatch):
    """v1 bug, seen in runs v1-learn-count, v1-learn-variables, v1-learn-eks: one connection reset
    while downloading a region's prices made every later query for that region fail with
    AttributeError, because the region was recorded before the download succeeded."""
    import urllib.error

    from tfcost import tools as tools_mod

    real_connect = tools_mod.prices.connect
    calls = {"n": 0}

    def flaky_connect(regions):
        calls["n"] += 1
        if calls["n"] == 1:
            raise urllib.error.URLError("[Errno 54] Connection reset by peer")
        return real_connect(regions)

    monkeypatch.setattr(tools_mod.prices, "connect", flaky_connect)
    with pytest.raises(urllib.error.URLError):
        tools.query_prices("us-east-1", "SELECT count(*) FROM prices")
    out = tools.query_prices("us-east-1", "SELECT count(*) FROM prices")
    assert out["rows"][0][0] > 0


def test_empty_result_names_the_filter_that_matches_nothing(tools):
    """Feature from v1 logs: 70 of 263 price queries returned 0 rows, most because one guessed
    value does not exist (volume_type = 'gp2' where the table says 'General Purpose';
    service = 'AmazonELB' where it says 'AWSELB')."""
    out = tools.query_prices("us-east-1", "SELECT sku FROM prices WHERE service = 'AmazonEC2' "
                             "AND product_family = 'Storage' AND volume_type = 'gp2'")
    assert out["rows"] == []
    hint = out["empty_result"]
    bad = {h["column"]: h for h in hint["filters_matching_nothing"]}
    assert set(bad) == {"volume_type"}
    assert "General Purpose" in bad["volume_type"]["existing_values"]


def test_empty_result_when_every_filter_matches_alone(tools):
    out = tools.query_prices("us-east-1", "SELECT sku FROM prices WHERE service = 'AWSELB' "
                             "AND instance_type = 'm5.large'")
    assert out["rows"] == []
    assert out["empty_result"]["filters_matching_nothing"] == []
    assert "combination" in out["empty_result"]["note"]


def test_non_empty_result_has_no_hint(tools):
    out = tools.query_prices("us-east-1", "SELECT DISTINCT service FROM prices")
    assert "empty_result" not in out
