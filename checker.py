#!/usr/bin/env python3
"""
BookMyShow ticket checker
Python 3.12, requests + smtplib only
Uses Selenium as fallback for JavaScript-heavy APIs
"""

import os, sys, json, re, smtplib, time
from email.mime.text import MIMEText
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_DIR = Path(__file__).resolve().parent
STATE_FILE = BASE_DIR / "state.json"
NOTIFY_ONCE = os.environ.get("NOTIFY_ONCE", "false").lower() == "true"

def load_state():
    if not os.path.exists(STATE_FILE):
        return {"notified_count": 0, "notified": False}
    with open(STATE_FILE, "r") as f:
        state = json.load(f)

    # Migrate legacy boolean state to count-based state
    if "notified_count" not in state:
        state["notified_count"] = 1 if state.get("notified") else 0
    state.setdefault("notified", False)
    return state

def save_state(state):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

REGION_ALIASES = {
    "hyd": "hyderabad",
    "hyderabad": "hyderabad",
    "mumbai": "mumbai",
    "delhi-ncr": "delhi-ncr",
    "bengaluru": "bengaluru",
    "chennai": "chennai",
    "kolkata": "kolkata",
    "pune": "pune",
    "kochi": "kochi",
}

def parse_event_info(bms_url):
    # Extract event code from the buytickets segment
    m = re.search(r"/buytickets/([^/]+)/", bms_url)
    if not m:
        raise ValueError("Could not parse event code from URL")
    event_code = m.group(1)

    # Extract region slug from either movie or cinema URL styles
    slug_match = re.search(r"/movies/([^/]+)/", bms_url)
    if not slug_match:
        slug_match = re.search(r"/cinemas/([^/]+)/", bms_url)
    if not slug_match:
        raise ValueError("Could not parse region slug from URL")

    region_slug = slug_match.group(1).lower()
    return event_code, REGION_ALIASES.get(region_slug, region_slug)

REGIONS = {
    "hyderabad": ("HYD","hyderabad",17.385,78.487,"tep"),
    "mumbai": ("MUMBAI","mumbai",19.076,72.878,"te7"),
    "delhi-ncr": ("NCR","delhi-ncr",28.613,77.209,"ttn"),
    "bengaluru": ("BANG","bengaluru",12.972,77.594,"tdr"),
    "chennai": ("CHEN","chennai",13.056,80.206,"tf3"),
    "kolkata": ("KOLK","kolkata",22.573,88.364,"tun"),
    "pune": ("PUNE","pune",18.520,73.856,"te2"),
    "kochi": ("KOCH","kochi",9.932,76.267,"t9z"),
}

def fetch_showtimes_with_selenium(event_code, region_slug, date_code):
    """Fallback: Use Selenium with headless Chrome to fetch data"""
    try:
        from selenium import webdriver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.chrome.options import Options
        import json as json_lib
    except ImportError:
        print("Selenium not installed, skipping Selenium approach", file=sys.stderr)
        return None

    if region_slug not in REGIONS:
        return None
    
    region_code, slug, lat, lon, geohash = REGIONS[region_slug]

    try:
        print("Attempting fetch with Selenium (headless browser)...", file=sys.stderr)
        
        # Set up Chrome options
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")

        driver = webdriver.Chrome(options=chrome_options)
        
        # Build the API URL
        url = f"https://in.bookmyshow.com/api/movies-data/v4/showtimes-by-event/primary-dynamic?eventCode={event_code}&dateCode={date_code}&regionCode={region_code}&isDesktop=true&lat={lat}&lon={lon}"
        
        print(f"Loading URL with Selenium: {url}", file=sys.stderr)
        driver.get(url)
        
        # Wait for page to load and capture response
        time.sleep(3)
        
        # Try to get the JSON data from the page
        body = driver.find_element(By.TAG_NAME, "body").text
        
        driver.quit()
        
        # Parse JSON response
        data = json_lib.loads(body)
        print("Successfully fetched with Selenium!", file=sys.stderr)
        return data
        
    except Exception as e:
        print(f"Selenium approach failed: {e}", file=sys.stderr)
        try:
            driver.quit()
        except:
            pass
        return None

