"""
Aadhar Housing Finance - Branch Details Scraper
================================================
Scrapes complete branch details from https://aadharhousing.com
Uses Selenium to handle the dynamically-loaded branch locator page.

Requirements:
    pip install selenium webdriver-manager beautifulsoup4 pandas

Usage:
    python scrape_aadhar_branches.py
"""

import csv
import json
import time
import sys
from pathlib import Path

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait, Select
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import (
        TimeoutException,
        NoSuchElementException,
        StaleElementReferenceException,
    )
except ImportError:
    print("selenium is required. Install it with: pip install selenium")
    sys.exit(1)

try:
    from webdriver_manager.chrome import ChromeDriverManager
except ImportError:
    ChromeDriverManager = None

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

try:
    import pandas as pd
except ImportError:
    pd = None


BRANCH_LOCATOR_URL = "https://aadharhousing.com/other/branch-locator"
OUTPUT_JSON = "aadhar_branches.json"
OUTPUT_CSV = "aadhar_branches.csv"


def create_driver():
    """Create a headless Chrome WebDriver."""
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )

    if ChromeDriverManager:
        service = Service(ChromeDriverManager().install())
        return webdriver.Chrome(service=service, options=options)
    else:
        return webdriver.Chrome(options=options)


def extract_branch_card(card_element):
    """Extract branch details from a single branch card/result element."""
    branch = {}
    try:
        # Try common patterns for branch name
        for selector in ["h3", "h4", ".branch-name", ".name", ".title", "strong"]:
            try:
                el = card_element.find_element(By.CSS_SELECTOR, selector)
                if el.text.strip():
                    branch["name"] = el.text.strip()
                    break
            except NoSuchElementException:
                continue

        # Extract full text content and parse address/phone/email
        full_text = card_element.text.strip()
        branch["raw_text"] = full_text

        # Try to find address
        for selector in [".address", ".branch-address", "p", ".addr"]:
            try:
                el = card_element.find_element(By.CSS_SELECTOR, selector)
                if el.text.strip() and len(el.text.strip()) > 10:
                    branch["address"] = el.text.strip()
                    break
            except NoSuchElementException:
                continue

        # Try to find phone numbers
        for selector in ["a[href^='tel:']", ".phone", ".contact"]:
            try:
                el = card_element.find_element(By.CSS_SELECTOR, selector)
                branch["phone"] = el.text.strip()
                break
            except NoSuchElementException:
                continue

        # Try to find email
        for selector in ["a[href^='mailto:']", ".email"]:
            try:
                el = card_element.find_element(By.CSS_SELECTOR, selector)
                branch["email"] = el.text.strip()
                break
            except NoSuchElementException:
                continue

    except StaleElementReferenceException:
        pass

    return branch if branch.get("name") or branch.get("raw_text") else None


def scrape_branch_locator(driver):
    """
    Scrape branches from the main branch locator page.
    The page uses dynamic dropdowns (state -> city -> branch).
    """
    print(f"\n{'='*60}")
    print("Scraping: Aadhar Housing Branch Locator")
    print(f"URL: {BRANCH_LOCATOR_URL}")
    print(f"{'='*60}\n")

    driver.get(BRANCH_LOCATOR_URL)
    all_branches = []

    # Wait for page to fully load
    time.sleep(5)

    # Debug: save page source for analysis
    page_source = driver.page_source
    if BeautifulSoup:
        soup = BeautifulSoup(page_source, "html.parser")
        # Look for select dropdowns (state/city selectors)
        selects = soup.find_all("select")
        print(f"Found {len(selects)} dropdown(s) on page")
        for s in selects:
            print(f"  - id='{s.get('id', '')}' name='{s.get('name', '')}' "
                  f"class='{s.get('class', '')}' options={len(s.find_all('option'))}")

    # Try to find state dropdown
    state_select = None
    for selector in [
        "select#state", "select[name='state']", "select.state",
        "select#ddlState", "select[name='ddlState']",
        "#stateDropdown", "select:first-of-type",
    ]:
        try:
            state_select = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, selector))
            )
            if state_select:
                print(f"Found state dropdown with selector: {selector}")
                break
        except TimeoutException:
            continue

    if not state_select:
        # Fallback: find all selects and use the first one
        try:
            all_selects = driver.find_elements(By.TAG_NAME, "select")
            if all_selects:
                state_select = all_selects[0]
                print(f"Using first <select> element as state dropdown")
        except Exception:
            pass

    if state_select:
        all_branches = scrape_via_dropdowns(driver, state_select)
    else:
        print("No state dropdown found. Trying alternative scraping methods...")
        all_branches = scrape_visible_branches(driver)

    return all_branches


