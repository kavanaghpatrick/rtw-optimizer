"""Segment counting rules. Rule 3015 4(h).

4(h): "A minimum of 3 and maximum of 16 segments, including surface segments
between any 2 airports, are permitted for the entire journey. Free flight
segments within each continent are limited as follows: Africa 4, Asia 4,
Europe/Middle East 4, North America 6, South America 4, South West Pacific 4."

The counts come from ``ValidationContext`` (rtw/validator.py): every flight
and every surface segment counts toward the 16, listed or not (a change of
airport, or an open jaw's origin-destination surface segment, 4(c)); only
flights count toward the per-continent limits.
"""

from rtw.continents import get_segment_limit
from rtw.models import RuleResult, Severity
from rtw.rules.base import register_rule

_REFERENCE = "Rule 3015 4(h)"


def _describe_unlisted(leg) -> str:
    if leg.origin_destination:
        return f"{leg.label} origin-destination"
    return f"{leg.label} airport change"


@register_rule
class SegmentCountRule:
    """3 to 16 segments for the entire journey, surface segments included."""

    rule_id = "segment_count"
    rule_name = "Segment Count"
    rule_reference = _REFERENCE

    def check(self, itinerary, context) -> list[RuleResult]:
        listed = len(itinerary.segments)
        unlisted = [leg for leg in context.legs if not leg.is_listed]
        total = context.segment_total
        if unlisted:
            plural = "s" if len(unlisted) != 1 else ""
            details = ", ".join(_describe_unlisted(leg) for leg in unlisted)
            breakdown = (
                f"{listed} listed + {len(unlisted)} unlisted surface segment{plural} "
                f"({details}) = {total} segments"
            )
        else:
            breakdown = f"{total} segments"

        if total < 3:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.VIOLATION,
                    message=f"Only {breakdown} — minimum is 3.",
                    fix_suggestion="Add more segments to reach at least 3.",
                )
            ]
        if total > 16:
            fix = "Remove segments; surface segments count toward the 16 too."
            if unlisted:
                fix = (
                    "Every change of airport, and the origin-destination surface "
                    "segment of an open jaw, counts toward the 16. Fly into and out "
                    "of the same airport, end the trip in the city of origin, or "
                    "remove segments."
                )
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.VIOLATION,
                    message=f"{breakdown} exceeds maximum of 16 (including surface segments).",
                    fix_suggestion=fix,
                )
            ]
        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                message=f"{breakdown} (limit: 16).",
            )
        ]


@register_rule
class PerContinentLimitRule:
    """Free flight segments within each continent: 4, or 6 in North America.

    Only flights with both airports in one continent count. Intercontinental
    flights are limited by 4(e) instead, and surface segments (a train, a ferry,
    a change of airport) count toward the 16 but not toward these limits.
    """

    rule_id = "per_continent_limit"
    rule_name = "Per-Continent Flight Limit"
    rule_reference = _REFERENCE

    def check(self, itinerary, context) -> list[RuleResult]:
        results = []
        for continent, count in context.segments_per_continent.items():
            limit = get_segment_limit(continent)
            noun = "flight" if count == 1 else "flights"
            if count > limit:
                results.append(
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=False,
                        severity=Severity.VIOLATION,
                        message=(
                            f"{continent.value}: {count} {noun} within the continent "
                            f"exceeds limit of {limit}."
                        ),
                        fix_suggestion=(
                            f"Cut flights within {continent.value} to {limit} or fewer. "
                            "A surface sector there does not count toward this limit."
                        ),
                    )
                )
            else:
                results.append(
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=True,
                        message=f"{continent.value}: {count}/{limit} flights within the continent.",
                    )
                )
        if not results:
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="No flights within a single continent.",
                )
            )
        return results


@register_rule
class SegmentConnectivityRule:
    """Point out each unlisted change of airport between two different cities.

    The trip is still counted correctly (the change is an unlisted surface
    segment under 4(h)), but it may be a typo, so the user is asked to list it
    or fix the airport code. Changes within one city (NRT -> HND) are reported
    by the same-city rule instead.
    """

    rule_id = "segment_connectivity"
    rule_name = "Segment Connectivity"
    rule_reference = _REFERENCE

    def check(self, itinerary, context) -> list[RuleResult]:
        same_city = set(context.same_city_pairs)
        results = []
        for seg_a, seg_b in context.airport_gaps:
            if (seg_a, seg_b) in same_city:
                continue
            arr = itinerary.segments[seg_a].to_airport
            dep = itinerary.segments[seg_b].from_airport
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.WARNING,
                    message=(
                        f"Segment {seg_b + 1} departs {dep} but segment {seg_a + 1} "
                        f"arrives {arr}. Counted as an unlisted surface segment "
                        f"{arr}->{dep}, which uses one of the 16."
                    ),
                    fix_suggestion=(
                        f"List the surface sector {arr}->{dep}, or correct the airport code."
                    ),
                    segments_involved=[seg_a, seg_b],
                )
            )
        if results:
            return results
        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                message="All segments connected.",
            )
        ]
