"""Point and country of origin. Rule 3015 4(d) and 4(f).

4(d) Travel may not be via the point of origin.
4(f) Only one international departure and one international arrival from/to
     the country of origin permitted.
     EXCEPTION: Two permitted for origin USA when one arrival-departure is a
     transfer without stopover.
     NOTE: travel between USA and Canada is not counted as international.
     No more than 4 international transfers from the one country permitted.

There is no ban on visiting another city in the country of origin mid-journey;
only the 4(f) counts and the 4(d) point-of-origin ban apply.
"""

from rtw.models import RuleResult, Severity
from rtw.rules.base import register_rule
from rtw.continents import are_same_city, get_country, get_country_name
from rtw.rules.origin import journey_ends


def _is_international(from_country: str, to_country: str) -> bool:
    """International for 4(f): a border crossing, except USA-Canada (4(f) NOTE)."""
    if from_country == to_country:
        return False
    # US<->CA exemption: movements between US and CA are NOT international
    if {from_country, to_country} == {"US", "CA"}:
        return False
    return True


def _has_us_transfer_without_stopover(itinerary) -> bool:
    """True if an international arrival into the US connects, without a
    stopover, to an international departure from the US. Rule 3015 4(f).

    The stay at each segment's destination is a transit when its timing
    proves 24 hours or less, or, with the timing unknown, when the segment
    is typed TRANSIT (``Itinerary.is_effective_transit``). The arrival leg
    must be a transit. Domestic US connections in between are
    allowed if every intermediate US stop is also TRANSIT. Surface
    segments are skipped when looking for the onward departure.
    """
    segments = itinerary.segments
    for i, seg in enumerate(segments):
        if seg.is_surface:
            continue
        from_c = get_country(seg.from_airport)
        to_c = get_country(seg.to_airport)
        if not from_c or to_c != "US" or not _is_international(from_c, to_c):
            continue
        if not itinerary.is_effective_transit(i):
            continue
        for j, nxt in enumerate(segments[i + 1 :], start=i + 1):
            if nxt.is_surface:
                continue
            n_from = get_country(nxt.from_airport)
            n_to = get_country(nxt.to_airport)
            if n_from != "US" or not n_to:
                break
            if _is_international(n_from, n_to):
                return True
            # Domestic connection: the next US stop must also be a transfer
            if n_to != "US" or not itinerary.is_effective_transit(j):
                break
    return False