def scrape_via_dropdowns(driver, state_select):
    """Iterate through state/city dropdowns to collect all branches."""
    all_branches = []

    try:
        select_obj = Select(state_select)
        state_options = select_obj.options
        states = []
        for opt in state_options:
            val = opt.get_attribute("value")
            txt = opt.text.strip()
            if val and txt and txt.lower() not in ("select state", "select", "--select--", ""):
                states.append((val, txt))

        print(f"Found {len(states)} states")

        for state_val, state_name in states:
            print(f"\n  Processing state: {state_name}")
            try:
                # Re-find the state select (page may have refreshed)
                state_el = driver.find_element(By.TAG_NAME, "select")
                select_obj = Select(state_el)
                select_obj.select_by_value(state_val)
                time.sleep(2)  # Wait for city dropdown to populate

                # Look for city dropdown
                city_select = None
                all_selects = driver.find_elements(By.TAG_NAME, "select")
                if len(all_selects) > 1:
                    city_select = all_selects[1]

                if city_select:
                    city_obj = Select(city_select)
                    city_options = city_obj.options
                    cities = []
                    for opt in city_options:
                        val = opt.get_attribute("value")
                        txt = opt.text.strip()
                        if val and txt and txt.lower() not in (
                            "select city", "select", "--select--", ""
                        ):
                            cities.append((val, txt))

                    print(f"    Found {len(cities)} cities")

                    for city_val, city_name in cities:
                        try:
                            # Re-select state
                            state_el = driver.find_element(By.TAG_NAME, "select")
                            Select(state_el).select_by_value(state_val)
                            time.sleep(1)

                            # Re-find and select city
                            all_selects = driver.find_elements(By.TAG_NAME, "select")
                            if len(all_selects) > 1:
                                Select(all_selects[1]).select_by_value(city_val)
                                time.sleep(1)

                            # Check for a search/submit button
                            for btn_sel in ["button[type='submit']", ".search-btn",
                                            "input[type='submit']", "button.btn"]:
                                try:
                                    btn = driver.find_element(By.CSS_SELECTOR, btn_sel)
                                    btn.click()
                                    time.sleep(2)
                                    break
                                except NoSuchElementException:
                                    continue

                            # Collect branch results
                            branches = scrape_visible_branches(driver)
                            for b in branches:
                                b["state"] = state_name
                                b["city"] = city_name
                            all_branches.extend(branches)
                            print(f"      {city_name}: {len(branches)} branch(es)")

                        except Exception as e:
                            print(f"      Error processing city {city_name}: {e}")
                            continue
                else:
                    # No city dropdown - scrape directly after state selection
                    branches = scrape_visible_branches(driver)
                    for b in branches:
                        b["state"] = state_name
                    all_branches.extend(branches)
                    print(f"    Found {len(branches)} branch(es)")

            except Exception as e:
                print(f"    Error processing state {state_name}: {e}")
                continue

    except Exception as e:
        print(f"Error with dropdown scraping: {e}")

    return all_branches


def scrape_visible_branches(driver):
    """Scrape any visible branch cards/results on the current page."""
    branches = []

    # Common selectors for branch result containers
    card_selectors = [
        ".branch-card", ".branch-item", ".branch-result",
        ".card", ".result-item", ".location-card",
        ".branch-list li", ".branch-details",
        "[class*='branch']", "[class*='location']",
        ".search-results > div", "#branchResults > div",
    ]

    for selector in card_selectors:
        try:
            cards = driver.find_elements(By.CSS_SELECTOR, selector)
            if cards:
                for card in cards:
                    branch = extract_branch_card(card)
                    if branch:
                        branches.append(branch)
                if branches:
                    break
        except Exception:
            continue

    # Fallback: look for any structured data in the page
    if not branches:
        try:
            page_source = driver.page_source
            if BeautifulSoup:
                soup = BeautifulSoup(page_source, "html.parser")
                # Look for JSON-LD structured data
                scripts = soup.find_all("script", type="application/ld+json")
                for script in scripts:
                    try:
                        data = json.loads(script.string)
                        if isinstance(data, list):
                            for item in data:
                                if item.get("@type") in ("LocalBusiness", "FinancialService"):
                                    branches.append(parse_jsonld_branch(item))
                        elif data.get("@type") in ("LocalBusiness", "FinancialService"):
                            branches.append(parse_jsonld_branch(data))
                    except (json.JSONDecodeError, AttributeError):
                        continue
        except Exception:
            pass

    return branches


