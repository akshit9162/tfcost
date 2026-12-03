# tfcost: an agent that prices Terraform, improved from its own logs

**Repository:** https://github.com/akshit9162/tfcost · **Video:** https://www.loom.com/share/e3f1bb6fc66f4124b68ee5a83ea50448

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
| Model | Gemini 3.5 Flash-Lite, called through OpenRouter for the final runs | Gemini 3.8 Flash; staying on the Gemini free tier | A probe of 9 tool-calling requests to 3.8 Flash on 2026-12-01 returned 6 errors (503 "high demand", 504); 3/3 to 3.5 Flash-Lite answered in 1–2 s. The free tier then capped v1 at 500 requests/day after 22 of 29 cases, and a firewall on my network intercepted TLS to Google. OpenRouter serves the same model; v1 was re-run on that route (v1r) so every comparison uses one model and one route. A full round of 29 cases costs about $0.60. |
| Temperature | provider default | 0 | Gemini 3.8 Flash returned 503 on every request with temperature 0 (3/3) and succeeded without it. |
| Price retrieval | AWS Price List bulk CSV → on-demand rows only → Parquet → DuckDB | AWS Pricing API (`GetProducts`); live calls per lookup | Bulk files need no AWS account; the EC2 file for one region is 300 MB but 4 MB after trimming. One SQL table lets the model filter on any column. Snapshot is committed, so grades are reproducible. |
| Code retrieval | GitHub tarball at a pinned commit; registry modules resolved through the registry's download endpoint | `git clone`; the GitHub contents API | Tarballs need no auth and no rate-limited API calls; pinning makes every run read the same code. |
| Tool surface | 5 tools: list, read, fetch module, SQL, submit | A tool per resource type ("price_ec2", "price_rds"…) | Per-type tools would turn the agent into a hand-written Infracost. The point is that the model handles code it has not seen; SQL is general enough for any SKU. |
| Arithmetic | `submit_estimate` takes SKU + quantity; code multiplies | Model reports dollar amounts | Models make arithmetic slips; a wrong SKU is a reasoning error worth logging, a wrong product is noise. |
| Yardstick | Infracost CLI estimate at the same commit, ±5% | AWS Pricing Calculator (no API); my own hand pricing | Independent of my agent, deterministic (built twice, identical on all 29 cases), and covers usage-based items the same way (priced at $0). |

## 3. Privacy

- **What the model sees:** Terraform source and SQL query results (public price rows). Before any file
  text leaves the machine, `privacy.redact` replaces AWS key IDs, private keys, GitHub tokens and
  `password|secret|token|… = "literal"` values. Across all runs it fired 104 times: real
  secrets (`password`, `auth_token`, `secret_key` in example code) and some harmless settings that
  match the name rule (`http_tokens = "required"`). Over-redacting is the safe direction: none of
  those settings changes the cost. Public repos still leak credentials; the brief says to
  treat data as a customer's, and the model never needs a secret to price infrastructure.
- **What the logs keep:** the same redacted text (redaction runs on every log event before it is
  written), tool inputs and outputs, token counts and timings. No API keys: the Gemini key is read
  from `.env`, which is git-ignored and never logged.
- **What never leaves the machine:** the price database, the full repository snapshot (only files the
  model asks for are sent), and the SQL engine. The model's SQL runs on a DuckDB connection with
  external access disabled and the configuration locked, so a query cannot read local files or reach
  the network (unit-tested with `read_csv('/etc/passwd')`).

- **Rejected:** sending the whole repository up front (simpler prompt, but ships every file whether it
  matters or not); masking resource names and amounts (the model needs them to price anything);
  a local model (keeps everything on the machine, but a reviewer would need a GPU, and small local
  models are unreliable at long tool-calling loops).

## 4. Concurrency

- **Parallel:** evaluation runs cases on a thread pool (3–4 workers); the three final rounds ran at the same time from separate git worktrees, each with its own price cache. Each run has its own DuckDB
  connection and its own log file, so runs share no mutable state.
- **Must not run twice:** downloading a price file or a repo snapshot. Both use a file lock plus a
  "complete" marker checked again after acquiring the lock, so two runs that need the same region wait
  for one download instead of writing the same file at once.
