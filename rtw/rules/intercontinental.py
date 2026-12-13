"""Intercontinental departures and arrivals per continent: Rule 3015 4(e).

(e) Only one intercontinental departure and one intercontinental arrival
    permitted in each continent except as follows:
    1. Two permitted in North America.
    2. Two permitted in Asia.
    3. Two permitted in Europe/Middle East for travel to/from/via Africa.
       If travel is to/from Europe in both directions, itinerary may not
       include Mauritius/South Africa.

The arrival/departure counts come from the validator context. The Africa checks
here look at every leg of the journey (flights and surface sectors, listed or
not), so a trip gets the same answer however its surface sectors are written.
"""

from typing import ClassVar

from rtw.continents import EUROPE_ZONE, get_country, get_eu_me_zone
from rtw.models import Continent, RuleResult, Severity
from rtw.rules.base import register_rule

_EU_ME_AFRICA = frozenset({Continent.EU_ME, Continent.AFRICA})


def _links_eu_me_and_africa(leg) -> bool:
    return frozenset({leg.from_continent, leg.to_continent}) == _EU_ME_AFRICA


@register_rule
class IntercontinentalLimitRule:
    """One intercontinental arrival and one departure per continent (4(e)),
    two in North America and Asia, and two in Europe/Middle East when the
    itinerary travels between Europe/Middle East and Africa."""

    rule_id = "intercontinental_limit"
    rule_name = "Intercontinental Arrival/Departure Limit"
    rule_reference = "Rule 3015 4(e)"

    DEFAULT_LIMIT = 1
    NA_LIMIT = 2
    ASIA_LIMIT = 2
    EU_ME_AFRICA_LIMIT = 2

    def check(self, itinerary, context) -> list[RuleResult]:
        results = []

        all_conts = set(context.intercontinental_arrivals) | set(
            context.intercontinental_departures
        )

        for continent in sorted(all_conts, key=lambda c: c.value):
            arrivals = context.intercontinental_arrivals.get(continent, 0)
            departures = context.intercontinental_departures.get(continent, 0)
            limit = self._get_limit(continent, context)

            for count, noun, fix in (
                (arrivals, "arrivals", "in"),
                (departures, "departures", "from"),
            ):
                if count > limit:
                    results.append(
                        RuleResult(
                            rule_id=self.rule_id,
                            rule_name=self.rule_name,
                            rule_reference=self.rule_reference,
                            passed=False,
                            severity=Severity.VIOLATION,
                            message=(
                                f"{continent.value}: {count} intercontinental "
                                f"{noun} exceeds limit of {limit}."
                            ),
                            fix_suggestion=(
                                f"Reduce intercontinental {noun} {fix} "
                                f"{continent.value} to {limit}."
                            ),
                        )
                    )

            if arrivals <= limit and departures <= limit:
                results.append(
                    RuleResult(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        rule_reference=self.rule_reference,
                        passed=True,
                        severity=Severity.INFO,
                        message=(
                            f"{continent.value}: {arrivals}/{limit} "
                            f"intercontinental arrivals, "
                            f"{departures}/{limit} departures."
                        ),
                    )
                )

        if not all_conts:
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="No intercontinental segments detected.",
                )
            )

        return results

    def _get_limit(self, continent, context) -> int:
        if continent == Continent.N_AMERICA:
            return self.NA_LIMIT  # 4(e)1
        if continent == Continent.ASIA:
            return self.ASIA_LIMIT  # 4(e)2, no condition in the 2026 filing
        if continent == Continent.EU_ME and self._eu_me_africa_applies(context):
            return self.EU_ME_AFRICA_LIMIT  # 4(e)3
        return self.DEFAULT_LIMIT

    @staticmethod
    def _eu_me_africa_applies(context) -> bool:
        """4(e)3 "for travel to/from/via Africa": the itinerary travels between
        Europe/Middle East and Africa (a flight or surface sector in either
        direction). Merely visiting Africa from another continent is not
        travel to/from Europe/Middle East."""
        return any(_links_eu_me_and_africa(leg) for leg in context.legs)


@register_rule
class EuMeAfricaZoneRule:
    """4(e)3: "If travel is to/from Europe in both directions, itinerary may
    not include Mauritius/South Africa."

    "Europe" is read as the Europe zone of Europe/Middle East (paragraph 0
    splits the continent into a Europe zone and a Middle East zone), so the
    restriction applies when Africa is entered from the Europe zone and left
    for the Europe zone. A Middle East zone gateway (e.g. DOH, CAI) on either
    side does not trigger it.
    """

    rule_id = "eu_me_africa_zone"
    rule_name = "EU/ME-Africa Zone Restriction"
    rule_reference = "Rule 3015 4(e)"

    _EXCLUDED_COUNTRIES: ClassVar[dict[str, str]] = {"ZA": "South Africa", "MU": "Mauritius"}

    def check(self, itinerary, context) -> list[RuleResult]:
        europe_to_africa = []
        africa_to_europe = []
        for leg in context.legs:
            if not _links_eu_me_and_africa(leg):
                continue
            if leg.to_continent == Continent.AFRICA:
                if get_eu_me_zone(leg.from_airport) == EUROPE_ZONE:
                    europe_to_africa.append(leg)
            elif get_eu_me_zone(leg.to_airport) == EUROPE_ZONE:
                africa_to_europe.append(leg)

        if not (europe_to_africa and africa_to_europe):
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message=(
                        "Europe zone-Africa restriction does not apply: travel to and "
                        "from Africa is not via the Europe zone in both directions "
                        "(Middle East zone points such as DOH or CAI are not 'Europe')."
                    ),
                )
            ]

        excluded: set[tuple[str, str]] = set()
        excluded_idx: set[int] = set()
        for i, seg in enumerate(itinerary.segments):
            for airport in (seg.from_airport, seg.to_airport):
                country = get_country(airport)
                if country in self._EXCLUDED_COUNTRIES:
                    excluded.add((airport, country))
                    excluded_idx.add(i)

        if excluded:
            airports = ", ".join(
                f"{apt} ({self._EXCLUDED_COUNTRIES[cc]})" for apt, cc in sorted(excluded)
            )
            seg_list = sorted(excluded_idx)
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.VIOLATION,
                    message=(
                        "Travel to and from Africa is via the Europe zone in both "
                        "directions, so South Africa and Mauritius cannot be included. "
                        f"Affected airports: {airports} "
                        f"(segments {', '.join(str(i + 1) for i in seg_list)})."
                    ),
                    fix_suggestion=(
                        "Route one direction via the Middle East zone (e.g. DOH, CAI) "
                        "or another continent, or remove the South Africa/Mauritius stops."
                    ),
                    segments_involved=seg_list,
                )
            ]

        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                message="Europe zone-Africa restriction applies: no excluded airports found.",
            )
        ]
