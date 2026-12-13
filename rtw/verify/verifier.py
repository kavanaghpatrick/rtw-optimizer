"""Availability verification orchestrator.

Coordinates the scraper, cache, and progress reporting to verify booking
class availability across all flown segments of an itinerary option.

The class checked on each flight follows the ticket's fare basis (Rule 3015
5(b) booking-code table): A or D for First, D for DONE* business, I for IONE3,
L for economy, with the per-carrier exceptions in carriers.yaml. When that
class is sold out, the lower classes Rule 3015 5(b) allows are scanned (see
rtw.booking.downgrade_classes) and reported as a downgrade, never as the
fare's own class.
"""

import logging
import time
from typing import Optional

from rtw.booking import BUSINESS_CABIN, downgrade_classes, fare_booking_class
from rtw.models import CabinClass, TicketType
from rtw.scraper.cache import ScrapeCache
from rtw.scraper.expertflyer import ExpertFlyerScraper, SessionExpiredError
from rtw.verify.models import (
    DClassResult,
    DClassStatus,
    ProgressCallback,
    SegmentVerification,
    VerifyOption,
    VerifyResult,
)

logger = logging.getLogger(__name__)

# D inventory moves within a day, so cached seat counts go stale quickly.
_CACHE_TTL_HOURS = 6
_CACHE_KEY_PREFIX = "dclass"

# Only definitive answers are cached. An ERROR/UNKNOWN (failed scrape) must
# never be replayed later as a sold-out D0.
_CACHEABLE_STATUSES = (DClassStatus.AVAILABLE, DClassStatus.NOT_AVAILABLE)

# Hubs where we look for connection-dependent availability. Our choice, not a
# rule: married segments are a GDS practice (Amadeus Service Hub,
# https://servicehub.amadeus.com/c/portal/view-solution/897686).
_MARRIED_SOURCE = "Practice: Amadeus Service Hub, married segments"
_MARRIED_CHECK_HUBS = {
    "CX": "HKG",
    "QR": "DOH",
}


