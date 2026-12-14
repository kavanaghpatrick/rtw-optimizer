"""Tests for shared carrier booking class resolution."""

import pytest

from rtw.carriers import (
    affiliate_parents,
    codeshare_permitted,
    eligible_codes,
    get_booking_class,
    get_fallback_class,
    get_middle_east_business_alternative,
    get_premium_economy_class,
)
from rtw.models import CabinClass


class TestGetBookingClass:
    """Test get_booking_class() for all carrier/cabin combinations."""

    def test_aa_business_returns_d(self):
        # AA's primary business RBD is D like every carrier; H is only fallback.
        assert get_booking_class("AA", CabinClass.BUSINESS) == "D"

    def test_aa_lowercase_returns_d(self):
        assert get_booking_class("aa", CabinClass.BUSINESS) == "D"

    def test_ba_business_returns_d(self):
        assert get_booking_class("BA", CabinClass.BUSINESS) == "D"

    def test_cx_business_returns_d(self):
        assert get_booking_class("CX", CabinClass.BUSINESS) == "D"

    def test_qr_business_returns_d(self):
        assert get_booking_class("QR", CabinClass.BUSINESS) == "D"

    def test_jl_business_returns_d(self):
        assert get_booking_class("JL", CabinClass.BUSINESS) == "D"

    def test_qf_business_returns_d(self):
        assert get_booking_class("QF", CabinClass.BUSINESS) == "D"

    def test_unknown_carrier_business_returns_d(self):
        assert get_booking_class("ZZ", CabinClass.BUSINESS) == "D"

    def test_economy_returns_l(self):
        assert get_booking_class("AA", CabinClass.ECONOMY) == "L"

    def test_economy_any_carrier_returns_l(self):
        assert get_booking_class("BA", CabinClass.ECONOMY) == "L"

    def test_first_returns_a(self):
        assert get_booking_class("AA", CabinClass.FIRST) == "A"

    def test_first_any_carrier_returns_a(self):
        assert get_booking_class("QF", CabinClass.FIRST) == "A"

    def test_none_carrier_returns_d(self):
        """Surface segments (carrier=None) return safe default."""
        assert get_booking_class(None, CabinClass.BUSINESS) == "D"

    def test_never_returns_none(self):
        """Function always returns a string, never None."""
        for carrier in [None, "AA", "BA", "ZZ"]:
            for cabin in CabinClass:
                result = get_booking_class(carrier, cabin)
                assert isinstance(result, str)
                assert len(result) == 1


class TestGetFallbackClass:
    """Test get_fallback_class() — the class to try when D is sold out."""

    def test_aa_fallback_is_h(self):
        assert get_fallback_class("AA", CabinClass.BUSINESS) == "H"

    def test_aa_lowercase_fallback_is_h(self):
        assert get_fallback_class("aa", CabinClass.BUSINESS) == "H"

    def test_non_aa_fallback_is_b(self):
        for carrier in ("BA", "CX", "QF", "QR", "JL", "AY", "MH"):
            assert get_fallback_class(carrier, CabinClass.BUSINESS) == "B"

    def test_economy_has_no_fallback(self):
        assert get_fallback_class("AA", CabinClass.ECONOMY) is None

    def test_first_falls_back_to_y(self):
        """5(b) NOTE: First Class fares may book Y when the lower class is unavailable."""
        for carrier in ("BA", "QR", "IB", "AS", "AY"):
            assert get_fallback_class(carrier, CabinClass.FIRST) == "Y"

    def test_first_no_fallback_when_primary_already_y(self):
        """AY domestic First already books Y, so there is nothing to fall back to."""
        assert get_fallback_class("AY", CabinClass.FIRST, "HEL", "OUL") is None

    def test_ay_domestic_business_still_falls_back_to_b(self):
        assert get_fallback_class("AY", CabinClass.BUSINESS, "HEL", "OUL") == "B"

    def test_surface_has_no_fallback(self):
        assert get_fallback_class(None, CabinClass.BUSINESS) is None

    def test_unknown_carrier_has_no_fallback(self):
        assert get_fallback_class("ZZ", CabinClass.BUSINESS) is None


