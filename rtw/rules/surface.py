"""Surface sector rules. Rule 3015 4(g) and 4(h).

Surface written before the first flight or after the last flight is the
origin-destination surface sector of 4(c) (see ``rtw.rules.origin``), checked
by the return-to-origin rule. The rules here cover intermediate surface
sectors only.
"""

from rtw.rules.base import register_rule
from rtw.models import RuleResult, Severity, Continent, TariffConference, CONTINENT_TO_TC
from rtw.continents import get_continent
from rtw.rules.origin import journey_ends


@register_rule
class SameCityResolutionRule:
    """Same-city airport changes (NRT->HND, TSA->TPE) are implicit surface sectors.

    Rule 3015 4(h) counts "surface segments between any 2 airports" toward the
    16 segments for the journey, so arriving at one airport and leaving from
    another uses a segment. The per-continent limits of 4(h) cover free flight
    segments only, so the change does not count toward them.
    """

    rule_id = "same_city_resolution"
    rule_name = "Same-City Resolution"
    rule_reference = "Rule 3015 4(h)"

    def check(self, itinerary, context) -> list[RuleResult]:
        results = []
        for seg_idx, next_idx in context.same_city_pairs:
            arr = itinerary.segments[seg_idx].to_airport
            dep = itinerary.segments[next_idx].from_airport
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.WARNING,
                    message=(
                        f"Same-city airport change {arr}->{dep} is a surface sector: "
                        f"it uses one of the 16 segments."
                    ),
                    fix_suggestion=(
                        f"Fly into and out of the same airport ({arr} or {dep}) "
                        f"to save a segment."
                    ),
                    segments_involved=[seg_idx, next_idx],
                )
            )
        if not results:
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="No same-city airport changes detected.",
                )
            )
        return results


@register_rule
class TransoceanicSurfaceRule:
    """Rule 3015 4(g): intermediate surface sectors are permitted, but not
    transoceanic ones between TC1-TC2 or TC1-TC3. EXCEPTION: travel
    originating in the South West Pacific may include one such sector.

    Origin-destination surface sectors (before the first flight or after the
    last) are governed by 4(c), not here.

    An unlisted change of airport between two flights (arrive JFK, next flight
    leaves MAN) is a surface segment too (4(h)), so it is judged the same way
    as the listed surface sector JFK->MAN: listed or not, same verdict.
    """

    rule_id = "transoceanic_surface"
    rule_name = "Transoceanic Surface Sectors"
    rule_reference = "Rule 3015 4(g)"

    def _result(self, passed: bool, message: str, **kw) -> RuleResult:
        return RuleResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_reference=self.rule_reference,
            passed=passed,
            message=message,
            **kw,
        )

    @staticmethod
    def _is_transoceanic(from_airport: str, to_airport: str) -> bool:
        from_continent = get_continent(from_airport)
        to_continent = get_continent(to_airport)
        if from_continent is None or to_continent is None:
            return False
        tcs = {CONTINENT_TO_TC[from_continent], CONTINENT_TO_TC[to_continent]}
        # Only TC1-TC2 and TC1-TC3 are transoceanic; TC2-TC3 is not restricted.
        return len(tcs) == 2 and TariffConference.TC1 in tcs

    def check(self, itinerary, context) -> list[RuleResult]:
        segs = itinerary.segments
        core = journey_ends(segs).core()
        # (label, segment indices) per intermediate transoceanic surface sector
        sectors: list[tuple[str, list[int]]] = []
        for i in core:
            seg = segs[i]
            if seg.is_surface and self._is_transoceanic(seg.from_airport, seg.to_airport):
                sectors.append((f"{seg.from_airport}->{seg.to_airport}", [i]))
        # Unlisted airport changes between two segments of the flown core.
        for i in range(len(segs) - 1):
            if i not in core or i + 1 not in core:
                continue
            arr, dep = segs[i].to_airport, segs[i + 1].from_airport
            if arr != dep and self._is_transoceanic(arr, dep):
                sectors.append((f"{arr}->{dep} (not listed)", [i, i + 1]))

        if not sectors:
            return [self._result(True, "No transoceanic surface sectors.")]

        sectors.sort(key=lambda s: s[1][0])
        legs = ", ".join(label for label, _ in sectors)
        found = sorted({i for _, idx in sectors for i in idx})
        if context.origin_continent == Continent.SWP:
            if len(sectors) == 1:
                return [
                    self._result(
                        True,
                        f"1 transoceanic surface sector ({legs}): permitted for travel "
                        "originating in the South West Pacific.",
                        severity=Severity.INFO,
                        segments_involved=found,
                    )
                ]
            return [
                self._result(
                    False,
                    f"{len(sectors)} transoceanic surface sectors ({legs}); travel "
                    "originating in the South West Pacific may include only 1.",
                    severity=Severity.VIOLATION,
                    fix_suggestion="Fly all but one of the ocean crossings.",
                    segments_involved=found,
                )
            ]

        return [
            self._result(
                False,
                f"{len(sectors)} transoceanic surface sector(s) ({legs}) between TC1 and "
                "TC2/TC3: not permitted.",
                severity=Severity.VIOLATION,
                fix_suggestion="Replace transoceanic surface sectors with flown segments.",
                segments_involved=found,
            )
        ]
