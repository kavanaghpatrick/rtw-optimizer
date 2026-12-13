"""Validator: builds the shared counting context and runs all rules.

All counting that more than one rule needs is done once here, from the
27 FEB 2026 filing of Rule 3015:

- 4(h): "A minimum of 3 and maximum of 16 segments, including surface segments
  between any 2 airports, are permitted for the entire journey. Free flight
  segments within each continent are limited ..." The 16 counts every
  flight and every surface segment, listed or not; the per-continent limits
  count flights only.
- 4(c): an open jaw is closed by an "origin-destination surface segment". It is
  a surface segment between two airports, so it counts toward the 16 whether
  the itinerary lists it or simply ends at the other city.
- 0: the fare counts "continents in the itinerary including the continent of
  origin and continents transited", and travel between South West Pacific and
  Europe/Middle East "on a single flight number/or by surface" counts Asia too.

Rules read these results from ``ValidationContext`` instead of recomputing them.
"""

from dataclasses import dataclass, field

from rtw.continents import are_same_city, get_continent
from rtw.models import (
    CONTINENT_TO_TC,
    Continent,
    Itinerary,
    RuleResult,
    TariffConference,
    ValidationReport,
)


@dataclass(frozen=True)
class JourneyLeg:
    """One leg of the journey, in travel order.

    A leg is either a listed segment (``segment_index`` set) or a surface
    segment the traveller must make that the itinerary does not list
    (``segment_index`` is None): a change of airport between two listed
    segments, or the origin-destination surface segment of an open jaw.
    """

    from_airport: str
    to_airport: str
    from_continent: Continent | None
    to_continent: Continent | None
    is_surface: bool
    # Index into itinerary.segments, or None for an unlisted surface segment.
    segment_index: int | None
    # For an unlisted leg: the listed segment it follows (-1 = before the first).
    # For a listed leg: its own index.
    after_index: int
    # The Rule 3015 4(c) origin-destination surface segment (listed or not):
    # a surface segment at the start or end of the itinerary with one end at
    # the point of origin and the other end at a different city.
    origin_destination: bool = False

    @property
    def is_listed(self) -> bool:
        return self.segment_index is not None

    @property
    def is_flight(self) -> bool:
        return not self.is_surface

    @property
    def is_intercontinental(self) -> bool:
        return (
            self.from_continent is not None
            and self.to_continent is not None
            and self.from_continent != self.to_continent
        )

    @property
    def label(self) -> str:
        return f"{self.from_airport}->{self.to_airport}"


