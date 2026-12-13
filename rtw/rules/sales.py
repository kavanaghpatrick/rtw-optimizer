"""Sales restrictions: Rule 3015 15 (27 FEB 2026 filing).

"Tickets must be issued on the stock of
AA/AS/AT/AY/BA/CX/FJ/IB/JL/MH/QF/QR/RJ/UL/WY.

EXCEPTION:
When JQ operated QF marketed is included in an itinerary IB/WY stock cannot
be utilized.

If a ticket includes travel to/from/via Cuba it may not also include flight
segments for travel on American Airlines / American Eagle (Operated by Envoy
Air, Piedmont Airlines, PSA Airlines, Republic Airways, Skywest Airlines) or
Alaska Airlines, Horizon Air due to U.S. Government restrictions.
Any such ticket will not be honoured by AA, or AS and cannot be used to
travel on AA or AS."

The stock list is not the list of carriers you may fly: NU may be flown
(Rule 3015 0, 4(j)) but is not ticket stock.
"""

from __future__ import annotations

from rtw.continents import get_country
from rtw.models import RuleResult, Severity
from rtw.rules.base import register_rule

RULE_REF = "Rule 3015 15"

# "Tickets must be issued on the stock of AA/AS/AT/AY/BA/CX/FJ/IB/JL/MH/QF/QR/RJ/UL/WY."
PERMITTED_TICKET_STOCK: frozenset[str] = frozenset(
    ["AA", "AS", "AT", "AY", "BA", "CX", "FJ", "IB", "JL", "MH", "QF", "QR", "RJ", "UL", "WY"]
)

# "When JQ operated QF marketed is included in an itinerary IB/WY stock cannot be utilized."
JETSTAR_EXCLUDED_STOCK: frozenset[str] = frozenset({"IB", "WY"})

# "American Airlines / American Eagle (Operated by Envoy Air, Piedmont
# Airlines, PSA Airlines, Republic Airways, Skywest Airlines) or Alaska
# Airlines, Horizon Air": AA, MQ, PT, OH, YX, OO; AS, QX.
CUBA_BARRED_CARRIERS: frozenset[str] = frozenset(
    {"AA", "MQ", "PT", "OH", "YX", "OO", "AS", "QX"}
)

CUBA = "CU"


def _is_qf_marketed_jq_operated(seg) -> bool:
    return seg.is_flown and seg.carrier == "QF" and seg.operating_carrier == "JQ"


def _touches_cuba(seg) -> bool:
    points = [seg.from_airport, seg.to_airport, *seg.via_airports]
    return any(get_country(p) == CUBA for p in points)


def _is_aa_or_as_flight(seg) -> bool:
    if not seg.is_flown:
        return False
    return any(c in CUBA_BARRED_CARRIERS for c in (seg.carrier, seg.operating_carrier) if c)


@register_rule
class TicketStockRule:
    """The plating carrier must be on the Rule 3015 15 ticket-stock list."""

    rule_id = "ticket_stock"
    rule_name = "Ticket Stock"
    rule_reference = RULE_REF

    def check(self, itinerary, context) -> list[RuleResult]:
        plating = itinerary.ticket.plating_carrier
        stock = "/".join(sorted(PERMITTED_TICKET_STOCK))
        if plating and plating not in PERMITTED_TICKET_STOCK:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.VIOLATION,
                    message=(
                        f"Plating carrier {plating} is not permitted ticket stock. "
                        f"Rule 3015 15: tickets must be issued on the stock of {stock}."
                    ),
                    fix_suggestion=f"Issue the ticket on one of {stock}.",
                )
            ]
        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                message=(
                    f"Plating carrier {plating} is permitted ticket stock."
                    if plating
                    else f"No plating carrier given; it must be one of {stock}."
                ),
            )
        ]


@register_rule
class QFJQCodeshareRule:
    """With a Jetstar-operated QF flight on the ticket, IB/WY stock cannot be used."""

    rule_id = "qf_jq_codeshare"
    rule_name = "Jetstar Ticket Stock"
    rule_reference = RULE_REF

    def check(self, itinerary, context) -> list[RuleResult]:
        jq = [i for i, s in enumerate(itinerary.segments) if _is_qf_marketed_jq_operated(s)]
        if not jq:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="No Jetstar-operated QF flights.",
                )
            ]

        plating = itinerary.ticket.plating_carrier
        if plating in JETSTAR_EXCLUDED_STOCK:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.VIOLATION,
                    message=(
                        f"Jetstar-operated QF flights are on this ticket (segment "
                        f"{', '.join(str(i + 1) for i in jq)}), so it cannot be issued on "
                        f"{plating} stock. Rule 3015 15: IB/WY stock cannot be utilized."
                    ),
                    fix_suggestion=(
                        "Issue the ticket on another permitted stock (e.g. QF, BA, AA, AS), "
                        "or replace the Jetstar-operated flight."
                    ),
                    segments_involved=jq,
                )
            ]
        return [
            RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_reference=self.rule_reference,
                passed=True,
                severity=Severity.INFO,
                message=(
                    f"Jetstar-operated QF flights found ({len(jq)}); plating carrier "
                    f"{plating} is fine." if plating else
                    f"Jetstar-operated QF flights found ({len(jq)}); the ticket cannot be "
                    "issued on IB or WY stock."
                ),
                segments_involved=jq,
            )
        ]


@register_rule
class CubaUSCarriersRule:
    """A ticket to/from/via Cuba may not include AA/American Eagle or AS/Horizon flights."""

    rule_id = "cuba_restriction"
    rule_name = "Cuba and US Carriers"
    rule_reference = RULE_REF

    def check(self, itinerary, context) -> list[RuleResult]:
        segs = itinerary.segments
        cuba = [i for i, s in enumerate(segs) if _touches_cuba(s)]
        if not cuba:
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="No travel to, from or via Cuba.",
                )
            ]

        results = []
        for i, seg in enumerate(segs):
            if not _is_aa_or_as_flight(seg):
                continue
            who = "/".join(c for c in (seg.carrier, seg.operating_carrier) if c)
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=False,
                    severity=Severity.VIOLATION,
                    message=(
                        f"Segment {i + 1} {seg.from_airport}-{seg.to_airport} is on "
                        f"{who}, but the ticket includes travel to/from/via Cuba "
                        f"(segment {cuba[0] + 1}). Rule 3015 15: such a ticket may not "
                        "include American Airlines/American Eagle or Alaska "
                        "Airlines/Horizon Air flights; AA and AS will not honour it."
                    ),
                    fix_suggestion=(
                        "Fly this sector on another oneworld carrier, or take Cuba off "
                        "the ticket."
                    ),
                    segments_involved=[i],
                )
            )
        if not results:
            results.append(
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message="Travel via Cuba with no American or Alaska Airlines flights.",
                )
            )
        return results
