"""Capture ExpertFlyer search results DOM.

Opens a browser with saved session, navigates to Flight Availability,
then monitors for search results to appear. You fill in the form and
click Search manually — the script captures the results page DOM.

Usage:
    python3 scripts/ef_test_search.py
"""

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
        ("Tables", "table"),
        ("data-testid", "[data-testid]"),
        ("class*=result", "[class*='result' i]"),
        ("class*=avail", "[class*='avail' i]"),
        ("class*=class", "[class*='class' i]"),
        ("class*=seat", "[class*='seat' i]"),
        ("class*=flight", "[class*='flight' i]"),
        ("class*=grid", "[class*='grid' i]"),
        ("class*=table", "[class*='table' i]"),
        ("class*=row", "[class*='row' i]"),
        ("class*=cell", "[class*='cell' i]"),
        ("class*=tab", "[class*='tab' i]"),
        ("class*=badge", "[class*='badge' i]"),
        ("Spans with single letter+digit (D2, F3)", "span"),
    ]:
        try:
            elements = page.query_selector_all(selector)
        except Exception:
            elements = []
        if elements and len(elements) < 300:
            print(f"\n  {selector_desc} ({len(elements)} found):")
            show = elements[:20] if selector_desc != "Spans with single letter+digit (D2, F3)" else []
            # For spans, look specifically for booking class patterns
            if "Span" in selector_desc:
                found_classes = []
                for el in elements:
                    try:
                        text = el.evaluate("el => (el.innerText || '').trim()")
                        if text and len(text) <= 3 and len(text) >= 1:
                            if re.match(r'^[A-Z]\d?$', text):
                                classes = el.evaluate("el => el.className") or ""
                                parent_tag = el.evaluate("el => el.parentElement?.tagName || ''")
                                parent_class = el.evaluate("el => el.parentElement?.className || ''")
                                grandparent = el.evaluate("el => el.parentElement?.parentElement?.className || ''")
                                found_classes.append(text)
                                print(f"    CLASS: '{text}' class='{str(classes)[:60]}' parent=<{parent_tag} class='{str(parent_class)[:60]}'> gp='{str(grandparent)[:60]}'")
                    except Exception:
                        continue
                if found_classes:
                    print(f"    Summary: {found_classes}")
                else:
                    print(f"    No booking class patterns found in {len(elements)} spans")
                continue

            for el in show:
                try:
                    tag = el.evaluate("el => el.tagName")
                    classes = el.evaluate("el => el.className") or ""
                    text = el.evaluate("el => (el.innerText || el.textContent || '').substring(0, 200)") or ""
                    text = text.replace("\n", " | ").strip()
                    eid = el.get_attribute("id") or ""
                    role = el.get_attribute("role") or ""
                    print(f"    <{tag} id='{eid}' class='{str(classes)[:100]}' role='{role}'> {text[:120]}")
                except Exception as e:
                    print(f"    (error: {e})")
            if len(elements) > 20:
                print(f"    ... and {len(elements) - 20} more")
        elif elements:
            print(f"\n  {selector_desc}: {len(elements)} found (too many to list)")


def dump_availability_specific(page):
    """Look specifically for availability grid patterns."""
    print("\n=== Availability-Specific Analysis ===")

    # Look for text patterns like "D2", "F0", "J4" etc
    body_text = page.evaluate("() => document.body.innerText")

    # Single letter + digit (booking class + count)
    class_matches = re.findall(r'\b([A-Z])(\d)\b', body_text)
    if class_matches:
        unique = sorted(set(class_matches))
        print(f"  Booking class patterns (letter+digit): {unique[:40]}")

    # Look for D specifically
    d_matches = re.findall(r'\bD[0-9]\b', body_text)
    if d_matches:
        print(f"  D-class references: {d_matches}")
    else:
        print(f"  No D-class (D0-D9) references in page text")

    # Look for flight number patterns (e.g., CX 101, QF 1)
    flight_nums = re.findall(r'\b([A-Z]{2})\s*(\d{1,4})\b', body_text)
    if flight_nums:
        unique_flights = sorted(set(flight_nums))[:20]
        print(f"  Flight numbers: {unique_flights}")

    # Look for specific availability keywords
    for keyword in ["availability", "sold out", "waitlist", "open", "closed",
                     "no seats", "seats available", "booking class"]:
        if keyword.lower() in body_text.lower():
            # Find context around it
            idx = body_text.lower().index(keyword.lower())
            context = body_text[max(0, idx - 50):idx + len(keyword) + 50]
            context = context.replace("\n", " ").strip()
            print(f"  Found '{keyword}': ...{context}...")

    # Try to find the main results container
    print("\n  --- Looking for results containers ---")
    for selector in [
        "table", "table tbody tr",
        "[class*='result']", "[class*='avail']",
        "[class*='flight-row']", "[class*='segment']",
        "[role='grid']", "[role='table']", "[role='row']",
        "div[class*='border'] > div[class*='flex']",
        "section", "article",
    ]:
        try:
            els = page.query_selector_all(selector)
            if els:
                print(f"  {selector}: {len(els)} found")
                for el in els[:3]:
                    text = el.evaluate("el => (el.innerText || '').substring(0, 200)") or ""
                    text = text.replace("\n", " | ").strip()
                    cls = el.evaluate("el => el.className") or ""
                    print(f"    class='{str(cls)[:80]}' text='{text[:120]}'")
        except Exception:
            pass

    # Save body text for analysis
    text_path = SCREENSHOTS_DIR / "results_body_text.txt"
    text_path.write_text(body_text, encoding="utf-8")
    print(f"\n  Body text saved: {text_path.name} ({len(body_text):,} chars)")


