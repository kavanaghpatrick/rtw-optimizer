"""Direction of travel (Rule 3015 4(b)), ocean crossings (4(a)) and repeated
city pairs (4(i))."""

from rtw.continents import get_same_city_group
from rtw.models import CONTINENT_TO_TC, RuleResult, Severity, TariffConference
from rtw.rules.base import register_rule


@register_rule
class DirectionOfTravelRule:
    """4(b): "Travel must be in a continuous forward direction between TC1 - TC2 - TC3."

    Reads the tariff-conference sequence the validator builds over every
    travelled leg (flights and surface). Backtracking within a continent or
    between continents of one TC is not a TC change, so it is not checked here.
    """

    rule_id = "direction_of_travel"
    rule_name = "Direction of Travel"
    rule_reference = "Rule 3015 4(b)"

    def check(self, itinerary, context) -> list[RuleResult]:
        tc_seq = context.tc_sequence
        if len(tc_seq) < 2:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="Insufficient TC transitions to validate direction.",
                )
            ]

        # Determine direction from first TC transition
        tc_order = [TariffConference.TC1, TariffConference.TC2, TariffConference.TC3]

        # Check if the sequence follows a consistent circular direction
        # Eastbound: TC2->TC3->TC1->TC2 or Westbound: TC2->TC1->TC3->TC2
        # Remove consecutive duplicates
        unique_tcs = [tc_seq[0]]
        for tc in tc_seq[1:]:
            if tc != unique_tcs[-1]:
                unique_tcs.append(tc)

        if len(unique_tcs) < 2:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="Single TC zone — direction not applicable.",
                )
            ]

        # Determine direction from first two distinct TCs
        first, second = unique_tcs[0], unique_tcs[1]
        idx_first = tc_order.index(first)
        idx_second = tc_order.index(second)

        # Eastbound: index increases (with wraparound)
        # TC2(1)->TC3(2) = eastbound, TC3(2)->TC1(0) = eastbound (wrap), TC1(0)->TC2(1) = eastbound
        eastbound = (idx_second - idx_first) % 3 == 1
        direction = "eastbound" if eastbound else "westbound"

        # Verify all transitions follow the same direction
        for i in range(len(unique_tcs) - 1):
            curr = unique_tcs[i]
            next_tc = unique_tcs[i + 1]
            idx_curr = tc_order.index(curr)
            idx_next = tc_order.index(next_tc)
            step = (idx_next - idx_curr) % 3

            if eastbound and step != 1:
                return [
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=False,
                        severity=Severity.VIOLATION,
                        message=f"Direction reversal detected: {curr.value}->{next_tc.value} breaks {direction} sequence.",
                        fix_suggestion="Reorder segments to maintain continuous forward direction.",
                    )
                ]
            if not eastbound and step != 2:  # Westbound = step of 2 (or -1 mod 3)
                return [
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=False,
                        severity=Severity.VIOLATION,
                        message=f"Direction reversal detected: {curr.value}->{next_tc.value} breaks {direction} sequence.",
                        fix_suggestion="Reorder segments to maintain continuous forward direction.",
                    )
                ]

        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                message=f"Continuous {direction} direction: {' → '.join(tc.value for tc in unique_tcs)}.",
            )
        ]


_PACIFIC = frozenset({TariffConference.TC1, TariffConference.TC3})
_ATLANTIC = frozenset({TariffConference.TC1, TariffConference.TC2})


