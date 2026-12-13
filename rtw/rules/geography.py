"""Geography rules from Rule 3015 (27 FEB 2026).

- Hawaii: no backtracking between Hawaii and other points in North America (4(b)).
- Alaska: one flight to the State of Alaska and one flight from it (4(k)).
- USA/Canada: one transcontinental flight, defined by the filing's two state
  columns (4(k)).
- Australia: one flight per listed set of points (4(l)).
- Implied Asia: South West Pacific <-> Europe/Middle East travel counts Asia (0).

States come from airportsdata's subdivision field (rtw.continents.get_us_state),
so every US airport is classified, not a hand-picked list.
"""

from rtw.airports import airports_db
from rtw.continents import get_same_city_group, get_us_state, is_in_us_state
from rtw.models import Continent, RuleResult, Severity
from rtw.rules.base import register_rule

# Rule 3015 4(k): "A transcontinental flight is defined as travel between a
# State in column A and a State in column B." Names as airportsdata spells them.
TRANSCON_COLUMN_A: frozenset[str] = frozenset(
    {"Arizona", "California", "Nevada", "Oregon", "Washington"}
)
TRANSCON_COLUMN_B: frozenset[str] = frozenset(
    {
        "Connecticut",
        "Florida",
        "Georgia",
        "Indiana",
        "Maryland",
        "Massachusetts",
        "New Jersey",
        "New York",
        "North Carolina",
        "Ohio",
        "Pennsylvania",
        "Michigan",
        "South Carolina",
        "Tennessee",
        "Virginia",
        "District of Columbia",  # the filing's "Washington DC"
        "Kentucky",
    }
)

# Rule 3015 4(l): "only one nonstop/single plane service flight is permitted
# between any of the following sets of points". Four separate sets, exactly as
# printed in the filing.
AU_TRANSCON_SETS: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("BME", ("BNE", "MEL", "SYD"), "Broome"),
    ("DRW", ("CBR", "MEL", "SYD"), "Darwin"),
    ("KTA", ("BNE", "MEL", "SYD"), "Karratha"),
    ("PER", ("BNE", "CBR", "CNS", "SYD", "MEL"), "Perth"),
)

# Fail fast if airportsdata ever renames a state the rules depend on.
_US_SUBDIVISIONS = frozenset(
    info.get("subd") for info in airports_db.values() if info.get("country") == "US"
)
_MISSING = (TRANSCON_COLUMN_A | TRANSCON_COLUMN_B | {"Hawaii", "Alaska"}) - _US_SUBDIVISIONS
if _MISSING:
    raise ValueError(f"airportsdata has no US airports in: {sorted(_MISSING)}")


def in_hawaii(airport: str) -> bool:
    return is_in_us_state(airport, "Hawaii")


def in_alaska(airport: str) -> bool:
    return is_in_us_state(airport, "Alaska")


def is_us_transcontinental(from_airport: str, to_airport: str) -> bool:
    """True when the flight links a column A state and a column B state (4(k))."""
    a, b = get_us_state(from_airport), get_us_state(to_airport)
    return (a in TRANSCON_COLUMN_A and b in TRANSCON_COLUMN_B) or (
        a in TRANSCON_COLUMN_B and b in TRANSCON_COLUMN_A
    )


def _city(airport: str) -> str:
    return get_same_city_group(airport) or airport.upper()


def _hawaii_backtracks(legs) -> list[list[int]]:
    """Leg positions, one list per stay in North America that backtracks
    between Hawaii and other North American points.

    ``legs`` is every leg of the journey from the validator context (listed
    segments and unlisted surface segments, flown or surface), so the answer is
    the same whether a surface sector is written out or not. A stay is a run of
    consecutive legs
    whose both ends are in North America. Within one stay, travel may switch
    between Hawaii and the rest of North America once (arriving in or leaving
    Hawaii); a second switch means going back, which 4(b) forbids. Leaving
    North America ends the stay, so a trip that starts on the mainland and comes
    home via Hawaii is not a backtrack.
    """
    runs: list[list[int]] = []
    current: list[int] = []
    for pos, leg in enumerate(legs):
        if leg.from_continent == Continent.N_AMERICA and leg.to_continent == Continent.N_AMERICA:
            current.append(pos)
        elif current:
            runs.append(current)
            current = []
    if current:
        runs.append(current)

    flagged: list[list[int]] = []
    for run in runs:
        side = in_hawaii(legs[run[0]].from_airport)
        switches: list[int] = []
        for pos in run:
            here = in_hawaii(legs[pos].to_airport)
            if here != side:
                switches.append(pos)
                side = here
        if len(switches) >= 2:
            flagged.append(list(range(switches[0], switches[-1] + 1)))
    return flagged