def fetch_showtimes(event_code, region_slug, date_code):
    if region_slug not in REGIONS:
        raise ValueError(f"Region slug {region_slug} not in table")
    region_code, slug, lat, lon, geohash = REGIONS[region_slug]

    # Enhanced headers with additional anti-bot measures
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": f"https://in.bookmyshow.com/movies/{slug}/buytickets/{event_code}/",
        "Origin": "https://in.bookmyshow.com",
        "x-app-code": "WEB",
        "x-region-code": region_code,
        "x-region-slug": slug,
        "x-geohash": geohash,
        "x-latitude": str(lat),
        "x-longitude": str(lon),
        "Connection": "keep-alive",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
        "Cache-Control": "max-age=0",
        "Pragma": "no-cache",
    }
    
    params = {
        "eventCode": event_code,
        "dateCode": date_code,
        "regionCode": region_code,
        "isDesktop": "true",
        "lat": str(lat),
        "lon": str(lon),
    }
    url = "https://in.bookmyshow.com/api/movies-data/v4/showtimes-by-event/primary-dynamic"

    # Attempt 1: Direct connection
    print("Attempt 1: Direct HTTP connection...", file=sys.stderr)
    session = requests.Session()
    retry = Retry(
        total=2,
        backoff_factor=1,
        status_forcelist=[403, 429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    
    try:
        r = session.get(url, headers=headers, params=params, timeout=20)
        print(f"Response status: {r.status_code}", file=sys.stderr)
        r.raise_for_status()
        print("Success with direct connection!", file=sys.stderr)
        return r.json()
    except Exception as e:
        print(f"Direct connection failed: {e}", file=sys.stderr)

    # Attempt 2: Try with cookies from homepage
    print("Attempt 2: Establishing session with homepage first...", file=sys.stderr)
    try:
        session.get(f"https://in.bookmyshow.com/", headers=headers, timeout=15)
        time.sleep(1)
        r = session.get(url, headers=headers, params=params, timeout=20)
        print(f"Response status: {r.status_code}", file=sys.stderr)
        r.raise_for_status()
        print("Success after homepage session!", file=sys.stderr)
        return r.json()
    except Exception as e:
        print(f"Homepage session approach failed: {e}", file=sys.stderr)

    # Attempt 3: Try with different User-Agent
    print("Attempt 3: Trying with different User-Agent...", file=sys.stderr)
    alt_headers = headers.copy()
    alt_headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    
    try:
        session2 = requests.Session()
        r = session2.get(url, headers=alt_headers, params=params, timeout=20)
        print(f"Response status: {r.status_code}", file=sys.stderr)
        r.raise_for_status()
        print("Success with alternative User-Agent!", file=sys.stderr)
        return r.json()
    except Exception as e:
        print(f"Alternative User-Agent failed: {e}", file=sys.stderr)

    # Attempt 4: Selenium as last resort
    print("Attempt 4: Using Selenium (headless browser)...", file=sys.stderr)
    selenium_data = fetch_showtimes_with_selenium(event_code, region_slug, date_code)
    if selenium_data:
        print("Success with Selenium!", file=sys.stderr)
        return selenium_data

    # All attempts failed
    print("All fetch attempts exhausted, returning empty data", file=sys.stderr)
    return {"data": {"showtimeWidgets": []}}

def normalize_text(value):
    return re.sub(r"[^a-z0-9]+", "", str(value).lower())


def split_list_env(value):
    if not value:
        return []
    return [item.strip() for item in str(value).split("|") if item.strip()]


def split_nested_list_env(value):
    entries = split_list_env(value)
    nested = []
    for entry in entries:
        parts = [item.strip() for item in re.split(r"[;,]", entry) if item.strip()]
        nested.append(parts)
    return nested


def broadcast_values(values, target_length, name):
    if len(values) == target_length:
        return values
    if len(values) == 1:
        return values * target_length
    raise ValueError(
        f"{name} must have either 1 value or {target_length} values when multiple entries are configured."
    )


def matches_target_time(showtime_title, target_times):
    if not target_times:
        return True
    title = showtime_title.lower()
    for target in target_times:
        if not target:
            continue
        normalized_target = re.sub(r"[^a-z0-9]+", "", target.lower())
        normalized_title = re.sub(r"[^a-z0-9]+", "", title)
        if normalized_target and normalized_target in normalized_title:
            return True
    return False


def check_availability(data, theater_substr, target_times):
    widgets = data.get("data", {}).get("showtimeWidgets", [])
    for w in widgets:
        if w.get("type") != "groupList":
            continue
        for g in w.get("data", []):
            if g.get("type") != "venueGroup":
                continue
            for v in g.get("data", []):
                if v.get("type") != "venue-card":
                    continue
                venue_name = v.get("additionalData", {}).get("venueName", "")
                normalized_venue = normalize_text(venue_name)
                normalized_theater = normalize_text(theater_substr)
                if normalized_theater not in normalized_venue:
                    continue

                for st in v.get("showtimes", []):
                    title = st.get("title", "")
                    cats = st.get("additionalData", {}).get("categories", [])
                    has_availability = any(str(c.get("availStatus")) in ("1", "2", "3") for c in cats)
                    if not has_availability:
                        continue

                    if target_times and not matches_target_time(title, target_times):
                        continue

                    return venue_name, title
    return None, None

def send_email(sender, app_password, recipient, matches):
    lines = ["Booking open for requested show(s):", ""]
    for match in matches:
        lines.append(f"Theater: {match['venue']}")
        lines.append(f"Movie URL: {match['url']}")
        lines.append(f"Date: {match['date']}")
        lines.append(f"Time: {match['showtime']}")
        lines.append("")
    body = "\n".join(lines).rstrip()
    subject = f"BookMyShow Alert ({len(matches)} match{'es' if len(matches) != 1 else ''})"

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient

    with smtplib.SMTP("smtp.gmail.com",587) as server:
        server.starttls()
        server.login(sender, app_password)
        server.send_message(msg)

def normalize_date_code(value):
    if not value:
        return value
    value = str(value).strip()
    if re.fullmatch(r"\d{8}", value):
        return value
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return value.replace("-", "")
    if re.fullmatch(r"\d{2}-\d{2}-\d{4}", value):
        day, month, year = value.split("-")
        return f"{year}{month}{day}"
    if re.fullmatch(r"\d{4}/\d{2}/\d{2}", value):
        year, month, day = value.split("/")
        return f"{year}{month}{day}"
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", value):
        day, month, year = value.split("/")
        return f"{year}{month}{day}"
    return value


def main():
    bms_urls_raw = os.environ.get("BMS_URLS") or os.environ.get("BMS_URL")
    theater_names_raw = os.environ.get("THEATER_NAMES") or os.environ.get("THEATER_NAME")
    target_dates_raw = os.environ.get("TARGET_DATES") or os.environ.get("TARGET_DATE")
    target_time_raw = os.environ.get("TARGET_TIME")
    email_address = os.environ.get("EMAIL_ADDRESS")
    email_password = os.environ.get("EMAIL_PASSWORD")  # Gmail App Password
    email_to = os.environ.get("EMAIL_TO")

    missing = [name for name, value in [
        ("BMS_URLS or BMS_URL", bms_urls_raw),
        ("THEATER_NAMES or THEATER_NAME", theater_names_raw),
        ("TARGET_DATES or TARGET_DATE", target_dates_raw),
        ("TARGET_TIME", target_time_raw),
        ("EMAIL_ADDRESS", email_address),
        ("EMAIL_PASSWORD", email_password),
        ("EMAIL_TO", email_to),
    ] if not value]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")

    bms_urls = split_list_env(bms_urls_raw)
    theater_names = split_list_env(theater_names_raw)
    target_dates = [normalize_date_code(date) for date in split_list_env(target_dates_raw)]

    if os.environ.get("TARGET_TIMES"):
        target_times = split_nested_list_env(os.environ.get("TARGET_TIMES"))
    else:
        global_target_times = split_list_env(target_time_raw)
        target_times = [global_target_times]

    entry_count = max(len(bms_urls), len(theater_names), len(target_dates), len(target_times))
    if entry_count == 0:
        raise RuntimeError("No BMS URL, theater, or target date entries found.")
    bms_urls = broadcast_values(bms_urls, entry_count, "BMS_URLS or BMS_URL")
    theater_names = broadcast_values(theater_names, entry_count, "THEATER_NAMES or THEATER_NAME")
    target_dates = broadcast_values(target_dates, entry_count, "TARGET_DATES or TARGET_DATE")
    target_times = broadcast_values(target_times, entry_count, "TARGET_TIMES or TARGET_TIME")

    state = load_state()
    notified_count = state.get("notified_count", 0)
    max_messages = int(os.environ.get("MAX_MESSAGES", "10"))

    if notified_count >= max_messages:
        print(f"Reached max messages ({max_messages}), exiting.")
        return
    if NOTIFY_ONCE and state.get("notified"):
        print("Already notified once and NOTIFY_ONCE enabled, exiting.")
        return

    matches = []
    for bms_url, theater_name, target_date, target_time in zip(bms_urls, theater_names, target_dates, target_times):
        event_code, region_slug = parse_event_info(bms_url)
        data = fetch_showtimes(event_code, region_slug, target_date)
        venue, showtime = check_availability(data, theater_name, target_time)
        if venue:
            matches.append({
                "url": bms_url,
                "venue": venue,
                "date": target_date,
                "showtime": showtime,
            })

    if matches:
        if not email_password or "YOUR_APP_PASSWORD" in email_password.upper():
            raise RuntimeError("Set EMAIL_PASSWORD to your real Gmail app password before sending email.")
        send_email(email_address, email_password, email_to, matches)
        state["notified_count"] = notified_count + 1
        if NOTIFY_ONCE:
            state["notified"] = True
        save_state(state)
        print(f"Notification sent ({state['notified_count']}/{max_messages}).")
    else:
        print("No availability yet.")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
