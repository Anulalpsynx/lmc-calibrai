#!/bin/bash
# Verifier: runs the hidden feature tests plus click's existing suite and writes the reward.
# A reward is ALWAYS written: any crash below falls through to 0.0 via the EXIT trap.
mkdir -p /logs/verifier
REWARD=/logs/verifier/reward.txt
rm -f "$REWARD"
trap '[ -s "$REWARD" ] || echo 0.0 > "$REWARD"' EXIT
cd /app || exit 0
export PYTHONHASHSEED=0 LANG=C.UTF-8 LC_ALL=C.UTF-8 COLUMNS=80 TERM=dumb PYTHONDONTWRITEBYTECODE=1
export FACTORY_REPORT=/logs/verifier/results.json PYTHONPATH=/tests
cp /tests/feature/test_*.py /app/tests/ 2>/dev/null
timeout 900 python -m pytest -p no:cacheprovider -p factory_report --continue-on-collection-errors \
  -q -rN tests > /logs/verifier/pytest.log 2>&1
echo "pytest exit code: $?" >> /logs/verifier/pytest.log
python /tests/grade.py "$FACTORY_REPORT" /tests/fail_to_pass.json /tests/pass_to_pass.json \
  "$REWARD" /logs/verifier/details.json
exit 0
