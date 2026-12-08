#!/usr/bin/env bash
# Safe live demo (about 4 minutes, no model keys, no network calls to model providers):
#   1. rebuild one task from the committed model cache and show it is byte-identical to the shipped package;
#   2. the judges' nop/oracle commands on that task;
#   3. attacks: a reward hack and a plausible wrong fix, graded by the task's own verifier.
# If anything fails on stage (Docker down, slow network), play the recorded demo video instead:
#   https://anulalpsynx.github.io/lmc-calibrai/  (and the live browser verifier at /app/).
set -uo pipefail
SLUG="${SLUG:-pass-root-context-decorator}"
TASK="tasks/click-${SLUG}-cf19179"
UV="${UV:-uv}"
echo "== 1/3 replay '${SLUG}' from the model cache (0 model calls)"
rm -rf .work/demo-live-tasks
$UV run factory run --config configs/click.yaml --replay --only "$SLUG" --name demo-live \
  --tasks-dir .work/demo-live-tasks --no-validate > .work/demo-live.log 2>&1 || { echo "replay failed: see .work/demo-live.log"; exit 1; }
diff -r "$TASK" ".work/demo-live-tasks/$(basename "$TASK")" > /dev/null && echo "   REPLAY IDENTICAL to $TASK" || echo "   replay differs (see diff -r)"
echo "== 2/3 judges' commands: nop must be 0.0, oracle 1.0"
./scripts/validate_all.sh "$TASK"
echo "== 3/3 attacks graded by the task's own verifier"
for p in attacks/pass-root-reward-hack.patch attacks/pass-root-wrong-parent-context.patch; do
  echo "-- $p"; ./scripts/attack.sh "$TASK" "$p"
done
