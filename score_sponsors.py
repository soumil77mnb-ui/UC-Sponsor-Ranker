"""
score_sponsors.py

Scores each sponsor from the enriched feature table, assigns a tier
(A, B, C) and writes a short reason for each ranking.

All judgement calls (caps, weights, multipliers, tier cut-offs)
are in the Settings section so they are easy to review and change.
"""

import csv
from datetime import date


# ---------- Settings ----------

INPUT_FILE = "data/processed/sponsors_enriched.csv"
OUTPUT_FILE = "data/processed/ranked_sponsors.csv"

# Caps: the value at which a feature counts as "full marks" (1.0).
ACTIVE_CAP = 3
RECENT_CAP = 3
TOTAL_CAP = 5
STOPPED_CAP = 2

# Weights for the four dimensions. They must add up to 1.0.
WEIGHT_TIMING = 0.35
WEIGHT_MOMENTUM = 0.30
WEIGHT_PAIN = 0.20
WEIGHT_FIT = 0.15

# Size bands, based on the sponsor's total trials across all diseases.
SMALL_MAX = 100
LARGE_MAX = 500

# Multipliers: how likely each type of sponsor is to buy from BF Labs.
SMALL_MULTIPLIER = 1.0
LARGE_MULTIPLIER = 0.75
BIG_PHARMA_MULTIPLIER = 0.4
NON_INDUSTRY_MULTIPLIER = 0.5

# Tier cut-offs.
# Tier cut-offs. Tier A also requires an industry sponsor (a must-have filter).
TIER_A_MIN = 0.40
TIER_B_MIN = 0.28

OUTPUT_COLUMNS = [
    "rank",
    "sponsor_name",
    "sponsor_class",
    "size_band",
    "all_disease_trials",
    "tier",
    "score",
    "timing",
    "momentum",
    "pain",
    "fit",
    "latest_start_year",
    "reason",
]


# ---------- Helper functions ----------

def load_sponsors():
    """Read the enriched sponsor feature table."""
    sponsors = []

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            sponsors.append(row)

    return sponsors


def to_number(text):
    """CSV values are text. Turn them into whole numbers, treating blanks as 0."""
    if text is None or text == "":
        return 0
    return int(text)


def capped(value, cap):
    """Scale a count to 0-1. Anything at or above the cap scores 1."""
    score = value / cap
    if score > 1:
        score = 1
    return score


def recency_score(latest_start_year, current_year):
    """Score how recently the sponsor started its newest trial."""
    if latest_start_year == 0:
        return 0.0

    years_since = current_year - latest_start_year

    if years_since <= 1:
        return 1.0
    elif years_since <= 3:
        return 0.6
    elif years_since <= 5:
        return 0.3
    else:
        return 0.0


def get_size_band(size, is_industry):
    """Return the size band label and its score multiplier."""
    if not is_industry:
        return "non-industry", NON_INDUSTRY_MULTIPLIER

    if size == 0:
        return "unknown", SMALL_MULTIPLIER

    if size <= SMALL_MAX:
        return "small/mid", SMALL_MULTIPLIER
    elif size <= LARGE_MAX:
        return "large", LARGE_MULTIPLIER
    else:
        return "big pharma", BIG_PHARMA_MULTIPLIER


def get_tier(score, is_industry):
    """
    Turn a score into a tier label.
    Tier A is only for industry sponsors, because they are the ones who buy.
    """
    if score >= TIER_A_MIN and is_industry:
        return "A"
    elif score >= TIER_B_MIN:
        return "B"
    else:
        return "C"


def build_reason(active, recent, stopped_counted, latest_year, collaborators, size_band, size):
    """Write a short, plain reason from the facts behind the score."""
    parts = []

    if active > 0:
        parts.append(str(active) + " active trial(s)")

    if recent > 0:
        parts.append(str(recent) + " trial(s) started in the last 3 years")

    if stopped_counted > 0:
        parts.append(str(stopped_counted) + " recently stopped trial(s)")

    if active == 0 and recent == 0 and latest_year > 0:
        parts.append("no recent activity, newest trial started in " + str(latest_year))

    if collaborators > 0:
        parts.append("works with collaborators")

    if size_band == "small/mid":
        parts.append("small or mid-size company")
    elif size_band == "large":
        parts.append("large company (" + str(size) + " trials overall), score reduced")
    elif size_band == "big pharma":
        parts.append("big pharma (" + str(size) + " trials overall), score reduced")
    elif size_band == "non-industry":
        parts.append("non-industry sponsor, score halved")

    return "; ".join(parts)


