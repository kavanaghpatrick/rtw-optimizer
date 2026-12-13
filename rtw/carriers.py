"""Shared carrier data: Rule 3015 booking codes and codeshare eligibility.

All rule text quoted here is from the oneworld Explorer RWR2 Rule 3015 filing
dated 27 FEB 2026.

Booking codes (Rule 3015 5(b)), read from carriers.yaml:

- First (AONE*): A on AA/BA/CX/MH/QF/QR/JL/WY, D on AS/AT/FJ/IB/RJ/UL and
  AY international, Y on AY domestic, E on NU international.
- Business (DONE*): D everywhere except Y on AY domestic and E on NU
  international.
- Business (IONE3): I everywhere except Y on AY domestic and E on NU
  international.
- Economy (LONE*): L everywhere.

Some carriers book differently on domestic flights (both airports in the
same country), so callers pass the segment's airports when they have them.

5(b) NOTE: "For flights where First or Business Class is not offered or
available, passengers may travel in a lower class, in the applicable booking
code for that lower class. Where the applicable booking class for the lower
class is not available, passengers travelling on First Class fares may book Y
Class. Passengers travelling on DONE* Business Class fares may book B Class
(except AA) or H Class on AA." ``get_fallback_class`` returns that last-resort
class (Y, B or H); the lower cabin's own code comes before it.
"""

from pathlib import Path
from typing import Optional

import yaml

from rtw.models import CabinClass

_DATA_DIR = Path(__file__).parent / "data"
with open(_DATA_DIR / "carriers.yaml") as f:
    _CARRIERS: dict = yaml.safe_load(f)

# Used when a carrier has no 5(b) entry of its own (unknown/ineligible codes).
_DEFAULT_CLASSES = {
    "first": "A",
    "business": "D",
    "ione3": "I",
    "economy": "L",
}

# 5(b) NOTE: "passengers travelling on First Class fares may book Y Class."
_FIRST_FALLBACK_CLASS = "Y"

# Fare basis first letter -> carriers.yaml booking-code column (Rule 3015 0, 18(a)).
_FARE_COLUMN = {"A": "first", "D": "business", "I": "ione3", "L": "economy"}


def is_domestic(from_airport: str | None, to_airport: str | None) -> bool:
    """True when both airports are known and in the same country."""
    if not from_airport or not to_airport:
        return False

    from rtw.continents import get_country

    c1 = get_country(from_airport)
    c2 = get_country(to_airport)
    return c1 is not None and c1 == c2


def _column(cabin: CabinClass, fare_basis: str | None) -> str:
    """The 5(b) column to read: from the fare basis when given, else the cabin."""
    if fare_basis:
        letter = str(getattr(fare_basis, "value", fare_basis))[:1].upper()
        if letter in _FARE_COLUMN:
            return _FARE_COLUMN[letter]
    return cabin.value


def get_booking_class(
    carrier: str | None,
    cabin: CabinClass,
    from_airport: str | None = None,
    to_airport: str | None = None,
    fare_basis: str | None = None,
) -> str:
    """Return the primary Rule 3015 5(b) booking class for a carrier and fare.

    Pass the segment's airports so carriers with a separate domestic row
    (AY, NU) resolve correctly; without them the international row is used.
    Pass ``fare_basis`` (e.g. the ticket type, "LONE4" or "IONE3") to read the
    column for the fare actually bought; it takes precedence over ``cabin``.
    Surface segments (carrier=None): returns D as safe default.

    Always returns a concrete single-letter string, never None.
    """
    if carrier is None:
        return "D"

    column = _column(cabin, fare_basis)
    default = _DEFAULT_CLASSES.get(column, "D")
    carrier_data = _CARRIERS.get(carrier.upper()) or {}

    classes = carrier_data.get("rtw_booking_classes") or {}
    domestic = carrier_data.get("rtw_booking_classes_domestic")
    if domestic and is_domestic(from_airport, to_airport):
        classes = domestic

    return classes.get(column) or default


def get_fallback_class(
    carrier: str | None,
    cabin: CabinClass,
    from_airport: str | None = None,
    to_airport: str | None = None,
    fare_basis: str | None = None,
) -> str | None:
    """Return the 5(b) NOTE last-resort class when the lower class is also sold out.

    First fares may book Y on any carrier. DONE* business fares may book H on
    AA and B on every other eligible carrier (carriers.yaml
    rtw_fallback_class). The NOTE gives IONE3 and economy fares no such class.

    Returns None when no fallback applies (economy, IONE3, surface segment, a
    carrier without a fallback defined, or a fallback identical to the
    primary class, e.g. First on AY domestic, which already books Y).
    """
    if carrier is None:
        return None

    column = _column(cabin, fare_basis)
    if column == "first":
        fallback: str | None = _FIRST_FALLBACK_CLASS
    elif column == "business":
        carrier_data = _CARRIERS.get(carrier.upper()) or {}
        fallback = carrier_data.get("rtw_fallback_class")
    else:
        return None

    if fallback is None:
        return None
    if fallback == get_booking_class(carrier, cabin, from_airport, to_airport, fare_basis):
        return None
    return fallback


def get_premium_economy_class(carrier: str | None) -> str | None:
    """Rule 3015 5(b)/12 premium economy booking code (AA P, BA/IB T, CX/QF R,
    JL/NU E, RJ W), or None where the filing gives the carrier none."""
    if not carrier:
        return None
    return (_CARRIERS.get(carrier.upper()) or {}).get("rtw_premium_economy_class")


