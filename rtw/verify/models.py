"""Pydantic models for D-class verification results."""

import datetime
from enum import Enum
from typing import Callable, Optional

from pydantic import BaseModel, Field


class DClassStatus(str, Enum):
    """Status of a D-class availability check."""

    AVAILABLE = "available"
    NOT_AVAILABLE = "not_available"
    UNKNOWN = "unknown"
    ERROR = "error"
    CACHED = "cached"


class AlternateDateResult(BaseModel):
    """D-class availability on an alternate date (±3 days)."""

    date: datetime.date
    seats: int = Field(ge=0, le=9)
    offset_days: int = Field(ge=-3, le=3)


class FlightAvailability(BaseModel):
    """D-class availability for a single flight."""

    carrier: str | None = None
    flight_number: str | None = None
    origin: str | None = None
    destination: str | None = None
    depart_time: str | None = None
    arrive_time: str | None = None
    aircraft: str | None = None
    seats: int = Field(default=0, ge=0, le=9)
    booking_class: str = "D"
    stops: int = Field(default=0, ge=0)


class DClassResult(BaseModel):
    """Result of an availability check for a single flight segment."""

    status: DClassStatus
    seats: int = Field(default=0, ge=0, le=9)
    flight_number: str | None = None
    carrier: str
    origin: str = Field(min_length=3, max_length=3)
    destination: str = Field(min_length=3, max_length=3)
    # Optional so an error/unknown result can be built for a segment that has
    # no date assigned (e.g. a dateless saved search) without raising.
    target_date: datetime.date | None = None
    booking_class: str = "D"
    checked_at: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.timezone.utc)
    )
    from_cache: bool = False
    error_message: str | None = None
    alternate_dates: list[AlternateDateResult] = Field(default_factory=list)
    flights: list[FlightAvailability] = Field(default_factory=list)

    @property
    def available(self) -> bool:
        return self.status == DClassStatus.AVAILABLE and self.seats > 0

    @property
    def available_flights(self) -> list[FlightAvailability]:
        """Flights with seats > 0, sorted by seats desc then departure."""
        avail = [f for f in self.flights if f.seats > 0]
        return sorted(avail, key=lambda f: (-f.seats, f.depart_time or ""))

    @property
    def nonstop_flights(self) -> list[FlightAvailability]:
        """Nonstop flights (stops==0) matching the requested O&D with seats > 0."""
        return [
            f for f in self.flights
            if f.stops == 0
            and f.seats > 0
            and f.origin == self.origin
            and f.destination == self.destination
        ]

    @property
    def has_nonstop(self) -> bool:
        """Whether at least one nonstop flight has seats available."""
        return len(self.nonstop_flights) > 0

    @property
    def nonstop_seats(self) -> int:
        """Best seat count on nonstop flights only (0 if no nonstops)."""
        ns = self.nonstop_flights
        return max(f.seats for f in ns) if ns else 0

    @property
    def connection_options(self) -> list[list[FlightAvailability]]:
        """Ways to fly the requested O&D without a nonstop, as lists of legs.

        ExpertFlyer lists each leg of a connection as its own row, in order.
        Consecutive rows are chained into one itinerary when a row departs
        from the airport the previous row arrived at (and that airport is not
        the requested destination). A chain only counts if it starts at the
        requested origin and ends at the requested destination, so a leg
        between two unrelated cities is never counted. A single O&D row with
        stops > 0 (a direct, same-flight-number service) also counts.
        """
        chains: list[list[FlightAvailability]] = []
        current: list[FlightAvailability] = []
        for f in self.flights:
            if (
                current
                and current[-1].destination == f.origin
                and current[-1].destination != self.destination
            ):
                current.append(f)
            else:
                if current:
                    chains.append(current)
                current = [f]
        if current:
            chains.append(current)

        options = []
        for chain in chains:
            if chain[0].origin != self.origin or chain[-1].destination != self.destination:
                continue
            if len(chain) > 1 or chain[0].stops > 0:
                options.append(chain)
        return options

    @property
    def available_connections(self) -> list[list[FlightAvailability]]:
        """Connection options where every leg has seats."""
        return [
            legs for legs in self.connection_options
            if min(f.seats for f in legs) > 0
        ]

    @property
    def connection_seats(self) -> int:
        """Best seat count on a connection (the lowest leg limits each one)."""
        return max(
            (min(f.seats for f in legs) for legs in self.available_connections),
            default=0,
        )

    @property
    def flight_count(self) -> int:
        return len(self.flights)

    @property
    def available_count(self) -> int:
        return len(self.available_flights)

    @property
    def display_code(self) -> str:
        """Short display code: D9 (3 ns), D9* (conn only), D0, D?, D!"""
        bc = self.booking_class
        if self.status == DClassStatus.ERROR:
            return f"{bc}!"
        if self.status == DClassStatus.UNKNOWN:
            return f"{bc}?"
        if self.flights:
            ns = self.nonstop_flights
            if ns:
                return f"{bc}{self.nonstop_seats} ({len(ns)} ns)"
            # Has flights but none are nonstop — flag with *
            return (
                f"{bc}{self.connection_seats}* "
                f"({len(self.available_connections)} conn)"
            )
        return f"{bc}{self.seats}"

    @property
    def best_alternate(self) -> AlternateDateResult | None:
        """Best alternate date with highest seat count, or None."""
        available = [a for a in self.alternate_dates if a.seats > 0]
        if not available:
            return None
        return max(available, key=lambda a: (a.seats, -abs(a.offset_days)))


