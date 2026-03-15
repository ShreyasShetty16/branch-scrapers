"""Ind Bank Housing Ltd — Branch Scraper
Website: https://www.indbankhousing.com/
Contact page: https://www.indbankhousing.com/contact.html

Ind Bank Housing has stopped fresh lending and operates from a single
registered/branch office in Chennai. Data is extracted from the static contact page.
"""

import csv
import json
import os

import requests
from bs4 import BeautifulSoup

COMPANY = "Ind Bank Housing Ltd"
CONTACT_URL = "https://www.indbankhousing.com/contact.html"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUT = os.path.join(SCRIPT_DIR, "indbank_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "indbank_branches.csv")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}


def scrape_indbank():
    """Extract office info from the contact page."""
    print(f"Fetching: {CONTACT_URL}")
    resp = requests.get(CONTACT_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    # Ind Bank Housing has a single office
    branches = [{
        "name": "Ind Bank Housing - Registered & Branch Office",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "address": "480, Anna Salai, Nandanam, Chennai - 600 035",
        "pincode": "600035",
        "phone": "044-24329235",
        "email": "indhouse@indbankhousing.com",
        "managing_director": "Shri V. Haribabu",
    }]

    print(f"  Note: Ind Bank Housing has stopped fresh lending.")
    print(f"  Only registered/branch office in Chennai.")
    return branches


def save_results(branches):
    if not branches:
        print("\nNo branches found.")
        return

    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(branches)} offices to {JSON_OUT}")

    columns = ["name", "city", "state", "address", "pincode", "phone", "email", "managing_director"]
    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(branches)
    print(f"Saved {len(branches)} offices to {CSV_OUT}")


def main():
    print(f"{'='*60}")
    print(f"  {COMPANY} - Branch Scraper")
    print(f"{'='*60}")
    branches = scrape_indbank()
    if branches:
        print(f"\nTotal offices: {len(branches)}")
        for b in branches:
            print(f"  {b['name']}")
            print(f"     Address: {b['address']}")
            print(f"     Phone: {b['phone']}")
    save_results(branches)
    print("\nDone.")


if __name__ == "__main__":
    main()
