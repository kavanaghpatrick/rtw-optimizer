"""Domain models for RTW Optimizer.

Pydantic models for oneworld Explorer itineraries, validation results,
NTP estimates, cost estimates, and segment value analysis.
"""

from datetime import date as Date
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


# --- Enums ---


class CabinClass(str, Enum):
    """Cabin classes."""

    ECONOMY = "economy"
    BUSINESS = "business"
    FIRST = "first"


class TicketType(str, Enum):
    """oneworld Explorer fare basis codes (Rule 3015 0 fare basis table, 18(a)).

    The first letter is the class purchased: A = First (AONE*), D = Business
    (DONE*), I = Business (IONE3, "offered from select markets only"),
    L = Economy (LONE*). The digit is the number of continents.
    """

    DONE3 = "DONE3"
    DONE4 = "DONE4"
    DONE5 = "DONE5"
    DONE6 = "DONE6"
    IONE3 = "IONE3"
    LONE3 = "LONE3"
    LONE4 = "LONE4"
    LONE5 = "LONE5"
    LONE6 = "LONE6"
    AONE3 = "AONE3"
    AONE4 = "AONE4"
    AONE5 = "AONE5"
    AONE6 = "AONE6"

    @property
    def cabin(self) -> CabinClass:
        """Class purchased, from the fare basis letter (Rule 3015 0, 18(a))."""
        return FARE_LETTER_CABIN[self.value[0]]

    @property
    def continents(self) -> int:
        """Number of continents the fare covers (Rule 3015 0)."""
        return int(self.value[-1])

    @property
    def booking_code_column(self) -> str:
        """Column of the Rule 3015 5(b) booking-code table this fare books from.

        One of ``first`` (AONE*), ``business`` (DONE*), ``ione3`` (IONE3) or
        ``economy`` (LONE*): the keys of ``rtw_booking_classes`` in
        rtw/data/carriers.yaml.
        """
        if self is TicketType.IONE3:
            return "ione3"
        return self.cabin.value

    def with_continents(self, continents: int) -> Optional["TicketType"]:
        """The fare of the same class for another number of continents.

        AONE4 -> AONE5, LONE6 -> LONE3. IONE3 exists for 3 continents only
        (Rule 3015 0), so business for any other count is DONE{n}. Returns
        None outside the filed 3-6 range.
        """
        for letter in (self.value[0], "D"):
            try:
                return TicketType(f"{letter}ONE{continents}")
            except ValueError:
                continue
        return None


# Rule 3015 0 fare basis table and 18(a): "First AONE*, Business IONE3/DONE*,
# Economy LONE*". The fare basis letter fixes the class purchased.
FARE_LETTER_CABIN: dict[str, CabinClass] = {
    "A": CabinClass.FIRST,
    "D": CabinClass.BUSINESS,
    "I": CabinClass.BUSINESS,
    "L": CabinClass.ECONOMY,
}


class SegmentType(str, Enum):
    """What happens at a segment's arrival point.

    Rule 3015 does not define a stopover; the labels follow the usual industry
    meaning (a stay of more than 24 hours) and are taken from the itinerary.
    """

    STOPOVER = "stopover"  # >24h between arrival and departure
    TRANSIT = "transit"  # <=24h between flights
    SURFACE = "surface"  # Ground transport between airports
    FINAL = "final"  # Arrival at the end of the journey (never a stopover)


class Continent(str, Enum):
    """oneworld Explorer continents (Rule 3015 0)."""

    EU_ME = "EU_ME"  # Europe-Middle East (TC2), incl. Algeria, Morocco, Tunisia, Egypt, Libya, Sudan
    AFRICA = "Africa"  # Africa (TC2), excluding the six countries listed for EU_ME
    ASIA = "Asia"  # Asia (TC3), incl. Central Asia and Russia east of the Urals
    SWP = "SWP"  # South West Pacific (TC3)
    N_AMERICA = "N_America"  # North America (TC1), incl. Caribbean, Central America, Panama
    S_AMERICA = "S_America"  # South America (TC1)


