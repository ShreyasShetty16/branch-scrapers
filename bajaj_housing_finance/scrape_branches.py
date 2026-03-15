"""Bajaj Housing Finance Ltd — Branch Scraper
Website: https://www.bajajhousingfinance.in/
Branch Locator: https://www.bajajhousingfinance.in/branch-locator

Uses a static JSON file served by the Liferay CMS:
  /documents/37350/7953389/bhfl-map-locations.json
Contains all branch locations with lat/lng, address, city, state, phone, postal code.

Pure requests, no Selenium needed.
"""

import csv
import json
import os

import requests

COMPANY = "Bajaj Housing Finance Ltd"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUT = os.path.join(SCRIPT_DIR, "bajaj_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "bajaj_branches.csv")

DATA_URL = "https://www.bajajhousingfinance.in/documents/37350/7953389/bhfl-map-locations.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}


def scrape_bajaj_branches():
    """Fetch all branches from the static JSON data file."""
    print(f"Fetching: {DATA_URL}")
    resp = requests.get(DATA_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    raw_data = resp.json()
    print(f"  Got {len(raw_data)} location entries")

    branches = []
    for item in raw_data:
        pos = item.get("position", {})
        branch = {
            "name": (item.get("branch_name") or item.get("name") or "").strip(),
            "city": (item.get("city") or "").strip(),
            "state": (item.get("state") or "").strip(),
            "address": (item.get("detailed_address") or item.get("formatted_address") or "").strip(),
            "pincode": (item.get("postal") or "").strip(),
            "phone": (item.get("primary_phone") or "").strip(),
            "type": (item.get("type") or "").strip(),
            "service": (item.get("servicename") or "").strip(),
            "latitude": pos.get("lat", ""),
            "longitude": pos.get("lng", ""),
            "google_place_id": (item.get("place_id") or "").strip(),
        }
        # Clean empty fields
        branch = {k: v for k, v in branch.items() if v}
        branches.append(branch)

    return branches


def save_results(branches):
    if not branches:
        print("\nNo branches found.")
        return

    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(branches)} branches to {JSON_OUT}")

    all_keys = set()
    for b in branches:
        all_keys.update(b.keys())
    priority = ["name", "city", "state", "address", "pincode", "phone",
                "type", "service", "latitude", "longitude", "google_place_id"]
    columns = [c for c in priority if c in all_keys]
    columns += sorted(all_keys - set(columns))

    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(branches)
    print(f"Saved {len(branches)} branches to {CSV_OUT}")


def main():
    print(f"{'='*60}")
    print(f"  {COMPANY} - Branch Scraper")
    print(f"{'='*60}")

    branches = scrape_bajaj_branches()

    if branches:
        print(f"\nTotal branches found: {len(branches)}")

        state_counts = {}
        for b in branches:
            s = b.get("state", "Unknown")
            state_counts[s] = state_counts.get(s, 0) + 1
        print("\nBranches by state:")
        for s, c in sorted(state_counts.items()):
            print(f"  {s}: {c}")

        print(f"\nSample (first 3):")
        for b in branches[:3]:
            print(f"  {b.get('name', 'N/A')} ({b.get('city', '')}, {b.get('state', '')})")
            print(f"     Address: {b.get('address', 'N/A')[:80]}")

    save_results(branches)
    print("\nDone.")


if __name__ == "__main__":
    main()
