"""Ruparel Food Products Ltd — Branch Scraper

Website: https://www.ruparelfoods.com/
Status:  NOT HOUSING FINANCE — This is a food products company.
         No branch locator. Included as requested.
"""

import sys
import os
import json

import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

COMPANY = "Ruparel Food Products Ltd"
JSON_OUT = os.path.join(SCRIPT_DIR, "ruparel_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "ruparel_branches.csv")


def main():
    print(f"{'=' * 60}")
    print(f"  {COMPANY} — Branch Scraper")
    print(f"{'=' * 60}")
    print()
    print("  STATUS: Food products company (not housing finance).")
    print("  No branch locator available.")
    print()

    branches = []

    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"  JSON saved: {JSON_OUT} (empty — not a housing finance company)")

    df = pd.DataFrame(branches)
    df.to_csv(CSV_OUT, index=False, encoding="utf-8-sig")
    print(f"  CSV saved:  {CSV_OUT}")

    print(f"\n{'=' * 60}")
    print("  Done.")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
