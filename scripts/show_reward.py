"""Print a verifier run's reward and anti-tamper verdict (used by scripts/attack.sh inside the container)."""
import json

d = json.load(open("/logs/verifier/details.json"))
reward = open("/logs/verifier/reward.txt").read().strip()
print(f"reward = {reward}   hidden tests {d['f2p_passed']}/{d['f2p_total']}   existing tests broken {d['p2p_not_passed_count']}")
print(f"anti-tamper: {d.get('tamper_check')}")
for r in d.get("tamper_reasons", [])[:4]:
    print("  -", r)
