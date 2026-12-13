"""Explore ExpertFlyer in a visible browser.

Opens Chromium, lets user log in manually, then captures screenshots
of key pages for scraper development.

Usage:
    python3 scripts/explore_expertflyer.py
"""

import time
from pathlib import Path
from playwright.sync_api import sync_playwright

SCREENSHOTS_DIR = Path(__file__).parent.parent / "docs" / "expertflyer_screenshots"
SESSION_PATH = Path.home() / ".rtw" / "expertflyer_session.json"


def main():
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    SESSION_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=500)
        context = browser.new_context(
            viewport={"width": 1400, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        # Step 1: Go to ExpertFlyer login page
        print("\n=== ExpertFlyer Explorer ===\n")
        print("Opening ExpertFlyer login page...")
        page.goto("https://www.expertflyer.com/")
        time.sleep(2)
        page.screenshot(path=str(SCREENSHOTS_DIR / "01_homepage.png"), full_page=True)
        print(f"  Screenshot saved: 01_homepage.png")

        # Step 2: Wait for manual login
        print("\n>>> Please log in to ExpertFlyer in the browser window. <<<")
        print("    (waiting up to 3 minutes for login...)\n")

        logged_in = False
        for i in range(90):  # 90 * 2s = 3 minutes
            time.sleep(2)
            url = page.url.lower()
            cookies = context.cookies("https://www.expertflyer.com")
            cookie_names = [c["name"] for c in cookies]

            # Check login signals
            if any(x in url for x in ["/home", "/flightAvail", "/seatMap", "/dashboard"]):
                logged_in = True
                break
            if "JSESSIONID" in cookie_names or "ef_session" in cookie_names:
                logged_in = True
                break
            if i % 5 == 0:
                print(f"  Still waiting... ({i*2}s elapsed, url={page.url[:60]})")

        if not logged_in:
            # Check if we're past the login page anyway
            if "login" not in page.url.lower():
                logged_in = True

        if not logged_in:
            print("\n  Login not detected after 3 minutes. Continuing anyway...")

        # Save session cookies
        context.storage_state(path=str(SESSION_PATH))
        SESSION_PATH.chmod(0o600)
        print(f"\n  Session saved to: {SESSION_PATH}")

        # Step 3: Screenshot current page (post-login)
        time.sleep(2)
        page.screenshot(path=str(SCREENSHOTS_DIR / "02_post_login.png"), full_page=True)
        print(f"  Screenshot saved: 02_post_login.png")
        print(f"  Current URL: {page.url}")

        # Step 4: Navigate to Flight Availability search
        print("\nNavigating to Flight Availability search...")
        try:
            page.goto("https://www.expertflyer.com/flightAvailability.do", timeout=30000)
            page.wait_for_load_state("networkidle", timeout=15000)
            time.sleep(2)
            page.screenshot(path=str(SCREENSHOTS_DIR / "03_availability_search.png"), full_page=True)
            print(f"  Screenshot saved: 03_availability_search.png")
            print(f"  Current URL: {page.url}")
        except Exception as e:
            print(f"  Could not navigate to availability search: {e}")

        # Step 5: Let user interact — try a search
        print("\n>>> Now try a search in the browser window. <<<")
        print("    Example: Origin=SYD, Dest=HKG, Carrier=CX, any future date")
        print("    Press Enter in THIS terminal when you've done a search and see results...")
        input("    [Press Enter to continue] ")

        # Screenshot the results
        page.screenshot(path=str(SCREENSHOTS_DIR / "04_search_results.png"), full_page=True)
        print(f"  Screenshot saved: 04_search_results.png")
        print(f"  Current URL: {page.url}")

        # Step 6: Dump the page HTML for analysis
        html = page.content()
        html_path = SCREENSHOTS_DIR / "results_page.html"
        html_path.write_text(html, encoding="utf-8")
        print(f"  HTML saved: results_page.html ({len(html)} bytes)")

        # Step 7: Try to identify key DOM elements
        print("\n=== DOM Analysis ===\n")

        # Look for form elements
        for selector_desc, selector in [
            ("Input fields", "input[type='text'], input[type='search']"),
            ("Select dropdowns", "select"),
            ("Buttons", "button, input[type='submit']"),
            ("Tables", "table"),
            ("Data-testid elements", "[data-testid]"),
            ("Aria-label elements", "[aria-label]"),
            ("Role elements", "[role='grid'], [role='table'], [role='row']"),
            ("Class=avail elements", "[class*='avail']"),
            ("Class=flight elements", "[class*='flight']"),
            ("Class=seat elements", "[class*='seat']"),
            ("Class=class elements", "[class*='class']"),
        ]:
            elements = page.query_selector_all(selector)
            if elements:
                print(f"  {selector_desc} ({len(elements)} found):")
                for el in elements[:5]:  # Show first 5
                    tag = el.evaluate("el => el.tagName")
                    classes = el.evaluate("el => el.className")
                    text = el.evaluate("el => el.innerText?.substring(0, 80) || ''")
                    name = el.get_attribute("name") or ""
                    aria = el.get_attribute("aria-label") or ""
                    tid = el.get_attribute("data-testid") or ""
                    print(f"    <{tag} class='{classes[:60]}' name='{name}' aria='{aria}' testid='{tid}'> {text[:50]}")
                if len(elements) > 5:
                    print(f"    ... and {len(elements) - 5} more")
            print()

        # Step 8: Let user explore more
        print(">>> Feel free to explore more pages in the browser. <<<")
        print("    Press Enter to take a final screenshot and close.\n")
        input("    [Press Enter to finish] ")

        page.screenshot(path=str(SCREENSHOTS_DIR / "05_final.png"), full_page=True)
        print(f"  Screenshot saved: 05_final.png")

        browser.close()

    print(f"\nAll screenshots saved to: {SCREENSHOTS_DIR}")
    print(f"Session saved to: {SESSION_PATH}")
    print("\nDone!")


if __name__ == "__main__":
    main()