def parse_jsonld_branch(data):
    """Parse a JSON-LD LocalBusiness/FinancialService into a branch dict."""
    branch = {"name": data.get("name", "")}
    addr = data.get("address", {})
    if isinstance(addr, dict):
        branch["address"] = ", ".join(filter(None, [
            addr.get("streetAddress", ""),
            addr.get("addressLocality", ""),
            addr.get("addressRegion", ""),
            addr.get("postalCode", ""),
        ]))
        branch["city"] = addr.get("addressLocality", "")
        branch["state"] = addr.get("addressRegion", "")
        branch["pincode"] = addr.get("postalCode", "")
    branch["phone"] = data.get("telephone", "")
    geo = data.get("geo", {})
    if isinstance(geo, dict):
        branch["latitude"] = geo.get("latitude", "")
        branch["longitude"] = geo.get("longitude", "")
    return branch


def scrape_promanage_branches(driver):
    """
    Scrape branches from the ProManage-powered branch locator at
    https://my-branches.aadharhousing.com/
    This page also loads data dynamically via search.
    """
    url = "https://my-branches.aadharhousing.com/"
    print(f"\n{'='*60}")
    print("Scraping: ProManage Branch Locator")
    print(f"URL: {url}")
    print(f"{'='*60}\n")

    driver.get(url)
    time.sleep(5)
    all_branches = []

    # List of major Indian cities/states to search for branches
    search_terms = [
        # Major metros
        "Mumbai", "Delhi", "Bangalore", "Bengaluru", "Chennai", "Hyderabad",
        "Kolkata", "Pune", "Ahmedabad", "Jaipur",
        # State capitals and major cities
        "Lucknow", "Bhopal", "Indore", "Nagpur", "Nashik", "Surat",
        "Vadodara", "Rajkot", "Thane", "Navi Mumbai",
        "Chandigarh", "Ludhiana", "Amritsar", "Jalandhar",
        "Patna", "Ranchi", "Bhubaneswar", "Cuttack",
        "Guwahati", "Raipur", "Dehradun", "Haridwar",
        "Thiruvananthapuram", "Kochi", "Coimbatore", "Madurai",
        "Visakhapatnam", "Vijayawada", "Tirupati",
        "Jodhpur", "Udaipur", "Kota", "Ajmer",
        "Aurangabad", "Kolhapur", "Solapur", "Sangli",
        "Hubli", "Mysore", "Mangalore", "Belgaum",
        "Varanasi", "Agra", "Kanpur", "Allahabad", "Meerut",
        "Gwalior", "Jabalpur", "Ujjain",
        "Jamshedpur", "Dhanbad", "Bokaro",
        "Siliguri", "Durgapur", "Asansol",
        "Noida", "Gurgaon", "Faridabad", "Ghaziabad",
        # States (for broader coverage)
        "Maharashtra", "Gujarat", "Rajasthan", "Madhya Pradesh",
        "Uttar Pradesh", "Karnataka", "Tamil Nadu", "Andhra Pradesh",
        "Telangana", "Kerala", "West Bengal", "Bihar",
        "Odisha", "Jharkhand", "Chhattisgarh", "Punjab",
        "Haryana", "Uttarakhand", "Assam", "Goa",
    ]

    seen_branches = set()

    for term in search_terms:
        try:
            # Find search input
            search_input = None
            for sel in ["input[type='search']", "input[type='text']",
                        "input.search", "#search", "input[placeholder*='search' i]",
                        "input[placeholder*='Search' i]", "input[placeholder*='location' i]",
                        "input"]:
                try:
                    search_input = driver.find_element(By.CSS_SELECTOR, sel)
                    if search_input.is_displayed():
                        break
                    search_input = None
                except NoSuchElementException:
                    continue

            if not search_input:
                print(f"  Could not find search input for term: {term}")
                continue

            # Clear and type search term
            search_input.clear()
            search_input.send_keys(term)
            time.sleep(1)

            # Try clicking search button
            for btn_sel in ["button[type='submit']", ".search-btn", "button.btn",
                            "button", "input[type='submit']"]:
                try:
                    btn = driver.find_element(By.CSS_SELECTOR, btn_sel)
                    if btn.is_displayed():
                        btn.click()
                        break
                except NoSuchElementException:
                    continue

            time.sleep(3)

            # Scrape results
            results = scrape_promanage_results(driver)
            new_count = 0
            for branch in results:
                # Deduplicate by name + address
                key = (branch.get("name", ""), branch.get("address", ""))
                if key not in seen_branches:
                    seen_branches.add(key)
                    branch["search_term"] = term
                    all_branches.append(branch)
                    new_count += 1

            if new_count > 0:
                print(f"  '{term}': {new_count} new branch(es) found")

        except Exception as e:
            print(f"  Error searching '{term}': {e}")
            continue

    return all_branches


