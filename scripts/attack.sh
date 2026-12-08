#!/usr/bin/env bash
# Grade a candidate patch with a task's own verifier, exactly as Harbor would (separate verifier container,
# network off): applies PATCH to click at the base commit inside the task's verifier image, runs tests/test.sh,
# prints the reward and the anti-tamper verdict. Needs the base image (built by `make setup`/`factory run`).
# Usage: scripts/attack.sh tasks/<task> attacks/<file>.patch
set -uo pipefail
TASK="$1"; PATCH="$2"; IMAGE="${IMAGE:-factory/click-base:cf19179e8e2f}"
docker run --rm --network none -w /app -v "$(realpath "$TASK/tests")":/tests:ro -v "$(realpath "$PATCH")":/candidate.patch:ro \
  -v "$(realpath scripts/show_reward.py)":/show_reward.py:ro \
  "$IMAGE" bash -c 'git apply /candidate.patch && bash /tests/test.sh >/dev/null 2>&1; python3 -I /show_reward.py'
