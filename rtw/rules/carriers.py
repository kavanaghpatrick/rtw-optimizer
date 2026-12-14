"""Carrier rules: Rule 3015 0 and 4(j) (27 FEB 2026 filing), plus one practice check.

The Rule 3015 15 sales restrictions (ticket stock, Jetstar stock exception,
Cuba) live in rtw/rules/sales.py.
"""

from pathlib import Path

import yaml

from rtw.carriers import codeshare_permitted
from rtw.models import RuleResult, Severity
from rtw.rules.base import register_rule

_DATA_DIR = Path(__file__).parent.parent / "data"
with open(_DATA_DIR / "carriers.yaml") as f:
    _CARRIERS = yaml.safe_load(f)

_CODESHARE_PARENTS = {
    code: info["codeshare_parent"]
    for code, info in _CARRIERS.items()
    if info.get("codeshare_parent")
}

# 4(j): "Ground transportation services operated by/for BA/QF may not be
# included as part of the oneworld Explorer."
_NO_GROUND_TRANSPORT = frozenset({"BA", "QF"})


def _first_flight(itinerary):
    """(index, segment) of the first flown segment with a carrier, or (None, None)."""
    for i, seg in enumerate(itinerary.segments):
        if seg.is_flown and seg.carrier:
            return i, seg
    return None, None


@register_rule
class QRNotFirstRule:
    """Practice check: oneworld.com says a trip cannot currently begin through
    Doha on Qatar Airways. Not part of Rule 3015, so a WARNING only."""

    rule_id = "qr_not_first"
    rule_name = "QR Not First Carrier"
    rule_reference = "Practice: oneworld.com Round the World FAQ"

    def check(self, itinerary, context) -> list[RuleResult]:
        idx, seg = _first_flight(itinerary)
        if seg is None or "QR" not in (seg.carrier, seg.operating_carrier):
            return [
                RuleResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_reference=self.rule_reference,
                    passed=True,
                    message=(
                        f"First carrier is {seg.carrier} (not QR)."
                        if seg is not None
                        else "No flown segments found."
                    ),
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
                    f"Segment {idx + 1} ({seg.from_airport}-{seg.to_airport}) starts the "
                    "trip on Qatar Airways. oneworld.com says it is currently not "
                    "possible to begin an itinerary through Doha on Qatar Airways. "
                    "This is not a Rule 3015 condition."
                ),
                fix_suggestion=(
                    "Start the trip on another oneworld carrier, or confirm with the "
                    "ticketing agent that this start can be booked."
                ),
                segments_involved=[idx],
            )
        ]


@register_rule
class EligibleCarrierRule:
    """Every flown segment must be marketed and operated as Rule 3015 0 and 4(j) allow."""

    rule_id = "eligible_carriers"
    rule_name = "Eligible Carriers"
    rule_reference = "Rule 3015 0, 4(j)"

    def _result(self, passed, severity, message, fix="", idx=None):
        return RuleResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_reference=self.rule_reference,
            passed=passed,
            severity=severity,
            message=message,
            fix_suggestion=fix,
            segments_involved=[idx] if idx is not None else [],
        )

    def _ground_transport(self, i, seg):
        codes = {c for c in (seg.carrier, seg.operating_carrier) if c}
        hit = sorted(codes & _NO_GROUND_TRANSPORT)
        if not hit:
            return None
        return self._result(
            False,
            Severity.VIOLATION,
            f"Segment {i + 1}: surface sector {seg.from_airport}-{seg.to_airport} is "
            f"a ground transportation service under {'/'.join(hit)}. Rule 3015 4(j): "
            "ground transportation services operated by/for BA/QF may not be "
            "included in a oneworld Explorer.",
            "Leave this surface sector off the ticket (travel at your own expense) "
            "or replace it with a flight.",
            i,
        )

    def check(self, itinerary, context) -> list[RuleResult]:
        results = []
        for i, seg in enumerate(itinerary.segments):
            if seg.is_surface:
                hit = self._ground_transport(i, seg)
                if hit:
                    results.append(hit)
                continue
            if not seg.carrier:
                continue
            carrier = seg.carrier
            info = _CARRIERS.get(carrier, {}) or {}
            name = info.get("name", carrier)

            # A codeshare-only code (JQ): its own flight numbers are not allowed.
            parent = _CODESHARE_PARENTS.get(carrier)
            if parent:
                results.append(
                    self._result(
                        False,
                        Severity.VIOLATION,
                        f"Segment {i + 1}: {carrier} ({name}) flight numbers are not "
                        f"permitted. Rule 3015 4(j) only allows {parent}-marketed "
                        f"flights operated by {carrier}.",
                        f"Book the {parent} flight number: carrier: {parent} with "
                        f"operating_carrier: {carrier}.",
                        i,
                    )
                )
                continue

            # A retired code (HA). Its flights are now sold under the successor
            # code, but the operator is still not named in the filing, so the
            # fix must not suggest relabelling the segment: an AS flight number
            # operated by Hawaiian is an "other codeshare service" (4(j)).
            successor = info.get("successor")
            if info.get("retired_code") and successor and not info.get("eligible"):
                results.append(
                    self._result(
                        False,
                        Severity.VIOLATION,
                        f"Segment {i + 1}: {carrier} ({name}) is not one of the carriers "
                        f"named in Rule 3015 0 and 4(j). The {carrier} code is retired and "
                        f"these flights are now sold under {successor} flight numbers, but "
                        f"a {name}-operated flight is not named in the 2026 filing under "
                        f"either code.",
                        f"Book a flight operated by {successor} or another Rule 3015 "
                        f"carrier, or confirm the {name} flight with the ticketing agent. "
                        f"Entering it under a {successor} flight number does not help: "
                        f"the flight is still operated by {name}, which 4(j) does not "
                        f"permit.",
                        i,
                    )
                )
                continue

            ok, reason = codeshare_permitted(carrier, seg.operating_carrier)
            if not ok:
                # Explain the code at fault (marketing, else operating) from carriers.yaml.
                bad = carrier if not info.get("eligible") else seg.operating_carrier
                bad_info = _CARRIERS.get(bad or "", {}) or {}
                note = bad_info.get("notes", "") if not bad_info.get("eligible") else ""
                results.append(
                    self._result(
                        False,
                        Severity.VIOLATION,
                        f"Segment {i + 1}: {reason} (Rule 3015 4(j)). {note}".rstrip(),
                        "Book a flight marketed and operated by a Rule 3015 carrier "
                        "or a listed affiliated airline.",
                        i,
                    )
                )

        if not results:
            results.append(
                self._result(
                    True,
                    Severity.VIOLATION,
                    "All flights are on Rule 3015 carriers or permitted codeshares.",
                )
            )
        return results