- **Shared limit:** model calls go through one rate limiter shared by all threads (10 requests/min by
  default), because the free-tier limit is per key, not per run.
- **Sequential within a run:** tool calls execute in the order the model asked for them; the model's
  next step depends on their results.

- **Rejected:** parallel tool calls inside a run (the model's next step depends on each result, and
  ordering bugs would hide in the logs); one DuckDB connection shared by all runs (sharing across
  threads needs locking, and a per-run connection costs about a second).

## 5. Error handling

- Provider errors 429/500/503/504 and dropped connections: retried with exponential backoff (5 s → 60 s,
  6 attempts), each retry logged as its own event so a slow run explains itself.
- Tool errors (bad path, SQL error, network failure while fetching a module) are returned to the model
  as `{"error": …}` so it can correct itself; they never crash the run.
- `submit_estimate` rejects unknown SKUs and returns the errors instead of accepting a partial estimate.
- Any unexpected exception still writes a `final` and `summary` event, so every run has an ending.
- What the retries did not cover: on 2026-12-01 a Sophos firewall on my network re-signed TLS traffic,
  so 23 of 29 runs in a round failed with "certificate is not trusted" after exhausting their retries.
  Backoff is right for blips, wrong for a certificate problem that lasts minutes; that round was
  discarded (kept in `results/v2-network-failed.*`) and re-run on a clean network. Certificate checks
  stayed on: turning them off would have sent the API key through whatever was intercepting.

- **Rejected:** ending the run on the first tool error (one bad path would waste every earlier step);
  silently skipping resources whose price lookup fails (the total would look right and be wrong).

## 6. Tests

- Unit tests (13): SQL guard (one SELECT only), external access off, region validation, path escape,
  pricing comes from the SKU not the model, unknown SKU rejected, tiered pricing, redaction, version
  constraints, the Phase 2 regression test, and three tests for the empty-result feature.
- The evaluation set (29 public repos at pinned commits) is the integration test; `scripts/eval.py`
  grades every run against Infracost and writes a scorecard.
- **Rejected:** mocking the model in tests (it would test my mock, not the agent); an LLM judge for
  the outcome (Infracost is deterministic and independent; a judge is neither).

## 7. Phase 2: the bug the logs exposed

**Symptom.** The v1 scorecard had two runs with no estimate after 40 turns (`learn-count`,
`learn-variables`). `scripts/logstats.py v1` counted 63 `query_prices` calls failing with
`AttributeError: 'NoneType' object has no attribute 'execute'`.

**Hypothesis 1: the model sends malformed SQL.** Killed: the same SQL shape succeeds in other runs,
and the error comes from Python, not from DuckDB (`SQL error:` prefix absent).

**Hypothesis 2: the connection is lost after a failed price download.** Every streak starts right
after one network error while downloading a region's price file:

```
v1-learn-count  step 18  query_prices us-east-2 → URLError: Connection reset by peer
v1-learn-count  step 20  query_prices us-east-2 → AttributeError: 'NoneType' ... 'execute'
                ... same error at every step to 40, then the 40-turn limit
v1-learn-eks    step 25 URLError → steps 27–31 AttributeError → step 33 asks another region,
                which happens to rebuild the connection, and the run recovers
```

Confirmed by the code: `query_prices` appended the region to `self.regions` and closed the old
connection *before* calling `prices.connect`. When the download raised, the region stayed marked
as loaded with no connection behind it. The re-run on OpenRouter (v1r, same frozen code) hit a
second form of it by chance: in `v1r-rds-mssql` a failed download for a second region (step 58)
had already closed the working connection, so even the region that worked before failed with
"Connection already closed!" for 12 calls.

**Fix (c1f5623).** Build the new connection first; swap it in and record the region only after it
exists. A regression test injects one failed download and checks the next query succeeds.

**Rejected.** (a) Retry the download: makes the failure rarer but leaves the state broken once
retries run out. (b) Catch `AttributeError` and reconnect: treats the symptom, and would have
missed the "already closed" variant. (c) Download every region up front: the region is unknown
until the Terraform is read, and it costs ~300 MB per region.