@dataclass
class ValidationContext:
    """Pre-computed context for rule evaluation."""

    # --- Per listed segment (indices match itinerary.segments) ---
    # Continent of each segment's arrival airport (None if unknown)
    segment_continents: list[Continent | None] = field(default_factory=list)
    # Tariff conference of each segment's arrival airport (None if unknown)
    segment_tcs: list[TariffConference | None] = field(default_factory=list)
    # Per-segment intercontinental flag (from_continent != to_continent)
    is_intercontinental: list[bool] = field(default_factory=list)

    # --- Origin ---
    origin_continent: Continent | None = None
    origin_tc: TariffConference | None = None

    # --- The whole journey (Rule 3015 4(h)) ---
    # Every leg in travel order: listed segments plus unlisted surface
    # segments (airport changes and the 4(c) origin-destination surface).
    legs: list[JourneyLeg] = field(default_factory=list)
    # 4(h) total: listed segments + unlisted surface segments (== len(legs)).
    segment_total: int = 0
    # Number of unlisted surface segments included in segment_total.
    implicit_surface_count: int = 0
    # (i, i+1) for every listed segment i that arrives at a different airport
    # from the one segment i+1 departs. Each is an unlisted surface segment.
    airport_gaps: list[tuple[int, int]] = field(default_factory=list)
    # The subset of airport_gaps where both airports are in one city (NRT->HND).
    same_city_pairs: list[tuple[int, int]] = field(default_factory=list)
    # The 4(c) origin-destination surface segments, listed or not (normally
    # none or one; two only when the ticket origin is not where the first
    # segment departs).
    od_surfaces: list[JourneyLeg] = field(default_factory=list)

    # --- Per-continent flight limits (4(h)) ---
    # Free flight segments within each continent: listed flights whose two
    # airports are in the same continent. Surface segments are not counted.
    segments_per_continent: dict[Continent, int] = field(default_factory=dict)

    # --- Stopovers (Rule 3015 8) ---
    # Index of the segment whose arrival ends the journey: the last flight
    # (trailing surface sectors, e.g. a listed origin-destination surface
    # segment, are skipped). Its arrival is never a stopover.
    destination_index: int | None = None
    # Segments typed ``stopover`` whose arrival is a stopover (destination excluded)
    stopover_indices: list[int] = field(default_factory=list)
    # Stopovers per continent, by arrival continent
    stopovers_per_continent: dict[Continent, int] = field(default_factory=dict)

    # --- Continents and direction ---
    # Continents in the itinerary (ordered, unique): origin, every continent
    # travelled through, via stops, and implied Asia (Rule 3015 0).
    continents_visited: list[Continent] = field(default_factory=list)
    # Tariff conference sequence over the travelled legs (listed segments and
    # unlisted airport changes), recorded at each change of TC.
    tc_sequence: list[TariffConference] = field(default_factory=list)
    # Intercontinental arrivals/departures per continent over the travelled
    # legs (flights and surface, listed or not).
    intercontinental_arrivals: dict[Continent, int] = field(default_factory=dict)
    intercontinental_departures: dict[Continent, int] = field(default_factory=dict)

    # --- Implied Asia (Rule 3015 0) ---
    # Continents added by paragraph 0 (Asia for SWP <-> Europe/Middle East)
    implicit_continents: list[Continent] = field(default_factory=list)
    # Listed segment indices that triggered it {continent: [seg_indices]}
    implicit_continent_segments: dict[Continent, list[int]] = field(default_factory=dict)
    # Every leg that triggered implied Asia, listed or not (flight or surface)
    implied_asia_legs: list[JourneyLeg] = field(default_factory=list)

    # --- Via stops (continents transited on a through flight, Rule 3015 0) ---
    via_continents: list[Continent] = field(default_factory=list)
    via_continent_segments: dict[Continent, list[tuple[int, str]]] = field(default_factory=dict)

    # Airports whose continent could not be resolved, mapped to the segment
    # indices they appear in (-1 = ticket origin). Non-empty means continent
    # counts, intercontinental flags and direction checks are unreliable.
    unknown_continent_airports: dict[str, list[int]] = field(default_factory=dict)

    @property
    def travelled_legs(self) -> list[JourneyLeg]:
        """Legs between origin and destination: listed segments plus unlisted
        airport changes. Leaves out an unlisted origin-destination surface
        segment, which only closes the open jaw and never changes continent
        when 4(c) permits it."""
        return [leg for leg in self.legs if leg.is_listed or not leg.origin_destination]


def find_airport_gaps(segments) -> list[tuple[int, int]]:
    """Return (i, i+1) for every listed segment i that arrives at a different
    airport from the one segment i+1 departs.

    Rule 3015 4(h) counts "surface segments between any 2 airports", so each
    gap is an unlisted surface segment, whether the two airports are in one
    city (NRT -> HND) or not (JFK -> PHL).
    """
    return [
        (i, i + 1)
        for i in range(len(segments) - 1)
        if segments[i].to_airport != segments[i + 1].from_airport
    ]


def find_same_city_gaps(segments) -> list[tuple[int, int]]:
    """The airport gaps where both airports are in one city (e.g. NRT -> HND)."""
    return [
        (i, j)
        for i, j in find_airport_gaps(segments)
        if are_same_city(segments[i].to_airport, segments[j].from_airport)
    ]


def _leg(from_apt: str, to_apt: str, *, surface: bool, index: int | None,
         after: int, od: bool = False) -> JourneyLeg:
    return JourneyLeg(
        from_airport=from_apt,
        to_airport=to_apt,
        from_continent=get_continent(from_apt),
        to_continent=get_continent(to_apt),
        is_surface=surface,
        segment_index=index,
        after_index=after,
        origin_destination=od,
    )


def build_legs(itinerary: Itinerary) -> list[JourneyLeg]:
    """All legs of the journey in travel order (Rule 3015 4(h), 4(c)).

    The journey runs from the point of origin back to it. Between listed
    segments, any change of airport is a surface segment. At the two ends the
    comparison is with the point of origin, which is a city: ending at LGW on
    a ticket from LHR terminates "at the same point" (4(c)) and adds nothing,
    while ending at EDI needs the origin-destination surface segment EDI-LHR.
    """
    segs = itinerary.segments
    origin = itinerary.ticket.origin
    last = len(segs) - 1
    legs: list[JourneyLeg] = []

    if segs and not are_same_city(origin, segs[0].from_airport):
        legs.append(_leg(origin, segs[0].from_airport, surface=True, index=None,
                         after=-1, od=True))

    for i, seg in enumerate(segs):
        if i > 0 and segs[i - 1].to_airport != seg.from_airport:
            legs.append(_leg(segs[i - 1].to_airport, seg.from_airport, surface=True,
                             index=None, after=i - 1))
        od = seg.is_surface and (
            (i == 0 and are_same_city(seg.from_airport, origin)
             and not are_same_city(seg.to_airport, origin))
            or (i == last and are_same_city(seg.to_airport, origin)
                and not are_same_city(seg.from_airport, origin))
        )
        legs.append(_leg(seg.from_airport, seg.to_airport, surface=seg.is_surface,
                         index=i, after=i, od=od))

    if segs and not are_same_city(segs[-1].to_airport, origin):
        legs.append(_leg(segs[-1].to_airport, origin, surface=True, index=None,
                         after=last, od=True))
    return legs


