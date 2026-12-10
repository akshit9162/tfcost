# tfcost

An agent that prices the AWS infrastructure a Terraform repository deploys.

**Video walkthrough (3 min):** https://www.loom.com/share/e3f1bb6fc66f4124b68ee5a83ea50448  
**Design doc:** [docs/DESIGN.md](docs/DESIGN.md)

## Outcome

Given a public GitHub repository (pinned to a commit) that contains Terraform, return the
monthly on-demand AWS cost of what it deploys, line by line with the price-list SKU and unit
price for each line and every assumption it made, with a total within 5% of Infracost's
estimate for the same commit.

```text
$ uv run tfcost terraform-aws-modules/terraform-aws-rds@175da04...:examples/complete-postgres
# final output from runs/v3-rds-postgres/log.md, trimmed
  "region": "eu-west-1",
  "lines": [
    { "resource": "module.db.aws_db_instance.this[0]",
      "description": "RDS db.t4g.large Multi-AZ instance hour running PostgreSQL",
      "sku": "D3GJ9ASCGFFZ3RFZ", "unit_price": 0.277, "quantity": 730.0, "monthly_usd": 202.21 },
    ...
  ],
  "total_monthly_usd": 310.55,          # Infracost at the same commit: 311.55
  "assumptions": [ "Region is eu-west-1 for module.db, module.db_default, module.db_disabled, ...", ... ]
```

## Results

29 public repositories pinned to commits, Infracost's estimate as the reference, Gemini 3.5 Flash-Lite through
OpenRouter. Each version ran three rounds on the same cases ([full write-up](docs/DESIGN.md)):

| Within 5% of Infracost, per round | v1r | v2 (+ bug fix) | v3 (+ feature, shipped) |
|---|---|---|---|
| Passed of 29 | 15, 17, 12 | 12, 14, 14 | 15, 14, 14 |
| Queries broken by the bug | 11 | 0 | 0 |
| Next price query returns rows after an empty one | 46% | 46% | 72% |

Where this is thin:
- **About half the cases pass.** The pass rate stays near 14/29 and swings by up to 5 between identical rounds.
- **9 cases fail in every round of every version,** 8 by nearly the same amount: reasoning errors, not
  retrieval. VPC interface endpoints treated as usage-only (−$145 on `vpc-complete`); RDS Extended Support
  never priced (−$163.52 per MySQL 8.0 instance).
- **Prompt rules didn't fix them.** v4's NAT-gateway rule broke two cases; v5 still scored 14.3/29, and the model
  overrode the Extended Support rule in every run. v3's prompt ships.
- **All 29 cases were used to tune.** A held-out set of repositories is needed before tuning further.
- **On-demand prices only;** usage-based items are priced at $0, as Infracost does.

### Tested on

| | |
|---|---|
| Model | Gemini 3.5 Flash-Lite via OpenRouter (final runs); about $0.60 per round of 29 cases |
| Prices | AWS Price List snapshot committed in `data/prices/` |
| Dates | runs from 1 to 3 December 2026 |

## Run it

Needs [uv](https://docs.astral.sh/uv/) and a model key: a Gemini API key from
https://aistudio.google.com/apikey, or an OpenRouter key (the evaluation used
`TFCOST_MODEL=google/gemini-3.5-flash-lite` through OpenRouter).

```sh
git clone https://github.com/akshit9162/tfcost && cd tfcost
echo "GEMINI_API_KEY=your-key" > .env      # or: printf 'OPENROUTER_API_KEY=...\nTFCOST_MODEL=google/gemini-3.5-flash-lite\n' > .env
uv run tfcost terraform-aws-modules/terraform-aws-rds@175da043429cbbe41c512f976105719f6d0e538c:examples/complete-postgres
```

The estimate prints to the terminal; the full trail of the run is in `runs/<run id>/log.md`.

## How it works

1. **Retrieve the code.** The repository is downloaded as a tarball pinned to a commit; Terraform
   Registry modules it calls are fetched the same way when the agent asks for them.
2. **Retrieve prices.** AWS's public Price List bulk files are trimmed to on-demand rows and kept as
   Parquet (`data/prices/`, a snapshot is committed so results are reproducible). A region missing
   from the snapshot is downloaded on first use.
3. **Reason.** Gemini reads the Terraform (variables, count, modules), writes SQL against a
   read-only DuckDB table of prices to find each resource's SKU, and submits line items.
4. **Output.** Code, not the model, multiplies quantity by the SKU's price and sums the lines.

Every run writes `runs/<run id>/log.jsonl` and a readable `log.md`: the input, the model's plan,
every tool call with its input and output, the final output, and the time and tokens spent.

## Evaluate

```sh
uv run python scripts/eval.py --label v1     # runs every case in cases/cases.jsonl
```

Compare versions over repeated rounds (one round swings by several cases):

```sh
uv run python scripts/compare.py v1r=v1r,v1r-r2,v1r-r3 v3=v3,v3-r2,v3-r3
```

`cases/cases.jsonl` pins public repositories to commits, with Infracost's estimate as the
reference (`scripts/make_cases.py` built it; it never runs the agent). Results go to
`results/<label>.md`.

| Option | Default |
|---|---|
| `TFCOST_MODEL` | `gemini-3.5-flash-lite` (Gemini API); an id with a slash, e.g. `google/gemini-3.5-flash-lite`, goes to OpenRouter |
| `TFCOST_RPM` | `10` model calls per minute, shared by parallel runs |

## Tests

```sh
uv run pytest
```