class TariffConference(str, Enum):
    """IATA Tariff Conference zones."""

    TC1 = "TC1"  # Americas
    TC2 = "TC2"  # Europe, Middle East, Africa
    TC3 = "TC3"  # Asia, South West Pacific


class NTPMethod(str, Enum):
    """NTP earning method."""

    REVENUE = "revenue"  # BA, AA, IB: 1 NTP per GBP 1
    DISTANCE = "distance"  # All others: percentage of miles


class Severity(str, Enum):
    """Validation result severity."""

    VIOLATION = "violation"  # Rule broken — ticket invalid
    WARNING = "warning"  # Ambiguous or risky
    INFO = "info"  # Informational


# --- Tariff Conference Mapping ---

CONTINENT_TO_TC: dict[Continent, TariffConference] = {
    Continent.N_AMERICA: TariffConference.TC1,
    Continent.S_AMERICA: TariffConference.TC1,
    Continent.EU_ME: TariffConference.TC2,
    Continent.AFRICA: TariffConference.TC2,
    Continent.ASIA: TariffConference.TC3,
    Continent.SWP: TariffConference.TC3,
}


# --- Core Itinerary Models ---


class Ticket(BaseModel):
    """RTW ticket metadata.

    ``cabin`` is the class purchased and follows from the fare basis (Rule 3015
    0 and 18(a): A = first, D and I = business, L = economy). Leave it out and
    it is filled in from ``type``; give a cabin that disagrees with the fare
    and the ticket is rejected, so an economy fare can never be booked as
    business (or a first fare as business).
    """

    type: TicketType
    cabin: CabinClass
    origin: str = Field(min_length=3, max_length=3, description="3-letter IATA airport code")
    passengers: int = Field(ge=1, le=9, default=1)
    departure: Optional[Date] = None
    plating_carrier: Optional[str] = Field(default=None, min_length=2, max_length=2)

    @model_validator(mode="before")
    @classmethod
    def _cabin_from_fare(cls, data: Any) -> Any:
        """Fill in a missing cabin from the fare basis letter."""
        if not isinstance(data, dict) or data.get("cabin") not in (None, ""):
            return data
        raw = data.get("type")
        raw = raw.value if isinstance(raw, Enum) else raw
        try:
            fare = TicketType(str(raw).strip().upper())
        except ValueError:
            return data  # the type field reports the bad value
        return {**data, "cabin": fare.cabin}

    @field_validator("type", mode="before")
    @classmethod
    def uppercase_type(cls, v: Any) -> Any:
        return v.strip().upper() if isinstance(v, str) else v

    @field_validator("cabin", mode="before")
    @classmethod
    def lowercase_cabin(cls, v: Any) -> Any:
        return v.strip().lower() if isinstance(v, str) else v

    @field_validator("origin", mode="before")
    @classmethod
    def uppercase_origin(cls, v: str) -> str:
        return v.upper() if isinstance(v, str) else v

    @field_validator("plating_carrier", mode="before")
    @classmethod
    def uppercase_plating(cls, v: Optional[str]) -> Optional[str]:
        return v.upper() if isinstance(v, str) else v

    @model_validator(mode="after")
    def _cabin_matches_fare(self) -> "Ticket":
        expected = self.type.cabin
        if self.cabin != expected:
            article = "an" if expected.value[0] in "aeiou" else "a"
            raise ValueError(
                f"cabin '{self.cabin.value}' conflicts with fare basis "
                f"{self.type.value}. Rule 3015 0 and 18(a) tie the fare basis to the "
                f"class purchased (A = first, D or I = business, L = economy), so "
                f"{self.type.value} is {article} {expected.value} fare. Set cabin: "
                f"{expected.value} (or leave cabin out), or change the ticket type "
                f"to the fare for the cabin you want."
            )
        return self

    @property
    def num_continents(self) -> int:
        """Number of continents from ticket type."""
        return self.type.continents

    @property
    def fare_prefix(self) -> str:
        """Fare basis letter: A = first, D or I = business, L = economy."""
        return self.type.value[0]

    @property
    def fare_basis(self) -> str:
        """Filed oneworld Explorer fare basis (== the ticket type, e.g. 'DONE4').

        The TicketType value is the filed fare basis: the Rule 3015 0 fare
        basis table and 18(a) list AONE*/DONE*/IONE3/LONE*, and fares.db files
        the same codes as ``fare_basis`` across every eligible carrier. Used to
        force pricing (``FXP/S{N}RW/A-{fare_basis}``) since these fares cannot
        be auto-priced. See docs/kb-owe-rtw-gds-firstparty.md.
        """
        return self.type.value


