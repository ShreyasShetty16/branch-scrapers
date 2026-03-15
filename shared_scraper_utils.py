"""
Shared utilities for housing finance branch scrapers.
Provides common Selenium setup, scraping helpers, and output functions.

Requirements:
    pip install selenium webdriver-manager beautifulsoup4 pandas requests
"""

import csv
import json
import re
import time
import sys

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait, Select
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import (
        TimeoutException, NoSuchElementException, StaleElementReferenceException,
    )
    HAS_SELENIUM = True
except ImportError:
    HAS_SELENIUM = False

try:
    from webdriver_manager.chrome import ChromeDriverManager
except ImportError:
    ChromeDriverManager = None

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

INDIAN_CITIES = [
    "Mumbai", "Delhi", "Bangalore", "Bengaluru", "Chennai", "Hyderabad",
    "Kolkata", "Pune", "Ahmedabad", "Jaipur", "Lucknow", "Bhopal",
    "Indore", "Nagpur", "Nashik", "Surat", "Vadodara", "Rajkot",
    "Thane", "Navi Mumbai", "Chandigarh", "Ludhiana", "Amritsar",
    "Patna", "Ranchi", "Bhubaneswar", "Guwahati", "Raipur", "Dehradun",
    "Thiruvananthapuram", "Kochi", "Coimbatore", "Madurai",
    "Visakhapatnam", "Vijayawada", "Tirupati", "Jodhpur", "Udaipur",
    "Kota", "Aurangabad", "Kolhapur", "Hubli", "Mysore", "Mangalore",
    "Varanasi", "Agra", "Kanpur", "Meerut", "Gwalior", "Jabalpur",
    "Jamshedpur", "Dhanbad", "Siliguri", "Noida", "Gurgaon",
    "Faridabad", "Ghaziabad",
]

INDIAN_STATES = [
    "Andhra Pradesh", "Assam", "Bihar", "Chhattisgarh", "Delhi",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand",
    "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra",
    "Odisha", "Punjab", "Rajasthan", "Tamil Nadu", "Telangana",
    "Uttar Pradesh", "Uttarakhand", "West Bengal",
]


def create_driver():
    """Create a headless Chrome WebDriver."""
    if not HAS_SELENIUM:
        print("ERROR: selenium not installed. Run: pip install selenium webdriver-manager")
        sys.exit(1)
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(f"user-agent={HEADERS['User-Agent']}")
    if ChromeDriverManager:
        service = Service(ChromeDriverManager().install())
        return webdriver.Chrome(service=service, options=options)
    return webdriver.Chrome(options=options)


def extract_branch_from_element(el):
    """Extract branch info from a DOM element using common selectors."""
    branch = {}
    try:
        for sel in ["h3", "h4", "h5", ".branch-name", ".name", ".title", "strong", "b"]:
            try:
                name_el = el.find_element(By.CSS_SELECTOR, sel)
                if name_el.text.strip():
                    branch["name"] = name_el.text.strip()
                    break
            except NoSuchElementException:
                continue
        branch["raw_text"] = el.text.strip()
        for sel in [".address", ".branch-address", "p", ".addr"]:
            try:
                addr_el = el.find_element(By.CSS_SELECTOR, sel)
                if addr_el.text.strip() and len(addr_el.text.strip()) > 10:
                    branch["address"] = addr_el.text.strip()
                    break
            except NoSuchElementException:
                continue
        for sel in ["a[href^='tel:']", ".phone", ".contact"]:
            try:
                ph_el = el.find_element(By.CSS_SELECTOR, sel)
                branch["phone"] = ph_el.text.strip()
                break
            except NoSuchElementException:
                continue
        for sel in ["a[href^='mailto:']", ".email"]:
            try:
                em_el = el.find_element(By.CSS_SELECTOR, sel)
                branch["email"] = em_el.text.strip()
                break
            except NoSuchElementException:
                continue
    except StaleElementReferenceException:
        pass
    return branch if branch.get("name") or branch.get("raw_text") else None


