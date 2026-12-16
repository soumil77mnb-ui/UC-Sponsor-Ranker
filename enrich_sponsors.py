"""
enrich_sponsors.py

Adds a company-size proxy to each industry sponsor: the total number
of trials (all diseases) on ClinicalTrials.gov that name the sponsor.

Results are cached in a JSON file so each name is only looked up once.
This file does not score sponsors.
"""

import csv
import json
import os
import time

import requests


# ---------- Settings ----------

API_URL = "https://clinicaltrials.gov/api/v2/studies"

INPUT_FILE = "data/processed/sponsors.csv"
OUTPUT_FILE = "data/processed/sponsors_enriched.csv"
CACHE_FILE = "data/processed/size_cache.json"

# Pause between API calls so we do not overload the service.
PAUSE_SECONDS = 0.5


# ---------- File helpers ----------

def load_sponsors():
    """Read the sponsor feature table."""
    sponsors = []

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            sponsors.append(row)

    return sponsors


def load_cache():
    """Load saved results from earlier runs, or start with an empty cache."""
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    return {}


def save_cache(cache):
    """Save the cache so finished lookups survive if the script stops."""
    with open(CACHE_FILE, "w", encoding="utf-8") as file:
        json.dump(cache, file, indent=2)


def save_sponsors(sponsors):
    """Write the enriched sponsor table to a CSV file."""
    columns = list(sponsors[0].keys())

    with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()

        for row in sponsors:
            writer.writerow(row)


# ---------- API helpers ----------

def fetch_trial_count(sponsor_name):
    """Ask the API how many trials (all diseases) name this sponsor."""
    params = {
        # Quotes make the API search for the exact phrase.
        "query.spons": '"' + sponsor_name + '"',
        "countTotal": "true",
        "pageSize": 1,
        "format": "json",
    }

    response = requests.get(API_URL, params=params, timeout=30)
    response.raise_for_status()

    data = response.json()
    return data.get("totalCount")


def get_trial_count(sponsor_name, cache):
    """Return the trial count for one name, using the cache when possible."""
    if sponsor_name in cache:
        return cache[sponsor_name]

    try:
        count = fetch_trial_count(sponsor_name)
    except requests.RequestException as error:
        # Not saved to the cache, so it will be retried on the next run.
        print("    Could not fetch:", sponsor_name, "-", error)
        return None

    cache[sponsor_name] = count
    save_cache(cache)
    time.sleep(PAUSE_SECONDS)

    return count


# ---------- Main logic ----------

def get_size_for_sponsor(row, cache):
    """
    A merged sponsor can have several names (for example Lilly and Morphic).
    Look up every name and keep the largest count.
    """
    variants = row["name_variants"].split(" | ")
    largest = None

    for name in variants:
        count = get_trial_count(name, cache)

        if count is not None:
            if largest is None:
                largest = count
            elif count > largest:
                largest = count

    return largest


def count_industry(sponsors):
    """Count how many sponsors are industry, for the progress display."""
    total = 0
    for row in sponsors:
        if row["sponsor_class"] == "INDUSTRY":
            total = total + 1
    return total


def enrich(sponsors, cache):
    """Add the all_disease_trials column. Only industry sponsors are looked up."""
    industry_total = count_industry(sponsors)
    done = 0

    for row in sponsors:
        if row["sponsor_class"] == "INDUSTRY":
            done = done + 1
            print("[", done, "/", industry_total, "]", row["sponsor_name"])

            size = get_size_for_sponsor(row, cache)

            if size is None:
                row["all_disease_trials"] = ""
            else:
                row["all_disease_trials"] = size
        else:
            row["all_disease_trials"] = ""

    return sponsors


def print_size_summary(sponsors):
    """Show how industry sponsors spread across size bands, to help choose cut-offs."""
    bands = {
        "1-20": 0,
        "21-100": 0,
        "101-500": 0,
        "501+": 0,
        "missing": 0,
    }
    biggest = []

    for row in sponsors:
        if row["sponsor_class"] != "INDUSTRY":
            continue

        value = row["all_disease_trials"]

        if value == "":
            bands["missing"] = bands["missing"] + 1
            continue

        if value <= 20:
            bands["1-20"] = bands["1-20"] + 1
        elif value <= 100:
            bands["21-100"] = bands["21-100"] + 1
        elif value <= 500:
            bands["101-500"] = bands["101-500"] + 1
        else:
            bands["501+"] = bands["501+"] + 1
            biggest.append(row["sponsor_name"] + " (" + str(value) + ")")

    print("\n=== Industry sponsors by size (all-disease trial count) ===")
    for band in bands:
        print(band, ":", bands[band])

    print("\n=== Sponsors with 501+ trials ===")
    for name in biggest:
        print("   ", name)


def main():
    sponsors = load_sponsors()
    cache = load_cache()

    sponsors = enrich(sponsors, cache)
    save_sponsors(sponsors)

    print_size_summary(sponsors)
    print("\nSaved to", OUTPUT_FILE)


if __name__ == "__main__":
    main()