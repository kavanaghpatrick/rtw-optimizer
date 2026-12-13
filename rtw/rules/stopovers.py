"""Stopover rules. Rule 3015 8 (STOPOVERS).

Paragraph 8 of the 27 FEB 2026 filing reads in full:

    Permitted.
    NOTE:
    1. Minimum 2 stopovers required
    2. Maximum 2 stopovers permitted in the continent of origin

Those are the only stopover limits in the filing, and the only ones checked
here. There is no per-country, per-direction or per-city cap.

A segment's ``type`` (stopover / transit) describes the stay at the point
where that segment arrives. The arrival that ends the journey is never a
stopover, whatever its ``type`` says: see ``journey_end_index``. The Itinerary
model already re-types that segment ``final`` when it is loaded; the rules
apply the same exclusion themselves so a segment re-typed after loading is
still counted correctly.
"""

from rtw.continents import get_continent
from rtw.models import Itinerary, RuleResult, Severity
from rtw.rules.base import register_rule

_REFERENCE = "Rule 3015 8"


def journey_end_index(itinerary: Itinerary) -> int:
    """Index of the segment whose arrival ends the journey.

    Normally the last segment. When the itinerary ends with one or more
    surface sectors (an origin-destination surface sector written out as a
    segment, Rule 3015 4(c)), the journey's destination is where the last
    flight lands, exactly as it would be if the same trip were written as an
    open jaw. Either way the arrival there is not a stopover. One definition
    for the whole tool: ``Itinerary.journey_end_index``.
    """
    return itinerary.journey_end_index


def stopover_indices(itinerary: Itinerary) -> list[int]:
    """Indices of the segments that arrive at a stopover (Rule 3015 8).

    A segment typed ``stopover`` counts, except the one that ends the journey
    (``journey_end_index``). Surface sectors and ``transit``/``final``
    segments never count.
    """
    end = journey_end_index(itinerary)
    return [
        i for i, seg in enumerate(itinerary.segments) if seg.is_stopover and i != end
    ]


@register_rule
class MinimumStopoverRule:
    """Rule 3015 8 note 1: minimum 2 stopovers required."""

    rule_id = "minimum_stopovers"
    rule_name = "Minimum Stopovers"
    rule_reference = _REFERENCE

    def check(self, itinerary, context) -> list[RuleResult]:
        count = len(stopover_indices(itinerary))
        if count < 2:
            noun = "stopover" if count == 1 else "stopovers"
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.VIOLATION,
                    message=f"Only {count} {noun} — minimum is 2.",
                    fix_suggestion="Change at least 2 transit connections to stopovers (>24h).",
                )
            ]
        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                message=f"{count} stopovers (minimum: 2).",
            )
        ]


@register_rule
class OriginContinentStopoverRule:
    """Rule 3015 8 note 2: maximum 2 stopovers in the continent of origin."""

    rule_id = "origin_continent_stopovers"
    rule_name = "Origin Continent Stopover Limit"
    rule_reference = _REFERENCE

    def check(self, itinerary, context) -> list[RuleResult]:
        origin_cont = context.origin_continent
        if not origin_cont:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    severity=Severity.INFO,
                    message="Cannot determine origin continent.",
                )
            ]

        involved = [
            i
            for i in stopover_indices(itinerary)
            if get_continent(itinerary.segments[i].to_airport) == origin_cont
        ]
        count = len(involved)

        if count > 2:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.VIOLATION,
                    message=(
                        f"{count} stopovers in origin continent {origin_cont.value} "
                        f"(limit: 2)."
                    ),
                    fix_suggestion="Convert excess origin-continent stopovers to transits (<24h).",
                    segments_involved=involved,
                )
            ]

        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                message=f"{count}/2 stopovers in origin continent {origin_cont.value}.",
            )
        ]
