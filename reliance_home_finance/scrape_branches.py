"""Reliance Home Finance Ltd — Branch Scraper

Original website: https://www.reliancehomefinance.com/ (no longer active)
Servicing portal: https://www.authum.com/credit.php

Status:  Reliance Home Finance was acquired by Authum Investment & Infrastructure Ltd.
         Loan servicing is handled through Authum's portal. There is no public branch
         locator — customers are directed to the Authum credit portal or helpline.
"""

import sys
import os
import json

import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

COMPANY = "Reliance Home Finance Ltd (now Authum)"
JSON_OUT = os.path.join(SCRIPT_DIR, "reliance_home_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "reliance_home_branches.csv")


def main():
    print(f"{'=' * 60}")
    print(f"  {COMPANY} — Branch Scraper")
    print(f"{'=' * 60}")
    print()
    print("  STATUS: Company acquired by Authum Investment & Infrastructure Ltd.")
    print("  Loan servicing via https://www.authum.com/credit.php")
    print("  No public branch locator available.")
    print()

    branches = [
        {
            "name": "Authum Investment & Infrastructure (Reliance Home Finance servicing)",
            "address": "Reliance Centre, 4th Floor, South Wing, Off Western Express Highway, "
                       "Santacruz East, Mumbai, Maharashtra 400055",
            "city": "Mumbai",
            "state": "Maharashtra",
            "pincode": "400055",
            "phone": "022-3303 1000",
            "email": "customercare@authum.com",
            "type": "Corporate Office",
            "note": "Reliance Home Finance acquired by Authum. No branch network.",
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
