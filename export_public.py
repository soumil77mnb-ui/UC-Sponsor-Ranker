"""
export_public.py

Creates the public output files from the full ranking:
- output/ranked_sponsors.csv : tier A and B sponsors, key columns only
- output/top_sponsors.md     : the same list as a readable table

Only tiers A and B are published. The full ranking and raw data stay local.
"""

import csv
import os
from datetime import datetime


# ---------- Settings ----------

INPUT_FILE = "data/processed/ranked_sponsors.csv"
RAW_DATA_FILE = "data/raw/trials.json"

OUTPUT_FOLDER = "output"
OUTPUT_CSV = "output/ranked_sponsors.csv"
OUTPUT_MD = "output/top_sponsors.md"

PUBLIC_TIERS = ["A", "B"]

PUBLIC_COLUMNS = [
    "rank",
    "sponsor_name",
    "tier",
    "score",
    "size_band",
    "latest_start_year",
    "reason",
]


# ---------- Functions ----------

def load_ranking():
    """Read the full local ranking."""
    rows = []

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            rows.append(row)

    return rows


def get_data_date():
    """Return the date the raw trial data was downloaded, e.g. '16 December 2026'."""
    timestamp = os.path.getmtime(RAW_DATA_FILE)
    return datetime.fromtimestamp(timestamp).strftime("%d %B %Y")


def select_public_rows(ranking):
    """Keep only tier A and B sponsors, and only the public columns."""
    public_rows = []

    for row in ranking:
        if row["tier"] in PUBLIC_TIERS:
            public_row = {}
            for column in PUBLIC_COLUMNS:
                public_row[column] = row[column]
            public_rows.append(public_row)

    return public_rows


def save_csv(rows):
    """Write the public list as a CSV file."""
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=PUBLIC_COLUMNS)
        writer.writeheader()

        for row in rows:
            writer.writerow(row)


def save_markdown(rows, data_date):
    """Write the public list as a readable Markdown table."""
    lines = []

    lines.append("# Phase 2 Ulcerative Colitis Sponsors: Priority List")
    lines.append("")
    lines.append("Data source: ClinicalTrials.gov API, pulled on " + data_date + ".")
    lines.append("")
    lines.append("- **Tier A:** highest priority (industry sponsors with strong, current activity)")
    lines.append("- **Tier B:** worth monitoring")
    lines.append("")
    lines.append("| Rank | Sponsor | Tier | Score | Size | Reason |")
    lines.append("|---|---|---|---|---|---|")

    for row in rows:
        line = (
            "| " + row["rank"]
            + " | " + row["sponsor_name"]
            + " | " + row["tier"]
            + " | " + row["score"]
            + " | " + row["size_band"]
            + " | " + row["reason"]
            + " |"
        )
        lines.append(line)

    with open(OUTPUT_MD, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")


def main():
    ranking = load_ranking()
    public_rows = select_public_rows(ranking)
    data_date = get_data_date()

    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    save_csv(public_rows)
    save_markdown(public_rows, data_date)

    print("Public sponsors exported:", len(public_rows))
    print("Saved to", OUTPUT_CSV, "and", OUTPUT_MD)


if __name__ == "__main__":
    main()