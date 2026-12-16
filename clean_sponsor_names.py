"""
clean_sponsor_names.py

Defines how sponsor names are cleaned so that the same company
written in different ways is counted as one sponsor.

Run this file on its own to print a report of which raw names
were merged together. Review the report before trusting the merges.
"""

import json


INPUT_FILE = "data/raw/trials.json"

# Characters replaced with a space before comparing names.
PUNCTUATION_TO_REMOVE = [",", ".", "&", "(", ")", "-", "/", "'"]

# Generic words that do not identify a company.
# Example: "Otsuka Pharmaceutical Co., Ltd." becomes "otsuka".
WORDS_TO_REMOVE = [
    "inc", "incorporated", "ltd", "limited", "co", "corp", "corporation",
    "company", "llc", "gmbh", "ag", "sa", "plc", "bv", "kk", "nv", "spa",
    "pharmaceutical", "pharmaceuticals", "pharma",
    "research", "development", "r", "d",
]

# Manual fixes for cases the rules above cannot catch.
# Left side: cleaned name as printed in the report.
# Right side: the single name it should be merged into.
# Fill this in after reviewing the report.
MANUAL_ALIASES = {
    "morphic therapeutic a wholly owned subsidiary of eli lilly and": "eli lilly and",
    "prometheus biosciences a subsidiary of merck rahway new jersey usa": "merck sharp dohme",
}


def clean_name(raw_name):
    """Turn a raw sponsor name into a simple comparison key."""
    if raw_name is None:
        return None

    name = raw_name.lower()

    # Replace punctuation with spaces.
    for character in PUNCTUATION_TO_REMOVE:
        name = name.replace(character, " ")

    # Keep only the words that identify the company.
    words = name.split()
    kept_words = []
    for word in words:
        if word not in WORDS_TO_REMOVE:
            kept_words.append(word)

    cleaned = " ".join(kept_words)

    # Safety check: if every word was removed, fall back to the lowercase name.
    if cleaned == "":
        cleaned = raw_name.lower().strip()

    # Apply manual fixes last.
    if cleaned in MANUAL_ALIASES:
        cleaned = MANUAL_ALIASES[cleaned]

    return cleaned


def load_trials():
    """Read the raw trials from the JSON file."""
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        trials = json.load(file)
    return trials


def get_lead_sponsor_name(trial):
    """Return the lead sponsor name of one trial, or None if missing."""
    protocol = trial.get("protocolSection", {})
    sponsor_module = protocol.get("sponsorCollaboratorsModule", {})
    lead_sponsor = sponsor_module.get("leadSponsor", {})
    return lead_sponsor.get("name")


def print_merge_report(trials):
    """Print every cleaned name that groups together more than one raw name."""
    groups = {}

    for trial in trials:
        raw_name = get_lead_sponsor_name(trial)
        if raw_name is None:
            continue

        key = clean_name(raw_name)

        if key not in groups:
            groups[key] = []

        if raw_name not in groups[key]:
            groups[key].append(raw_name)

    print("=== Names that were merged ===")
    merge_count = 0

    for key in groups:
        raw_names = groups[key]
        if len(raw_names) > 1:
            merge_count = merge_count + 1
            print("\n" + key)
            for raw_name in raw_names:
                print("   -", raw_name)

    print("\nGroups merged:", merge_count)
    print("Unique sponsors after cleaning:", len(groups))

def print_all_names_sorted(trials):
    """Print every cleaned name in A to Z order, so duplicates sit next to each other."""
    groups = {}

    for trial in trials:
        raw_name = get_lead_sponsor_name(trial)
        if raw_name is None:
            continue

        key = clean_name(raw_name)

        if key not in groups:
            groups[key] = []

        if raw_name not in groups[key]:
            groups[key].append(raw_name)

    sorted_keys = list(groups.keys())
    sorted_keys.sort()

    print("\n=== All sponsors, A to Z ===")
    for key in sorted_keys:
        print(key, "  <-  ", " | ".join(groups[key]))

def main():
    trials = load_trials()
    print_merge_report(trials)
    print_all_names_sorted(trials)


if __name__ == "__main__":
    main()