# Video script (target 3:00; hard limit is under 4:00)

Run it: `scripts/demo.sh` (Enter advances, nothing else shows on screen; read the lines below aloud, or rehearse with `DEMO_NOTES=1`). `DEMO_LIVE=0` replays a recorded run instead of a live one.

Screen: terminal on the left, `log.md` open in an editor on the right. Font large. Pre-run
everything below once so cached snapshots make the live parts fast; keep the recorded runs'
`log.md` files open in tabs as backup.

## 0:00–0:20 · Outcome
> "tfcost takes a public GitHub repo with Terraform, pinned to a commit, and returns the monthly AWS
> cost of what it deploys, every line tied to an AWS price-list SKU. The check is objective: the total
> must be within 5% of Infracost on the same commit. I stated that before writing code; it's the first
> commit."

Show: `git log --oneline | tail -2` (a47aa8a "State the outcome before building").

## 0:20–1:05 · Phase 1 reaching the outcome
```sh
uv run tfcost terraform-aws-modules/terraform-aws-rds@175da043429cbbe41c512f976105719f6d0e538c:examples/complete-postgres
```
> "It downloads the repo at that commit, reads the Terraform, fetches the registry modules it calls,
> and writes SQL against a local DuckDB table of AWS prices. Code, not the model, multiplies price by
> quantity."

Show the printed table and total next to the reference ($311.55). Scroll `log.md`: the plan, one
`read_file`, one `query_prices` with its SQL and rows, `submit_estimate`, tokens and seconds.
> "Every run writes this log: input, plan, each tool call with input and output, final output, time,
> tokens, dollars."

## 1:05–2:05 · The bug, before and after
> "I ran 29 public repos, frozen in a commit before the first run, and read the logs. Two runs never
> finished. logstats counted 63 price queries failing with AttributeError."

Show `runs/v1-learn-count/log.md`: step 18 `URLError: Connection reset by peer`, then step 20 onward
`AttributeError ... 'execute'` until the 40-turn limit.
> "One network blip while downloading a region's price file. The code recorded the region as loaded
> before the download succeeded, so every later query hit a missing connection. The re-run even found
> a second form: a failed second region closed the connection that was working."

Side by side, the injected-fault demo (same case, same forced failure):
```sh
# v1 code                                   # fixed code
runs/demo-before-fix/log.md                 runs/demo-after-fix/log.md
```
> "Before: stuck. After: the next query retries the download and the run finishes. The fix changes
> state only after the connection exists; I rejected retries alone, because they leave the same
> broken state once they run out."

Show the regression test passing: `uv run pytest -q -k poison`.

## 2:05–2:40 · The feature
> "The most common data problem in the logs: 70 of 263 price queries returned nothing, because the
> model guessed a value the column doesn't have, like volume_type 'gp2' when the table says 'General
> Purpose'. Now an empty result names the filter that matched nothing and lists the real values."

Show the hint from `v3-eks-managed-ng`: the model asked for `product_family = 'Management'`, the tool
said the only value is `Compute`, and the next query returned 40 rows.

## 2:25–2:40 · Did it help? (3 rounds per version)
> "Each version ran three times, because one round swings by up to five cases. The fix took broken
> queries to zero in every round. With the feature, the next query after an empty one finds prices
> 72% of the time instead of 46%, and the worst round with it beats the best round without it."

## 2:40–3:00 · What still fails
> "The pass rate stays around 14 of 29. These nine cases fail in all twelve rounds: reasoning errors,
> like counting what a module creates or treating VPC endpoints as free. I tried prompt rules for two
> of them; one was ignored, one helped only sometimes, so I didn't ship them. Next is moving those
> counts into code, and a held-out set of repos before tuning anything else."
