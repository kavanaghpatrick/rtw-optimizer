"""Explore ExpertFlyer pages using saved session.

Uses the session cookies saved from the login step to navigate
key pages and capture DOM structure.

Usage:
    python3 scripts/explore_ef_pages.py
"""

import json
import re
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

SCREENSHOTS_DIR = Path(__file__).parent.parent / "docs" / "expertflyer_screenshots"
SESSION_PATH = Path.home() / ".rtw" / "expertflyer_session.json"


def dump_dom_info(page, label):
    """Print useful DOM info about the current page."""
    print(f"\n=== DOM Analysis: {label} ===")
    print(f"  URL: {page.url}")
    print(f"  Title: {page.title()}")

    for selector_desc, selector in [
        ("Input[text/search]", "input[type='text'], input[type='search'], input:not([type='hidden']):not([type='checkbox']):not([type='radio']):not([type='submit'])"),
        ("Select dropdowns", "select"),
        ("Buttons", "button"),
        ("Links (nav/sidebar)", "nav a, aside a, [class*='sidebar' i] a, [class*='menu' i] a, [class*='nav' i] a"),
        ("Tables", "table"),
        ("data-testid", "[data-testid]"),
        ("aria-label", "[aria-label]"),
        ("class*=avail", "[class*='avail' i]"),
        ("class*=search", "[class*='search' i]"),
        ("class*=form", "[class*='form' i]"),
    ]:
        try:
            elements = page.query_selector_all(selector)
        except Exception:
            elements = []
        if elements:
            print(f"\n  {selector_desc} ({len(elements)} found):")
            for el in elements[:10]:
                try:
                    tag = el.evaluate("el => el.tagName")
                    classes = el.evaluate("el => el.className") or ""
                    text = el.evaluate("el => (el.innerText || el.textContent || '').substring(0, 100)") or ""
                    text = text.replace("\n", " ").strip()
                    name = el.get_attribute("name") or ""
                    aria = el.get_attribute("aria-label") or ""
                    tid = el.get_attribute("data-testid") or ""
                    href = el.get_attribute("href") or ""
                    placeholder = el.get_attribute("placeholder") or ""
                    eid = el.get_attribute("id") or ""
                    print(f"    <{tag} id='{eid}' class='{str(classes)[:80]}' name='{name}' aria='{aria}' testid='{tid}' href='{href[:60]}' placeholder='{placeholder}'> {text[:60]}")
                except Exception as e:
                    print(f"    (error: {e})")
            if len(elements) > 10:
                print(f"    ... and {len(elements) - 10} more")


def save_html(page, filename):
    """Save page HTML for later analysis."""
    html = page.content()
    path = SCREENSHOTS_DIR / filename
    path.write_text(html, encoding="utf-8")
    print(f"  HTML saved: {filename} ({len(html):,} bytes)")


def wait_for_page(page, timeout=10):
    """Wait for page to settle without using networkidle."""
    time.sleep(2)
    try:
        page.wait_for_load_state("domcontentloaded", timeout=timeout * 1000)
    except Exception:
        pass
    time.sleep(3)