class TestFallbackClassSchema:
    """Every eligible carrier must define a business fallback class (Rule 3015 5(b) NOTE)."""

    @staticmethod
    def _carriers():
        import yaml
        from pathlib import Path

        carriers_path = Path(__file__).parent.parent / "rtw" / "data" / "carriers.yaml"
        with open(carriers_path) as f:
            return yaml.safe_load(f)

    def test_aa_primary_d_fallback_h(self):
        aa = self._carriers()["AA"]
        assert aa["rtw_booking_classes"]["business"] == "D"
        assert aa["rtw_fallback_class"] == "H"

    def test_every_eligible_carrier_has_fallback(self):
        carriers = self._carriers()
        eligible = {c: v for c, v in carriers.items() if isinstance(v, dict) and v.get("eligible")}
        missing = [c for c, v in eligible.items() if not v.get("rtw_fallback_class")]
        assert not missing, f"eligible carriers missing rtw_fallback_class: {missing}"

    def test_non_aa_eligible_fallback_is_b(self):
        carriers = self._carriers()
        bad = [
            c
            for c, v in carriers.items()
            if isinstance(v, dict)
            and v.get("eligible")
            and c != "AA"
            and v.get("rtw_fallback_class") != "B"
        ]
        assert not bad, f"non-AA eligible carriers with fallback != B: {bad}"


class TestRule3015BookingCodeTable:
    """Rule 3015 5(b) booking codes, 27 FEB 2026 filing."""

    @pytest.mark.parametrize("carrier", ["AA", "BA", "CX", "MH", "QF", "QR", "JL", "WY"])
    def test_first_a_carriers(self, carrier):
        assert get_booking_class(carrier, CabinClass.FIRST, "LHR", "JFK") == "A"

    @pytest.mark.parametrize("carrier", ["AS", "AT", "FJ", "IB", "RJ", "UL"])
    def test_first_d_carriers(self, carrier):
        assert get_booking_class(carrier, CabinClass.FIRST) == "D"

    def test_ib_first_is_d(self):
        assert get_booking_class("IB", CabinClass.FIRST, "MAD", "JFK") == "D"

    def test_as_first_is_d(self):
        assert get_booking_class("AS", CabinClass.FIRST, "JFK", "SEA") == "D"

    def test_ba_first_is_a(self):
        assert get_booking_class("BA", CabinClass.FIRST, "LHR", "JFK") == "A"

    def test_ay_domestic_first_and_business_are_y(self):
        assert get_booking_class("AY", CabinClass.FIRST, "HEL", "OUL") == "Y"
        assert get_booking_class("AY", CabinClass.BUSINESS, "HEL", "OUL") == "Y"
        assert get_booking_class("AY", CabinClass.ECONOMY, "HEL", "OUL") == "L"

    def test_ay_international_first_and_business_are_d(self):
        assert get_booking_class("AY", CabinClass.FIRST, "HEL", "JFK") == "D"
        assert get_booking_class("AY", CabinClass.BUSINESS, "HEL", "JFK") == "D"

    def test_ay_without_airports_uses_international_row(self):
        assert get_booking_class("AY", CabinClass.BUSINESS) == "D"

    def test_nu_international_is_e(self):
        assert get_booking_class("NU", CabinClass.FIRST, "OKA", "TPE") == "E"
        assert get_booking_class("NU", CabinClass.BUSINESS, "OKA", "TPE") == "E"
        assert get_booking_class("NU", CabinClass.ECONOMY, "OKA", "TPE") == "L"

    def test_nu_domestic_books_like_jl(self):
        assert get_booking_class("NU", CabinClass.FIRST, "OKA", "HND") == "A"
        assert get_booking_class("NU", CabinClass.BUSINESS, "OKA", "HND") == "D"

    def test_issue_itinerary_first_classes(self):
        """AONE3 HEL-OUL(AY)-MAD(IB)-JFK(IB)-SEA(AS)-NRT(JL)-HEL(AY)."""
        legs = [
            ("AY", "HEL", "OUL"),
            ("IB", "OUL", "MAD"),
            ("IB", "MAD", "JFK"),
            ("AS", "JFK", "SEA"),
            ("JL", "SEA", "NRT"),
            ("AY", "NRT", "HEL"),
        ]
        got = [get_booking_class(c, CabinClass.FIRST, a, b) for c, a, b in legs]
        assert got == ["Y", "D", "D", "D", "A", "D"]