def get_middle_east_business_alternative(
    carrier: str | None,
    from_airport: str | None,
    to_airport: str | None,
) -> str | None:
    """Rule 3015 5(b) EXCEPTION: the class business passengers may book on a
    service within the Middle East where no Business Class is offered.

    "For services within the Middle East, where no Business Class is offered,
    Business Class passengers may book and travel in A Class on QR, subject to
    availability. This provision does not apply on any flight where Business
    Class exists but is unavailable for booking."

    Returns "A" for QR when both airports are in the Middle East zone, else
    None. Whether the aircraft has a business cabin is not known here, so the
    caller must present this as conditional on that.
    """
    if not carrier or not from_airport or not to_airport:
        return None
    alt = (_CARRIERS.get(carrier.upper()) or {}).get("rtw_middle_east_no_business_class")
    if not alt:
        return None

    from rtw.continents import MIDDLE_EAST_COUNTRIES, get_country

    if get_country(from_airport) in MIDDLE_EAST_COUNTRIES and get_country(
        to_airport
    ) in MIDDLE_EAST_COUNTRIES:
        return alt
    return None


# ---------------------------------------------------------------------------
# Rule 3015 4(j) codeshare eligibility
# ---------------------------------------------------------------------------
#
# 4(j): "Travel on any AA/AS/AT/AY/BA/CX/FJ/IB/JL/MH/NU/QF/QR/RJ/UL/WY codeshare
# service operated by AA/AS/AT/AY/BA/CX/FJ/IB/JL/MH/NU/QF/QR/RJ/UL/WY is
# permitted. Other codeshare services not permitted with the exception of QF
# Codeshare services operated by Jetstar (JQ) and QF services operated by
# Alliance Airlines (QQ). Additionally, travel permitted on the following
# affiliated airlines: ..." (the table is rtw_affiliates in carriers.yaml).
#
# Affiliates without an IATA designator of their own fly under the parent's
# code (code: null in carriers.yaml), so they need no operator entry here.


def _affiliate_operators() -> dict[str, frozenset[str]]:
    """Operator code -> the member(s) it flies for, from the 4(j) table."""
    out: dict[str, set[str]] = {}
    for parent, info in _CARRIERS.items():
        for aff in (info or {}).get("rtw_affiliates") or []:
            code = (aff or {}).get("code")
            if code:
                out.setdefault(str(code).upper(), set()).add(parent)
    return {code: frozenset(parents) for code, parents in out.items()}


_CODESHARE_AFFILIATES: dict[str, frozenset[str]] = _affiliate_operators()

# The only non-member operators 4(j) allows, and only on QF-marketed services.
_QF_OPERATOR_EXCEPTIONS: dict[str, str] = {
    "JQ": "Jetstar (JQ)",
    "QQ": "Alliance Airlines (QQ)",
}


def eligible_codes() -> set[str]:
    """The carriers named in Rule 3015 0 and 4(j) (carriers.yaml eligible: true)."""
    return {c for c, info in _CARRIERS.items() if (info or {}).get("eligible")}


def affiliate_parents(operator: str | None) -> frozenset[str]:
    """The eligible members a 4(j) affiliated airline flies for (empty if none)."""
    if not operator:
        return frozenset()
    return _CODESHARE_AFFILIATES.get(operator.upper(), frozenset()) & eligible_codes()


def codeshare_permitted(
    marketing: str | None, operating: str | None = None
) -> tuple[bool, str]:
    """Whether a marketing/operating pair is allowed under Rule 3015 4(j).

    Returns ``(permitted, reason)``. ``reason`` explains a refusal, or names
    the exception or affiliate that made the pair pass ("" for a plain pass).
    A missing operating carrier means the marketing carrier operates it.
    """
    if not marketing:
        return True, ""
    m = marketing.upper()
    o = (operating or m).upper()
    eligible = eligible_codes()

    if m in _QF_OPERATOR_EXCEPTIONS:
        return False, (
            f"{m} flight numbers are not permitted; only QF-marketed flights "
            f"operated by {_QF_OPERATOR_EXCEPTIONS[m]} are allowed"
        )
    if m not in eligible:
        # A 4(j) affiliated airline entered under its own code: travel on it
        # is permitted.
        parents = affiliate_parents(m)
        if parents and o == m:
            return True, f"{m} is a 4(j) affiliated airline of {'/'.join(sorted(parents))}"
        return False, (
            f"{m} is not one of the carriers named in Rule 3015 "
            f"(AA/AS/AT/AY/BA/CX/FJ/IB/JL/MH/NU/QF/QR/RJ/UL/WY)"
        )
    if o == m or o in eligible:
        return True, ""
    if m == "QF" and o in _QF_OPERATOR_EXCEPTIONS:
        return True, f"QF service operated by {_QF_OPERATOR_EXCEPTIONS[o]}, a 4(j) exception"
    parents = affiliate_parents(o)
    if parents:
        return True, f"{o} is a 4(j) affiliated airline of {'/'.join(sorted(parents))}"
    return False, (
        f"{m}-marketed flight operated by {o}; codeshares are allowed only when "
        f"operated by a Rule 3015 carrier or a listed affiliated airline (or "
        f"QF services operated by Jetstar or Alliance Airlines)"
    )
