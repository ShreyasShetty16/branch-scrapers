"""Aavas Financiers Ltd — Branch Scraper
Website: https://www.aavas.in/
Branch page: https://www.aavas.in/branch-locator

Uses two AJAX API endpoints:
  /ajax-branch-by-state?id=STATE → list of {id, branch_name}
  /branch-pin-code?id=BRANCH_ID&type=state → full branch details

Pure requests, no Selenium needed.
"""

import csv
import json
import re
import os
import time

import requests
from bs4 import BeautifulSoup

COMPANY = "Aavas Financiers Ltd"
BASE_URL = "https://www.aavas.in"
BRANCH_PAGE = f"{BASE_URL}/branch-locator"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUT = os.path.join(SCRIPT_DIR, "aavas_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "aavas_branches.csv")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "X-Requested-With": "XMLHttpRequest",
}


def extract_pincode(text: str) -> str:
    matches = re.findall(r'(\d{6})', text)
    return matches[-1] if matches else ""


def scrape_aavas_branches():
    """Fetch all branches via the AJAX API."""
    # First get the list of states from the page
    print(f"Fetching: {BRANCH_PAGE}")
    resp = requests.get(BRANCH_PAGE, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    state_select = soup.find("select", id="state")
    if not state_select:
        print("  ERROR: Could not find state dropdown")
        return []

    states = [(o.get("value", ""), o.text.strip())
              for o in state_select.find_all("option") if o.get("value")]
    print(f"  Found {len(states)} states")

    all_branches = []
    for state_val, state_name in states:
        # Get branches for this state
        url = f"{BASE_URL}/ajax-branch-by-state?id={state_val}"
        resp = requests.get(url, headers=HEADERS, timeout=15)
        branch_list = resp.json() if resp.status_code == 200 else []
        print(f"  {state_name}: {len(branch_list)} branches")

        for bl in branch_list:
            bid = bl.get("id")
            if not bid:
                continue

            # Get full branch details
            url = f"{BASE_URL}/branch-pin-code?id={bid}&type=state"
            resp = requests.get(url, headers=HEADERS, timeout=15)
            details_list = resp.json() if resp.status_code == 200 else []

            for d in details_list:
                address = d.get("branch_address", "")
                branch = {
                    "name": d.get("branch_name", bl.get("branch_name", "")),
                    "state": state_name,
                    "address": address,
                    "pincode": extract_pincode(address),
                    "phone": d.get("branch_phone", ""),
                    "email": d.get("branch_email", ""),
                    "latitude": d.get("latitude", ""),
                    "longitude": d.get("longitude", ""),
                }
                all_branches.append(branch)

            time.sleep(0.1)

    return all_branches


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
    priority = ["name", "state", "address", "pincode", "phone", "email", "latitude", "longitude"]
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

    branches = scrape_aavas_branches()

    if branches:
        print(f"\nTotal branches found: {len(branches)}")
        state_counts = {}
        for b in branches:
            s = b.get("state", "Unknown")
            state_counts[s] = state_counts.get(s, 0) + 1
        print("\nBranches by state:")
        for state, count in sorted(state_counts.items()):
            print(f"  {state}: {count}")

        print(f"\nSample (first 3):")
        for b in branches[:3]:
            print(f"  {b['name']} ({b['state']})")
            print(f"     Address: {b.get('address', 'N/A')[:80]}")

    save_results(branches)
    print("\nDone.")


if __name__ == "__main__":
    main()
