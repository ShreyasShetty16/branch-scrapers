"""GIC Housing Finance Ltd — Branch Scraper
Website: https://gichfindia.com/
Data source: https://customercarelink.com/en/gic-housing-finance-ltd-customer-care-numbers/

Page structure: branches grouped by state, each entry has City, Phone, Email, Address.
Pure requests + BeautifulSoup.
"""

import csv
import json
import re
import os

import requests
from bs4 import BeautifulSoup

COMPANY = "GIC Housing Finance Ltd"
DATA_URL = "https://customercarelink.com/en/gic-housing-finance-ltd-customer-care-numbers/"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUT = os.path.join(SCRIPT_DIR, "gic_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "gic_branches.csv")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}

INDIAN_STATES = {
    "andhra pradesh", "arunachal pradesh", "assam", "bihar", "chhattisgarh",
    "goa", "gujarat", "haryana", "himachal pradesh", "jharkhand", "karnataka",
    "kerala", "madhya pradesh", "maharashtra", "manipur", "meghalaya",
    "mizoram", "nagaland", "odisha", "punjab", "rajasthan", "sikkim",
    "tamil nadu", "telangana", "tripura", "uttar pradesh", "uttarakhand",
    "west bengal", "delhi", "chandigarh", "puducherry", "jammu and kashmir",
}


def extract_pincode(text: str) -> str:
    matches = re.findall(r'(\d{6})', text)
    return matches[-1] if matches else ""


def is_email(line: str) -> bool:
    """Check if line is an email (including obfuscated [email protected] patterns)."""
    return "@" in line or "[email" in line.lower() or "protected" in line.lower()


def is_phone(line: str) -> bool:
    """Check if line is a phone number."""
    cleaned = re.sub(r'[\s\-\(\)\+\/,]', '', line)
    return bool(cleaned) and cleaned.isdigit() and len(cleaned) >= 7


def scrape_gic_branches():
    """Parse GIC Housing branch offices from the customer care page."""
    print(f"Fetching: {DATA_URL}")
    resp = requests.get(DATA_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    content = soup.find("div", class_="entry-content") or soup

    text = content.get_text(separator="\n")
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    branches = []
    current_state = ""

    # Find "Branch offices" section
    start = 0
    for i, l in enumerate(lines):
        if "branch offices" in l.lower():
            start = i + 1
            break

    # Skip header row
    skip = {"city", "contact no.", "email", "address", "n/a", "copy", "call now"}
    i = start
    while i < len(lines) and lines[i].lower() in skip:
        i += 1

    while i < len(lines):
        line = lines[i]
        low = line.lower()

        # Skip noise
        if low in skip:
            i += 1
            continue

        # State name
        if low in INDIAN_STATES:
            current_state = line
            i += 1
            continue

        # Skip emails and phones at top level (orphaned)
        if is_email(line) or is_phone(line):
            i += 1
            continue

        # This should be a city name — start a branch entry
        # City: short, no digits (mostly), no @
        if (len(line) < 50 and not is_email(line) and not is_phone(line)
                and not re.search(r'\d{6}', line) and current_state):

            branch = {
                "name": f"GIC Housing - {line}",
                "city": line,
                "state": current_state,
            }
            i += 1

            # Next lines: phone (or N/A), email, address
            while i < len(lines):
                l = lines[i]

                if l.lower() in skip:
                    i += 1
                    continue

                # Email line
                if is_email(l):
                    # Try to extract actual email if not obfuscated
                    email_match = re.search(r'[\w.\-]+@[\w.\-]+\.\w+', l)
                    if email_match:
                        branch["email"] = email_match.group()
                    i += 1
                    continue

                # Phone line
                if is_phone(l):
                    branch["phone"] = l
                    i += 1
                    continue

                # Address line (long or contains pincode)
                if re.search(r'\d{6}', l) or len(l) > 40:
                    branch["address"] = l
                    pincode = extract_pincode(l)
                    if pincode:
                        branch["pincode"] = pincode
                    i += 1
                    break

                # Hit next state or city — stop
                if l.lower() in INDIAN_STATES:
                    break
                if len(l) < 50 and not re.search(r'\d', l):
                    break

                i += 1

            branches.append(branch)
        else:
            i += 1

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
    priority = ["name", "city", "state", "address", "pincode", "phone", "email"]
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

    branches = scrape_gic_branches()
    if branches:
        print(f"\nTotal branches found: {len(branches)}")
        print(f"\nSample (first 5):")
        for b in branches[:5]:
            print(f"  {b.get('name')} ({b.get('state')})")
            print(f"     Address: {b.get('address', 'N/A')[:80]}")
            print(f"     Phone: {b.get('phone', 'N/A')}")
            print(f"     Email: {b.get('email', 'N/A')}")

    save_results(branches)
    print("\nDone.")


if __name__ == "__main__":
    main()
