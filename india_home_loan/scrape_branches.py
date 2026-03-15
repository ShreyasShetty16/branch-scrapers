"""India Home Loan Ltd — Branch Scraper
Website: https://www.indiahomeloan.co.in/
Contact page: https://www.indiahomeloan.co.in/Home/ContactUs

Branch data is listed on the Contact Us page as city + address pairs.
Pure requests + BeautifulSoup. No Selenium needed.
"""

import csv
import json
import re
import os

import requests
from bs4 import BeautifulSoup

COMPANY = "India Home Loan Ltd"
CONTACT_URL = "https://www.indiahomeloan.co.in/Home/ContactUs"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUT = os.path.join(SCRIPT_DIR, "india_home_loan_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "india_home_loan_branches.csv")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}

# Map cities to states
CITY_STATE_MAP = {
    "Mumbai": "Maharashtra",
    "Jalgaon": "Maharashtra",
    "Ahmedabad": "Gujarat",
    "Surat": "Gujarat",
    "Vadodara": "Gujarat",
    "Rajkot": "Gujarat",
    "Kutch": "Gujarat",
    "Patan": "Gujarat",
    "Jodhpur": "Rajasthan",
    "New Delhi": "Delhi",
    "Delhi": "Delhi",
}


def extract_pincode(text: str) -> str:
    matches = re.findall(r'(\d{6})', text)
    return matches[-1] if matches else ""


def scrape_ihl_branches():
    """Extract branch data from the Contact Us page."""
    print(f"Fetching: {CONTACT_URL}")
    resp = requests.get(CONTACT_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    print(f"  Page size: {len(resp.text):,} bytes")

    soup = BeautifulSoup(resp.text, "html.parser")
    branches = []

    # Branch entries are in divs with a city heading and address paragraph
    # Look for paired city + address patterns within the contact section
    # Each branch block has: <city_name>\n<full_address_with_pincode>
    
    # Find the contact/branch section specifically
    contact_section = None
    for section in soup.find_all(["div", "section"]):
        text = section.get_text()
        if "Headquarter" in text and "Branches" in text:
            contact_section = section
            break
    
    if not contact_section:
        contact_section = soup  # fallback to full page
    
    text = contact_section.get_text(separator="\n")
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    
    i = 0
    while i < len(lines):
        line = lines[i]
        # A city name: short, no digits, and the NEXT line must contain a pincode
        if (len(line) < 30 and not re.search(r'\d', line) 
                and line in CITY_STATE_MAP
                and i + 1 < len(lines) 
                and re.search(r'\d{6}', lines[i + 1])):
            city = line
            address = lines[i + 1].strip()
            branch = {
                "name": f"India Home Loan - {city}",
                "city": city,
                "state": CITY_STATE_MAP.get(city, ""),
                "address": address,
                "pincode": extract_pincode(address),
            }
            branches.append(branch)
            i += 2
            continue
        i += 1

    # Add company email from homepage
    if branches:
        branches[0]["email"] = "customercare@indiahomeloan.co.in"
        branches[0]["is_head_office"] = True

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
    priority = ["name", "city", "state", "address", "pincode", "email", "is_head_office"]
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

    branches = scrape_ihl_branches()

    if branches:
        print(f"\nTotal branches found: {len(branches)}")
        for b in branches:
            print(f"  {b['name']} ({b.get('state', '')})")
            print(f"     Address: {b['address']}")
            print(f"     Pincode: {b.get('pincode', 'N/A')}")
    else:
        print("\nNo branches found.")

    save_results(branches)
    print("\nDone.")


if __name__ == "__main__":
    main()