def segment_total(itinerary: Itinerary) -> int:
    """Rule 3015 4(h) segment total: listed segments plus every unlisted
    surface segment (airport changes and an open jaw's origin-destination
    surface segment)."""
    return len(build_legs(itinerary))


def destination_index(itinerary: Itinerary) -> int:
    """Index of the segment whose arrival ends the journey: the last segment,
    skipping trailing surface sectors, so an open jaw has the same destination
    whether or not its origin-destination surface segment is listed. One
    definition for the whole tool: ``Itinerary.journey_end_index``."""
    return itinerary.journey_end_index


def build_context(itinerary: Itinerary) -> ValidationContext:
    """Build validation context from an itinerary."""
    ctx = ValidationContext()
    segs = itinerary.segments

    # Origin
    ctx.origin_continent = get_continent(itinerary.ticket.origin)
    if ctx.origin_continent:
        ctx.origin_tc = CONTINENT_TO_TC[ctx.origin_continent]
    else:
        ctx.unknown_continent_airports.setdefault(
            itinerary.ticket.origin.upper(), []
        ).append(-1)

    # Per listed segment. The segment is assigned to its arrival continent; if
    # that is unknown it stays unassigned rather than borrowing the departure
    # continent (which would turn an intercontinental flight into a domestic
    # one). UnknownContinentRule reports it.
    for i, seg in enumerate(segs):
        from_cont = get_continent(seg.from_airport)
        to_cont = get_continent(seg.to_airport)
        for apt, apt_cont in ((seg.from_airport, from_cont), (seg.to_airport, to_cont)):
            if apt_cont is None:
                seen_at = ctx.unknown_continent_airports.setdefault(apt.upper(), [])
                if i not in seen_at:
                    seen_at.append(i)
        ctx.segment_continents.append(to_cont)
        ctx.segment_tcs.append(CONTINENT_TO_TC[to_cont] if to_cont else None)
        ctx.is_intercontinental.append(
            from_cont is not None and to_cont is not None and from_cont != to_cont
        )

    # Whole journey (4(h), 4(c))
    ctx.legs = build_legs(itinerary)
    ctx.segment_total = len(ctx.legs)
    ctx.implicit_surface_count = sum(1 for leg in ctx.legs if not leg.is_listed)
    ctx.airport_gaps = find_airport_gaps(segs)
    ctx.same_city_pairs = [
        (i, j) for i, j in ctx.airport_gaps
        if are_same_city(segs[i].to_airport, segs[j].from_airport)
    ]
    ctx.od_surfaces = [leg for leg in ctx.legs if leg.origin_destination]
    travelled = ctx.travelled_legs

    # Free flight segments within each continent (4(h)): flights only.
    per: dict[Continent, int] = {}
    for leg in ctx.legs:
        if (leg.is_listed and leg.is_flight and leg.from_continent is not None
                and leg.from_continent == leg.to_continent):
            per[leg.from_continent] = per.get(leg.from_continent, 0) + 1
    ctx.segments_per_continent = per

    # Stopovers (8): the arrival that ends the journey is never a stopover.
    ctx.destination_index = destination_index(itinerary)
    ctx.stopover_indices = [
        i for i, seg in enumerate(segs)
        if seg.is_stopover and i != ctx.destination_index
    ]
    stopovers: dict[Continent, int] = {}
    for i in ctx.stopover_indices:
        cont = ctx.segment_continents[i]
        if cont:
            stopovers[cont] = stopovers.get(cont, 0) + 1
    ctx.stopovers_per_continent = stopovers

    # Continents, direction and intercontinental moves over the travelled legs.
    seen: list[Continent] = []
    if ctx.origin_continent:
        seen.append(ctx.origin_continent)
    tc_seq: list[TariffConference] = []
    ic_arr: dict[Continent, int] = {}
    ic_dep: dict[Continent, int] = {}
    for leg in travelled:
        for cont in (leg.from_continent, leg.to_continent):
            if cont and cont not in seen:
                seen.append(cont)
        if not leg.is_intercontinental:
            continue
        ic_arr[leg.to_continent] = ic_arr.get(leg.to_continent, 0) + 1
        ic_dep[leg.from_continent] = ic_dep.get(leg.from_continent, 0) + 1
        from_tc = CONTINENT_TO_TC[leg.from_continent]
        to_tc = CONTINENT_TO_TC[leg.to_continent]
        if from_tc != to_tc:
            if not tc_seq or tc_seq[-1] != from_tc:
                tc_seq.append(from_tc)
            tc_seq.append(to_tc)
    ctx.continents_visited = seen
    ctx.tc_sequence = tc_seq
    ctx.intercontinental_arrivals = ic_arr
    ctx.intercontinental_departures = ic_dep

    # Continents transited at through-flight stops (0).
    _detect_via_continents(ctx, itinerary)

    # Implied Asia for SWP <-> Europe/Middle East travel (0).
    _detect_implicit_continents(ctx, itinerary)

    return ctx