@register_rule
class HawaiiAlaskaRule:
    """Hawaii backtracking (4(b)) and the Alaska one-in/one-out limit (4(k))."""

    rule_id = "hawaii_alaska"
    rule_name = "Hawaii & Alaska Restrictions"
    rule_reference = "Rule 3015 4(b), 4(k)"

    def _fail(self, message: str, fix: str, segments: list[int]) -> RuleResult:
        return RuleResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_reference=self.rule_reference,
            passed=False,
            severity=Severity.VIOLATION,
            message=message,
            fix_suggestion=fix,
            segments_involved=segments,
        )

    def check(self, itinerary, context) -> list[RuleResult]:
        segs = itinerary.segments
        results: list[RuleResult] = []

        legs = context.legs
        for span in _hawaii_backtracks(legs):
            route = "-".join([legs[span[0]].from_airport] + [legs[p].to_airport for p in span])
            involved = [legs[p].segment_index for p in span if legs[p].is_listed]
            results.append(
                self._fail(
                    f"{route} goes back and forth between Hawaii and the mainland: "
                    "backtracking between Hawaii and other points in North America is "
                    "not permitted (4(b)).",
                    "Enter or leave Hawaii on a transpacific flight (e.g. NRT-HNL-LAX) "
                    "instead of a round trip from the mainland.",
                    involved,
                )
            )

        # 4(k): "only one flight to State of Alaska and one flight from State of
        # Alaska permitted." A flight inside Alaska is neither.
        to_alaska = [
            i
            for i, s in enumerate(segs)
            if s.is_flown and in_alaska(s.to_airport) and not in_alaska(s.from_airport)
        ]
        from_alaska = [
            i
            for i, s in enumerate(segs)
            if s.is_flown and in_alaska(s.from_airport) and not in_alaska(s.to_airport)
        ]
        for label, indices in (("to", to_alaska), ("from", from_alaska)):
            if len(indices) > 1:
                flights = ", ".join(f"{segs[i].from_airport}-{segs[i].to_airport}" for i in indices)
                results.append(
                    self._fail(
                        f"{len(indices)} flights {label.upper()} Alaska ({flights}) — only 1 "
                        f"flight {label} the State of Alaska permitted (4(k)).",
                        f"Keep one flight {label} Alaska; flights within Alaska are not limited.",
                        indices,
                    )
                )

        if not results:
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message=(
                        "Hawaii/Alaska restrictions: OK (flights into/out of Alaska: "
                        f"{len(to_alaska)}/1 in, {len(from_alaska)}/1 out)."
                    ),
                )
            )
        return results


@register_rule
class TranscontinentalUSRule:
    """Only one transcontinental flight within the USA/Canada (4(k))."""

    rule_id = "transcontinental_us"
    rule_name = "US Transcontinental Limit"
    rule_reference = "Rule 3015 4(k)"

    def check(self, itinerary, context) -> list[RuleResult]:
        segs = itinerary.segments
        indices = [
            i
            for i, s in enumerate(segs)
            if s.is_flown and is_us_transcontinental(s.from_airport, s.to_airport)
        ]
        flights = ", ".join(f"{segs[i].from_airport}-{segs[i].to_airport}" for i in indices)

        if len(indices) > 1:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.VIOLATION,
                    message=(
                        f"{len(indices)} transcontinental US flights ({flights}) — only 1 "
                        "permitted. A transcontinental flight links a column A state "
                        "(AZ, CA, NV, OR, WA) and a column B state."
                    ),
                    fix_suggestion=(
                        "Break all but one of these with a connection in a state outside "
                        "both columns (e.g. Texas, Illinois, Colorado)."
                    ),
                    segments_involved=indices,
                )
            ]

        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                message=f"US transcontinental flights: {len(indices)}/1"
                + (f" ({flights})." if flights else "."),
            )
        ]


@register_rule
class TranscontinentalAURule:
    """One flight per listed Australian set of points (4(l))."""

    rule_id = "transcontinental_au"
    rule_name = "AU Transcontinental Limit"
    rule_reference = "Rule 3015 4(l)"

    def check(self, itinerary, context) -> list[RuleResult]:
        segs = itinerary.segments
        results: list[RuleResult] = []

        for hub, others, name in AU_TRANSCON_SETS:
            label = f"{name} ({hub} - {'/'.join(others)})"
            indices = []
            for i, seg in enumerate(segs):
                if not seg.is_flown:
                    continue
                ends = {_city(seg.from_airport), _city(seg.to_airport)}
                if hub in ends and ends.intersection(others):
                    indices.append(i)

            if len(indices) >= 2:
                flights = ", ".join(f"{segs[i].from_airport}-{segs[i].to_airport}" for i in indices)
                results.append(
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=False,
                        severity=Severity.VIOLATION,
                        message=(
                            f"{len(indices)} flights in the {label} set ({flights}) — "
                            "only 1 permitted."
                        ),
                        fix_suggestion=(
                            f"Keep one {name} flight in this set; connect the other via a "
                            "city outside the set, or use a surface sector."
                        ),
                        segments_involved=indices,
                    )
                )
            elif indices:
                results.append(
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=True,
                        severity=Severity.INFO,
                        message=f"1 flight in the {label} set (within limit).",
                    )
                )

        if not results:
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="No AU transcontinental flights detected.",
                )
            )
        return results


@register_rule
class ImplicitAsiaRule:
    """Reports the implied Asia visit that the validator context records (0)."""

    rule_id = "implicit_asia"
    rule_name = "Implicit Continent: Asia"
    rule_reference = "Rule 3015 0"

    def check(self, itinerary, context) -> list[RuleResult]:
        # The validator context decides which legs imply Asia: a flight (one
        # flight number), a listed surface sector or an unlisted change of
        # airport. This rule only reports that result.
        legs = context.implied_asia_legs

        if not legs:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="No implicit continent visits detected.",
                )
            ]

        sectors = ", ".join(
            f"{leg.from_airport}-{leg.to_airport}"
            + (" (surface)" if leg.is_surface else "")
            + ("" if leg.is_listed else " (unlisted)")
            for leg in legs
        )
        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                severity=Severity.INFO,
                message=(
                    f"{len(legs)} sector(s) between South West Pacific and "
                    f"Europe/Middle East ({sectors}) count as travelling via Asia. "
                    "Asia counted as a visited continent for pricing."
                ),
                segments_involved=[leg.segment_index for leg in legs if leg.is_listed],
            )
        ]
