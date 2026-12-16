"""
sensitivity_check.py

Checks how stable the ranking is when the dimension weights change.
If the same sponsors stay near the top under different weightings,
the ranking does not depend on one exact choice of weights.

This file does not change any data or settings on disk.
"""

import score_sponsors as scoring


TOP_N = 10

# Alternative weight sets to test. Each set must add up to 1.0.
# The baseline is read from score_sponsors.py, so it always matches the real settings.
ALTERNATIVE_SCENARIOS = {
    "timing-heavy": {"timing": 0.50, "momentum": 0.20, "pain": 0.15, "fit": 0.15},
    "momentum-heavy": {"timing": 0.20, "momentum": 0.50, "pain": 0.15, "fit": 0.15},
    "pain-heavy": {"timing": 0.25, "momentum": 0.25, "pain": 0.35, "fit": 0.15},
    "equal-weights": {"timing": 0.25, "momentum": 0.25, "pain": 0.25, "fit": 0.25},
}


def get_baseline_weights():
    """Read the current weights from score_sponsors.py."""
    weights = {
        "timing": scoring.WEIGHT_TIMING,
        "momentum": scoring.WEIGHT_MOMENTUM,
        "pain": scoring.WEIGHT_PAIN,
        "fit": scoring.WEIGHT_FIT,
    }
    return weights


def apply_weights(weights):
    """Temporarily set the weights inside the scoring module for this run."""
    scoring.WEIGHT_TIMING = weights["timing"]
    scoring.WEIGHT_MOMENTUM = weights["momentum"]
    scoring.WEIGHT_PAIN = weights["pain"]
    scoring.WEIGHT_FIT = weights["fit"]


def get_top_names(results, how_many):
    """Return the sponsor names of the top results."""
    names = []

    for result in results:
        if len(names) == how_many:
            break
        names.append(result["sponsor_name"])

    return names


def count_overlap(list_a, list_b):
    """Count how many names appear in both lists."""
    overlap = 0

    for name in list_a:
        if name in list_b:
            overlap = overlap + 1

    return overlap


def main():
    sponsors = scoring.load_sponsors()

    # Baseline ranking with the real settings.
    baseline_weights = get_baseline_weights()
    apply_weights(baseline_weights)
    baseline_results = scoring.rank_sponsors(sponsors)
    baseline_top = get_top_names(baseline_results, TOP_N)

    # Count how often each baseline top sponsor stays in the top N.
    stay_counts = {}
    for name in baseline_top:
        stay_counts[name] = 0

    print("=== Overlap with baseline top", TOP_N, "===")

    for scenario_name in ALTERNATIVE_SCENARIOS:
        weights = ALTERNATIVE_SCENARIOS[scenario_name]
        apply_weights(weights)

        results = scoring.rank_sponsors(sponsors)
        top = get_top_names(results, TOP_N)

        overlap = count_overlap(baseline_top, top)
        print(scenario_name, ":", overlap, "of", TOP_N)

        for name in baseline_top:
            if name in top:
                stay_counts[name] = stay_counts[name] + 1

    # Put the real settings back.
    apply_weights(baseline_weights)

    total_scenarios = len(ALTERNATIVE_SCENARIOS)
    print("\n=== How often each baseline top sponsor stays in the top", TOP_N, "===")

    rank = 1
    for name in baseline_top:
        print(rank, "|", name, "|", stay_counts[name], "of", total_scenarios, "scenarios")
        rank = rank + 1


if __name__ == "__main__":
    main()