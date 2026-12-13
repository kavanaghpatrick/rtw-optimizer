"""Origin/destination, continent count, minimum and maximum stay.

Rule 3015 (27 FEB 2026) paragraphs 0, 4(c), 6 and 7.
"""

import calendar
from datetime import date as Date

from rtw.rules.base import register_rule
from rtw.models import RuleResult, Severity, TariffConference
from rtw.continents import are_same_city, check_open_jaw_permitted
from rtw.rules.origin import is_international, journey_ends, od_surface_problems

_OD_PAIRS = (
    "within the country of origin, within the Middle East, between the USA and "
    "Canada, between HKG and China, between Malaysia and SIN, within Africa, or "
    "between the Maldives and Sri Lanka/India"
)


@register_rule
class ReturnToOriginRule:
    """Rule 3015 4(c): travel must terminate at the point of origin, except
    for the origin-destination surface sectors listed in 4(c) a-g.

    The fare runs from the first flight's departure to the last flight's
    arrival. Surface travel written before the first flight or after the last
    one is the origin-destination surface sector, checked against the same
    list as an open jaw, so both ways of writing a trip get the same verdict.
    """

    rule_id = "return_to_origin"
    rule_name = "Return to Origin"
    rule_reference = "Rule 3015 4(c)"

    def _result(self, passed: bool, message: str, **kw) -> RuleResult:
        return RuleResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_reference=self.rule_reference,
            passed=passed,
            message=message,
            **kw,
        )

    def check(self, itinerary, context) -> list[RuleResult]:
        segs = itinerary.segments
        if not segs:
            return [self._result(False, "No segments found.", severity=Severity.VIOLATION)]
        ends = journey_ends(segs)
        if not ends.has_flights:
            return [
                self._result(
                    False,
                    "No flights in the itinerary, so there is no fare to originate "
                    "and terminate.",
                    severity=Severity.VIOLATION,
                )
            ]

        fare_origin = segs[ends.first_flown].from_airport
        fare_dest = segs[ends.last_flown].to_airport
        od = ends.od_surface
        written = ""
        if od:
            legs = ", ".join(f"{segs[i].from_airport}->{segs[i].to_airport}" for i in od)
            written = (
                f" Surface {legs} is the origin-destination surface sector, "
                "not part of the journey."
            )

        problems = od_surface_problems(itinerary)
        if problems:
            detail = "; ".join(f"{p.point}: {p.reason}" for p in problems)
            return [
                self._result(
                    False,
                    (
                        f"The flights start at {fare_origin} and end at {fare_dest}. "
                        f"The ground link back to {fare_origin} is an origin-destination "
                        f"surface sector, which 4(c) permits only {_OD_PAIRS}. "
                        f"Not permitted: {detail}."
                    ),
                    severity=Severity.VIOLATION,
                    fix_suggestion=(
                        f"End the last flight at {fare_origin}, or at a city that forms "
                        f"a permitted pair with it ({_OD_PAIRS})."
                    ),
                    segments_involved=sorted({ends.last_flown, *od}),
                )
            ]

        if are_same_city(fare_origin, fare_dest):
            msg = f"Flights start at {fare_origin} and end at {fare_dest}: same point."
        else:
            reason = check_open_jaw_permitted(fare_origin, fare_dest).reason
            msg = (
                f"Flights start at {fare_origin} and end at {fare_dest}: "
                f"origin-destination surface sector permitted ({reason})."
            )
        return [self._result(True, msg + written)]


@register_rule
class ContinentCountRule:
    """Rule 3015 0: the fare is set by the number of continents in the
    itinerary, including the continent of origin and continents transited."""

    rule_id = "continent_count"
    rule_name = "Continent Count"
    rule_reference = "Rule 3015 0"

    def check(self, itinerary, context) -> list[RuleResult]:
        expected = itinerary.ticket.num_continents
        actual = len(context.continents_visited)

        if actual != expected:
            continents = ", ".join(c.value for c in context.continents_visited)
            # Same class, other continent count. IONE3 exists for 3 continents
            # only (Rule 3015 0 table), so IONE3 on 4 continents becomes DONE4.
            fare = itinerary.ticket.type.with_continents(actual) if 3 <= actual <= 6 else None
            if fare is not None:
                suggested = fare.value
                ticket_advice = f"Ticket as {suggested}"
            else:
                suggested = None
                ticket_advice = (
                    f"No oneworld Explorer fare covers {actual} continents (3-6 only); "
                    "change the routing"
                )

            if actual > expected:
                # The fare is priced on continents visited, so an
                # under-labelled ticket is under-priced and cannot be issued.
                must = f"this must be ticketed as {suggested}" if suggested else (
                    "no oneworld Explorer fare covers this routing"
                )
                return [
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=False,
                        severity=Severity.VIOLATION,
                        message=f"Itinerary visits {actual} continents but ticket is for "
                        f"{expected}; the fare is priced on the continents visited, "
                        f"so {must}. Continents: {continents}.",
                        fix_suggestion=f"{ticket_advice}, or modify routing to visit "
                        f"exactly {expected} continents.",
                    )
                ]

            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.WARNING,
                    message=f"Visiting {actual} continents but ticket is for {expected} "
                    f"(overpaying). Continents: {continents}.",
                    fix_suggestion=(
                        f"{ticket_advice} to avoid overpaying, or add continents to "
                        f"use the full {expected}."
                        if suggested
                        else f"{ticket_advice}."
                    ),
                )
            ]

        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                message=f"{actual} continents: {', '.join(c.value for c in context.continents_visited)}.",
            )
        ]


