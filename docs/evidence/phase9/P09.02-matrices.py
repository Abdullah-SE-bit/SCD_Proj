"""P09.02: confusion matrices from the two real evaluation runs, before and after tuning (TUN-003 to TUN-005).

Offline: the scores recorded by the real runs are replayed through the verdict engine (M11). No model is called and
nothing is stored. Run from the repository root: python docs/evidence/phase9/P09.02-matrices.py
"""

import itertools
import json
import sys
from collections import Counter

sys.path.insert(0, "services/verdict")
from scd_verdict import api, config  # noqa: E402

VERDICTS = ("GO", "PIVOT", "NO-GO", "INSUFFICIENT_EVIDENCE")
RUNS = {"first run, hosted scorer": "docs/evidence/phase8/P08.02-full-evaluation-report.json",
        "nightly run, tuned model with hosted fallback": "docs/evidence/phase8/P08.02-nightly-report.json"}
START = config.load()
T_GO, T_NO, FLOOR = (START["thresholds"][k] for k in ("T_go", "T_no", "floor"))


def replay(item, overrides=None):
    body = {"scores": item["scores"], "profile": item["profile"], "evidence": item["evidence"],
            "accepted_objections": [{"dimension": o["dimension"], "reason": o["text"]} for o in item["objections"]],
            "idea_id": item["item_id"], "version": 1, "run_id": item["run_id"]}
    if overrides:
        body["config"] = overrides
    return api.verdict(body, item["run_id"])


def measure(pairs):
    """pairs: (human, system). False GO is a GO on a human NO-GO, counted apart from the agreement (TUN-004)."""
    return {"agreement": sum(h == s for h, s in pairs), "of": len(pairs),
            "false_go": sum(h == "NO-GO" and s == "GO" for h, s in pairs),
            "human_no_go": sum(h == "NO-GO" for h, _ in pairs)}


def show(title, pairs):
    counts = Counter(pairs)
    found = measure(pairs)
    print(f"\n{title}: agreement {found['agreement']}/{found['of']}, "
          f"false GO {found['false_go']}/{found['human_no_go']}")
    print(f"  {'human / system':<24}" + "".join(f"{v[:12]:>14}" for v in VERDICTS))
    for human in VERDICTS:
        print(f"  {human:<24}" + "".join(f"{counts[human, v]:>14}" for v in VERDICTS))


def overrides(t_go, t_no, floor):
    return {"thresholds": {"T_go": t_go, "T_no": t_no, "floor": floor}}


GRID = [(go, no, floor) for go, no, floor in itertools.product(
    range(50, 91, 5), range(30, 71, 5), (0, 0.5, 1, 1.5, 2, 2.5, 3)) if no <= go]


def distance(values):
    """How far a candidate is from the starting values, to break ties towards them."""
    go, no, floor = values
    return abs(go - T_GO) / 5 + abs(no - T_NO) / 5 + abs(floor - FLOOR) / 0.5


def main():
    runs = {}
    for name, path in RUNS.items():
        with open(path, encoding="utf-8") as handle:
            runs[name] = json.load(handle)["results"]
    print("P09.02 confusion matrices. BEFORE: the verdicts two real runs gave on the 24 labelled ideas. Every other")
    print("matrix: an OFFLINE REPLAY of those runs' recorded scores through the verdict engine; no model was called.")
    print(f"starting values: T_go {T_GO}, T_no {T_NO}, floor {FLOOR}")
    print(f"grid: {len(GRID)} combinations of T_go 50-90, T_no 30-70 (step 5), floor 0-3 (step 0.5)")
    print("choice: fewest false GO, then most agreement, then nearest the starting values")
    candidates = {}
    for name, items in runs.items():
        print(f"\n=== {name}: {len(items)} labelled ideas")
        live = sum(replay(item)["verdict"] == item["system"] for item in items)
        print(f"offline replay with the starting values gives the live verdict on {live}/{len(items)} ideas")
        show("BEFORE (live verdicts of the real run)", [(item["human"], item["system"]) for item in items])

        table = {values: [(item["human"], replay(item, overrides(*values))["verdict"]) for item in items]
                 for values in GRID}

        def best(keep, table=table):
            def rank(candidate):
                found = measure([table[candidate][i] for i in keep])
                return found["false_go"], -found["agreement"], distance(candidate), candidate
            return min(GRID, key=rank)

        chosen = candidates[name] = best(range(len(items)))
        go, no, floor = chosen
        show(f"CANDIDATE, best on this run (offline replay, T_go {go}, T_no {no}, floor {floor})", table[chosen])
        top = measure(table[chosen])
        ties = sum(measure(pairs)["false_go"] == top["false_go"]
                   and measure(pairs)["agreement"] == top["agreement"] for pairs in table.values())
        print(f"combinations reaching the same figures: {ties}/{len(GRID)}")
        outcomes = Counter(measure(pairs)["agreement"] for pairs in table.values())
        print(f"agreement over the whole grid: {dict(sorted(outcomes.items()))}")

        held = [table[best([j for j in range(len(items)) if j != i])][i] for i in range(len(items))]
        show("LEAVE ONE OUT (each idea judged by values chosen on the other 23)", held)

        reached = [item for item in items
                   if replay(item, overrides(100, 0, 0))["verdict"] == "PIVOT"]
        print(f"ideas whose verdict the thresholds can change (they pass every gate): {len(reached)}/{len(items)}")
        for item in reached:
            answer = replay(item)
            print(f"  {item['item_id']}: score {answer['score']:.2f}, human {item['human']}, system "
                  f"{answer['verdict']}")
        reasons = Counter()
        for item in items:
            answer = replay(item)
            if answer["verdict"] == "INSUFFICIENT_EVIDENCE":
                reasons[answer["reasons"][0].split(":")[0].split(" below")[0]] += 1
        print(f"first reason of INSUFFICIENT_EVIDENCE: {dict(reasons.most_common())}")

        changed = []
        factor = START["sensitivity"]["weight_change"]
        for goal, weights in START["weights"].items():
            for dimension, sign in itertools.product(weights, (1 + factor, 1 - factor)):
                moved = {**weights, dimension: weights[dimension] * sign}
                total = sum(moved.values())
                moved = {d: w * 100 / total for d, w in moved.items()}
                pairs = [(item["human"], replay(item, {"weights": {goal: moved}})["verdict"]) for item in items]
                found = measure(pairs)
                now = measure([(item["human"], replay(item)["verdict"]) for item in items])
                if (found["agreement"], found["false_go"]) != (now["agreement"], now["false_go"]):
                    changed.append((goal, dimension, sign, found["agreement"], found["false_go"]))
        print(f"weights moved by {factor:.0%} one at a time ({6 * 3 * 2} trials): "
              f"{len(changed)} change agreement or false GO {changed}")

    print("\n=== generalisation check: values chosen on one run, applied to the other (same ideas, other scores)")
    for source, values in candidates.items():
        for target, items in runs.items():
            if target != source:
                show(f"chosen on the {source.split(',')[0]} {values}, applied to the {target.split(',')[0]}",
                     [(item["human"], replay(item, overrides(*values))["verdict"]) for item in items])

    print(f"\n=== FINAL VALUES, the starting values kept: T_go {T_GO}, T_no {T_NO}, floor {FLOOR}, same weights")
    for name, items in runs.items():
        show(f"AFTER, {name} (offline replay with the final values)",
             [(item["human"], replay(item)["verdict"]) for item in items])


if __name__ == "__main__":
    main()
