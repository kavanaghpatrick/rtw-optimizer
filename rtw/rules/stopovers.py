"""Stopover rules. Rule 3015 8 (STOPOVERS).

Paragraph 8 of the 27 FEB 2026 filing reads in full:

    Permitted.
    NOTE:
    1. Minimum 2 stopovers required
    2. Maximum 2 stopovers permitted in the continent of origin

Those are the only stopover limits in the filing, and the only ones checked
here. There is no per-country, per-direction or per-city cap.

A stopover is a stay of more than 24 hours (the filing does not define it;
see the ``stopover-meaning`` interpretation in rtw/data/rule3015_2026.yaml).
Each stay is classified by its timing when the itinerary proves it (times, or
dates far enough apart: ``Itinerary.stay_over_24h``) and by the segment's
``type`` label otherwise. The arrival that ends the journey is never a
stopover, whatever its ``type`` says: see ``journey_end_index``.
``StopoverTimingRule`` warns when a label contradicts the proven timing.
"""

from rtw.continents import get_continent
from rtw.models import Itinerary, RuleResult, SegmentType, Severity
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

    A stay counts when its timing proves it is over 24 hours, or, when the
    timing is unknown, when the segment is typed ``stopover``. The arrival
    that ends the journey (``journey_end_index``) and surface sectors never
    count. One definition: ``Itinerary.effective_stopover_indices``.
    """
    return itinerary.effective_stopover_indices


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


@register_rule
class StopoverTimingRule:
    """Rule 3015 8: warn when a stopover/transit label contradicts the timing.

    The stopover counts above already use the proven timing; this check says
    so, so a mislabelled stay (for example a "transit" that is really 42
    hours) is visible instead of silently passing.
    """

    rule_id = "stopover_timing"
    rule_name = "Stopover Timing"
    rule_reference = _REFERENCE

    def check(self, itinerary, context) -> list[RuleResult]:
        segs = itinerary.segments
        results: list[RuleResult] = []
        checked = 0
        for i, seg in enumerate(segs[:-1]):
            if seg.is_surface or i == itinerary.journey_end_index:
                continue
            proven = itinerary.stay_over_24h(i)
            if proven is None or seg.type not in (SegmentType.STOPOVER, SegmentType.TRANSIT):
                continue
            checked += 1
            labelled_stopover = seg.type == SegmentType.STOPOVER
            if proven == labelled_stopover:
                continue
            hours = itinerary.stay_hours(i)
            if hours is not None:
                stay = f"{hours:.1f} hours"
            else:
                stay = f"{(segs[i + 1].date - seg.date).days} days by the dates"
            actual = "a stopover (over 24 hours)" if proven else "a transit (24 hours or less)"
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.WARNING,
                    message=(
                        f"{seg.to_airport} after segment {i + 1}: labelled "
                        f"{seg.type.value} but the stay is {stay}, so it is {actual}. "
                        "The stopover counts use the timing."
                    ),
                    fix_suggestion=(
                        f"Change segment {i + 1}'s type to "
                        f"{'stopover' if proven else 'transit'}, or check its dates and times."
                    ),
                    segments_involved=[i, i + 1],
                )
            )
        if results:
            return results
        msg = (
            f"Stopover labels match the timing for the {checked} stays it proves."
            if checked
            else "No stay times or wide date gaps to check labels against."
        )
        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                severity=Severity.WARNING if checked else Severity.INFO,
                message=msg,
            )
        ]

