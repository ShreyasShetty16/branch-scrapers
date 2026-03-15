"""Sammaan Capital Ltd (formerly Indiabulls Housing Finance) — Branch Scraper

Website: https://www.sammaancapital.com/
Status:  BLOCKED — Website is behind Incapsula/Imperva WAF.
         All pages return a tiny iframe challenge response.
         Cannot scrape with requests/BeautifulSoup. Requires Selenium.

Note:    Install selenium to enable scraping:
           pip install selenium webdriver-manager
"""

import sys
import os
import json

import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

COMPANY = "Sammaan Capital Ltd"
BASE_URL = "https://www.sammaancapital.com"
JSON_OUT = os.path.join(SCRIPT_DIR, "sammaan_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "sammaan_branches.csv")


def main():
    print(f"{'=' * 60}")
    print(f"  {COMPANY} — Branch Scraper")
    print(f"{'=' * 60}")
    print()
    print("  STATUS: Website behind Incapsula/Imperva WAF.")
    print("  All requests return a JavaScript challenge page.")
    print()
    print("  To scrape this site, you need:")
    print("    1. Install: pip install selenium webdriver-manager")
    print("    2. Google Chrome browser installed")
    print()

    # Provide registered/corporate office as minimum data
    branches = [
        {
            "name": "Sammaan Capital — Registered Office",
            "address": "M-62 & 63, First Floor, Connaught Place, New Delhi 110001",
            "city": "New Delhi",
            "state": "Delhi",
            "pincode": "110001",
            "phone": "011-4390 9000",
            "type": "Registered Office",
        },
        {
            "name": "Sammaan Capital — Corporate Office",
            "address": "One International Center, Tower 1, 5th Floor, "
                       "Senapati Bapat Marg, Elphinstone Road, Mumbai 400013",
            "city": "Mumbai",
            "state": "Maharashtra",
            "pincode": "400013",
            "phone": "022-6189 1800",
            "type": "Corporate Office",
        },
    ]

    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"  JSON saved: {JSON_OUT} (offices only)")

    df = pd.DataFrame(branches)
    df.to_csv(CSV_OUT, index=False, encoding="utf-8-sig")
    print(f"  CSV saved:  {CSV_OUT}")

    print(f"\n  NOTE: Only registered/corporate offices saved. Full branch list")
    print(f"        requires Selenium (site has Incapsula WAF protection).")
    print(f"\n{'=' * 60}")
    print("  Done.")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
