"""Tests for EligibleCarrierRule's Rule 3015 4(j) codeshare handling (27 FEB 2026).

The Jetstar ticket-stock check (Rule 3015 15) is tested in test_sales.py. The
pre-2026 (2023) QF-operated-services-within-USA sentence is not in the 2026 filing,
so no rule enforces it.
"""

from rtw.models import Itinerary, Segment, Severity, Ticket
from rtw.rules.base import get_registered_rules
from rtw.rules.carriers import EligibleCarrierRule
from rtw.validator import Validator, build_context


def _make_itinerary(segments_data, origin="SYD", plating_carrier=None):
    ticket = Ticket(type="DONE4", cabin="business", origin=origin, plating_carrier=plating_carrier)
    segments = [Segment(**s) for s in segments_data]
    return Itinerary(ticket=ticket, segments=segments)


def _violations(segs, origin="LHR"):
    itin = _make_itinerary(segs, origin=origin)
    results = EligibleCarrierRule().check(itin, build_context(itin))
    return [r for r in results if not r.passed and r.severity == Severity.VIOLATION]


class TestJetstar:
    def test_jq_flight_number_is_violation(self):
        """A Jetstar flight number is not permitted; only QF-marketed Jetstar flights."""
        v = _violations([{"from": "SYD", "to": "MEL", "carrier": "JQ"}], "SYD")
        assert len(v) == 1
        assert "operating_carrier: JQ" in v[0].fix_suggestion
        assert "carrier: QF" in v[0].fix_suggestion
        assert v[0].rule_reference == "Rule 3015 0, 4(j)"

    def test_qf_operated_by_jq_passes(self):
        assert not _violations(
            [{"from": "SYD", "to": "MEL", "carrier": "QF", "operating_carrier": "JQ"}], "SYD"
        )

    def test_jq_under_other_marketing_code_violation(self):
        """Only QF codeshares on Jetstar are excepted, not e.g. BA-marketed."""
        v = _violations(
            [{"from": "SYD", "to": "MEL", "carrier": "BA", "operating_carrier": "JQ"}], "SYD"
        )
        assert len(v) == 1


class TestAllianceAirlines:
    """4(j) 2026: 'QF services operated by Alliance Airlines (QQ)' are permitted."""

    def test_qf_operated_by_qq_passes(self):
        assert not _violations(
            [{"from": "BNE", "to": "ROK", "carrier": "QF", "operating_carrier": "QQ"}], "BNE"
        )

    def test_qq_flight_number_is_violation(self):
        assert len(_violations([{"from": "BNE", "to": "ROK", "carrier": "QQ"}], "BNE")) == 1

    def test_qq_under_other_marketing_code_violation(self):
        v = _violations(
            [{"from": "BNE", "to": "ROK", "carrier": "AA", "operating_carrier": "QQ"}], "BNE"
        )
        assert len(v) == 1