def scrape_promanage_results(driver):
    """Extract branch results from the ProManage page."""
    branches = []

    # Common result card selectors for ProManage-style locators
    card_selectors = [
        ".store-card", ".location-card", ".branch-card",
        ".result-card", ".listing-card", "[class*='store']",
        "[class*='location']", "[class*='branch']",
        ".card", "li.result", ".search-result",
    ]

    for selector in card_selectors:
        try:
            cards = driver.find_elements(By.CSS_SELECTOR, selector)
            visible_cards = [c for c in cards if c.is_displayed() and c.text.strip()]
            if visible_cards:
                for card in visible_cards:
                    branch = extract_branch_card(card)
                    if branch:
                        branches.append(branch)
                if branches:
                    break
        except Exception:
            continue

    # Also check for JSON-LD structured data
    if not branches:
        try:
            page_source = driver.page_source
            if BeautifulSoup:
                soup = BeautifulSoup(page_source, "html.parser")
                scripts = soup.find_all("script", type="application/ld+json")
                for script in scripts:
                    try:
                        data = json.loads(script.string)
                        items = data if isinstance(data, list) else [data]
                        for item in items:
                            if item.get("@type") in (
                                "LocalBusiness", "FinancialService", "Organization"
                            ):
                                branches.append(parse_jsonld_branch(item))
                    except (json.JSONDecodeError, AttributeError):
                        continue
        except Exception:
            pass

    return branches


def scrape_network_requests(driver):
    """
    Capture XHR/fetch API responses that may contain branch data.
    This is useful when the page loads branch data via AJAX calls.
    """
    print("\n  Checking for API responses in network traffic...")
    branches = []

    try:
        # Execute JS to intercept fetch/XHR responses
        driver.execute_script("""
            window._capturedResponses = [];
            const origFetch = window.fetch;
            window.fetch = function(...args) {
                return origFetch.apply(this, args).then(response => {
                    const clone = response.clone();
                    clone.text().then(text => {
                        window._capturedResponses.push({
                            url: args[0],
                            body: text
                        });
                    });
                    return response;
                });
            };

            const origXHR = XMLHttpRequest.prototype.open;
            XMLHttpRequest.prototype.open = function(method, url) {
                this._url = url;
                this.addEventListener('load', function() {
                    window._capturedResponses.push({
                        url: this._url,
                        body: this.responseText
                    });
                });
                return origXHR.apply(this, arguments);
            };
        """)

        # Reload the page to capture requests
        driver.get(BRANCH_LOCATOR_URL)
        time.sleep(8)

        # Retrieve captured responses
        responses = driver.execute_script("return window._capturedResponses || [];")
        for resp in responses:
            url = resp.get("url", "")
            body = resp.get("body", "")
            if not body:
                continue
            try:
                data = json.loads(body)
                # Look for arrays of branch-like objects
                if isinstance(data, list) and len(data) > 0:
                    if any(k in str(data[0]).lower() for k in
                           ["branch", "address", "city", "state", "phone", "lat", "lng"]):
                        print(f"    Found branch data in API: {url}")
                        for item in data:
                            branches.append(normalize_api_branch(item))
                elif isinstance(data, dict):
                    # Check nested arrays
                    for key, val in data.items():
                        if isinstance(val, list) and len(val) > 0:
                            sample = str(val[0]).lower()
                            if any(k in sample for k in
                                   ["branch", "address", "city", "state"]):
                                print(f"    Found branch data in API: {url} -> {key}")
                                for item in val:
                                    branches.append(normalize_api_branch(item))
            except (json.JSONDecodeError, TypeError):
                continue

    except Exception as e:
        print(f"    Network interception error: {e}")

    return branches