def main():
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    if not SESSION_PATH.exists():
        print(f"No session at {SESSION_PATH}. Run explore_expertflyer.py first.")
        return

    print("\n=== ExpertFlyer Results Capture ===")
    print("This script opens the browser and waits for you to:")
    print("  1. Fill in the Flight Availability form")
    print("  2. Click Search")
    print("  3. Wait for results to appear")
    print("\nThe script will monitor for results and capture the DOM.\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=100)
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

        # Navigate to Flight Availability
        print("Navigating to /air/availability...")
        page.goto("https://www.expertflyer.com/air/availability", timeout=30000)
        time.sleep(3)
        print("  Form loaded. Fill it in manually and click Search.")
        print("  Suggested: SYD → HKG, carrier CX, date ~30 days out")
        print("  Tip: Try 'D' in the 'Only Show Class(es)' field\n")

        # Monitor for results - poll every 5 seconds for up to 5 minutes
        initial_url = page.url
        results_captured = False

        for i in range(60):  # 5 minutes max
            time.sleep(5)
            current_url = page.url

            # Check if URL changed (search submitted)
            if current_url != initial_url:
                print(f"\n  URL changed to: {current_url}")

            # Check for results indicators
            try:
                body_text = page.evaluate("() => document.body.innerText")
                # Look for booking class patterns (A0-Z9)
                class_matches = re.findall(r'\b[A-Z][0-9]\b', body_text)
                # Look for flight numbers
                flight_matches = re.findall(r'\b[A-Z]{2}\s*\d{1,4}\b', body_text)

                if class_matches and len(class_matches) > 3:
                    print(f"\n  Results detected! Found {len(class_matches)} booking class patterns")
                    print(f"  Sample: {class_matches[:15]}")
                    results_captured = True

                    # Wait a moment for page to fully render
                    time.sleep(3)

                    # Capture everything
                    print("\n  Capturing results page...")
                    page.screenshot(path=str(SCREENSHOTS_DIR / "30_results.png"), full_page=True)
                    print(f"  Screenshot: 30_results.png")

                    html = page.content()
                    html_path = SCREENSHOTS_DIR / "results.html"
                    html_path.write_text(html, encoding="utf-8")
                    print(f"  HTML saved: {len(html):,} bytes")

                    dump_dom_info(page, "Search Results")
                    dump_availability_specific(page)

                    # Now wait a bit more for the user to interact (tabs, etc.)
                    print("\n\n>>> Results captured! Browser stays open for 120 more seconds. <<<")
                    print(">>> Navigate to other tabs/views and the script will capture changes. <<<\n")

                    prev_url = current_url
                    for j in range(24):  # 120 seconds
                        time.sleep(5)
                        try:
                            cur = page.url
                            if cur != prev_url:
                                print(f"  New page: {cur}")
                                page.screenshot(
                                    path=str(SCREENSHOTS_DIR / f"31_extra_{j}.png"),
                                    full_page=True,
                                )
                                extra_html = page.content()
                                (SCREENSHOTS_DIR / f"extra_{j}.html").write_text(
                                    extra_html, encoding="utf-8"
                                )
                                dump_dom_info(page, f"Extra Page {j}")
                                dump_availability_specific(page)
                                prev_url = cur
                            elif j % 4 == 0:
                                print(f"  ({(j+1)*5}s) Still on: {cur[:60]}")
                        except Exception:
                            break

                    break

                elif i % 4 == 0:
                    print(f"  ({(i+1)*5}s) Waiting for results... (URL: {current_url[:50]})")

            except Exception as e:
                if "Target closed" in str(e):
                    print("  Browser was closed.")
                    break
                print(f"  ({(i+1)*5}s) Monitoring... ({e})")

        if not results_captured:
            # Capture whatever is showing
            print("\n  Timeout - capturing current state...")
            try:
                page.screenshot(path=str(SCREENSHOTS_DIR / "30_timeout.png"), full_page=True)
                html = page.content()
                (SCREENSHOTS_DIR / "timeout_page.html").write_text(html, encoding="utf-8")
                dump_dom_info(page, "Timeout Page")
                dump_availability_specific(page)
            except Exception:
                pass

        # Save session
        try:
            context.storage_state(path=str(SESSION_PATH))
        except Exception:
            pass

        try:
            browser.close()
        except Exception:
            pass

    print(f"\nScreenshots in: {SCREENSHOTS_DIR}")
    print("Done!")


if __name__ == "__main__":
    main()