class Segment(BaseModel):
    """A single flight or surface segment."""

    from_airport: str = Field(alias="from", min_length=3, max_length=3)
    to_airport: str = Field(alias="to", min_length=3, max_length=3)
    carrier: Optional[str] = Field(default=None, min_length=2, max_length=2)
    operating_carrier: Optional[str] = Field(default=None, min_length=2, max_length=2)
    flight: Optional[str] = None
    date: Optional[Date] = None
    type: SegmentType = SegmentType.STOPOVER
    via: Optional[str | list[str]] = None
    notes: Optional[str] = None
    booking_class: Optional[str] = Field(default=None, min_length=1, max_length=2)
    """Actual RBD the segment is/was booked in (e.g. D, or B as a Rule 3015
    5(b) business fallback). Drives per-segment earning; if unset, earning assumes
    the cabin's primary class. A fallback bucket earns far less than D — see
    docs earning rules (rtw/data/ntp_rates.yaml)."""

    model_config = {"populate_by_name": True}

    @field_validator("from_airport", "to_airport", mode="before")
    @classmethod
    def uppercase_airports(cls, v: str) -> str:
        return v.upper() if isinstance(v, str) else v

    @field_validator("carrier", mode="before")
    @classmethod
    def uppercase_carrier(cls, v: Optional[str]) -> Optional[str]:
        return v.upper() if isinstance(v, str) else v

    @field_validator("operating_carrier", mode="before")
    @classmethod
    def uppercase_operating_carrier(cls, v: Optional[str]) -> Optional[str]:
        return v.upper() if isinstance(v, str) else v

    @field_validator("booking_class", mode="before")
    @classmethod
    def uppercase_booking_class(cls, v: Optional[str]) -> Optional[str]:
        return v.upper() if isinstance(v, str) else v

    @field_validator("via", mode="before")
    @classmethod
    def normalize_via(cls, v):
        if v is None:
            return None
        if isinstance(v, str):
            return [v.upper()]
        if isinstance(v, list):
            return [x.upper() for x in v if isinstance(x, str)]
        return v

    @property
    def has_via(self) -> bool:
        return self.via is not None and len(self.via) > 0

    @property
    def via_airports(self) -> list[str]:
        return self.via if self.via else []

    @property
    def is_surface(self) -> bool:
        return self.type == SegmentType.SURFACE

    @property
    def is_stopover(self) -> bool:
        return self.type == SegmentType.STOPOVER

    @property
    def is_flown(self) -> bool:
        return self.type != SegmentType.SURFACE


class Itinerary(BaseModel):
    """Complete RTW itinerary."""

    ticket: Ticket
    segments: list[Segment] = Field(min_length=1)

    @property
    def journey_end_index(self) -> int:
        """Index of the segment whose arrival ends the journey.

        Normally the last segment. Trailing surface sectors (an
        origin-destination surface sector written out as a segment, Rule 3015
        4(c)) are skipped, so the journey ends where the last flight lands,
        exactly as in the open-jaw form of the same trip.
        """
        end = len(self.segments) - 1
        while end > 0 and self.segments[end].is_surface:
            end -= 1
        return end

    @property
    def flown_segments(self) -> list[Segment]:
        """Segments that are actually flown (excludes surface)."""
        return [s for s in self.segments if s.is_flown]

    @property
    def surface_segments(self) -> list[Segment]:
        """Surface sectors only."""
        return [s for s in self.segments if s.is_surface]

    @property
    def stopovers(self) -> list[Segment]:
        """Segments arriving at a stopover (Rule 3015 8).

        The arrival that ends the journey (``journey_end_index``) is never a
        stopover, whatever its ``type`` says; Segment.type defaults to
        ``stopover``, so an untyped last leg would otherwise be counted.
        """
        end = self.journey_end_index
        return [s for i, s in enumerate(self.segments) if s.is_stopover and i != end]