class DClassVerifier:
    """Verify booking class availability for itinerary segments.

    Checks each flown segment against ExpertFlyer, using the cache
    to avoid redundant queries. Surface segments are skipped.

    The class checked follows ``fare`` (the ticket's fare basis) per carrier,
    unless an explicit override is provided. When that class is sold out, the
    lower classes Rule 3015 5(b) allows are scanned unless fallback scanning
    is disabled or an override is set.
    """

    def __init__(
        self,
        scraper: ExpertFlyerScraper,
        cache: Optional[ScrapeCache] = None,
        booking_class: Optional[str] = None,
        fare: TicketType = TicketType.DONE4,
        enable_fallback: bool = True,
    ) -> None:
        self.scraper = scraper
        self.cache = cache or ScrapeCache()
        self._booking_class_override = booking_class
        self.fare = fare
        self._enable_fallback = enable_fallback
        self._session_expired = False

    @property
    def cabin(self) -> CabinClass:
        """Class purchased, from the fare basis (Rule 3015 0, 18(a))."""
        return self.fare.cabin

    def _get_segment_booking_class(self, seg: SegmentVerification) -> str:
        """Resolve the booking class for a segment.

        If an override was set, use it for all segments. Otherwise the
        fare's own code on this carrier (Rule 3015 5(b)).
        """
        if self._booking_class_override is not None:
            return self._booking_class_override
        return fare_booking_class(
            seg.carrier or "", self.fare, seg.origin, seg.destination
        ) or "D"

    def _fallback_plan(self, seg: SegmentVerification) -> list[tuple[str, str]]:
        """Lower classes to scan when the fare's class is sold out.

        From the Rule 3015 5(b) order (rtw.booking.downgrade_classes): the
        business step for a First fare, then the last economy step. Economy
        classes nest (L inside B inside Y), so the last one answers whether
        any permitted economy seat is left with a single query.
        """
        chain = downgrade_classes(
            seg.carrier, self.fare, seg.origin, seg.destination
        )
        plan = [step for step in chain if step[1] == BUSINESS_CABIN][:1]
        if chain and chain[-1] not in plan:
            plan.append(chain[-1])
        return plan

    def _cache_key(
        self, seg: SegmentVerification, booking_class: Optional[str] = None
    ) -> str:
        """Build cache key for a segment + booking class.

        Defaults to the segment's resolved primary class; pass an explicit
        class to cache fallback scans independently.
        """
        bc = booking_class or self._get_segment_booking_class(seg)
        return (
            f"{_CACHE_KEY_PREFIX}_{seg.carrier}_{seg.origin}_"
            f"{seg.destination}_{seg.target_date}_{bc}"
        )

    def _check_cache(
        self, seg: SegmentVerification, booking_class: Optional[str] = None
    ) -> Optional[DClassResult]:
        """Look up cached result for a segment + booking class.

        Keeps the stored status. A stored ERROR/UNKNOWN (left by older
        versions) is ignored so the segment is re-scraped rather than shown
        as sold out. Status is derived from seats only when none was stored.
        """
        if self.cache is None:
            return None
        key = self._cache_key(seg, booking_class)
        cached = self.cache.get(key)
        if not isinstance(cached, dict):
            return None
        try:
            data = dict(cached)
            if data.get("status") is None:
                data["status"] = (
                    DClassStatus.AVAILABLE
                    if data.get("seats", 0) > 0
                    else DClassStatus.NOT_AVAILABLE
                )
            result = DClassResult.model_validate(data)
        except Exception:
            return None
        if result.status not in _CACHEABLE_STATUSES:
            return None
        result.from_cache = True
        return result

    def _store_cache(
        self,
        seg: SegmentVerification,
        result: DClassResult,
        booking_class: Optional[str] = None,
    ) -> None:
        """Cache a result under its booking-class-specific key."""
        if self.cache is None:
            return
        key = self._cache_key(seg, booking_class)
        self.cache.set(key, result.model_dump(mode="json"), ttl_hours=_CACHE_TTL_HOURS)

    def _scan_class(
        self,
        seg: SegmentVerification,
        booking_class: str,
        no_cache: bool = False,
    ) -> DClassResult:
        """Scan a single booking class for a segment: cache -> scrape -> store.

        Returns a populated DClassResult. Lets SessionExpiredError and other
        scraper exceptions propagate to the caller for status handling.
        """
        if not no_cache:
            cached = self._check_cache(seg, booking_class)
            if cached is not None:
                return cached

        start = time.time()
        dclass = self.scraper.check_availability(
            origin=seg.origin,
            dest=seg.destination,
            date=seg.target_date,
            carrier=seg.carrier or "",
            booking_class=booking_class,
        )
        elapsed = time.time() - start
        logger.debug(
            "ExpertFlyer check %s→%s %s: %s (%.1fs)",
            seg.origin,
            seg.destination,
            booking_class,
            dclass.display_code if dclass else "None",
            elapsed,
        )

        if dclass:
            dclass.booking_class = booking_class
            if dclass.status in _CACHEABLE_STATUSES:
                self._store_cache(seg, dclass, booking_class)
            return dclass

        return DClassResult(
            status=DClassStatus.UNKNOWN,
            seats=0,
            carrier=seg.carrier or "??",
            origin=seg.origin,
            destination=seg.destination,
            target_date=seg.target_date,
            booking_class=booking_class,
            error_message="Scraper returned None (no session?)",
        )

    def _should_scan_fallback(
        self, seg: SegmentVerification, primary: DClassResult
    ) -> bool:
        """Whether to scan the lower classes after the primary result.

        Only when fallback is enabled, no explicit override is in force, the
        primary scan succeeded (not ERROR/UNKNOWN) but found no nonstop seats,
        and the fare has a lower class on this flight. Seats on connection
        legs don't count: the segment is booked as the nonstop.
        """
        if not self._enable_fallback:
            return False
        if self._booking_class_override is not None:
            return False
        if primary.status in (DClassStatus.ERROR, DClassStatus.UNKNOWN):
            return False
        if primary.has_nonstop:
            return False
        return bool(self._fallback_plan(seg))

    def _check_married_pattern(
        self, seg: SegmentVerification, result: DClassResult
    ) -> Optional[str]:
        """Note where a flight's availability depends on a hub connection.

        Two patterns, for the carriers in _MARRIED_CHECK_HUBS:
        1. The nonstop is sold out but connections via the hub have seats.
        2. The segment touches the hub and ExpertFlyer shows seats.

        Not a Rule 3015 matter. The source is Amadeus Service Hub,
        "Understanding married segments": some airlines offer more
        availability on a flight sold as part of a connection, and married
        segments cannot be rebooked or cancelled one at a time. Which hubs we
        flag is our choice.
        """
        carrier = seg.carrier
        if not carrier or carrier not in _MARRIED_CHECK_HUBS:
            return None
        hub = _MARRIED_CHECK_HUBS[carrier]
        bc = result.booking_class

        # Pattern 1: Neither endpoint is the hub — check nonstop vs connection.
        # Connection legs parse as separate rows with stops=0, so detect
        # connections by chaining legs from origin to destination.
        if seg.origin != hub and seg.destination != hub:
            if result.nonstop_seats == 0 and result.available_connections:
                return (
                    f"{bc}-class only via connection through {hub}; those "
                    f"flights would be sold together as married segments "
                    f"({_MARRIED_SOURCE})."
                )
            return None

        # Pattern 2: Segment touches the hub and the flight shows seats.
        if result.nonstop_seats > 0:
            return (
                f"EF shows {bc}{result.nonstop_seats} on this flight. Airlines may "
                f"offer different availability when a flight is sold as part of "
                f"a connection; if {bc} will not sell on "
                f"{seg.origin}-{seg.destination} alone, ask the agent to sell it "
                f"together with the connecting flight via {hub} "
                f"({_MARRIED_SOURCE})."
            )
        return None

    def verify_option(
        self,
        option: VerifyOption,
        progress_cb: Optional[ProgressCallback] = None,
        no_cache: bool = False,
    ) -> VerifyResult:
        """Verify the fare's booking class on all flown segments of one option.

        Surface segments are skipped (not sent to scraper).
        On SessionExpiredError, remaining segments are marked UNKNOWN.
        On individual segment errors, that segment is marked ERROR
        and verification continues.
        """
        result = VerifyResult(option_id=option.option_id, segments=[])

        for seg in option.segments:
            # Copy segment for result
            verified = seg.model_copy()

            if seg.segment_type == "SURFACE":
                result.segments.append(verified)
                if progress_cb:
                    progress_cb(len(result.segments), len(option.segments), verified)
                continue

            if seg.target_date is None:
                # No date to query — can't verify. Mark UNKNOWN rather than
                # calling the scraper with a None date (which would crash).
                verified.dclass = DClassResult(
                    status=DClassStatus.UNKNOWN,
                    seats=0,
                    carrier=seg.carrier or "??",
                    origin=seg.origin,
                    destination=seg.destination,
                    target_date=None,
                    booking_class=self._get_segment_booking_class(seg),
                    error_message="No date assigned to segment — cannot verify",
                )
                result.segments.append(verified)
                if progress_cb:
                    progress_cb(len(result.segments), len(option.segments), verified)
                continue

            if self._session_expired:
                # Session died mid-batch — mark remaining as unknown
                verified.dclass = DClassResult(
                    status=DClassStatus.UNKNOWN,
                    seats=0,
                    carrier=seg.carrier or "??",
                    origin=seg.origin,
                    destination=seg.destination,
                    target_date=seg.target_date,
                    booking_class=self._get_segment_booking_class(seg),
                    error_message="Session expired during batch",
                )
                result.segments.append(verified)
                if progress_cb:
                    progress_cb(len(result.segments), len(option.segments), verified)
                continue

            # Scrape primary class (cache handled inside _scan_class)
            seg_bc = self._get_segment_booking_class(seg)
            try:
                dclass = self._scan_class(seg, seg_bc, no_cache)
                verified.dclass = dclass
                # Check for married segment pattern on the primary result
                verified.married_segment_note = self._check_married_pattern(
                    seg, dclass
                )

                # Primary sold out → scan the lower classes Rule 3015 5(b)
                # allows, best first; stop at the first with nonstop seats.
                # Best-effort: failures leave fallback unset rather than
                # failing the whole segment.
                if self._should_scan_fallback(seg, dclass):
                    for fb_class, fb_cabin in self._fallback_plan(seg):
                        try:
                            fb = self._scan_class(seg, fb_class, no_cache)
                        except SessionExpiredError:
                            self._session_expired = True
                            break
                        except Exception:
                            break
                        verified.fallback = fb
                        verified.fallback_cabin = fb_cabin
                        if fb.has_nonstop:
                            break

            except SessionExpiredError as exc:
                self._session_expired = True
                verified.dclass = DClassResult(
                    status=DClassStatus.UNKNOWN,
                    seats=0,
                    carrier=seg.carrier or "??",
                    origin=seg.origin,
                    destination=seg.destination,
                    target_date=seg.target_date,
                    booking_class=seg_bc,
                    error_message=str(exc),
                )
            except Exception as exc:
                verified.dclass = DClassResult(
                    status=DClassStatus.ERROR,
                    seats=0,
                    carrier=seg.carrier or "??",
                    origin=seg.origin,
                    destination=seg.destination,
                    target_date=seg.target_date,
                    booking_class=seg_bc,
                    error_message=str(exc),
                )

            result.segments.append(verified)
            if progress_cb:
                progress_cb(len(result.segments), len(option.segments), verified)

        return result

    def verify_batch(
        self,
        options: list[VerifyOption],
        progress_cb: Optional[ProgressCallback] = None,
        no_cache: bool = False,
    ) -> list[VerifyResult]:
        """Verify multiple itinerary options sequentially."""
        results = []
        for option in options:
            result = self.verify_option(option, progress_cb, no_cache)
            results.append(result)
        return results