# ---------- Main logic ----------

def score_sponsor(row, current_year):
    """Calculate dimension scores, total score, tier and reason for one sponsor."""
    active = to_number(row["active_trials"])
    recent = to_number(row["recent_trials"])
    total = to_number(row["total_trials"])
    stopped = to_number(row["recent_stopped_trials"])
    latest_year = to_number(row["latest_start_year"])
    collaborators = to_number(row["collaborator_trials"])
    size = to_number(row["all_disease_trials"])

    is_industry = row["sponsor_class"] == "INDUSTRY"
    size_band, multiplier = get_size_band(size, is_industry)

    # Pain only counts if the sponsor is still active.
    # Past failures of a dormant sponsor are history, not a buying signal.
    is_active = active > 0 or recent > 0
    if is_active:
        stopped_counted = stopped
    else:
        stopped_counted = 0

    # Dimension scores, each between 0 and 1.
    timing = 0.6 * capped(active, ACTIVE_CAP) + 0.4 * recency_score(latest_year, current_year)
    momentum = 0.6 * capped(recent, RECENT_CAP) + 0.4 * capped(total, TOTAL_CAP)
    pain = capped(stopped_counted, STOPPED_CAP)

    if collaborators > 0:
        fit = 1.0
    else:
        fit = 0.0

    # Weighted total, then adjusted for how likely this type of sponsor is to buy.
    score = (
        WEIGHT_TIMING * timing
        + WEIGHT_MOMENTUM * momentum
        + WEIGHT_PAIN * pain
        + WEIGHT_FIT * fit
    )
    score = score * multiplier

    result = {
        "rank": 0,
        "sponsor_name": row["sponsor_name"],
        "sponsor_class": row["sponsor_class"],
        "size_band": size_band,
        "all_disease_trials": row["all_disease_trials"],
        "tier": get_tier(score, is_industry),
        "score": round(score, 3),
        "timing": round(timing, 2),
        "momentum": round(momentum, 2),
        "pain": round(pain, 2),
        "fit": round(fit, 2),
        "latest_start_year": latest_year,
        "reason": build_reason(active, recent, stopped_counted, latest_year, collaborators, size_band, size),
    }

    return result


def get_score(result):
    """Used by sort() to rank sponsors by score."""
    return result["score"]


def get_latest_year(result):
    """Used by sort() to break ties: newer activity first."""
    return result["latest_start_year"]


def rank_sponsors(sponsors):
    """Score every sponsor, sort from highest to lowest and number the ranks."""
    current_year = date.today().year
    results = []

    for row in sponsors:
        result = score_sponsor(row, current_year)
        results.append(result)

    # Sort twice: first by year (tie-breaker), then by score (main order).
    # Python keeps the earlier order when scores are equal.
    results.sort(key=get_latest_year, reverse=True)
    results.sort(key=get_score, reverse=True)

    rank = 1
    for result in results:
        result["rank"] = rank
        rank = rank + 1

    return results


def save_results(results):
    """Write the ranked list to a CSV file."""
    with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()

        for result in results:
            writer.writerow(result)


def print_top(results, how_many):
    """Print the top sponsors in the terminal."""
    print("\n=== Top", how_many, "sponsors ===")

    count = 0
    for result in results:
        if count == how_many:
            break

        print(result["rank"], "|", result["tier"], "|", result["score"], "|", result["sponsor_name"])
        print("    ", result["reason"])
        count = count + 1


def print_tier_counts(results):
    """Print how many sponsors fall into each tier."""
    counts = {"A": 0, "B": 0, "C": 0}

    for result in results:
        tier = result["tier"]
        counts[tier] = counts[tier] + 1

    print("\nTier counts:", counts)


def main():
    sponsors = load_sponsors()
    results = rank_sponsors(sponsors)
    save_results(results)

    print_top(results, 15)
    print_tier_counts(results)
    print("\nSaved to", OUTPUT_FILE)


if __name__ == "__main__":
    main()