# --- Reference Data Models ---


class Airport(BaseModel):
    """Airport reference data."""

    iata: str = Field(min_length=3, max_length=3)
    name: str = ""
    city: str = ""
    country: str = ""
    continent: Optional[Continent] = None
    tariff_conference: Optional[TariffConference] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    same_city_group: Optional[str] = None


class CarrierInfo(BaseModel):
    """Carrier reference data."""

    code: str = Field(min_length=2, max_length=2)
    name: str
    alliance: str = "oneworld"
    eligible: bool = True
    ntp_method: Optional[NTPMethod] = None
    ntp_rates: Optional[dict[str, float]] = None
    yq_tier: Optional[str] = None
    yq_estimate_per_segment: Optional[float] = None
    rtw_booking_classes: Optional[dict[str, str]] = None
    rtw_booking_classes_domestic: Optional[dict[str, str]] = None
    rtw_fallback_class: Optional[str] = None
    notes: str = ""


class FareReference(BaseModel):
    """Fare reference data for a specific origin."""

    origin: str = Field(min_length=3, max_length=3)
    ticket_type: TicketType
    base_fare_usd: float
    currency: str = "USD"
    last_updated: Optional[Date] = None


# --- Result Models ---


class RuleResult(BaseModel):
    """Result of a single rule check."""

    rule_id: str
    rule_name: str
    rule_reference: str = ""  # e.g. "Rule 3015 4(h)" or "Rule 3015 4(c), 4(d)"
    passed: bool
    severity: Severity = Severity.VIOLATION
    message: str
    fix_suggestion: str = ""
    segments_involved: list[int] = Field(default_factory=list)


class ValidationReport(BaseModel):
    """Complete validation report for an itinerary."""

    itinerary: Itinerary
    results: list[RuleResult] = Field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.results if r.severity == Severity.VIOLATION)

    @property
    def violations(self) -> list[RuleResult]:
        return [r for r in self.results if not r.passed and r.severity == Severity.VIOLATION]

    @property
    def warnings(self) -> list[RuleResult]:
        return [r for r in self.results if not r.passed and r.severity == Severity.WARNING]

    @property
    def violation_count(self) -> int:
        return len(self.violations)

    @property
    def warning_count(self) -> int:
        return len(self.warnings)


class NTPEstimate(BaseModel):
    """NTP estimate for a single segment."""

    segment_index: int
    route: str  # e.g. "DOH-NRT"
    carrier: str
    distance_miles: float = 0.0
    method: NTPMethod
    rate: Optional[float] = None  # percentage for distance-based
    estimated_ntp: float = 0.0
    confidence: str = "calculated"  # "calculated" or "estimated"
    notes: str = ""


class CostEstimate(BaseModel):
    """Cost estimate for an itinerary."""

    origin: str
    ticket_type: TicketType
    base_fare_usd: float = 0.0
    total_yq_usd: float = 0.0
    total_per_person_usd: float = 0.0
    total_all_pax_usd: float = 0.0
    passengers: int = 1
    plating_carrier: str = ""
    fare_carrier: str = ""  # carrier(s) filing the base fare used
    fare_source: str = ""  # where the base fare came from, incl. data date
    notes: str = ""


class SegmentValue(BaseModel):
    """Value analysis for a single segment."""

    segment_index: int
    route: str
    carrier: str
    estimated_j_cost_usd: float = 0.0
    verdict: str = ""  # "Excellent", "Good", "Moderate", "Low"
    suggestion: str = ""
    source: str = "reference"  # "reference" or "scraped"
