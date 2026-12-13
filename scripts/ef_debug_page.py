"""Quick diagnostic: capture ExpertFlyer page HTML + screenshot for NRT-LAX."""

import datetime
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rtw.scraper.expertflyer import ExpertFlyerScraper

scraper = ExpertFlyerScraper()
scraper._ensure_browser()
scraper._login()

# Build URL for NRT-LAX on a sample date
url = scraper._build_results_url("NRT", "LAX", datetime.date(2026, 6, 15), "D", "JL")
print(f"URL: {url}")

page = scraper._page
page.goto(url, timeout=30000)
import time; time.sleep(5)

# Save screenshot
page.screenshot(path="/tmp/ef_nrt_lax.png", full_page=True)
print("Screenshot saved to /tmp/ef_nrt_lax.png")

# Save HTML
html = page.content()
with open("/tmp/ef_nrt_lax.html", "w") as f:
    f.write(html)
print(f"HTML saved to /tmp/ef_nrt_lax.html ({len(html)} bytes)")

# Check for known selectors
selectors = [
    "table.w-full.bg-white.shadow-md",
    "table.w-full",
    "table",
    "tr.hover\\:bg-sky-50",
    "tr",
    ".bg-white",
    ".shadow-md",
    "#results",
    "[class*='result']",
    "[class*='table']",
    "[class*='avail']",
]
for sel in selectors:
    try:
        els = page.query_selector_all(sel)
        if els:
            print(f"  FOUND {len(els)} elements for: {sel}")
    except Exception as e:
        print(f"  ERROR for {sel}: {e}")

scraper.close()
