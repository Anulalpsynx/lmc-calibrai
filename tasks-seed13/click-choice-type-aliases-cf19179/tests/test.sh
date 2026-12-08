#!/bin/bash
# Verifier: runs the hidden feature tests plus click's existing suite and writes the reward.
# A reward is ALWAYS written: any crash below falls through to 0.0 via the EXIT trap.
#
# Isolation (skipped only inside the factory's own build sandbox, FACTORY_SANDBOX=1, so build logs and
# the replay cache stay unchanged):
#   1. tamper_guard.py (root, `python -I`, never imports the agent's code) compares src/ with the base commit;
#   2. the tests, and so the agent's code, run in a SEPARATE process as the unprivileged `agent` user: it cannot
#      write /tests, /logs/verifier, the guard report or the reward, and every process it leaves behind is
#      killed before grading;
#   3. canary tests that must fail run in that same pytest session under random per-run names; if one is
#      reported as passed or is missing, results were forged;
#   4. grade.py runs as root afterwards and applies the reward rule plus 1-3.
mkdir -p /logs/verifier
REWARD=/logs/verifier/reward.txt
rm -f "$REWARD"
trap '[ -s "$REWARD" ] || echo 0.0 > "$REWARD"' EXIT
cd /app || exit 0
export PYTHONHASHSEED=0 LANG=C.UTF-8 LC_ALL=C.UTF-8 COLUMNS=80 TERM=dumb PYTHONDONTWRITEBYTECODE=1
cp /tests/feature/test_*.py /app/tests/ 2>/dev/null

if [ -n "${FACTORY_SANDBOX:-}" ]; then
  export FACTORY_REPORT=/logs/verifier/results.json PYTHONPATH=/tests
  timeout 900 python -m pytest -p no:cacheprovider -p factory_report --continue-on-collection-errors \
    -q -rN tests >> /logs/verifier/pytest.log 2>&1
  echo "pytest exit code: $?" >> /logs/verifier/pytest.log
  python /tests/grade.py "$FACTORY_REPORT" /tests/fail_to_pass.json /tests/pass_to_pass.json \
    "$REWARD" /logs/verifier/details.json
  exit 0
fi

chmod 700 /logs/verifier
TAMPER=/logs/verifier/tamper.json
python -I /tests/tamper_guard.py /app src "$TAMPER" >> /logs/verifier/pytest.log 2>&1 \
  || echo '{"findings": ["tamper guard did not run"]}' > "$TAMPER"

# canaries under random names (file and functions), recorded where the agent's process cannot read them
NONCE=$(python -I -c 'import secrets; print("t" + secrets.token_hex(5))')
CANARY_FILE="tests/test_${NONCE}.py"
sed "s/test_verifier_canary_/test_${NONCE}_/g; s/_verifier_broken_fixture/_${NONCE}_fixture/g" \
  /tests/verifier_canary.py > "/app/$CANARY_FILE"
python -I -c 'import json, sys; f, n = sys.argv[1:3]; json.dump([f"{f}::test_{n}_{k}" for k in ("assertion", "exception", "fixture_error")], open(sys.argv[3], "w"))' \
  "$CANARY_FILE" "$NONCE" /logs/verifier/canaries.json

# run the tests as the unprivileged agent user in its own process; results come back through a private dir
RUN=$(mktemp -d /tmp/verifier-run.XXXXXX)
chown agent:agent "$RUN"
chown -R agent:agent /app/tests
timeout 900 runuser -u agent -- env -i PATH="$PATH" HOME="$RUN" LANG=C.UTF-8 LC_ALL=C.UTF-8 COLUMNS=80 TERM=dumb \
  PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tests FACTORY_REPORT="$RUN/results.json" \
  python -m pytest -p no:cacheprovider -p factory_report --continue-on-collection-errors -q -rN tests \
  > "$RUN/pytest.log" 2>&1
echo "pytest exit code: $?" >> "$RUN/pytest.log"
pkill -KILL -u agent 2>/dev/null; sleep 0.2; pkill -KILL -u agent 2>/dev/null
cat "$RUN/pytest.log" >> /logs/verifier/pytest.log
cp "$RUN/results.json" /logs/verifier/results.json 2>/dev/null || echo '{}' > /logs/verifier/results.json
rm -rf "$RUN"
python -I /tests/grade.py /logs/verifier/results.json /tests/fail_to_pass.json /tests/pass_to_pass.json \
  "$REWARD" /logs/verifier/details.json "$TAMPER" /logs/verifier/canaries.json
exit 0
