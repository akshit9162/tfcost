# Where a coding assistant was used, and what it got wrong

Claude Code (Opus) wrote most of the code from design decisions made in conversation.
Each entry: what it did, what was wrong, how it was caught.

- 2026-12-01 · prices.py · Wrote columns a service lacks as untyped `NULL`, so Parquet files for
  different services had different column types and loading them together failed
  ("failed to cast column cache_engine from VARCHAR to NULL"). Caught by the first unit-test run;
  fixed by typing missing columns as `NULL::VARCHAR` and rewriting the cached files.
- 2026-12-01 · agent.py · Retried only on API errors (429/500/503), not on dropped connections.
  The pre-freeze smoke run (on a repo outside the eval set) died on its first model call with
  `RemoteProtocolError: Server disconnected`. Fixed before the freeze: network errors are
  retried with the same backoff and logged.
- 2026-12-01 · scripts/make_cases.py · Ran Infracost inside the same snapshot directory the agent
  reads, so Infracost's module cache (`.infracost/terraform_modules/...`) appeared in the agent's
  file listings. Seen in the pre-freeze smoke run's list_files output. Fixed: Infracost runs on a
  temporary copy; the polluted caches were deleted and the cases rebuilt.
- 2026-12-01 · repo.py / agent.py · A network error inside a tool (connection reset while fetching)
  ended the whole run. Fixed before the freeze: fetches retry 3 times, and any tool exception is
  returned to the model as an error result instead of crashing the run.
- 2026-12-01 · tools.py · Wrote `query_prices` so it recorded a region and closed the old
  connection before the new one existed. This is the Phase 2 bug: one failed download poisoned
  every later query for that region (63 AttributeErrors in v1). It was in the frozen v1 code,
  not planted; the v1 logs exposed it. Fixed in c1f5623 with a regression test.
- 2026-12-02 · agent.py · The tool dispatcher used `getattr(tools, name)` on whatever name the
  model sent, so a model could call private methods such as `_resolve`. Noticed while moving the
  loop onto the provider interface; fixed by allowing only declared tool names (5d865e0).
- 2026-12-01 · model choice · The assistant first defaulted to `gemini-2.5-flash` from memory;
  listing the API's models showed newer ones, and a probe showed 2.5 Flash rejected the tool
  schema (400) while 3.x models accepted it.
- 2026-12-01 · eval budget · The assistant did not check the free tier's daily request limit
  before the first eval; v1 hit 500 requests/day after 22 of 29 cases.
- 2026-12-02 · README.md · The run example used a full commit SHA the assistant made up from the
  first 12 characters it had seen. Caught by checking it against cases/cases.jsonl before release.
- 2026-12-03 · agent.py (v4) · The assistant wrote the NAT-count rule without the module's
  `enable_nat_gateway` condition. The v4 scorecard caught it: nlb-complete and valkey-replication
  priced three NAT gateways that are never deployed (+1345% and +529%). Fixed in v5.
- 2026-12-03 · agent.py (v4) · The assistant expected a prompt rule to make the model price RDS
  Extended Support. The model overrode it in every run ("Extended support is not billed because
  engine version is 8.0"). Dropped in v5; facts the model disputes need to live in code or data.
