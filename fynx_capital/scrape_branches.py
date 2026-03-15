"""Fynx Capital Ltd — Branch Scraper

Website: https://fynxcapital.com/
Status:  Fynx Capital is an MSME lending company (not housing finance).
         They have only a registered office address — no branch network or locator.
"""

import sys
import os
import json

import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

COMPANY = "Fynx Capital Ltd"
JSON_OUT = os.path.join(SCRIPT_DIR, "fynx_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "fynx_branches.csv")


def main():
    print(f"{'=' * 60}")
    print(f"  {COMPANY} — Branch Scraper")
    print(f"{'=' * 60}")
    print()
    print("  STATUS: MSME lending company (not housing finance).")
    print("  Only registered office — no branch network.")
    print()

    branches = [
        {
            "name": "Fynx Capital Ltd — Registered Office",
            "address": "Office No. 101, 1st Floor, Sai Arcade, Plot No. 81, "
                       "Sector 11, CBD Belapur, Navi Mumbai, Maharashtra 400614",
            "city": "Navi Mumbai",
            "state": "Maharashtra",
            "pincode": "400614",
            "type": "Registered Office",
            "note": "MSME lender, not housing finance. No branch network.",
        },
    ]

    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"  JSON saved: {JSON_OUT}")

    df = pd.DataFrame(branches)
    df.to_csv(CSV_OUT, index=False, encoding="utf-8-sig")
    print(f"  CSV saved:  {CSV_OUT}")

    print(f"\n{'=' * 60}")
    print("  Done.")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
