"""HUDCO (Housing & Urban Development Corp) — Regional Office Scraper
Website: https://hudco.org.in/
Data source: https://m.indiacustomercare.com/housing-and-urban-development-corporation-ltd-hudco-contact-no

HUDCO has 20 regional offices + 1 corporate office (not retail branches).
Data is scraped from the customer care directory which lists all regional offices.
"""

import csv
import json
import re
import os

import requests
from bs4 import BeautifulSoup

COMPANY = "HUDCO (Housing & Urban Development Corp)"
DATA_URL = "https://m.indiacustomercare.com/housing-and-urban-development-corporation-ltd-hudco-contact-no"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUT = os.path.join(SCRIPT_DIR, "hudco_offices.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "hudco_offices.csv")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}

def fix_email(raw: str) -> str:
    e = raw.replace("[at]", "@").replace("[dot]", ".").strip()
    return re.sub(r'\s+', '', e)  # remove all whitespace

def extract_pincode(text: str) -> str:
    matches = re.findall(r'(\d{6})', text)
    return matches[0] if matches else ""

def scrape_hudco_offices():
    """Parse HUDCO regional offices from the customer care page."""
    print(f"Fetching: {DATA_URL}")
    resp = requests.get(DATA_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    offices = []

    # Find all tables - the regional offices table has columns: Sr No, Location, Contact No, Email, Address
    tables = soup.find_all("table")
    for table in tables:
        rows = table.find_all("tr")
        headers = []
        for row in rows:
            cells = row.find_all(["th", "td"])
            texts = [c.get_text(separator=" ", strip=True) for c in cells]

            if not headers:
                header_text = " ".join(texts).lower()
                if "location" in header_text and "address" in header_text:
                    headers = [t.strip().lower().replace(" ", "_") for t in texts]
                    continue

            if headers and len(texts) >= 4:
                office = {}
                for i, val in enumerate(texts):
                    if i < len(headers):
                        key = headers[i]
                        if "sr" in key:
                            office["serial"] = val
                        elif "location" in key:
                            office["name"] = f"HUDCO Regional Office - {val}"
                            office["city"] = val
                        elif "contact" in key:
                            office["phone"] = val
                        elif "email" in key:
                            office["email"] = fix_email(val)
                        elif "address" in key:
                            office["address"] = val
                            pincode = extract_pincode(val)
                            if pincode:
                                office["pincode"] = pincode

                if office.get("city"):
                    offices.append(office)

    # Add corporate office
    offices.insert(0, {
        "serial": "0",
        "name": "HUDCO Corporate Office",
        "city": "New Delhi",
        "phone": "011-24649610",
        "email": "grievance@hudco.org",
        "address": "HUDCO Bhawan, Core-7-A, India Habitat Centre, Lodhi Road, New Delhi - 110003",
        "pincode": "110003",
    })

    return offices


def save_results(offices):
    if not offices:
        print("\nNo offices found.")
        return

    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(offices, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(offices)} offices to {JSON_OUT}")

    all_keys = set()
    for b in offices:
        all_keys.update(b.keys())
    priority = ["serial", "name", "city", "address", "pincode", "phone", "email"]
    columns = [c for c in priority if c in all_keys]
    columns += sorted(all_keys - set(columns))

    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(offices)
    print(f"Saved {len(offices)} offices to {CSV_OUT}")


def main():
    print(f"{'='*60}")
    print(f"  {COMPANY} - Regional Office Scraper")
    print(f"{'='*60}")

    offices = scrape_hudco_offices()

    if offices:
        print(f"\nTotal offices found: {len(offices)}")
        print(f"\nSample (first 3):")
        for o in offices[:3]:
            print(f"  {o.get('name', 'N/A')}")
            print(f"     Address: {o.get('address', 'N/A')[:80]}...")
            print(f"     Phone: {o.get('phone', 'N/A')}")
            print(f"     Email: {o.get('email', 'N/A')}")

    save_results(offices)
    print("\nDone.")


if __name__ == "__main__":
    main()