**After.** Over three rounds per version, queries broken by this bug went from 33 (v1r) to 0
(v2, v3), and runs ending with no estimate from 2 to 0 (v3). Real download failures still happen and
now recover on the next call (`v2-rds-mssql` step 40 reset → step 42 `rows=40`).
`scripts/demo_fault.py` injects the failure on demand, for a repeatable before and after.

## 8. Phase 2: the feature the logs argued for

**Evidence.** The most common data problem in v1 was a price query returning nothing: 70 of 263
queries. Grouping the filters in those queries showed why: one guessed value that the column does not
have (`volume_type = 'gp2'` where the table says `General Purpose`; `service = 'AmazonELB'` where
it says `AWSELB`). An empty result tells the model nothing, so it guessed again; the longest run of
consecutive empty queries in one run was 17 (v1r).

**Feature (5ac2591).** On an empty result, `query_prices` names each `column = 'value'` or `LIKE`
filter that matches no row in the region and lists the values that column does have. Before running
it, I replayed the 75 empty queries from the v1 logs through it: 65 got a named filter.

**Effect.** One round is not enough: the same code can score 12 one round and 17 the next. So each
version ran three times on the same 29 cases, model and route (`scripts/compare.py` builds this):

| per round, mean of 3 | v1r (before) | v2 (+ fix) | v3 (+ feature) |
|---|---|---|---|
| queries broken by the bug | 11 | 0 | 0 |
| empty price queries | 65 | 77 | 55 |
| next query returns rows after an empty one | 46% | 46% | 72% |
| mean / max run of consecutive empty queries | 2.11 / 17 | 1.98 / 27 | 1.36 / 6 |
| passed (within 5% of Infracost), each round | 15, 17, 12 | 12, 14, 14 | 15, 14, 14 |

Both changes do what they target: no v2 or v3 round has a broken query, and the worst v3 round
(67%) recovers from an empty query more often than the best earlier round (52%). Neither moves the
pass rate: it stays near 14/29
and swings by up to 5 between identical rounds. The per-case table explains why: 9 cases fail in all
12 rounds of all four versions, 8 of them by nearly the same amount every time. Those are reasoning errors, not
retrieval: counting what a module creates, VPC interface endpoints treated as usage-only (−$145 on
`vpc-complete`), RDS Extended Support never priced (−$163.52 per MySQL 8.0 instance).

**Trying to move the outcome (v4, v5).** I added two rules aimed at those errors and measured them the
same way. The NAT-gateway rule first left out `enable_nat_gateway`, and v4 priced three gateways that
`nlb-complete` and `valkey-replication` never deploy (+1345%, +529%); the corrected v5 still scored
14.3/29, because the model applied the count rule only some of the time. The Extended Support rule
did nothing: the model overrode it in every run ("Extended support is not billed because engine
version is 8.0"). A rule with no measured benefit does not ship, so the agent keeps v3's prompt. The
lesson for the next step: counts and dated facts the model disputes belong in code, not in the prompt,
and a held-out set of repositories is needed before tuning anything else on these 29.

## 9. Where a coding assistant was used, and what it got wrong

I used Claude Code throughout: it proposed options and wrote most of the code, and I directed the
work. I picked the agent from its shortlist, approved the design, set the rules (state the outcome
first, freeze v1 and the cases before any run, fix only a bug the logs showed), read the logs and
results, and decided which bug and feature to ship. Every mistake below is logged in
`ASSISTANT_LOG.md`. What it got wrong:

- **The Phase 2 bug itself.** It wrote `query_prices` to change state before the download succeeded.
- **Model choice from memory.** It defaulted to Gemini 2.5 Flash, which rejected the tool schema (400).
- **No quota check.** It started the first eval without checking the free tier's 500 requests/day.
- **Infracost's cache in the agent's input.** It ran Infracost inside the snapshot the agent reads.
- **Unsafe dispatch.** The loop would call any method name the model sent, including private ones.
- **A made-up commit SHA** in the README example, built from the 12 characters it had seen.
- **An incomplete rule (v4).** Its NAT-gateway rule left out `enable_nat_gateway`; the scorecard caught two
  cases it broke.
- **Parquet schema.** Missing columns typed as `NULL` broke loading services together (tests caught it).