def _detect_via_continents(ctx: ValidationContext, itinerary: Itinerary) -> None:
    """Count continents transited at through-flight stops (Rule 3015 0:
    "continents transited").

    A through flight is still one segment, so a via stop adds its continent to
    the fare count but nothing to the 16 or the per-continent flight limits.
    """
    via_segments: dict[Continent, list[tuple[int, str]]] = {}

    for i, seg in enumerate(itinerary.segments):
        if not seg.has_via:
            continue
        for via_apt in seg.via_airports:
            via_cont = get_continent(via_apt)
            if via_cont is None:
                continue
            via_segments.setdefault(via_cont, []).append((i, via_apt))
            if via_cont not in ctx.continents_visited:
                ctx.continents_visited.append(via_cont)

    ctx.via_continent_segments = via_segments
    ctx.via_continents = list(via_segments.keys())


_SWP_EU_ME = {Continent.SWP, Continent.EU_ME}


def _detect_implicit_continents(ctx: ValidationContext, itinerary: Itinerary) -> None:
    """Rule 3015 0: "Travel between South West Pacific and Europe/Middle East on
    a single flight number/or by surface ... is considered travelling via Asia.
    Continents South West Pacific, Asia and Europe/Middle East must each be
    counted."

    Every travelled leg qualifies: a flight (one listed segment is one flight
    number), a listed surface sector, or an unlisted change of airport.
    """
    legs = [
        leg for leg in ctx.travelled_legs
        if {leg.from_continent, leg.to_continent} == _SWP_EU_ME
    ]
    ctx.implied_asia_legs = legs
    listed = [leg.segment_index for leg in legs if leg.is_listed]
    ctx.implicit_continent_segments = {Continent.ASIA: listed} if listed else {}
    ctx.implicit_continents = [Continent.ASIA] if legs else []
    if legs and Continent.ASIA not in ctx.continents_visited:
        ctx.continents_visited.append(Continent.ASIA)


class Validator:
    """Runs all registered rules against an itinerary."""

    def __init__(self) -> None:
        # Import rule modules to trigger registration
        self._discover_rules()

    # Report order for the long-standing modules; any other module in
    # rtw/rules/ (e.g. a newly added rule file) is imported after these.
    def _discover_rules(self) -> None:
        """Import every rule module so its @register_rule decorators fire.

        The explicit imports fix the report order. The sweep after them picks
        up any rule module added to rtw/rules/ later, so a new rule can never
        be silently skipped.
        """
        import importlib
        import pkgutil

        import rtw.rules
        import rtw.rules.segments
        import rtw.rules.direction
        import rtw.rules.stopovers
        import rtw.rules.surface
        import rtw.rules.geography
        import rtw.rules.carriers
        import rtw.rules.validity
        import rtw.rules.intercontinental
        import rtw.rules.country
        import rtw.rules.continent_coverage
        import rtw.rules.origin
        import rtw.rules.sales

        for module in sorted(m.name for m in pkgutil.iter_modules(rtw.rules.__path__)):
            if module != "base":
                importlib.import_module(f"rtw.rules.{module}")

    def validate(self, itinerary: Itinerary) -> ValidationReport:
        """Run all rules and return a validation report."""
        from rtw.rules.base import get_registered_rules

        context = build_context(itinerary)
        all_results: list[RuleResult] = []

        for rule_cls in get_registered_rules():
            rule = rule_cls()
            try:
                results = rule.check(itinerary, context)
                all_results.extend(results)
            except Exception as e:
                all_results.append(
                    RuleResult(
                        rule_id=getattr(rule, "rule_id", "unknown"),
                        rule_name=getattr(rule, "rule_name", "Unknown"),
                        passed=False,
                        message=f"Rule execution error: {e}",
                        fix_suggestion="Check rule implementation.",
                    )
                )

        return ValidationReport(itinerary=itinerary, results=all_results)
