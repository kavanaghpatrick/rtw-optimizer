"""Capture an ExpertFlyer results page to repair the scraper after a site change.

Logs in with the stored credentials, opens the results page for one route
and date, saves the HTML and a full-page screenshot, then reports which of the
scraper's selectors still match and every distinct table and row class on the
page. Compare that list with the selectors in rtw/scraper/expertflyer.py.

The captures are logged-in account pages, so they are written outside the
repository, to ~/.rtw/ef-debug/.

Usage:
    uv run python scripts/ef_debug_page.py ORIGIN DEST CARRIER [DATE] [--class D]
    uv run python scripts/ef_debug_page.py LHR HKG CX            # 30 days ahead
    uv run python scripts/ef_debug_page.py LHR HKG CX 2027-03-01
"""

from __future__ import annotations

import argparse
import datetime
import sys
import time
from collections import Counter
from pathlib import Path

from rtw.scraper.expertflyer import ExpertFlyerScraper, ScrapeError

OUT_DIR = Path.home() / ".rtw" / "ef-debug"

# The selectors the scraper relies on today (see rtw/scraper/expertflyer.py).
SCRAPER_SELECTORS = [
    "table.w-full.bg-white",
    "tr.table-custom-hover-group",
    "tbody.table-custom-hover-group",
]

_CLASS_LIST_JS = """
(tag) => Array.from(document.querySelectorAll(tag)).map(el => el.className || '(none)')
"""


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("origin", help="Origin airport code, e.g. LHR")
    parser.add_argument("dest", help="Destination airport code, e.g. HKG")
    parser.add_argument("carrier", help="Two-letter carrier code, e.g. CX")
    parser.add_argument(
        "date",
        nargs="?",
        type=datetime.date.fromisoformat,
        default=datetime.date.today() + datetime.timedelta(days=30),
        help="Departure date YYYY-MM-DD (default: 30 days from today)",
    )
    parser.add_argument(
        "--class",
        dest="booking_class",
        default="D",
        help="Booking class filter (default: D)",
    )
    return parser.parse_args(argv)


def _print_classes(page, tag: str) -> None:
    counts = Counter(page.evaluate(_CLASS_LIST_JS, tag))
    print(f"\nDistinct <{tag} class> values ({sum(counts.values())} elements):")
    if not counts:
        print("  (none)")
    for cls, n in counts.most_common():
        print(f"  {n:4d}  {cls}")


def main(argv: list[str]) -> int:
    args = _parse_args(argv)
    origin, dest, carrier = args.origin.upper(), args.dest.upper(), args.carrier.upper()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stem = f"{origin}-{dest}-{carrier}-{args.date.isoformat()}"
    html_path = OUT_DIR / f"{stem}.html"
    png_path = OUT_DIR / f"{stem}.png"

    scraper = ExpertFlyerScraper()
    try:
        try:
            scraper._ensure_logged_in()
        except ScrapeError as exc:
            print(f"Login failed: {exc}. Check `python3 -m rtw login status`.", file=sys.stderr)
            return 1

        url = scraper._build_results_url(origin, dest, args.date, args.booking_class, carrier)
        print(f"URL: {url}")

        page = scraper._page
        page.goto(url, timeout=30000)
        try:
            page.wait_for_selector(SCRAPER_SELECTORS[0], timeout=15000)
        except Exception:
            print(f"Results table ({SCRAPER_SELECTORS[0]}) did not appear within 15 s.")
        time.sleep(2)  # let late rows render before capturing

        print(f"Landed on: {page.url}")
        if "/login" in page.url or "auth.expertflyer.com" in page.url:
            print("WARNING: this looks like the login page, not results.")

        page.screenshot(path=str(png_path), full_page=True)
        html = page.content()
        html_path.write_text(html, encoding="utf-8")
        print(f"Screenshot: {png_path}")
        print(f"HTML:       {html_path} ({len(html)} bytes)")

        print("\nScraper selectors:")
        for sel in SCRAPER_SELECTORS:
            n = len(page.query_selector_all(sel))
            print(f"  {'FOUND' if n else 'MISSING':7s} {n:4d}  {sel}")

        _print_classes(page, "table")
        _print_classes(page, "tbody")
        _print_classes(page, "tr")
        return 0
    finally:
        scraper.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
