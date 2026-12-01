# tfcost: an agent that prices Terraform, improved from its own logs

**Outcome (stated before any code, commit a47aa8a).** Given a public GitHub repository pinned to a
commit, return the monthly on-demand AWS cost of what its Terraform deploys, line by line with the
price-list SKU and unit price and every assumption made, with a total within 5% of Infracost's
estimate for the same commit.

Why this agent: estimating cloud cost from infrastructure code is a real task (Infracost is a company
built on it), it needs two kinds of retrieval (code from GitHub and the Terraform Registry, prices from
AWS), and it has an independent yardstick, so every run is graded by a number, not by my opinion.

## 1. Architecture

```
owner/repo@commit:path
   │
   ├─ fetch repo tarball (pinned) ──► local snapshot ◄── fetch_module (Terraform Registry → GitHub)
   │
   ├─ Gemini loop (≤ 40 turns) ── list_files / read_file ──► Terraform text (secrets redacted)
   │                           ── query_prices(region, SQL) ──► DuckDB `prices` (read-only)
   │                           ── submit_estimate(lines) ──► code looks up each SKU and multiplies
   │
   └─ output.json + runs/<id>/log.jsonl + log.md
```

The model decides *what* is deployed and *which SKU* prices it. Code does everything that has one
right answer: fetching, SQL execution, looking up the unit price, multiplying, summing.

## 2. Decisions

| Area | Chose | Rejected | Why |
|---|---|---|---|
| Model | Gemini 3.5 Flash-Lite (free tier) | Gemini 3.8 Flash; Claude/GPT via paid API | On 2026-12-01 a probe of 9 identical tool-calling requests to 3.8 Flash returned 6 errors (503 "high demand", 504 timeouts); 3/3 to 3.5 Flash-Lite answered in 1–2 s. Free tier is what a reviewer can run. Availability over capability, measured, not assumed. |
| Temperature | provider default | 0 | Gemini 3.8 Flash returned 503 on every request with temperature 0 (3/3) and succeeded without it. |
| Price retrieval | AWS Price List bulk CSV → on-demand rows only → Parquet → DuckDB | AWS Pricing API (`GetProducts`); live calls per lookup | Bulk files need no AWS account; the EC2 file for one region is 300 MB but 4 MB after trimming. One SQL table lets the model filter on any column. Snapshot is committed, so grades are reproducible. |
| Code retrieval | GitHub tarball at a pinned commit; registry modules resolved through the registry's download endpoint | `git clone`; the GitHub contents API | Tarballs need no auth and no rate-limited API calls; pinning makes every run read the same code. |
| Tool surface | 5 tools: list, read, fetch module, SQL, submit | A tool per resource type ("price_ec2", "price_rds"…) | Per-type tools would turn the agent into a hand-written Infracost. The point is that the model handles code it has not seen; SQL is general enough for any SKU. |
| Arithmetic | `submit_estimate` takes SKU + quantity; code multiplies | Model reports dollar amounts | Models make arithmetic slips; a wrong SKU is a reasoning error worth logging, a wrong product is noise. |
| Yardstick | Infracost CLI estimate at the same commit, ±5% | AWS Pricing Calculator (no API); my own hand pricing | Independent of my agent, deterministic (built twice, identical on all 29 cases), and covers usage-based items the same way (priced at $0). |

## 3. Privacy

- **What the model sees:** Terraform source and SQL query results (public price rows). Before any file
  text leaves the machine, `privacy.redact` replaces AWS key IDs, private keys, GitHub tokens and
  `password|secret|token|… = "literal"` values. Public repos still leak credentials; the brief says to
  treat data as a customer's, and the model never needs a secret to price infrastructure.
- **What the logs keep:** the same redacted text (redaction runs on every log event before it is
  written), tool inputs and outputs, token counts and timings. No API keys: the Gemini key is read
  from `.env`, which is git-ignored and never logged.
- **What never leaves the machine:** the price database, the full repository snapshot (only files the
  model asks for are sent), and the SQL engine. The model's SQL runs on a DuckDB connection with
  external access disabled and the configuration locked, so a query cannot read local files or reach
  the network (unit-tested with `read_csv('/etc/passwd')`).

## 4. Concurrency

- **Parallel:** evaluation runs cases on a thread pool (3 workers). Each run has its own DuckDB
  connection and its own log file, so runs share no mutable state.
- **Must not run twice:** downloading a price file or a repo snapshot. Both use a file lock plus a
  "complete" marker checked again after acquiring the lock, so two runs that need the same region wait
  for one download instead of writing the same file at once.
- **Shared limit:** model calls go through one rate limiter shared by all threads (10 requests/min by
  default), because the free-tier limit is per key, not per run.
- **Sequential within a run:** tool calls execute in the order the model asked for them; the model's
  next step depends on their results.

## 5. Error handling

- Provider errors 429/500/503/504 and dropped connections: retried with exponential backoff (5 s → 60 s,
  6 attempts), each retry logged as its own event so a slow run explains itself.
- Tool errors (bad path, SQL error, network failure while fetching a module) are returned to the model
  as `{"error": …}` so it can correct itself; they never crash the run.
- `submit_estimate` rejects unknown SKUs and returns the errors instead of accepting a partial estimate.
- Any unexpected exception still writes a `final` and `summary` event, so every run has an ending.

## 6. Tests

- Unit tests (9): SQL guard (one SELECT only), external access off, region validation, path escape,
  pricing comes from the SKU not the model, unknown SKU rejected, tiered pricing, redaction, version
  constraints.
- The evaluation set (29 public repos at pinned commits) is the integration test; `scripts/eval.py`
  grades every run against Infracost and writes a scorecard.

## 7. Phase 2: the bug the logs exposed

_To be written from the v1 logs: symptom, hypothesis, log lines that confirmed or killed it, fix,
fixes rejected, before/after on the same cases._

## 8. Phase 2: the feature the logs argued for

_To be written from `scripts/logstats.py v1`._

## 9. Where a coding assistant was used, and what it got wrong

Claude Code wrote most of the code from design decisions made in conversation. What it got wrong is
in ASSISTANT_LOG.md; the main items:
- Typed missing Parquet columns as `NULL`, which broke loading services together (caught by tests).
- Ran Infracost inside the agent's snapshot directory, so the agent saw Infracost's module cache
  (caught in the pre-freeze smoke run's file listing).
- Retried only API errors, not dropped connections, and let a tool's network error crash the run
  (caught in the pre-freeze smoke runs).