class TestCodeshare4j:
    def test_qf_operated_by_ek_violation(self):
        v = _violations(
            [{"from": "SYD", "to": "DXB", "carrier": "QF", "operating_carrier": "EK"}], "SYD"
        )
        assert len(v) == 1
        assert "EK" in v[0].message and "4(j)" in v[0].message

    def test_aa_operated_by_ei_violation(self):
        assert (
            len(
                _violations(
                    [{"from": "JFK", "to": "DUB", "carrier": "AA", "operating_carrier": "EI"}],
                    "JFK",
                )
            )
            == 1
        )

    def test_qr_operated_by_la_violation(self):
        assert (
            len(
                _violations(
                    [{"from": "GRU", "to": "SCL", "carrier": "QR", "operating_carrier": "LA"}],
                    "GRU",
                )
            )
            == 1
        )

    def test_operated_by_other_eligible_member_passes(self):
        assert not _violations(
            [{"from": "LHR", "to": "HEL", "carrier": "BA", "operating_carrier": "AY"}]
        )

    def test_affiliate_operators_pass(self):
        """The 4(j) affiliated-airline table, operators with their own codes."""
        segs = [
            {"from": "SEA", "to": "PDX", "carrier": "AS", "operating_carrier": "QX"},
            {"from": "PDX", "to": "SLC", "carrier": "AS", "operating_carrier": "OO"},
            {"from": "SLC", "to": "DFW", "carrier": "AA", "operating_carrier": "OO"},
            {"from": "DFW", "to": "AUS", "carrier": "AA", "operating_carrier": "MQ"},
            {"from": "AUS", "to": "CLT", "carrier": "AA", "operating_carrier": "PT"},
            {"from": "CLT", "to": "PHL", "carrier": "AA", "operating_carrier": "OH"},
            {"from": "PHL", "to": "DCA", "carrier": "AA", "operating_carrier": "YX"},
            {"from": "DCA", "to": "LCY", "carrier": "BA", "operating_carrier": "CJ"},
            {"from": "LCY", "to": "MAD", "carrier": "IB", "operating_carrier": "I2"},
            {"from": "MAD", "to": "VLC", "carrier": "IB", "operating_carrier": "YW"},
            {"from": "VLC", "to": "HEL", "carrier": "AY", "operating_carrier": "N7"},
            {"from": "HEL", "to": "ITM", "carrier": "JL", "operating_carrier": "XM"},
            {"from": "ITM", "to": "KOJ", "carrier": "JL", "operating_carrier": "JC"},
        ]
        assert not _violations(segs, "SEA")

    def test_mesa_no_longer_listed(self):
        """Mesa Airlines (YV) was in the 2023 table and is not in the 2026 one."""
        assert (
            len(
                _violations(
                    [{"from": "LAX", "to": "PHX", "carrier": "AA", "operating_carrier": "YV"}],
                    "LAX",
                )
            )
            == 1
        )

    def test_sun_air_no_longer_listed(self):
        """SUN-AIR of Scandinavia (EZ) was in the 2023 table and is not in the 2026 one."""
        assert (
            len(
                _violations(
                    [{"from": "BLL", "to": "LHR", "carrier": "BA", "operating_carrier": "EZ"}],
                    "BLL",
                )
            )
            == 1
        )

    def test_affiliate_entered_as_marketing_code_passes(self):
        """'travel permitted on the following affiliated airlines'."""
        assert not _violations([{"from": "SEA", "to": "PDX", "carrier": "QX"}], "SEA")

    def test_nu_is_eligible(self):
        segs = [
            {"from": "LHR", "to": "HND", "carrier": "JL"},
            {"from": "HND", "to": "OKA", "carrier": "NU"},
        ]
        assert not _violations(segs)

    def test_s7_ineligible(self):
        assert _violations([{"from": "OVB", "to": "SVO", "carrier": "S7"}], "OVB")

    def test_la_ineligible(self):
        assert _violations([{"from": "SCL", "to": "GRU", "carrier": "LA"}], "SCL")

    def test_ha_retired_code_routes_to_as(self):
        """The fix names the AS successor code but never advises relabelling a
        Hawaiian-operated flight as AS: that is also a violation (4(j))."""
        v = _violations([{"from": "HNL", "to": "LAX", "carrier": "HA"}], "HNL")
        assert len(v) == 1
        assert "operated by AS" in v[0].fix_suggestion
        assert "Use carrier: AS" not in v[0].fix_suggestion


class TestGroundTransport:
    """4(j): ground transportation operated by/for BA/QF may not be included."""

    def test_surface_under_ba_is_violation(self):
        v = _violations(
            [
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "EWR", "carrier": "BA", "type": "surface"},
            ]
        )
        assert len(v) == 1 and "ground transportation" in v[0].message

    def test_surface_operated_for_qf_is_violation(self):
        v = _violations(
            [{"from": "SYD", "to": "CBR", "operating_carrier": "QF", "type": "surface"}], "SYD"
        )
        assert len(v) == 1

    def test_plain_surface_passes(self):
        assert not _violations(
            [
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "EWR", "type": "surface"},
            ]
        )


class TestQFWithinUSADeleted:
    """The 2023 'QF operated services within USA' sentence is gone from 2026 4(j)."""

    def test_rule_not_registered(self):
        Validator()
        assert "qf_within_usa" not in {r.rule_id for r in get_registered_rules()}

    def test_qf_us_domestic_not_flagged(self):
        itin = _make_itinerary(
            [
                {"from": "JFK", "to": "LAX", "carrier": "QF"},
                {"from": "LAX", "to": "SYD", "carrier": "AA"},
            ],
            origin="JFK",
        )
        report = Validator().validate(itin)
        assert not any(r.rule_id == "qf_within_usa" for r in report.results)