@register_rule
class MinimumStayRule:
    """Rule 3015 6: no minimum stay, except for fares originating in TC1, where
    travel on the last international sector must commence no earlier than 10
    days after commencement of the first international sector.

    "International" has its plain meaning here (the sector crosses a national
    border); the USA-Canada note is part of 4(f), not of paragraph 6.
    Origin-destination surface sectors are not part of the journey and are
    ignored. An undated (open) first or last international sector cannot be
    judged yet, so it never produces a violation (5(a) allows open dates).
    """

    rule_id = "minimum_stay"
    rule_name = "Minimum Stay"
    rule_reference = "Rule 3015 6"

    def _result(self, passed: bool, message: str, **kw) -> RuleResult:
        return RuleResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_reference=self.rule_reference,
            passed=passed,
            message=message,
            **kw,
        )

    def check(self, itinerary, context) -> list[RuleResult]:
        if context.origin_tc != TariffConference.TC1:
            return [
                self._result(True, "No minimum stay: the fare does not originate in TC1.")
            ]

        segs = itinerary.segments
        intl = [i for i in journey_ends(segs).core() if is_international(
            segs[i].from_airport, segs[i].to_airport
        )]
        if not intl:
            return [
                self._result(
                    True, "No international sectors found.", severity=Severity.INFO
                )
            ]

        first, last = segs[intl[0]], segs[intl[-1]]
        if first.date is None or last.date is None:
            missing = "first" if first.date is None else "last"
            return [
                self._result(
                    True,
                    f"TC1 origin: minimum stay cannot be checked yet, the {missing} "
                    f"international sector has no date.",
                    severity=Severity.INFO,
                )
            ]

        days = (last.date - first.date).days
        span = (
            f"first international sector {first.from_airport}-{first.to_airport} on "
            f"{first.date}, last {last.from_airport}-{last.to_airport} on {last.date}"
        )
        if days < 10:
            return [
                self._result(
                    False,
                    f"TC1 origin: the last international sector starts {days} days after "
                    f"the first ({span}); it must be at least 10 days.",
                    severity=Severity.VIOLATION,
                    fix_suggestion=(
                        "Move the last international flight to on or after "
                        f"{Date.fromordinal(first.date.toordinal() + 10)}."
                    ),
                    segments_involved=[intl[0], intl[-1]],
                )
            ]
        return [self._result(True, f"TC1 origin: {days} days ({span}); minimum is 10.")]


def add_months(d: Date, months: int) -> Date:
    """Same day ``months`` later; the month's last day when that day is missing."""
    month_index = d.month - 1 + months
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    return d.replace(year=year, month=month, day=min(d.day, calendar.monthrange(year, month)[1]))


