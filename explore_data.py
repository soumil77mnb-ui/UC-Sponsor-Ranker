"""
explore_data.py

Profiles the raw trial data:
1. How often each important field is filled in.
2. Which values appear for key categorical fields.
3. How many unique lead sponsors there are.
"""

import json


INPUT_FILE = "data/raw/trials.json"


# Fields we might use for ranking, with the path to reach each one.
FIELDS_TO_CHECK = {
    "sponsor_name": ["protocolSection", "sponsorCollaboratorsModule", "leadSponsor", "name"],
    "sponsor_class": ["protocolSection", "sponsorCollaboratorsModule", "leadSponsor", "class"],
    "status": ["protocolSection", "statusModule", "overallStatus"],
    "phases": ["protocolSection", "designModule", "phases"],
    "start_date": ["protocolSection", "statusModule", "startDateStruct", "date"],
    "last_update_date": ["protocolSection", "statusModule", "lastUpdatePostDateStruct", "date"],
    "enrollment": ["protocolSection", "designModule", "enrollmentInfo", "count"],
    "why_stopped": ["protocolSection", "statusModule", "whyStopped"],
    "allocation": ["protocolSection", "designModule", "designInfo", "allocation"],
    "arm_groups": ["protocolSection", "armsInterventionsModule", "armGroups"],
    "locations": ["protocolSection", "contactsLocationsModule", "locations"],
    "has_results": ["hasResults"],
}


def load_trials():
    """Read the raw trials from the JSON file."""
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        trials = json.load(file)
    return trials


def get_value(trial, path):
    """
    Follow a list of keys into the nested trial data.
    Returns None if any step along the path is missing.
    """
    current = trial

    for key in path:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return None

    return current


def is_filled(value):
    """A value counts as filled if it is not None, not an empty string and not an empty list."""
    if value is None:
        return False
    if value == "":
        return False
    if value == []:
        return False
    return True


def check_field_coverage(trials):
    """Print what percentage of trials have each field filled in."""
    print("\n=== Field coverage ===")
    total = len(trials)

    for field_name in FIELDS_TO_CHECK:
        path = FIELDS_TO_CHECK[field_name]
        filled_count = 0

        for trial in trials:
            value = get_value(trial, path)
            if is_filled(value):
                filled_count = filled_count + 1

        percent = round(filled_count / total * 100, 1)
        print(field_name, ":", filled_count, "of", total, "(", percent, "% )")


def count_values(trials, field_name):
    """Print how many times each value appears for one field."""
    print("\n=== Values for", field_name, "===")
    path = FIELDS_TO_CHECK[field_name]
    counts = {}

    for trial in trials:
        value = get_value(trial, path)

        # Phases come as a list, e.g. ["PHASE1", "PHASE2"]. Join them into one text label.
        if isinstance(value, list):
            value = ", ".join(value)

        if value is None:
            value = "MISSING"

        if value in counts:
            counts[value] = counts[value] + 1
        else:
            counts[value] = 1

    for value in counts:
        print(value, ":", counts[value])


def count_unique_sponsors(trials):
    """Print how many different lead sponsor names exist."""
    path = FIELDS_TO_CHECK["sponsor_name"]
    unique_names = set()

    for trial in trials:
        name = get_value(trial, path)
        if name is not None:
            unique_names.add(name)

    print("\n=== Unique lead sponsors ===")
    print(len(unique_names))


def main():
    trials = load_trials()
    print("Total trials:", len(trials))

    check_field_coverage(trials)
    count_values(trials, "sponsor_class")
    count_values(trials, "status")
    count_values(trials, "phases")
    count_unique_sponsors(trials)


if __name__ == "__main__":
    main()