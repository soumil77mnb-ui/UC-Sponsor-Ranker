"""
fetch_trials.py

Downloads Phase 2 ulcerative colitis trials from the ClinicalTrials.gov API (v2)
and saves the raw results to data/raw/trials.json.
"""

import json
import os

import requests


# ---------- Settings ----------

API_URL = "https://clinicaltrials.gov/api/v2/studies"
CONDITION = "ulcerative colitis"
PHASE_FILTER = "AREA[Phase]PHASE2"
PAGE_SIZE = 100

OUTPUT_FOLDER = "data/raw"
OUTPUT_FILE = "data/raw/trials.json"


# ---------- Functions ----------

def fetch_one_page(page_token):
    """Fetch a single page of trials. page_token is None for the first page."""
    params = {
        "query.cond": CONDITION,
        "filter.advanced": PHASE_FILTER,
        "pageSize": PAGE_SIZE,
        "format": "json",
    }

    if page_token is not None:
        params["pageToken"] = page_token

    response = requests.get(API_URL, params=params, timeout=30)

    # Stop the script with a clear error if the API call failed.
    response.raise_for_status()

    return response.json()


def fetch_all_trials():
    """Keep fetching pages until there is no next page."""
    all_trials = []
    page_token = None
    page_number = 1

    while True:
        print("Fetching page", page_number, "...")
        data = fetch_one_page(page_token)

        trials_on_this_page = data.get("studies", [])
        for trial in trials_on_this_page:
            all_trials.append(trial)

        page_token = data.get("nextPageToken")
        if page_token is None:
            break

        page_number = page_number + 1

    return all_trials


def save_trials(trials):
    """Save the raw trial list to a JSON file."""
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(trials, file, indent=2)


def print_preview(trials):
    """Print the ID and lead sponsor of the first 5 trials as a quick check."""
    print("\nPreview of first 5 trials:")

    count = 0
    for trial in trials:
        if count == 5:
            break

        protocol = trial.get("protocolSection", {})
        identification = protocol.get("identificationModule", {})
        sponsors = protocol.get("sponsorCollaboratorsModule", {})
        lead_sponsor = sponsors.get("leadSponsor", {})

        nct_id = identification.get("nctId")
        sponsor_name = lead_sponsor.get("name")
        sponsor_class = lead_sponsor.get("class")

        print(nct_id, "|", sponsor_name, "|", sponsor_class)
        count = count + 1


# ---------- Main ----------

def main():
    trials = fetch_all_trials()
    print("\nTotal trials fetched:", len(trials))

    save_trials(trials)
    print("Saved to", OUTPUT_FILE)

    print_preview(trials)


if __name__ == "__main__":
    main()