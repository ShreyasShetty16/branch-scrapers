"""PNB Housing Finance Ltd — Branch Scraper (Roshni Branches)
Website: https://www.pnbhousing.com/
Branch page: https://www.pnbhousing.com/home-loan/roshni-home-loans/branch-locator

Uses the Liferay portlet AJAX API:
  cmd=state  → returns cities for a state
  cmd=city   → returns branch names for a city
  cmd=getMapData → returns address/lat/lng for a branch

Pure requests, no Selenium needed.
"""

import csv
import json
import os
import time

import requests

COMPANY = "PNB Housing Finance Ltd"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUT = os.path.join(SCRIPT_DIR, "pnb_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "pnb_branches.csv")

API_URL = (
    "https://www.pnbhousing.com/home-loan/roshni-home-loans/branch-locator"
    "?p_p_id=com_pnb_roshni_locate_branches_RoshniLocateBranchPortlet_INSTANCE_tgto"
    "&p_p_lifecycle=2&p_p_state=normal&p_p_mode=view&p_p_cacheability=cacheLevelPage"
)
PREFIX = "_com_pnb_roshni_locate_branches_RoshniLocateBranchPortlet_INSTANCE_tgto_"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "X-Requested-With": "XMLHttpRequest",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
}

STATES = [
    "Andhra Pradesh", "Assam", "Chhattisgarh", "Delhi", "Gujarat", "Haryana",
    "Karnataka", "Madhya Pradesh", "Maharashtra", "Rajasthan", "Tamil Nadu",
    "Telangana", "Uttar Pradesh", "Uttrakhand",
]


def api_call(cmd: str, param_name: str, param_value: str) -> dict:
    """Make a POST request to the Liferay portlet API."""
    data = f"{PREFIX}cmd={cmd}&{PREFIX}{param_name}={param_value}"
    resp = requests.post(API_URL, data=data, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return resp.json() if resp.text else {}


def scrape_pnb_branches():
    """Fetch all branches via the Liferay portlet API."""
    all_branches = []

    for state in STATES:
        # Get cities for this state
        result = api_call("state", "state", state)
        cities = result.get("output", [])
        print(f"  {state}: {len(cities)} cities")

        for city in cities:
            # Get branch names for this city
            result = api_call("city", "city", city)
            branch_names = result.get("output", [])

            for name in branch_names:
                # Get branch details (address, lat/lng)
                details = api_call("getMapData", "branch", name)

                branch = {
                    "name": name,
                    "city": city,
                    "state": state,
                    "address": details.get("address", ""),
                    "latitude": details.get("latitude", ""),
                    "longitude": details.get("longitude", ""),
                }
                all_branches.append(branch)

            if branch_names:
                print(f"    {city}: {len(branch_names)} branches")

            time.sleep(0.2)  # Be polite

    return all_branches


def save_results(branches):
    """Save branches to JSON and CSV files."""
    if not branches:
        print("\nNo branches found.")
        return

    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(branches)} branches to {JSON_OUT}")

    columns = ["name", "city", "state", "address", "latitude", "longitude"]
    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(branches)
    print(f"Saved {len(branches)} branches to {CSV_OUT}")


def main():
    print(f"{'='*60}")
    print(f"  {COMPANY} - Branch Scraper (Roshni)")
    print(f"{'='*60}")

    branches = scrape_pnb_branches()

    if branches:
        print(f"\nTotal branches found: {len(branches)}")
        print(f"\nSample (first 3):")
        for b in branches[:3]:
            print(f"  {b['name']} ({b['city']}, {b['state']})")
            print(f"     Address: {b.get('address', 'N/A')[:80]}")

    save_results(branches)
    print("\nDone.")


if __name__ == "__main__":
    main()