@register_rule
class OceanCrossingRule:
    """4(a): "Travel must be via the Atlantic and Pacific Oceans and only one
    crossing of each ocean is permitted."

    Pacific = travel between TC1 and TC3; Atlantic = travel between TC1 and TC2.
    Every leg of the journey counts, flown or surface, listed or not (an
    unlisted change of airport or open-jaw surface segment is still travel), so
    a trip gets the same answer however its surface sectors are written. 4(g)
    lets a South West Pacific origin cross one ocean by surface, and that
    surface sector is the crossing of that ocean. Whether a surface crossing is
    allowed at all is 4(g)'s question (TransoceanicSurfaceRule), and whether an
    open jaw is allowed is 4(c)'s, not this rule's.
    """

    rule_id = "ocean_crossings"
    rule_name = "Ocean Crossings"
    rule_reference = "Rule 3015 4(a)"

    def check(self, itinerary, context) -> list[RuleResult]:
        crossings: dict[str, list] = {"Pacific": [], "Atlantic": []}
        for leg in context.legs:
            if not leg.from_continent or not leg.to_continent:
                continue
            tcs = frozenset(
                {CONTINENT_TO_TC[leg.from_continent], CONTINENT_TO_TC[leg.to_continent]}
            )
            if tcs == _PACIFIC:
                crossings["Pacific"].append(leg)
            elif tcs == _ATLANTIC:
                crossings["Atlantic"].append(leg)

        results = []
        for ocean, tcs_label, between in (
            ("Pacific", "TC3↔TC1", "Asia/South West Pacific and the Americas"),
            ("Atlantic", "TC1↔TC2", "the Americas and Europe/Middle East/Africa"),
        ):
            legs = crossings[ocean]
            described = ", ".join(
                f"{leg.from_airport}-{leg.to_airport}"
                + (" by surface" if leg.is_surface else "")
                + ("" if leg.is_listed else " (not listed)")
                for leg in legs
            )
            involved = [leg.segment_index for leg in legs if leg.is_listed]
            if not legs:
                results.append(
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=False,
                        severity=Severity.VIOLATION,
                        message=f"No {ocean} ocean crossing ({tcs_label}) found.",
                        fix_suggestion=f"Add a segment between {between}.",
                    )
                )
            elif len(legs) > 1:
                results.append(
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=False,
                        severity=Severity.VIOLATION,
                        message=f"{len(legs)} {ocean} crossings ({described}) — only 1 permitted.",
                        fix_suggestion=f"Remove extra {ocean} crossing segments.",
                        segments_involved=involved,
                    )
                )
            else:
                results.append(
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=True,
                        message=f"{ocean} crossing: 1 ({described}) (OK).",
                        segments_involved=involved,
                    )
                )
        return results


@register_rule
class CityPairDirectionRule:
    """4(i): "The same city pairs/sectors cannot be flown more than once in the
    same direction." Airports of one city count as one city; surface sectors
    are not flown."""

    rule_id = "city_pair_direction"
    rule_name = "City-Pair Direction"
    rule_reference = "Rule 3015 4(i)"

    def check(self, itinerary, context) -> list[RuleResult]:
        seen: dict[tuple[str, str], list[int]] = {}

        for i, seg in enumerate(itinerary.segments):
            if seg.is_surface:
                continue

            from_group = get_same_city_group(seg.from_airport) or seg.from_airport
            to_group = get_same_city_group(seg.to_airport) or seg.to_airport

            if from_group == to_group:
                continue

            pair = (from_group, to_group)
            if pair not in seen:
                seen[pair] = []
            seen[pair].append(i)

        results: list[RuleResult] = []

        for pair, indices in seen.items():
            if len(indices) <= 1:
                continue

            # Get airport codes from the first occurrence for the message
            first_seg = itinerary.segments[indices[0]]
            from_code = first_seg.from_airport
            to_code = first_seg.to_airport

            seg_nums = ", ".join(str(idx + 1) for idx in indices)
            message = (
                f"Duplicate city-pair: {from_code}\u2192{to_code} "
                f"flown {len(indices)} times (segments {seg_nums})."
            )

            # Note same-city resolution if applicable
            from_group, to_group = pair
            if from_group != from_code or to_group != to_code:
                message += (
                    f" {from_code}\u2192{to_code} resolved as "
                    f"{from_group}\u2192{to_group} (same city group)."
                )

            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.VIOLATION,
                    message=message,
                    fix_suggestion="Remove the duplicate segment or use different city pairs.",
                    segments_involved=indices,
                )
            )

        if not results:
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="No duplicate city-pair directions detected.",
                )
            )

        return results
