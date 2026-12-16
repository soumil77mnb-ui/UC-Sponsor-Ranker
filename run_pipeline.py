"""
run_pipeline.py

Runs the full pipeline in order with one command:
1. Fetch Phase 2 ulcerative colitis trials from ClinicalTrials.gov
2. Build the sponsor feature table (sponsor names are cleaned here)
3. Add the company size proxy (cached API lookups)
4. Score, tier and rank sponsors
5. Check how stable the ranking is when weights change

Review tools (explore_data.py, clean_sponsor_names.py) are run separately.
"""

import build_sponsor_table
import enrich_sponsors
import fetch_trials
import score_sponsors
import sensitivity_check
import export_public

def run_step(number, title, step_function):
    """Print a clear header, then run one pipeline step."""
    print("\n" + "=" * 60)
    print("STEP", number, ":", title)
    print("=" * 60)

    step_function()


def main():
    run_step(1, "Fetch trials from ClinicalTrials.gov", fetch_trials.main)
    run_step(2, "Build sponsor feature table", build_sponsor_table.main)
    run_step(3, "Add company size proxy", enrich_sponsors.main)
    run_step(4, "Score and rank sponsors", score_sponsors.main)
    run_step(5, "Export public priority list", export_public.main)
    run_step(6, "Check ranking stability", sensitivity_check.main)

    print("\nPipeline finished.")


if __name__ == "__main__":
    main()