class TestFareBasisColumn:
    """The fare bought picks the 5(b) column, so IONE3 books I and LONE books L."""

    @pytest.mark.parametrize(
        "fare,expected",
        [("AONE4", "A"), ("DONE4", "D"), ("IONE3", "I"), ("LONE4", "L")],
    )
    def test_ba_by_fare(self, fare, expected):
        # cabin is ignored when the fare basis is given
        assert (
            get_booking_class("BA", CabinClass.BUSINESS, "LHR", "JFK", fare_basis=fare) == expected
        )

    def test_ione3_domestic_and_nu_rows(self):
        """5(b): IONE3 is Y on AY domestic and E on NU international."""
        assert get_booking_class("AY", CabinClass.BUSINESS, "HEL", "OUL", fare_basis="IONE3") == "Y"
        assert get_booking_class("NU", CabinClass.BUSINESS, "OKA", "TPE", fare_basis="IONE3") == "E"
        assert get_booking_class("NU", CabinClass.BUSINESS, "OKA", "HND", fare_basis="IONE3") == "I"

    def test_ione3_has_no_b_fallback(self):
        """5(b) NOTE gives B/H to DONE* fares only, not IONE3."""
        assert get_fallback_class("BA", CabinClass.BUSINESS, fare_basis="IONE3") is None
        assert get_fallback_class("BA", CabinClass.BUSINESS, fare_basis="DONE3") == "B"
        assert get_fallback_class("AA", CabinClass.BUSINESS, fare_basis="DONE3") == "H"

    def test_economy_fare_has_no_fallback(self):
        assert get_fallback_class("BA", CabinClass.BUSINESS, fare_basis="LONE4") is None

    def test_unknown_carrier_ione3_defaults_to_i(self):
        assert get_booking_class("ZZ", CabinClass.BUSINESS, fare_basis="IONE3") == "I"


class TestPremiumEconomyCodes:
    """Rule 3015 5(b) premium economy rows and 12 'Book in' list."""

    @pytest.mark.parametrize(
        "carrier,code",
        [
            ("AA", "P"),
            ("BA", "T"),
            ("IB", "T"),
            ("CX", "R"),
            ("QF", "R"),
            ("JL", "E"),
            ("NU", "E"),
            ("RJ", "W"),
        ],
    )
    def test_codes(self, carrier, code):
        assert get_premium_economy_class(carrier) == code

    @pytest.mark.parametrize("carrier", ["AS", "AT", "AY", "FJ", "MH", "QR", "UL", "WY"])
    def test_carriers_without_premium_economy_row(self, carrier):
        assert get_premium_economy_class(carrier) is None


class TestQRMiddleEastException:
    """5(b) EXCEPTION: within the Middle East, no Business cabin -> A on QR."""

    def test_qr_within_middle_east(self):
        assert get_middle_east_business_alternative("QR", "DOH", "BAH") == "A"

    def test_qr_leaving_middle_east(self):
        assert get_middle_east_business_alternative("QR", "DOH", "LHR") is None

    def test_other_carrier_within_middle_east(self):
        assert get_middle_east_business_alternative("RJ", "AMM", "DOH") is None


class TestCodeshare4j:
    """Rule 3015 4(j), 27 FEB 2026 wording and affiliated-airline table."""

    def test_eligible_carriers_are_the_16_named(self):
        assert eligible_codes() == {
            "AA",
            "AS",
            "AT",
            "AY",
            "BA",
            "CX",
            "FJ",
            "IB",
            "JL",
            "MH",
            "NU",
            "QF",
            "QR",
            "RJ",
            "UL",
            "WY",
        }

    def test_qf_operated_by_jetstar(self):
        assert codeshare_permitted("QF", "JQ")[0]

    def test_qf_operated_by_alliance_airlines(self):
        ok, reason = codeshare_permitted("QF", "QQ")
        assert ok and "Alliance Airlines" in reason

    def test_alliance_airlines_only_under_qf(self):
        assert not codeshare_permitted("BA", "QQ")[0]
        assert not codeshare_permitted("QQ", "QQ")[0]

    @pytest.mark.parametrize(
        "operator,parents",
        [
            ("QX", {"AS"}),
            ("OO", {"AA", "AS"}),
            ("MQ", {"AA"}),
            ("PT", {"AA"}),
            ("OH", {"AA"}),
            ("YX", {"AA"}),
            ("CJ", {"BA"}),
            ("N7", {"AY"}),
            ("YW", {"IB"}),
            ("I2", {"IB"}),
            ("XM", {"JL"}),
            ("JC", {"JL"}),
        ],
    )
    def test_affiliate_table(self, operator, parents):
        assert affiliate_parents(operator) == parents

    @pytest.mark.parametrize("operator", ["YV", "EZ"])
    def test_2023_affiliates_dropped(self, operator):
        """Mesa (YV) and SUN-AIR (EZ) are not in the 2026 table."""
        assert affiliate_parents(operator) == frozenset()
        assert not codeshare_permitted("AA" if operator == "YV" else "BA", operator)[0]

    def test_hawaiian_not_named(self):
        """HA is not named in the 27 FEB 2026 filing."""
        assert "HA" not in eligible_codes()
        assert not codeshare_permitted("AS", "HA")[0]
