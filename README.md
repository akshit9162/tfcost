# tfcost

An agent that prices the AWS infrastructure a Terraform repository deploys.

**Video walkthrough (3 min):** https://www.loom.com/share/e3f1bb6fc66f4124b68ee5a83ea50448  
**Design doc:** [docs/DESIGN.md](docs/DESIGN.md)

## Outcome

Given a public GitHub repository (pinned to a commit) that contains Terraform, return the
monthly on-demand AWS cost of what it deploys, line by line with the price-list SKU and unit
price for each line and every assumption it made, with a total within 5% of Infracost's
estimate for the same commit.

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