def scrape_dropdown_based(driver, url, state_sel_css=None, city_sel_css=None):
    """Generic scraper for pages with state/city dropdown selectors."""
    driver.get(url)
    time.sleep(5)
    all_branches = []

    # Find state dropdown
    state_el = None
    selectors = [state_sel_css] if state_sel_css else []
    selectors += ["select#state", "select[name='state']", "select#ddlState",
                  "select.state-select", "select:first-of-type"]
    for sel in selectors:
        if not sel:
            continue
        try:
            state_el = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, sel)))
            break
        except TimeoutException:
            continue

    if not state_el:
        try:
            all_selects = driver.find_elements(By.TAG_NAME, "select")
            if all_selects:
                state_el = all_selects[0]
        except Exception:
            pass

    if not state_el:
        return all_branches

    select_obj = Select(state_el)
    states = [(o.get_attribute("value"), o.text.strip()) for o in select_obj.options
              if o.get_attribute("value") and o.text.strip().lower()
              not in ("select state", "select", "--select--", "", "all")]

    print(f"  Found {len(states)} states")
    for state_val, state_name in states:
        try:
            state_el = driver.find_elements(By.TAG_NAME, "select")[0]
            Select(state_el).select_by_value(state_val)
            time.sleep(2)
            # Try city dropdown
            all_selects = driver.find_elements(By.TAG_NAME, "select")
            if len(all_selects) > 1:
                city_el = all_selects[1]
                city_obj = Select(city_el)
                cities = [(o.get_attribute("value"), o.text.strip())
                          for o in city_obj.options
                          if o.get_attribute("value") and o.text.strip().lower()
                          not in ("select city", "select", "--select--", "", "all")]
                for city_val, city_name in cities:
                    try:
                        state_el = driver.find_elements(By.TAG_NAME, "select")[0]
                        Select(state_el).select_by_value(state_val)
                        time.sleep(1)
                        all_selects = driver.find_elements(By.TAG_NAME, "select")
                        if len(all_selects) > 1:
                            Select(all_selects[1]).select_by_value(city_val)
                            time.sleep(1)
                        click_search_button(driver)
                        time.sleep(2)
                        cards = find_branch_cards(driver)
                        for b in cards:
                            b["state"] = state_name
                            b["city"] = city_name
                        all_branches.extend(cards)
                        if cards:
                            print(f"    {state_name} > {city_name}: {len(cards)}")
                    except Exception:
                        continue
            else:
                click_search_button(driver)
                time.sleep(2)
                cards = find_branch_cards(driver)
                for b in cards:
                    b["state"] = state_name
                all_branches.extend(cards)
                if cards:
                    print(f"    {state_name}: {len(cards)}")
        except Exception as e:
            print(f"    Error: {state_name}: {e}")
    return all_branches


def click_search_button(driver):
    """Try to click a search/submit button."""
    for sel in ["button[type='submit']", ".search-btn", "input[type='submit']",
                "button.btn-primary", "button.btn", "#btnSearch", ".btn-search"]:
        try:
            btn = driver.find_element(By.CSS_SELECTOR, sel)
            if btn.is_displayed():
                btn.click()
                return True
        except NoSuchElementException:
            continue
    return False


def find_branch_cards(driver):
    """Find and extract branch cards from the current page."""
    branches = []
    card_selectors = [
        ".branch-card", ".branch-item", ".branch-result", ".branch-details",
        ".card", ".result-item", ".location-card", ".store-card",
        "[class*='branch']", "[class*='location']",
        ".search-results > div", "#branchResults > div",
        ".branch-list li", "table tbody tr",
    ]
    for sel in card_selectors:
        try:
            cards = driver.find_elements(By.CSS_SELECTOR, sel)
            visible = [c for c in cards if c.is_displayed() and c.text.strip()]
            if visible:
                for card in visible:
                    b = extract_branch_from_element(card)
                    if b:
                        branches.append(b)
                if branches:
                    return branches
        except Exception:
            continue
    return branches


def scrape_static_page(url, card_selector=None, table_mode=False):
    """Scrape branch data from a static HTML page using requests + BS4."""
    if not HAS_REQUESTS or not HAS_BS4:
        print("  requests and beautifulsoup4 required for static scraping")
        return []
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    branches = []

    if table_mode:
        branches = scrape_tables(soup)
        if branches:
            return branches

    if card_selector:
        cards = soup.select(card_selector)
        for card in cards:
            b = parse_soup_card(card)
            if b:
                branches.append(b)
        if branches:
            return branches

    # Try JSON-LD
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string)
            items = data if isinstance(data, list) else [data]
            for item in items:
                if item.get("@type") in ("LocalBusiness", "FinancialService", "Organization"):
                    branches.append(parse_jsonld(item))
        except (json.JSONDecodeError, AttributeError, TypeError):
            continue

    # Try embedded JS data
    for script in soup.find_all("script"):
        text = script.string or ""
        for pattern in [r'branches\s*[:=]\s*(\[.+?\])', r'locations\s*[:=]\s*(\[.+?\])',
                        r'branchData\s*[:=]\s*(\[.+?\])', r'data\s*[:=]\s*(\[.+?\])']:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                try:
                    data = json.loads(match.group(1))
                    if isinstance(data, list) and len(data) > 0:
                        for item in data:
                            branches.append(normalize_branch(item))
                        return branches
                except json.JSONDecodeError:
                    pass
    return branches


def scrape_tables(soup):
    """Extract branch data from HTML tables."""
    branches = []
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        headers = []
        for row in rows:
            cells = row.find_all(["th", "td"])
            texts = [c.get_text(separator=" ", strip=True) for c in cells]
            if not headers:
                if any(kw in " ".join(texts).lower() for kw in
                       ["branch", "address", "city", "state", "name", "office", "location"]):
                    headers = [t.lower().replace(" ", "_") for t in texts]
                    continue
            if headers and len(texts) >= 2:
                branch = {}
                for i, val in enumerate(texts):
                    if i < len(headers):
                        branch[headers[i]] = val
                if branch:
                    branches.append(branch)
    return branches


