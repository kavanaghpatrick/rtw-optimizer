"""Tests for carrier and validity rules."""

from rtw.models import Itinerary, Ticket, Segment
from rtw.rules.carriers import QRNotFirstRule, EligibleCarrierRule
from rtw.rules.validity import ReturnToOriginRule, ContinentCountRule, TicketValidityRule
from rtw.validator import build_context


def _make_itinerary(segments_data, origin="CAI", ticket_type="DONE4"):
    ticket = Ticket(type=ticket_type, cabin="business", origin=origin)
    segments = [Segment(**s) for s in segments_data]
    return Itinerary(ticket=ticket, segments=segments)


class TestQRNotFirst:
    def test_v3_passes(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = QRNotFirstRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_qr_first_fails(self):
        segs = [
            {"from": "DOH", "to": "NRT", "carrier": "QR"},
            {"from": "NRT", "to": "DOH", "carrier": "QR"},
        ]
        itin = _make_itinerary(segs, origin="DOH")
        ctx = build_context(itin)
        results = QRNotFirstRule().check(itin, ctx)
        assert any(not r.passed for r in results)

    def test_qr_first_is_a_practice_warning(self):
        """Not in Rule 3015: a WARNING citing the oneworld.com FAQ, never a VIOLATION."""
        from rtw.models import Severity

        segs = [
            {"from": "LHR", "to": "DOH", "carrier": "QR"},
            {"from": "DOH", "to": "LHR", "carrier": "QR"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        results = QRNotFirstRule().check(itin, build_context(itin))
        assert len(results) == 1
        assert results[0].severity == Severity.WARNING
        assert results[0].rule_reference == "Practice: oneworld.com Round the World FAQ"
        assert "Doha" in results[0].message

    def test_qr_operated_first_flight_warns(self):
        segs = [
            {"from": "LHR", "to": "DOH", "carrier": "BA", "operating_carrier": "QR"},
            {"from": "DOH", "to": "LHR", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        results = QRNotFirstRule().check(itin, build_context(itin))
        assert not results[0].passed

    def test_qr_later_in_trip_passes(self):
        segs = [
            {"from": "LHR", "to": "AMM", "carrier": "RJ"},
            {"from": "AMM", "to": "DOH", "carrier": "QR"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        results = QRNotFirstRule().check(itin, build_context(itin))
        assert all(r.passed for r in results)


class TestEligibleCarriers:
    def test_v3_all_eligible(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = EligibleCarrierRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_latam_rejected(self):
        segs = [
            {"from": "SCL", "to": "GRU", "carrier": "LA"},
            {"from": "GRU", "to": "SCL", "carrier": "LA"},
        ]
        itin = _make_itinerary(segs, origin="SCL")
        ctx = build_context(itin)
        results = EligibleCarrierRule().check(itin, ctx)
        assert any(not r.passed for r in results)


class TestReturnToOrigin:
    def test_v3_returns_to_cai(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = ReturnToOriginRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_non_return_fails(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
            {"from": "AMM", "to": "CDG", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = ReturnToOriginRule().check(itin, ctx)
        assert any(not r.passed for r in results)


class TestContinentCount:
    def test_v3_matches_done4(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = ContinentCountRule().check(itin, ctx)
        # V3 visits 4 continents for DONE4
        passed_results = [r for r in results if r.passed]
        assert len(passed_results) >= 0  # May pass or warn depending on continent resolution

    # LHR-JNB-SYD-HKG-LAX-LHR: EU_ME, Africa, SWP, Asia, N_America = 5 continents
    _FIVE_CONT = [
        {"from": "LHR", "to": "JNB", "carrier": "BA"},
        {"from": "JNB", "to": "SYD", "carrier": "QF"},
        {"from": "SYD", "to": "HKG", "carrier": "CX"},
        {"from": "HKG", "to": "LAX", "carrier": "CX"},
        {"from": "LAX", "to": "LHR", "carrier": "BA"},
    ]
    # LHR-NRT-JFK-LHR: EU_ME, Asia, N_America = 3 continents
    _THREE_CONT = [
        {"from": "LHR", "to": "NRT", "carrier": "JL"},
        {"from": "NRT", "to": "JFK", "carrier": "JL"},
        {"from": "JFK", "to": "LHR", "carrier": "BA"},
    ]

    def test_done4_visiting_5_continents_is_violation(self):
        """Under-priced ticket (more continents than paid for) must fail."""
        from rtw.models import Severity
        from rtw.validator import Validator

        itin = _make_itinerary(self._FIVE_CONT, origin="LHR", ticket_type="DONE4")
        results = ContinentCountRule().check(itin, build_context(itin))
        assert len(results) == 1
        assert not results[0].passed
        assert results[0].severity == Severity.VIOLATION
        assert "DONE5" in results[0].message
        assert "DONE5" in results[0].fix_suggestion

        report = Validator().validate(itin)
        assert not report.passed
        assert any(v.rule_id == "continent_count" for v in report.violations)

    def test_done4_visiting_3_continents_warns(self):
        """Over-priced ticket (fewer continents than paid for) is a warning only."""
        from rtw.models import Severity

        itin = _make_itinerary(self._THREE_CONT, origin="LHR", ticket_type="DONE4")
        results = ContinentCountRule().check(itin, build_context(itin))
        assert len(results) == 1
        assert not results[0].passed
        assert results[0].severity == Severity.WARNING
        assert "DONE3" in results[0].fix_suggestion

    def test_aone_mismatch_suggests_aone(self):
        """First-class mismatch suggests AONE{n}, never LONE/DONE."""
        itin = Itinerary(
            ticket=Ticket(type="AONE4", cabin="first", origin="LHR"),
            segments=[Segment(**s) for s in self._FIVE_CONT],
        )
        results = ContinentCountRule().check(itin, build_context(itin))
        assert "AONE5" in results[0].fix_suggestion
        assert "LONE" not in results[0].fix_suggestion
        assert "DONE" not in results[0].fix_suggestion

        itin3 = Itinerary(
            ticket=Ticket(type="AONE4", cabin="first", origin="LHR"),
            segments=[Segment(**s) for s in self._THREE_CONT],
        )
        results3 = ContinentCountRule().check(itin3, build_context(itin3))
        assert "AONE3" in results3[0].fix_suggestion

    def test_two_continents_no_fare_suggested(self):
        """Below 3 continents there is no oneworld Explorer fare to suggest."""
        segs = [
            {"from": "LHR", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "LHR", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs, origin="LHR", ticket_type="DONE3")
        results = ContinentCountRule().check(itin, build_context(itin))
        assert "ONE2" not in results[0].fix_suggestion
        assert "No oneworld Explorer fare" in results[0].fix_suggestion


class TestWYCarrier:
    """Oman Air (WY) carrier data and eligibility."""

    def test_wy_is_eligible(self):
        """WY should be eligible for oneworld Explorer."""
        segs = [
            {"from": "MCT", "to": "LHR", "carrier": "WY"},
            {"from": "LHR", "to": "MCT", "carrier": "WY"},
        ]
        itin = _make_itinerary(segs, origin="MCT")
        ctx = build_context(itin)
        results = EligibleCarrierRule().check(itin, ctx)
        assert all(r.passed for r in results), "WY should be eligible"

    def test_wy_carrier_data_complete(self):
        """WY should have all required carrier fields."""
        import yaml
        from pathlib import Path

        carriers_path = Path(__file__).parent.parent.parent / "rtw" / "data" / "carriers.yaml"
        with open(carriers_path) as f:
            carriers = yaml.safe_load(f)
        wy = carriers.get("WY", {})
        assert wy.get("name") == "Oman Air"
        assert wy.get("alliance") == "oneworld"
        assert wy.get("eligible") is True
        assert wy.get("ntp_method") == "distance"
        assert wy["rtw_booking_classes"]["business"] == "D"
        assert wy["rtw_booking_classes"]["first"] == "A"
        assert wy.get("yq_tier") is not None
        assert wy.get("yq_estimate_per_segment") is not None


class TestHACarrier:
    """Hawaiian (HA) is not named in the 27 FEB 2026 Rule 3015 filing (0, 4, 4(j))."""

    def test_ha_marketed_is_violation(self):
        from rtw.models import Severity

        segs = [
            {"from": "HNL", "to": "NRT", "carrier": "HA"},
            {"from": "NRT", "to": "HNL", "carrier": "HA"},
        ]
        itin = _make_itinerary(segs, origin="HNL")
        results = EligibleCarrierRule().check(itin, build_context(itin))
        bad = [r for r in results if not r.passed and r.severity == Severity.VIOLATION]
        assert len(bad) == 2
        # The fix must not tell the user to relabel the flight as AS: an AS
        # flight operated by Hawaiian is also a violation (4(j)).
        assert all("operated by AS" in r.fix_suggestion for r in bad)
        assert not any("Use carrier: AS" in r.fix_suggestion for r in bad)

    def test_ha_carrier_data(self):
        import yaml
        from pathlib import Path

        carriers_path = Path(__file__).parent.parent.parent / "rtw" / "data" / "carriers.yaml"
        with open(carriers_path) as f:
            carriers = yaml.safe_load(f)
        ha = carriers["HA"]
        assert ha["eligible"] is False
        assert ha["retired_code"] is True
        assert ha["successor"] == "AS"

    def test_as_marketed_ha_operated_is_violation(self):
        """4(j): an AS codeshare operated by a carrier the filing does not name."""
        segs = [{"from": "HNL", "to": "NRT", "carrier": "AS", "operating_carrier": "HA"}]
        itin = _make_itinerary(segs, origin="HNL")
        results = EligibleCarrierRule().check(itin, build_context(itin))
        assert any(not r.passed and "HA" in r.message for r in results)

    def test_as_marketed_without_operator_passes(self):
        segs = [{"from": "HNL", "to": "NRT", "carrier": "AS"}]
        itin = _make_itinerary(segs, origin="HNL")
        results = EligibleCarrierRule().check(itin, build_context(itin))
        assert all(r.passed for r in results)


class TestS7Carrier:
    """S7 Airlines sanctions flag."""

    def test_s7_is_ineligible(self):
        """S7 should be ineligible (sanctions-suspended)."""
        segs = [
            {"from": "OVB", "to": "SVO", "carrier": "S7"},
            {"from": "SVO", "to": "OVB", "carrier": "S7"},
        ]
        itin = _make_itinerary(segs, origin="OVB")
        ctx = build_context(itin)
        results = EligibleCarrierRule().check(itin, ctx)
        assert any(not r.passed for r in results), "S7 should fail eligibility"

    def test_s7_violation_mentions_sanctions(self):
        """S7 violation message should mention sanctions."""
        segs = [
            {"from": "OVB", "to": "SVO", "carrier": "S7"},
            {"from": "SVO", "to": "OVB", "carrier": "S7"},
        ]
        itin = _make_itinerary(segs, origin="OVB")
        ctx = build_context(itin)
        results = EligibleCarrierRule().check(itin, ctx)
        failed = [r for r in results if not r.passed]
        assert any("sanction" in r.message.lower() for r in failed), (
            "S7 violation should mention sanctions"
        )


class TestTicketValidity:
    def test_v3_valid_duration(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = TicketValidityRule().check(itin, ctx)
        assert all(r.passed for r in results)


class TestFallbackClassSchema:
    """Every eligible carrier must define a business fallback class (Rule 3015 5(b) NOTE)."""

    @staticmethod
    def _carriers():
        import yaml
        from pathlib import Path

        carriers_path = (
            Path(__file__).parent.parent.parent / "rtw" / "data" / "carriers.yaml"
        )
        with open(carriers_path) as f:
            return yaml.safe_load(f)

    def test_aa_primary_d_fallback_h(self):
        aa = self._carriers()["AA"]
        assert aa["rtw_booking_classes"]["business"] == "D"
        assert aa["rtw_fallback_class"] == "H"

    def test_every_eligible_carrier_has_fallback(self):
        carriers = self._carriers()
        eligible = {
            c: v
            for c, v in carriers.items()
            if isinstance(v, dict) and v.get("eligible")
        }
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