@register_rule
class OriginCountryIntlLimitRule:
    """Rule 3015 4(f): international departures/arrivals from/to the country
    of origin, and international transfers from any one country.

    A "transfer" is any change of flight at a point, stopover or not (the
    filing's own phrase "a transfer without stopover" implies transfers can
    include stopovers), so every international departure from a country is
    counted toward its limit of 4. Surface sectors are not counted.
    """

    rule_id = "origin_country_intl_limit"
    rule_name = "Origin Country Intl Flights"
    rule_reference = "Rule 3015 4(f)"

    def check(self, itinerary, context) -> list[RuleResult]:
        origin_country = get_country(itinerary.ticket.origin)
        if not origin_country:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    severity=Severity.INFO,
                    message="Origin airport country unknown — skipping intl limit check.",
                )
            ]

        results = []
        origin_name = get_country_name(origin_country)

        # Count international departures and arrivals from origin country
        intl_departures = 0
        intl_arrivals = 0
        intl_dep_segments = []
        intl_arr_segments = []

        # Count international transfers from any single country
        country_transfers: dict[str, int] = {}

        for i, seg in enumerate(itinerary.segments):
            if seg.is_surface:
                continue

            from_country = get_country(seg.from_airport)
            to_country = get_country(seg.to_airport)

            if not from_country or not to_country:
                continue

            # Count intl departures from origin country
            if from_country == origin_country and _is_international(from_country, to_country):
                intl_departures += 1
                intl_dep_segments.append(i)

            # Count intl arrivals into origin country
            if to_country == origin_country and _is_international(from_country, to_country):
                intl_arrivals += 1
                intl_arr_segments.append(i)

            # Count transfers per country (for 4-transfer sub-rule)
            if _is_international(from_country, to_country):
                country_transfers[from_country] = country_transfers.get(from_country, 0) + 1

        # US exception: 2 departures and 2 arrivals when one arrival-departure
        # is a transfer without stopover in the US.
        dep_limit = 1
        arr_limit = 1
        if origin_country == "US" and _has_us_transfer_without_stopover(itinerary):
            dep_limit = 2
            arr_limit = 2

        if intl_departures > dep_limit:
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.VIOLATION,
                    message=f"{intl_departures} international departures from {origin_name} — limit is {dep_limit}.",
                    fix_suggestion=f"Reduce international departures from {origin_name}. US-origin allows 2 if one arrival-departure is a transfer without stopover.",
                    segments_involved=intl_dep_segments,
                )
            )

        # Arrival limit check
        if intl_arrivals > arr_limit:
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.VIOLATION,
                    message=f"{intl_arrivals} international arrivals into {origin_name} — limit is {arr_limit}.",
                    fix_suggestion=f"Reduce international arrivals into {origin_name}. "
                    f"US-origin allows 2 if one arrival-departure is a transfer without stopover.",
                    segments_involved=intl_arr_segments,
                )
            )

        # 4-transfer sub-rule: max 4 intl transfers from any single country
        for country, count in country_transfers.items():
            if count > 4:
                c_name = get_country_name(country)
                results.append(
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=False,
                        severity=Severity.VIOLATION,
                        message=(
                            f"{count} international transfers from {c_name} — limit is 4 "
                            "(every international departure from a country counts, "
                            "stopover or not)."
                        ),
                        fix_suggestion=f"Reduce international departures from {c_name}.",
                    )
                )

        if not results:
            dep_msg = f"{intl_departures}/{dep_limit} departures"
            arr_msg = f"{intl_arrivals}/{arr_limit} arrivals"
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    severity=Severity.INFO,
                    message=f"{origin_name} international flights: {dep_msg}, {arr_msg}.",
                )
            )

        return results


@register_rule
class ViaPointOfOriginRule:
    """Rule 3015 4(d): travel may not be via the point of origin.

    The point of origin is the city (same-city airport group) where the first
    flight departs. Any later point on the journey in that city is a
    violation: an intermediate arrival or departure, an intermediate surface
    sector's end, or a stop on a through flight. The journey's final arrival
    there is the termination, not "via". The USA exception in 4(f) changes
    only the 4(f) counts and does not lift 4(d).
    """

    rule_id = "via_origin"
    rule_name = "Not Via Point of Origin"
    rule_reference = "Rule 3015 4(d)"

    def check(self, itinerary, context) -> list[RuleResult]:
        segs = itinerary.segments
        ends = journey_ends(segs)
        if not ends.has_flights:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="No flights to check.",
                )
            ]

        origin = segs[ends.first_flown].from_airport
        core = list(ends.core())
        hits: list[tuple[int, str]] = []
        for i in core:
            seg = segs[i]
            points = list(seg.via_airports)
            if i != core[0]:
                points.append(seg.from_airport)
            if i != core[-1]:
                points.append(seg.to_airport)
            for point in points:
                if are_same_city(origin, point):
                    hits.append((i, point))

        if not hits:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message=f"Journey does not pass back through the point of origin ({origin}).",
                )
            ]

        involved = sorted({i for i, _ in hits})
        where = ", ".join(
            f"segment {i + 1} {segs[i].from_airport}->{segs[i].to_airport}" for i in involved
        )
        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=False,
                severity=Severity.VIOLATION,
                message=(
                    f"Travel passes back through the point of origin ({origin}) mid-journey "
                    f"({where}); travel may not be via the point of origin."
                ),
                fix_suggestion=(
                    f"Route the journey so it touches {origin} (or any airport in the same "
                    "city) only at the start and the end, e.g. connect elsewhere or start "
                    "from the other city instead."
                ),
                segments_involved=involved,
            )
        ]
