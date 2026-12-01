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
