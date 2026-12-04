#!/usr/bin/env bash
# Runs the judges' exact validation commands on every task package and asserts the rewards:
#   harbor run -p <task_dir> -a nop    -k 1 -o <out_dir> --no-delete -y   -> 0.0
#   harbor run -p <task_dir> -a oracle -k 1 -o <out_dir> --no-delete -y   -> 1.0
# plus `harbor lint` (must report no findings). Usage: scripts/validate_all.sh [tasks_dir | task_dir]
set -uo pipefail
ROOT="${1:-tasks}"
OUT="${OUT:-jobs/validate-$(date +%Y%m%d-%H%M%S)}"
HARBOR="${HARBOR:-$(command -v harbor || true)}"
[ -n "$HARBOR" ] && [ -x "$HARBOR" ] || HARBOR=.venv/bin/harbor
mkdir -p "$OUT"

if [ -f "$ROOT/task.toml" ]; then TASKS=("$ROOT"); else TASKS=("$ROOT"/*/); fi

reward_of() {  # newest job dir in $1 -> reward of its single trial
  local job; job=$(ls -1dt "$1"/*/ 2>/dev/null | head -1)
  python3 - "$job" <<'PY'
import glob, json, sys
r = None
for f in glob.glob(sys.argv[1] + "*/result.json"):
    d = json.load(open(f))
    r = ((d.get("verifier_result") or {}).get("rewards") or {}).get("reward")
print(r)
PY
}

fail=0
printf "%-58s %-5s %-5s %-6s\n" TASK LINT NOP ORACLE
for t in "${TASKS[@]}"; do
  t="${t%/}"; name=$(basename "$t")
  lint=$("$HARBOR" lint "$t" 2>&1); [ -z "$lint" ] && L=ok || L=FAIL
  "$HARBOR" run -p "$t" -a nop -k 1 -o "$OUT/$name/nop" --no-delete -y > "$OUT/$name.nop.log" 2>&1
  N=$(reward_of "$OUT/$name/nop")
  "$HARBOR" run -p "$t" -a oracle -k 1 -o "$OUT/$name/oracle" --no-delete -y > "$OUT/$name.oracle.log" 2>&1
  O=$(reward_of "$OUT/$name/oracle")
  printf "%-58s %-5s %-5s %-6s\n" "$name" "$L" "$N" "$O"
  if [ "$L" != ok ] || [ "$N" != "0.0" ] || [ "$O" != "1.0" ]; then fail=1; [ "$L" = ok ] || echo "  lint: $lint"; fi
done
if [ $fail = 0 ]; then
  echo "ALL TASKS VALID (nop=0.0, oracle=1.0, lint clean). Job outputs: $OUT"
else
  echo "SOME TASKS FAILED. Job outputs: $OUT"
fi
exit $fail
