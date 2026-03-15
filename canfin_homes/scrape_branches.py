"""Can Fin Homes Ltd — Branch Scraper
Website: https://www.canfinhomes.com/
Branch page: https://canfinhomes.com/Branch/BranchLocator

All 249 branches are rendered server-side in static HTML.
No Selenium needed — pure requests + BeautifulSoup.
"""

import csv
import json
import re
import os
import sys

import requests
from bs4 import BeautifulSoup

COMPANY = "Can Fin Homes Ltd"
BRANCH_URL = "https://canfinhomes.com/Branch/BranchLocator"
# Output files saved in the same directory as this script
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUT = os.path.join(SCRIPT_DIR, "canfin_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "canfin_branches.csv")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}


def fix_email(raw: str) -> str:
    """Convert 'name[at]canfinhomes[dot]com' to 'name@canfinhomes.com'."""
    return raw.replace("[at]", "@").replace("[dot]", ".").strip()


def extract_pincode(text: str) -> str:
    """Extract 6-digit Indian pincode from address text."""
    # Look for pincode patterns like -560001, - 560 001, PIN: 560001
    matches = re.findall(r'\b(\d{3}\s?\d{3})\b', text)
    for m in matches:
        clean = m.replace(" ", "")
        if len(clean) == 6 and clean[0] in "1234567890":
            return clean
    return ""


def scrape_canfin_branches():
    """Fetch and parse all branches from the static HTML page."""
    print(f"Fetching: {BRANCH_URL}")
    resp = requests.get(BRANCH_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    print(f"  Page size: {len(resp.text):,} bytes")

    soup = BeautifulSoup(resp.text, "html.parser")

    # The page renders branches as repeated blocks of text.
    # Each branch block contains: serial_no, branch_name, address, phone, email
    # We'll get the full text and parse it with regex.
    full_text = soup.get_text(separator="\n")

    # Clean up: remove excessive blank lines
    lines = [line.strip() for line in full_text.split("\n") if line.strip()]

    branches = []
    i = 0
    while i < len(lines):
        # Look for a line that is just a number (serial number)
        if re.match(r'^\d{1,3}$', lines[i]):
            serial = int(lines[i])
            branch = {"serial": serial}

            # Next line should be the branch name
            if i + 1 < len(lines):
                branch["name"] = lines[i + 1]
                i += 2
            else:
                i += 1
                continue

            # Collect address lines until we hit a phone or email pattern
            address_parts = []
            while i < len(lines):
                line = lines[i]
                # Check if this line is an email
                if "[at]" in line and "[dot]" in line:
                    branch["email"] = fix_email(line)
                    i += 1
                    break
                # Check if this line looks like a phone number
                # Phone patterns: starts with 0, or is 10 digits, or has dashes
                if re.match(r'^[\d\s\-\/\(\)\+,]+$', line) and len(line) >= 7:
                    branch["phone"] = line.strip()
                    i += 1
                    continue
                # Check if next serial number (means we're done with this branch)
                if re.match(r'^\d{1,3}$', line) and not address_parts:
                    break
                if re.match(r'^\d{1,3}$', line) and address_parts:
                    # Could be a new branch serial - check if it's sequential
                    potential_serial = int(line)
                    if potential_serial == serial + 1:
                        break
                    # Otherwise it might be part of address
                    address_parts.append(line)
                    i += 1
                    continue

                address_parts.append(line)
                i += 1

            if address_parts:
                full_address = ", ".join(address_parts)
                # Clean up "CAN FIN HOMES LIMITED," prefix
                full_address = re.sub(
                    r'^CAN FIN HOMES LIMITED\s*[,.]?\s*',
                    '', full_address, flags=re.IGNORECASE
                )
                # Also handle "Can Fin Homes Limited," prefix
                full_address = re.sub(
                    r'^Can Fin Homes Limited\s*[,.]?\s*',
                    '', full_address, flags=re.IGNORECASE
                )
                branch["address"] = full_address.strip().strip(",").strip()

            # Extract pincode from address
            if branch.get("address"):
                pincode = extract_pincode(branch["address"])
                if pincode:
                    branch["pincode"] = pincode

            branches.append(branch)
        else:
            i += 1

    return branches


def save_results(branches):
    """Save branches to JSON and CSV files."""
    if not branches:
        print("\nNo branches found.")
        return

    # Save JSON
    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(branches)} branches to {JSON_OUT}")

    # Save CSV
    all_keys = set()
    for b in branches:
        all_keys.update(b.keys())
    priority = ["serial", "name", "address", "pincode", "phone", "email"]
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

    branches = scrape_canfin_branches()

    if branches:
        # Print sample
        print(f"\nTotal branches found: {len(branches)}")
        print(f"\nSample (first 3):")
        for b in branches[:3]:
            print(f"  #{b.get('serial', '?')} {b.get('name', 'N/A')}")
            print(f"     Address: {b.get('address', 'N/A')[:80]}...")
            print(f"     Phone: {b.get('phone', 'N/A')}")
            print(f"     Email: {b.get('email', 'N/A')}")

    save_results(branches)
    print("\nDone.")


if __name__ == "__main__":
    main()
