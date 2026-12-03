#!/usr/bin/env bash
# Video walkthrough: press Enter to advance (nothing is printed for it). Narration: docs/VIDEO_SCRIPT.md,
# or DEMO_NOTES=1 to show it on screen while rehearsing.
#   scripts/demo.sh            # live Phase 1 run (needs a model key in .env)
#   DEMO_LIVE=0 scripts/demo.sh  # replay a recorded run instead
set -uo pipefail
cd "$(dirname "$0")/.."

# Use the evaluation's route (OpenRouter) when its key is in .env, so the live run matches the logs.
if [ -z "${TFCOST_MODEL:-}" ] && grep -q '^OPENROUTER_API_KEY=' .env 2>/dev/null; then
  export TFCOST_MODEL=google/gemini-3.5-flash-lite
fi
CASE="terraform-aws-modules/terraform-aws-rds@175da043429cbbe41c512f976105719f6d0e538c:examples/complete-postgres"
show() { uv run --quiet python scripts/showlog.py "$@"; }
# Narration stays off screen for recording; DEMO_NOTES=1 shows it for a rehearsal.
say() { [ "${DEMO_NOTES:-0}" = 1 ] && printf '\n\033[2m  “%s”\033[0m\n' "$*"; return 0; }
title() { clear; printf '\033[1;36m%s\033[0m\n\n' "$*"; }
run() { printf '\033[1;32m$ %s\033[0m\n' "$*"; eval "$@"; }
next() { read -r -s _; }

# ---------------------------------------------------------------- 0:00 outcome
title "tfcost · the outcome, stated before any code"
sed -n '7,10p' README.md
echo
run "git log --oneline --reverse | head -2"
say "tfcost takes a public GitHub repo with Terraform, pinned to a commit, and returns the monthly AWS cost of what it deploys, every line tied to an AWS price-list SKU. The check is objective: within 5% of Infracost on the same commit. I stated that before writing code; it's the first commit."
next

# ---------------------------------------------------------------- 0:20 phase 1
title "Phase 1 · the agent reaching its outcome"
REPO=${CASE%%@*}; REST=${CASE#*@}; SHA=${REST%%:*}; DIR=${REST#*:}
printf 'repo     %s\ncommit   %s   (the exact version priced)\nfolder   %s\n\n' "$REPO" "${SHA:0:12}" "$DIR"
say "It downloads the repo at that commit, reads the Terraform, fetches the registry modules it calls, and writes SQL against a local DuckDB table of AWS prices. Code, not the model, multiplies price by quantity."
if [ "${DEMO_LIVE:-1}" = 1 ]; then
  uv run tfcost "$CASE" 2> /tmp/tfcost-demo.err
  RUN=$(sed -n 's|^log: runs/\(.*\)/log.md$|\1|p' /tmp/tfcost-demo.err | tail -1)
else
  RUN=v3-rds-postgres
  show estimate "$RUN"
fi
RUN=${RUN:-v3-rds-postgres}
echo; echo "Infracost, same commit: \$311.55"
next

title "Phase 1 · the log a stranger can follow   (runs/$RUN/log.md)"
echo "PLAN"; show plan "$RUN" | head -8
echo; echo "TOOL CALLS"; show calls "$RUN" "" 12
echo; echo "COST"; show summary "$RUN"
say "Every run writes this: the input, the plan, each tool call with its input and output, the final output, time, tokens and dollars."
next

# ---------------------------------------------------------------- 1:05 bug
title "Phase 2 · the bug the logs exposed   (v1, real network failure)"
run "head -1 results/v1.md"
echo; show calls v1-learn-count query_prices 4
say "I ran 29 public repos, frozen before the first run, and read the logs. Two runs never finished: 63 price queries failed with AttributeError. Step 18: one network reset while downloading a region's price file. The code had already recorded the region as loaded, so every later query hit a missing connection until the 40-turn limit."
next

title "Phase 2 · the fix"
run "git show c1f5623 --stat --format='%h %s' | head -4"
run "git show c1f5623 -- src/tfcost/tools.py | sed -n '/^@@/,\$p' | head -22"
say "The fix builds the new connection first and records the region only once it exists. I rejected retries alone: once they run out, the state is just as broken."
next

title "Phase 2 · same case, same injected failure: before vs after"
echo "BEFORE (v1 code)"; show calls demo-before-fix query_prices 3; show summary demo-before-fix
echo; echo "AFTER (fixed code)"; show calls demo-after-fix query_prices 3; show summary demo-after-fix
echo
run "uv run pytest -q -k poison 2>&1 | tail -1"
say "Before: stuck, no estimate. After: the next query retries the download and the run finishes. A regression test injects the same failure."
next

# ---------------------------------------------------------------- 2:05 feature
title "Phase 2 · the feature the logs argued for"
say "The most common data problem in the logs: 70 of 263 price queries returned nothing, because the model guessed a value the column doesn't have. Now an empty result names the filter that matched nothing and lists the real values."
show empty v3-eks-managed-ng
next

title "Phase 2 · did it help?   (3 rounds per version, same 29 cases, model and route)"
uv run --quiet python scripts/compare.py v1r=v1r,v1r-r2,v1r-r3 v2=v2,v2-r2,v2-r3 v3=v3,v3-r2,v3-r3 \
  | head -5 | grep -v -- '---' | cut -d'|' -f2,4,7,9,10 | column -t -s'|'
say "Each version ran three times, because one round swings by up to five cases. The fix took broken queries to zero in every round. With the feature, the next query after an empty one finds prices 72% of the time instead of 46%, and the worst round with it beats the best round without it."
next

title "Scorecard · what still fails"
echo "cases that failed in all 12 rounds (3 per version):"; echo
uv run --quiet python scripts/compare.py v1r=v1r,v1r-r2,v1r-r3 v2=v2,v2-r2,v2-r3 v3=v3,v3-r2,v3-r3 v5=v5,v5-r2,v5-r3 \
  | sed -n '/per case/,$p' | grep -E '^case|0/3 +0/3 +0/3 +0/3'
say "The pass rate stays around 14 of 29. These nine cases fail in all twelve rounds: reasoning errors, like counting what a module creates or treating VPC endpoints as free. I tried prompt rules for two of them; one was ignored, one helped only sometimes, so I didn't ship them. Next is moving those counts into code, and a held-out set of repos before tuning anything else."
next