def main():
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    if not SESSION_PATH.exists():
        print(f"No session file found at {SESSION_PATH}")
        print("Run explore_expertflyer.py first to log in.")
        return

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=300)
        context = browser.new_context(
            storage_state=str(SESSION_PATH),
            viewport={"width": 1400, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        # Step 1: Go to dashboard
        print("\n=== ExpertFlyer Page Explorer (using saved session) ===\n")
        print("Step 1: Loading dashboard...")
        page.goto("https://www.expertflyer.com/", timeout=30000)
        wait_for_page(page)
        page.screenshot(path=str(SCREENSHOTS_DIR / "10_dashboard.png"), full_page=True)
        print(f"  Screenshot: 10_dashboard.png")
        print(f"  URL: {page.url}")

        # Collect all hrefs on the page
        print("\n  All internal links on dashboard:")
        all_links = page.query_selector_all("a[href]")
        seen = set()
        for link in all_links:
            try:
                href = link.get_attribute("href") or ""
                text = link.evaluate("el => (el.innerText || '').substring(0, 60)").strip().replace("\n", " ")
                if text and href and href not in seen:
                    if href.startswith("/") or "expertflyer" in href:
                        seen.add(href)
                        print(f"    '{text[:50]}' → {href[:80]}")
            except Exception:
                continue

        dump_dom_info(page, "Dashboard")
        save_html(page, "dashboard.html")

        # Step 2: Try to find and navigate to Flight Availability
        print("\n\nStep 2: Finding Flight Availability page...")

        # Try clicking sidebar links
        nav_targets = [
            ("Flight Availability", [
                "a:has-text('Flight Availability')",
                "text=Flight Availability",
                "a >> text=Flight Availability",
            ]),
            ("Awards & Upgrades", [
                "a:has-text('Awards & Upgrades')",
                "text=Awards & Upgrades",
                "a >> text=Awards",
            ]),
        ]

        for target_name, selectors in nav_targets:
            print(f"\n  Looking for '{target_name}'...")
            found = False
            for selector in selectors:
                try:
                    loc = page.locator(selector).first
                    if loc.is_visible(timeout=3000):
                        href = loc.get_attribute("href") or "no-href"
                        print(f"    Found with selector: {selector}")
                        print(f"    href: {href}")
                        loc.click()
                        wait_for_page(page)
                        ss_name = f"11_{target_name.replace(' ', '_').lower()}.png"
                        page.screenshot(path=str(SCREENSHOTS_DIR / ss_name), full_page=True)
                        print(f"    Screenshot: {ss_name}")
                        print(f"    URL: {page.url}")
                        dump_dom_info(page, target_name)
                        html_name = f"{target_name.replace(' ', '_').lower()}.html"
                        save_html(page, html_name)
                        found = True
                        break
                except Exception as e:
                    print(f"    Selector '{selector}' failed: {e}")
                    continue

            if not found:
                print(f"    Could not find '{target_name}' link!")

            # Go back to dashboard for next link
            page.goto("https://www.expertflyer.com/", timeout=30000)
            wait_for_page(page)

        # Step 3: Try direct URLs that might work
        print("\n\nStep 3: Testing direct URLs...")
        test_urls = [
            "https://www.expertflyer.com/flightAvailability",
            "https://www.expertflyer.com/flight-availability",
            "https://www.expertflyer.com/availability",
            "https://www.expertflyer.com/awardsUpgrades",
            "https://www.expertflyer.com/awards-upgrades",
            "https://www.expertflyer.com/awards",
            "https://www.expertflyer.com/search",
        ]
        for url in test_urls:
            try:
                page.goto(url, timeout=10000)
                time.sleep(2)
                content = page.content()[:1000].lower()
                is_404 = "404" in content and "page not found" in content
                print(f"  {url:55s} → {'404' if is_404 else 'OK'} ({page.url[:60]})")
                if not is_404:
                    ss_name = f"url_{url.split('/')[-1]}.png"
                    page.screenshot(path=str(SCREENSHOTS_DIR / ss_name), full_page=True)
                    save_html(page, f"url_{url.split('/')[-1]}.html")
            except Exception as e:
                print(f"  {url:55s} → ERROR: {e}")

        # Step 4: Wait for user to explore
        print("\n\n>>> Browser stays open for 120 seconds. <<<")
        print("    Try navigating to the availability search and do a test search.")
        print("    Example: SYD → HKG, carrier CX, a future date.\n")

        for i in range(24):  # 120 seconds
            time.sleep(5)
            if i % 4 == 0:
                current_url = page.url
                print(f"  ({(i+1)*5}s) URL: {current_url}")

        # Final capture
        page.screenshot(path=str(SCREENSHOTS_DIR / "19_final.png"), full_page=True)
        save_html(page, "final_page.html")
        dump_dom_info(page, "Final Page")

        # Update session
        context.storage_state(path=str(SESSION_PATH))

        browser.close()

    print(f"\nAll screenshots in: {SCREENSHOTS_DIR}")
    print("Done!")


if __name__ == "__main__":
    main()