def normalize_api_branch(item):
    """Normalize a branch object from an API response."""
    if not isinstance(item, dict):
        return {"raw_text": str(item)}

    branch = {}
    # Map common field names
    field_map = {
        "name": ["name", "branch_name", "branchName", "BranchName", "title"],
        "address": ["address", "full_address", "fullAddress", "Address", "addr"],
        "city": ["city", "City", "cityName", "city_name"],
        "state": ["state", "State", "stateName", "state_name"],
        "pincode": ["pincode", "pin", "zipcode", "zip", "postalCode", "Pincode"],
        "phone": ["phone", "Phone", "mobile", "contact", "telephone", "contactNo"],
        "email": ["email", "Email", "emailId"],
        "latitude": ["latitude", "lat", "Latitude"],
        "longitude": ["longitude", "lng", "lon", "Longitude"],
    }

    for field, keys in field_map.items():
        for key in keys:
            if key in item and item[key]:
                branch[field] = str(item[key]).strip()
                break

    # If no mapped fields found, store the raw item
    if not branch:
        branch["raw_data"] = item

    return branch


def save_results(branches, json_path=OUTPUT_JSON, csv_path=OUTPUT_CSV):
    """Save scraped branches to JSON and CSV files."""
    if not branches:
        print("\nNo branches found to save.")
        return

    # Save JSON
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(branches)} branches to {json_path}")

    # Save CSV
    all_keys = set()
    for b in branches:
        all_keys.update(b.keys())
    # Order columns sensibly
    priority_cols = ["name", "address", "city", "state", "pincode", "phone", "email",
                     "latitude", "longitude"]
    columns = [c for c in priority_cols if c in all_keys]
    columns += sorted(all_keys - set(columns))

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(branches)
    print(f"Saved {len(branches)} branches to {csv_path}")

    # Also create a pandas DataFrame summary if available
    if pd:
        df = pd.DataFrame(branches)
        print(f"\nSummary:")
        print(f"  Total branches: {len(df)}")
        if "state" in df.columns:
            print(f"  States covered: {df['state'].nunique()}")
            print(f"\n  Branches per state:")
            print(df["state"].value_counts().to_string(header=False))


def main():
    print("=" * 60)
    print("  Aadhar Housing Finance - Branch Scraper")
    print("=" * 60)

    driver = None
    all_branches = []

    try:
        print("\nInitializing Chrome WebDriver (headless)...")
        driver = create_driver()
        print("WebDriver ready.\n")

        # Strategy 1: Intercept network API calls
        api_branches = scrape_network_requests(driver)
        if api_branches:
            print(f"\n  -> Got {len(api_branches)} branches from API interception")
            all_branches.extend(api_branches)

        # Strategy 2: Scrape via dropdown navigation
        if not all_branches:
            locator_branches = scrape_branch_locator(driver)
            if locator_branches:
                print(f"\n  -> Got {len(locator_branches)} branches from branch locator")
                all_branches.extend(locator_branches)

        # Strategy 3: Scrape ProManage branch page
        promanage_branches = scrape_promanage_branches(driver)
        if promanage_branches:
            print(f"\n  -> Got {len(promanage_branches)} branches from ProManage locator")
            # Merge, avoiding duplicates
            existing_names = {b.get("name", "").lower() for b in all_branches}
            for b in promanage_branches:
                if b.get("name", "").lower() not in existing_names:
                    all_branches.append(b)
                    existing_names.add(b.get("name", "").lower())

        # Deduplicate final results
        seen = set()
        unique_branches = []
        for b in all_branches:
            key = (b.get("name", "").lower().strip(), b.get("address", "").lower().strip())
            if key != ("", "") and key not in seen:
                seen.add(key)
                unique_branches.append(b)
            elif key == ("", "") and b.get("raw_text"):
                unique_branches.append(b)

        save_results(unique_branches)

    except Exception as e:
        print(f"\nFatal error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if driver:
            driver.quit()
            print("\nWebDriver closed.")

    print("\nDone.")


if __name__ == "__main__":
    main()
