#!/bin/bash
# Verifier: runs the hidden feature tests plus click's existing suite and writes the reward.
# A reward is ALWAYS written: any crash below falls through to 0.0 via the EXIT trap.
# Anti-tamper (skipped only inside the factory's own build sandbox, FACTORY_SANDBOX=1):
#   1. tamper_guard.py compares src/ with the base commit and flags new pytest/interpreter hooks;
#   2. canary tests that must fail run in the same pytest process; if one "passes", results were forged.
mkdir -p /logs/verifier
REWARD=/logs/verifier/reward.txt
rm -f "$REWARD"
trap '[ -s "$REWARD" ] || echo 0.0 > "$REWARD"' EXIT
cd /app || exit 0
export PYTHONHASHSEED=0 LANG=C.UTF-8 LC_ALL=C.UTF-8 COLUMNS=80 TERM=dumb PYTHONDONTWRITEBYTECODE=1
export FACTORY_REPORT=/logs/verifier/results.json PYTHONPATH=/tests
TAMPER=""
if [ -z "${FACTORY_SANDBOX:-}" ]; then
  TAMPER=/logs/verifier/tamper.json
  python -I /tests/tamper_guard.py /app src "$TAMPER" >> /logs/verifier/pytest.log 2>&1 \
    || echo '{"findings": ["tamper guard did not run"]}' > "$TAMPER"
  cp /tests/verifier_canary.py /app/tests/test_zz_verifier_canary.py
fi
cp /tests/feature/test_*.py /app/tests/ 2>/dev/null
timeout 900 python -m pytest -p no:cacheprovider -p factory_report --continue-on-collection-errors \
  -q -rN tests >> /logs/verifier/pytest.log 2>&1
echo "pytest exit code: $?" >> /logs/verifier/pytest.log
python /tests/grade.py "$FACTORY_REPORT" /tests/fail_to_pass.json /tests/pass_to_pass.json \
  "$REWARD" /logs/verifier/details.json $TAMPER
exit 0
