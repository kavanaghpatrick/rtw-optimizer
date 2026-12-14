"""Scraper module for RTW Optimizer.

Provides flight price scraping and availability checking.
All scrapers degrade gracefully when external services are unavailable.
"""

from __future__ import annotations

# Re-export key classes for convenient imports
from rtw.scraper.cache import ScrapeCache

__all__ = ["ScrapeCache"]
