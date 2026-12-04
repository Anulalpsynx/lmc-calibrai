"""Reward rule (official): if any pass_to_pass test did not pass, reward = 0.0;
otherwise reward = passing fail_to_pass tests / total fail_to_pass tests.
A test that is missing from the results (collection error, crash) counts as not passed."""
import json
import sys


def grade(results, f2p, p2p):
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
    return reward, details


def main(argv):
    res_path, f2p_path, p2p_path, out_reward, out_details = argv[1:6]
    try:
        with open(res_path) as f:
            results = json.load(f)
    except Exception:
        results = {}
    with open(f2p_path) as f:
        f2p = json.load(f)
    with open(p2p_path) as f:
        p2p = json.load(f)
    reward, details = grade(results, f2p, p2p)
    with open(out_details, "w") as f:
        json.dump(details, f, indent=2)
    with open(out_reward, "w") as f:
        f.write(f"{round(reward, 4)}")
    print(f"reward={round(reward, 4)}")


if __name__ == "__main__":
    main(sys.argv)