@register_rule
class TicketValidityRule:
    """Rule 3015 7: return travel from the last stopover point must commence no
    later than 12 months after departure.

    Departure is the first flight's date (or the ticket's departure date when
    that flight is undated). The last stopover point is where the last segment
    typed ``stopover`` arrives, excluding the arrival that ends the journey.
    Twelve months are calendar months, not 365 days.
    """

    rule_id = "ticket_validity"
    rule_name = "Maximum Stay"
    rule_reference = "Rule 3015 7"

    def _result(self, passed: bool, message: str, **kw) -> RuleResult:
        return RuleResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_reference=self.rule_reference,
            passed=passed,
            message=message,
            **kw,
        )

    def check(self, itinerary, context) -> list[RuleResult]:
        segs = itinerary.segments
        ends = journey_ends(segs)
        if not ends.has_flights:
            return [self._result(True, "No flights to check.", severity=Severity.INFO)]

        departure = segs[ends.first_flown].date or itinerary.ticket.departure
        if departure is None:
            return [
                self._result(
                    True,
                    "Insufficient dates to check the maximum stay (no departure date).",
                    severity=Severity.INFO,
                )
            ]

        stopovers = [
            i for i in ends.core()
            if i != ends.last_flown and itinerary.is_effective_stopover(i)
        ]
        if not stopovers:
            return [
                self._result(
                    True, "No stopover points marked; nothing to check.", severity=Severity.INFO
                )
            ]

        k = stopovers[-1]
        point = segs[k].to_airport
        ret = segs[k + 1]
        limit = add_months(departure, 12)
        if ret.date is None:
            return [
                self._result(
                    True,
                    f"Return travel from the last stopover point {point} is open-dated; "
                    f"it must start by {limit}.",
                    severity=Severity.INFO,
                )
            ]
        if ret.date > limit:
            return [
                self._result(
                    False,
                    f"Return travel from the last stopover point {point} starts on "
                    f"{ret.date}, later than 12 months after departure on {departure} "
                    f"(limit {limit}).",
                    severity=Severity.VIOLATION,
                    fix_suggestion=f"Leave {point} on or before {limit}.",
                    segments_involved=[k + 1],
                )
            ]
        return [
            self._result(
                True,
                f"Return travel from the last stopover point {point} starts on {ret.date}, "
                f"within 12 months of departure on {departure} (limit {limit}).",
            )
        ]


@register_rule
class OriginMatchesFirstSegmentRule:
    """Ticket origin must match the first segment's departure airport.

    A data-consistency check supporting 4(c): origin-based rules read the
    ticket origin, so a mismatch makes their results unreliable.
    """

    rule_id = "origin_matches_first_segment"
    rule_name = "Origin Matches First Segment"
    rule_reference = "Rule 3015 4(c)"

    def check(self, itinerary, context) -> list[RuleResult]:
        if not itinerary.segments:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="No segments to check.",
                )
            ]

        origin = itinerary.ticket.origin
        first_dep = itinerary.segments[0].from_airport
        if are_same_city(origin, first_dep):
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message=f"Origin {origin} matches first segment departure {first_dep}.",
                )
            ]

        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=False,
                severity=Severity.WARNING,
                message=(
                    f"Ticket origin {origin} does not match first segment departure "
                    f"{first_dep}. Origin-based rules may produce incorrect results."
                ),
                fix_suggestion=f"Change ticket origin to {first_dep} or update the first segment to depart from {origin}.",
                segments_involved=[0],
            )
        ]


@register_rule
class DateSequenceRule:
    """Segment dates must be in chronological order.

    Not a Rule 3015 paragraph. A trip dated backwards is one the passenger
    physically could not complete, which American Airlines' Conditions of
    Carriage list as a prohibited booking ("impossible trips"):
    https://www.aa.com/web/i18n/customer-service/support/conditions-of-carriage.html
    (verbatim excerpt, read 2026-12-13:
    docs/first-party/aa-conditions-of-carriage-prohibited-booking-practices.txt).
    Reported as a WARNING, never a VIOLATION.
    """

    rule_id = "date_sequence"
    rule_name = "Date Sequence"
    rule_reference = "Practice: AA Conditions of Carriage (impossible trips)"

    def check(self, itinerary, context) -> list[RuleResult]:
        dated_segments = [
            (i, s) for i, s in enumerate(itinerary.segments) if s.date is not None
        ]

        if len(dated_segments) < 2:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    severity=Severity.INFO,
                    message="Insufficient dates to check sequence.",
                )
            ]

        violations = []
        for j in range(len(dated_segments) - 1):
            idx_a, seg_a = dated_segments[j]
            idx_b, seg_b = dated_segments[j + 1]
            if seg_b.date < seg_a.date:
                violations.append(
                    (idx_a, idx_b, seg_a.date, seg_b.date)
                )

        if violations:
            results = []
            for idx_a, idx_b, date_a, date_b in violations:
                results.append(
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=False,
                        severity=Severity.WARNING,
                        message=(
                            f"Segment {idx_b + 1} date {date_b} is before "
                            f"segment {idx_a + 1} date {date_a}."
                        ),
                        fix_suggestion="Correct the segment dates to be in chronological order.",
                        segments_involved=[idx_a, idx_b],
                    )
                )
            return results

        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                message="All segment dates in chronological order.",
            )
        ]
