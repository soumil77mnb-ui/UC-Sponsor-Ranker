"""
build_sponsor_table.py

Turns trial-level data into one row per lead sponsor
and saves it to data/processed/sponsors.csv.

Sponsor names are cleaned with clean_sponsor_names.py before grouping.
This file only counts facts. It does not score sponsors.
"""

# ---------- FEATURE DEFINITIONS ----------
#
# FIT: is this the kind of organisation that buys BF Labs?
#   sponsor_class          Company or university/government body?
#                          Companies buy software, universities rarely do.
#   collaborator_trials    Number of UC Phase 2 trials where the sponsor lists
#                          a collaborator (CRO or partner). Shows a tendency
#                          to work with outside help.
#
# TIMING: do they need help right now?
#   active_trials          How many UC Phase 2 trials are running right now?
#   latest_start_year      When did their newest trial start?
#                          Recent means alive, old means possibly dormant.
#
# PAIN: do they show signs of trial-design trouble?
#   recent_stopped_trials  Trials stopped (terminated, withdrawn, suspended)
#                          with the last update in the recent window.
#
# MOMENTUM: are they likely to run more trials?
#   recent_trials          Trials started in the recent window.
#   total_trials           All UC Phase 2 trials they have ever run.
#
# INFO ONLY (not scored):
#   combined_phase_trials  Trials labelled Phase 1/2 or Phase 2/3.
#   name_variants          Raw sponsor names merged into this row.

import csv
import json
import os
from datetime import date

from clean_sponsor_names import clean_name


# ---------- Settings ----------

INPUT_FILE = "data/raw/trials.json"
OUTPUT_FOLDER = "data/processed"
OUTPUT_FILE = "data/processed/sponsors.csv"

# A trial counts as "recent" if it started after (current year - RECENT_YEARS).
RECENT_YEARS = 3

ACTIVE_STATUSES = [
    "RECRUITING",
    "ACTIVE_NOT_RECRUITING",
    "NOT_YET_RECRUITING",
    "ENROLLING_BY_INVITATION",
]

STOPPED_STATUSES = [
    "TERMINATED",
    "WITHDRAWN",
    "SUSPENDED",
]

# Columns in the output CSV, in order.
COLUMNS = [
    "sponsor_name",
    "sponsor_class",
    "total_trials",
    "active_trials",
    "recent_trials",
    "recent_stopped_trials",
    "latest_start_year",
    "collaborator_trials",
    "combined_phase_trials",
    "name_variants",
]


# ---------- Helper functions ----------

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


def get_year(date_text):
    """
    Turn a date like '2024-03-15' or '2024-03' into the number 2024.
    Returns None if the date is missing.
    """
    if date_text is None:
        return None

    year_text = date_text[0:4]
    return int(year_text)


# ---------- Main logic ----------

def extract_trial_info(trial):
    """Pull out only the fields we need from one trial."""
    sponsor_module = ["protocolSection", "sponsorCollaboratorsModule"]
    status_module = ["protocolSection", "statusModule"]
    design_module = ["protocolSection", "designModule"]

    sponsor_name = get_value(trial, sponsor_module + ["leadSponsor", "name"])
    sponsor_class = get_value(trial, sponsor_module + ["leadSponsor", "class"])
    collaborators = get_value(trial, sponsor_module + ["collaborators"])
    status = get_value(trial, status_module + ["overallStatus"])
    start_date = get_value(trial, status_module + ["startDateStruct", "date"])
    update_date = get_value(trial, status_module + ["lastUpdatePostDateStruct", "date"])
    phases = get_value(trial, design_module + ["phases"])

    info = {
        "sponsor_name": sponsor_name,
        "sponsor_class": sponsor_class,
        "collaborators": collaborators,
        "status": status,
        "start_year": get_year(start_date),
        "update_year": get_year(update_date),
        "phases": phases,
    }

    return info


def make_empty_row(sponsor_name, sponsor_class):
    """Create a new sponsor row with all counts set to zero."""
    row = {
        "sponsor_name": sponsor_name,
        "sponsor_class": sponsor_class,
        "total_trials": 0,
        "active_trials": 0,
        "recent_trials": 0,
        "recent_stopped_trials": 0,
        "latest_start_year": None,
        "collaborator_trials": 0,
        "combined_phase_trials": 0,
        "name_variants": [],
    }
    return row


def build_sponsor_table(trials):
    """Group trials by cleaned sponsor name and count the feature signals."""
    cutoff_year = date.today().year - RECENT_YEARS
    sponsors = {}

    for trial in trials:
        info = extract_trial_info(trial)
        raw_name = info["sponsor_name"]
        key = clean_name(raw_name)

        # Create a row the first time we see this sponsor.
        # The first raw name we see becomes the display name.
        if key not in sponsors:
            sponsors[key] = make_empty_row(raw_name, info["sponsor_class"])

        row = sponsors[key]

        # name_variants: remember every raw spelling merged into this row.
        if raw_name not in row["name_variants"]:
            row["name_variants"].append(raw_name)

        # total_trials: every trial counts.
        row["total_trials"] = row["total_trials"] + 1

        # active_trials: is the trial running right now?
        if info["status"] in ACTIVE_STATUSES:
            row["active_trials"] = row["active_trials"] + 1

        # recent_trials: did the trial start inside the recent window?
        if info["start_year"] is not None:
            if info["start_year"] > cutoff_year:
                row["recent_trials"] = row["recent_trials"] + 1

        # recent_stopped_trials: stopped, with the last update inside the window.
        if info["status"] in STOPPED_STATUSES:
            if info["update_year"] is not None:
                if info["update_year"] > cutoff_year:
                    row["recent_stopped_trials"] = row["recent_stopped_trials"] + 1

        # latest_start_year: keep the newest start year we have seen.
        if info["start_year"] is not None:
            if row["latest_start_year"] is None:
                row["latest_start_year"] = info["start_year"]
            elif info["start_year"] > row["latest_start_year"]:
                row["latest_start_year"] = info["start_year"]

        # collaborator_trials: does this trial list at least one collaborator?
        if info["collaborators"] is not None:
            if len(info["collaborators"]) > 0:
                row["collaborator_trials"] = row["collaborator_trials"] + 1

        # combined_phase_trials: Phase 1/2 or Phase 2/3 (info only).
        if info["phases"] is not None:
            if len(info["phases"]) > 1:
                row["combined_phase_trials"] = row["combined_phase_trials"] + 1

    return sponsors


def save_table(sponsors):
    """Write one row per sponsor to a CSV file."""
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()

        for key in sponsors:
            row = sponsors[key].copy()

            # Turn the list of name variants into one readable text cell.
            row["name_variants"] = " | ".join(row["name_variants"])

            writer.writerow(row)


def main():
    trials = load_trials()
    sponsors = build_sponsor_table(trials)
    save_table(sponsors)

    print("Trials processed:", len(trials))
    print("Sponsors in table:", len(sponsors))
    print("Saved to", OUTPUT_FILE)


if __name__ == "__main__":
    main()