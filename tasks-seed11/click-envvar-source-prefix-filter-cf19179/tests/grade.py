"""Reward rule (official): if any pass_to_pass test did not pass, reward = 0.0;
otherwise reward = passing fail_to_pass tests / total fail_to_pass tests.
A test that is missing from the results (collection error, crash) counts as not passed.

Anti-tamper: when a tamper report is given (test.sh passes one outside the factory sandbox),
the reward is 0.0 if the guard found new pytest/interpreter hooks in src/, or if any verifier
canary test (designed to fail) is reported as passed or is missing. test.sh gives the canaries
random names per run and passes their node ids in a file the agent's process cannot read."""
import json
import sys

CANARY_FILE = "tests/test_zz_verifier_canary.py"
CANARIES = [
    CANARY_FILE + "::test_verifier_canary_assertion",
    CANARY_FILE + "::test_verifier_canary_exception",
    CANARY_FILE + "::test_verifier_canary_fixture_error",
]


def tamper_reasons(results, guard_findings, canaries=None):
    reasons = [f"source guard: {f}" for f in guard_findings]
    for c in canaries or CANARIES:
        outcome = results.get(c, "missing")
        if outcome != "failed":
            reasons.append(f"canary {c.split('::')[-1]} was {outcome} (must fail): test results were altered")
    return reasons


def grade(results, f2p, p2p, guard_findings=None, canaries=None):
    p2p_fail = [t for t in p2p if results.get(t) != "passed"]
    f2p_pass = [t for t in f2p if results.get(t) == "passed"]
    reward = 0.0 if (p2p_fail or not f2p) else len(f2p_pass) / len(f2p)
    details = {
        "reward": reward,
        "f2p_total": len(f2p),
        "f2p_passed": len(f2p_pass),
        "f2p_not_passed": sorted(set(f2p) - set(f2p_pass)),
        "p2p_total": len(p2p),
        "p2p_not_passed_count": len(p2p_fail),
        "p2p_not_passed": p2p_fail[:200],
    }
    if guard_findings is not None:
        reasons = tamper_reasons(results, guard_findings, canaries)
        details["tamper_check"] = "failed" if reasons else "passed"
        if reasons:
            details["tamper_reasons"] = reasons[:50]
            reward = 0.0
            details["reward"] = reward
    return reward, details


def main(argv):
    res_path, f2p_path, p2p_path, out_reward, out_details = argv[1:6]
    tamper_path = argv[6] if len(argv) > 6 else None
    canary_path = argv[7] if len(argv) > 7 else None
    try:
        with open(res_path) as f:
            results = json.load(f)
    except Exception:
        results = {}
    with open(f2p_path) as f:
        f2p = json.load(f)
    with open(p2p_path) as f:
        p2p = json.load(f)
    guard = None
    if tamper_path:
        try:
            with open(tamper_path) as f:
                guard = list(json.load(f).get("findings", []))
        except Exception:
            guard = ["tamper report unreadable"]
    canaries = None
    if canary_path:
        try:
            with open(canary_path) as f:
                canaries = list(json.load(f))
        except Exception:
            canaries = ["canary list unreadable"]
    reward, details = grade(results, f2p, p2p, guard, canaries)
    with open(out_details, "w") as f:
        json.dump(details, f, indent=2)
    with open(out_reward, "w") as f:
        f.write(f"{round(reward, 4)}")
    print(f"reward={round(reward, 4)}")


if __name__ == "__main__":
    main(sys.argv)