class SegmentVerification(BaseModel):
    """Verification result for one segment of an itinerary."""

    index: int
    segment_type: str  # FLOWN, SURFACE, TRANSIT
    origin: str = Field(min_length=3, max_length=3)
    destination: str = Field(min_length=3, max_length=3)
    carrier: str | None = None
    flight_number: str | None = None
    target_date: datetime.date | None = None
    dclass: DClassResult | None = None
    # Lower-class result (Rule 3015 5(b) downgrade), populated only when the
    # fare's own class had no nonstop seats: the first lower class scanned
    # that has seats, else the last one scanned.
    fallback: DClassResult | None = None
    # Cabin of the fallback class, e.g. "economy cabin" or "business cabin".
    fallback_cabin: str | None = None
    married_segment_note: str | None = None


class VerifyOption(BaseModel):
    """An itinerary option to verify D-class for."""

    option_id: int
    segments: list[SegmentVerification] = Field(default_factory=list)


class VerifyResult(BaseModel):
    """Complete D-class verification result for one itinerary option."""

    option_id: int
    segments: list[SegmentVerification] = Field(default_factory=list)

    @property
    def flown_segments(self) -> list[SegmentVerification]:
        return [s for s in self.segments if s.segment_type == "FLOWN"]

    @property
    def confirmed(self) -> int:
        """Count of flown segments with nonstop D-class available."""
        return sum(
            1
            for s in self.flown_segments
            if s.dclass and s.dclass.has_nonstop
        )

    @property
    def confirmed_any(self) -> int:
        """Count of flown segments with any D-class available (including connections)."""
        return self.confirmed + len(self.connection_only_segments)

    @property
    def total_flown(self) -> int:
        return len(self.flown_segments)

    @property
    def percentage(self) -> float:
        if self.total_flown == 0:
            return 0.0
        return self.confirmed / self.total_flown * 100

    @property
    def fully_bookable(self) -> bool:
        if self.total_flown == 0:
            return True  # Vacuously true
        return self.confirmed == self.total_flown

    @property
    def connection_only_segments(self) -> list[SegmentVerification]:
        """Segments with D-class available only via connections (no nonstop)."""
        return [
            s for s in self.flown_segments
            if s.dclass
            and s.dclass.status not in (DClassStatus.ERROR, DClassStatus.UNKNOWN)
            and not s.dclass.has_nonstop
            and s.dclass.connection_seats > 0
        ]

    @property
    def fallback_segments(self) -> list[SegmentVerification]:
        """Segments where the fare's class is sold out but a lower class has seats.

        Rule 3015 5(b) lets the passenger travel in that lower class; the
        fare for the highest class used applies, without refund.
        """
        return [
            s for s in self.flown_segments
            if s.dclass
            and not s.dclass.has_nonstop
            and s.fallback
            and s.fallback.has_nonstop
        ]

    @property
    def fallback_bookable(self) -> int:
        """Count of flown segments bookable only as a downgrade (Rule 3015 5(b))."""
        return len(self.fallback_segments)


# Type alias for progress callbacks
ProgressCallback = Callable[[int, int, SegmentVerification], None]
