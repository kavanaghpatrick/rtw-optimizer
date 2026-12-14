"""Tests for the Rule 3015 15 sales restrictions (27 FEB 2026 filing)."""

import pytest

from rtw.models import Itinerary, Segment, Severity, Ticket
from rtw.rules.sales import (
    CUBA_BARRED_CARRIERS,
    JETSTAR_EXCLUDED_STOCK,
    PERMITTED_TICKET_STOCK,
    CubaUSCarriersRule,
    QFJQCodeshareRule,
    TicketStockRule,
)
from rtw.validator import build_context


def _itin(segs, origin="SYD", plating=None):
    ticket = Ticket(type="DONE4", cabin="business", origin=origin, plating_carrier=plating)
    return Itinerary(ticket=ticket, segments=[Segment(**s) for s in segs])


def _run(rule, itin):
    return rule().check(itin, build_context(itin))


def _violations(results):
    return [r for r in results if not r.passed and r.severity == Severity.VIOLATION]


_JQ = {"from": "SYD", "to": "MEL", "carrier": "QF", "operating_carrier": "JQ"}


class TestTicketStock:
    def test_stock_list_as_printed(self):
        """'Tickets must be issued on the stock of AA/AS/AT/AY/BA/CX/FJ/IB/JL/MH/QF/QR/RJ/UL/WY.'"""
        assert PERMITTED_TICKET_STOCK == {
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
            "QF",
            "QR",
            "RJ",
            "UL",
            "WY",
        }

    def test_nu_may_fly_but_is_not_stock(self):
        r = _run(
            TicketStockRule, _itin([{"from": "LHR", "to": "HND", "carrier": "JL"}], "LHR", "NU")
        )
        v = _violations(r)
        assert len(v) == 1
        assert v[0].rule_reference == "Rule 3015 15"
        assert "NU" in v[0].message

    @pytest.mark.parametrize("plating", ["HA", "JQ", "LA", "EK"])
    def test_other_stock_is_violation(self, plating):
        r = _run(
            TicketStockRule, _itin([{"from": "LHR", "to": "HND", "carrier": "JL"}], "LHR", plating)
        )
        assert _violations(r)

    @pytest.mark.parametrize("plating", sorted(PERMITTED_TICKET_STOCK))
    def test_listed_stock_passes(self, plating):
        r = _run(
            TicketStockRule, _itin([{"from": "LHR", "to": "HND", "carrier": "JL"}], "LHR", plating)
        )
        assert all(x.passed for x in r)

    def test_no_plating_passes(self):
        r = _run(TicketStockRule, _itin([{"from": "LHR", "to": "HND", "carrier": "JL"}], "LHR"))
        assert all(x.passed for x in r)


class TestJetstarStock:
    """'When JQ operated QF marketed is included in an itinerary IB/WY stock cannot be utilized.'"""

    def test_excluded_stock_as_printed(self):
        assert JETSTAR_EXCLUDED_STOCK == {"IB", "WY"}

    @pytest.mark.parametrize("plating", ["IB", "WY"])
    def test_ib_wy_stock_violation(self, plating):
        v = _violations(_run(QFJQCodeshareRule, _itin([_JQ], plating=plating)))
        assert len(v) == 1
        assert plating in v[0].message
        assert v[0].segments_involved == [0]

    @pytest.mark.parametrize("plating", ["AS", "BA", "QF", "AA"])
    def test_other_stock_passes(self, plating):
        """AS was named in the 2023 text; the 2026 text names IB/WY only."""
        assert all(r.passed for r in _run(QFJQCodeshareRule, _itin([_JQ], plating=plating)))

    def test_no_plating_passes_with_reminder(self):
        r = _run(QFJQCodeshareRule, _itin([_JQ]))
        assert all(x.passed for x in r)
        assert "IB or WY" in r[0].message

    def test_no_jetstar_passes(self):
        r = _run(
            QFJQCodeshareRule, _itin([{"from": "SYD", "to": "MEL", "carrier": "QF"}], plating="IB")
        )
        assert all(x.passed for x in r)

    def test_jq_flight_number_not_counted(self):
        """Only 'JQ operated QF marketed' triggers it; JQ numbers fail 4(j) instead."""
        r = _run(
            QFJQCodeshareRule, _itin([{"from": "SYD", "to": "MEL", "carrier": "JQ"}], plating="IB")
        )
        assert all(x.passed for x in r)


class TestCuba:
    """Travel to/from/via Cuba may not include AA/American Eagle or AS/Horizon flights."""

    def test_barred_carriers_as_printed(self):
        # AA, American Eagle operators (Envoy, Piedmont, PSA, Republic, SkyWest), AS, Horizon
        assert CUBA_BARRED_CARRIERS == {"AA", "MQ", "PT", "OH", "YX", "OO", "AS", "QX"}

    def test_cuba_with_aa_is_violation(self):
        segs = [
            {"from": "MAD", "to": "HAV", "carrier": "IB"},
            {"from": "HAV", "to": "MIA", "carrier": "AA"},
            {"from": "MIA", "to": "LAX", "carrier": "AA"},
            {"from": "LAX", "to": "HKG", "carrier": "CX"},
        ]
        v = _violations(_run(CubaUSCarriersRule, _itin(segs, "MAD")))
        assert [x.segments_involved for x in v] == [[1], [2]]
        assert all(x.rule_reference == "Rule 3015 15" for x in v)

    def test_cuba_with_as_and_eagle_operator(self):
        segs = [
            {"from": "MAD", "to": "HAV", "carrier": "IB"},
            {"from": "SEA", "to": "PDX", "carrier": "AS", "operating_carrier": "QX"},
            {"from": "DFW", "to": "AUS", "carrier": "BA", "operating_carrier": "MQ"},
        ]
        v = _violations(_run(CubaUSCarriersRule, _itin(segs, "MAD")))
        assert len(v) == 2

    def test_via_cuba_counts(self):
        segs = [
            {"from": "MAD", "to": "CUN", "carrier": "IB", "via": "HAV"},
            {"from": "CUN", "to": "DFW", "carrier": "AA"},
        ]
        assert _violations(_run(CubaUSCarriersRule, _itin(segs, "MAD")))

    def test_cuba_without_us_carriers_passes(self):
        segs = [
            {"from": "MAD", "to": "HAV", "carrier": "IB"},
            {"from": "HAV", "to": "LAX", "type": "surface"},
            {"from": "LAX", "to": "NRT", "carrier": "JL"},
        ]
        assert all(r.passed for r in _run(CubaUSCarriersRule, _itin(segs, "MAD")))

    def test_aa_without_cuba_passes(self):
        segs = [{"from": "LAX", "to": "JFK", "carrier": "AA"}]
        r = _run(CubaUSCarriersRule, _itin(segs, "LAX"))
        assert all(x.passed for x in r)
        assert "No travel" in r[0].message
