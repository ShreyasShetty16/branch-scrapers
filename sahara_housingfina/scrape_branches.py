"""Sahara Housingfina Corporation Ltd — Branch Scraper

Website: https://www.saharahousingfina.com/
Status:  UNREACHABLE — SSL certificate error / site is down.
         The Sahara group's housing finance operations have been
         largely wound down.
"""

import sys
import os
import json

import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

COMPANY = "Sahara Housingfina Corporation Ltd"
JSON_OUT = os.path.join(SCRIPT_DIR, "sahara_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "sahara_branches.csv")


def main():
    print(f"{'=' * 60}")
    print(f"  {COMPANY} — Branch Scraper")
    print(f"{'=' * 60}")
    print()
    print("  STATUS: Website (saharahousingfina.com) has SSL errors / is down.")
    print("  Sahara group housing finance operations largely wound down.")
    print()

    branches = []

    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"  JSON saved: {JSON_OUT} (empty — site unreachable)")

    df = pd.DataFrame(branches)
    df.to_csv(CSV_OUT, index=False, encoding="utf-8-sig")
    print(f"  CSV saved:  {CSV_OUT}")

    print(f"\n{'=' * 60}")
    print("  Done.")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