def parse_soup_card(card):
    """Parse a BeautifulSoup element into a branch dict."""
    branch = {}
    name_el = card.find(["h3", "h4", "h5", "strong", "b"])
    if name_el:
        branch["name"] = name_el.get_text(strip=True)
    text = card.get_text(separator="\n", strip=True)
    if len(text) < 10:
        return None
    branch["raw_text"] = text
    phone = re.search(r'[\+]?[\d\s\-\(\)]{10,}', text)
    if phone:
        branch["phone"] = phone.group().strip()
    email = re.search(r'[\w\.\-]+@[\w\.\-]+\.\w+', text)
    if email:
        branch["email"] = email.group()
    pin = re.search(r'\b\d{6}\b', text)
    if pin:
        branch["pincode"] = pin.group()
    return branch


def parse_jsonld(data):
    """Parse JSON-LD into branch dict."""
    branch = {"name": data.get("name", "")}
    addr = data.get("address", {})
    if isinstance(addr, dict):
        branch["address"] = ", ".join(filter(None, [
            addr.get("streetAddress", ""), addr.get("addressLocality", ""),
            addr.get("addressRegion", ""), addr.get("postalCode", ""),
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


def normalize_branch(item):
    """Normalize a branch dict from API data."""
    if not isinstance(item, dict):
        return {"raw_data": str(item)}
    branch = {}
    field_map = {
        "name": ["name", "branch_name", "branchName", "BranchName", "title", "Name", "BranchTitle"],
        "address": ["address", "full_address", "fullAddress", "Address", "BranchAddress"],
        "city": ["city", "City", "cityName", "city_name"],
        "state": ["state", "State", "stateName", "state_name"],
        "pincode": ["pincode", "pin", "zipcode", "postalCode", "Pincode", "PinCode"],
        "phone": ["phone", "Phone", "mobile", "contact", "telephone", "contactNo", "ContactNo"],
        "email": ["email", "Email", "emailId"],
        "latitude": ["latitude", "lat", "Latitude"],
        "longitude": ["longitude", "lng", "lon", "Longitude"],
    }
    for field, keys in field_map.items():
        for key in keys:
            if key in item and item[key]:
                branch[field] = str(item[key]).strip()
                break
    if not branch:
        branch["raw_data"] = json.dumps(item)
    return branch


def intercept_network_requests(driver, url, wait=8):
    """Load a page with network interception to capture API responses."""
    branches = []
    try:
        driver.execute_script("""
            window._captured = [];
            const _f = window.fetch;
            window.fetch = function(...a) {
                return _f.apply(this, a).then(r => {
                    const c = r.clone();
                    c.text().then(t => window._captured.push({url: a[0], body: t}));
                    return r;
                });
            };
            const _x = XMLHttpRequest.prototype.open;
            XMLHttpRequest.prototype.open = function(m, u) {
                this._u = u;
                this.addEventListener('load', function() {
                    window._captured.push({url: this._u, body: this.responseText});
                });
                return _x.apply(this, arguments);
            };
        """)
        driver.get(url)
        time.sleep(wait)
        responses = driver.execute_script("return window._captured || [];")
        for resp in responses:
            body = resp.get("body", "")
            if not body:
                continue
            try:
                data = json.loads(body)
                candidates = []
                if isinstance(data, list) and len(data) > 0:
                    candidates = data
                elif isinstance(data, dict):
                    for v in data.values():
                        if isinstance(v, list) and len(v) > 0:
                            candidates = v
                            break
                if candidates:
                    sample = str(candidates[0]).lower()
                    if any(k in sample for k in ["branch", "address", "city", "state", "phone", "lat"]):
                        for item in candidates:
                            branches.append(normalize_branch(item))
            except (json.JSONDecodeError, TypeError):
                continue
    except Exception as e:
        print(f"  Network intercept error: {e}")
    return branches


def save_results(branches, json_path, csv_path):
    """Save branches to JSON and CSV."""
    if not branches:
        print("\nNo branches found to save.")
        return
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(branches)} branches to {json_path}")

    all_keys = set()
    for b in branches:
        all_keys.update(b.keys())
    priority = ["name", "address", "city", "state", "pincode", "phone", "email",
                "latitude", "longitude"]
    columns = [c for c in priority if c in all_keys]
    columns += sorted(all_keys - set(columns))

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(branches)
    print(f"Saved {len(branches)} branches to {csv_path}")

    if HAS_PANDAS:
        df = pd.DataFrame(branches)
        print(f"Total branches: {len(df)}")
        if "state" in df.columns:
            print(f"States covered: {df['state'].nunique()}")


def deduplicate(branches):
    """Remove duplicate branches."""
    seen = set()
    unique = []
    for b in branches:
        key = (b.get("name", "").lower().strip(), b.get("address", "").lower().strip()[:50])
        if key != ("", "") and key not in seen:
            seen.add(key)
            unique.append(b)
        elif key == ("", "") and b.get("raw_text"):
            unique.append(b)
    return unique
