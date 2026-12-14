"""Rule 3015 6 (minimum stay) and 7 (maximum stay).

6. MINIMUM STAY  No minimum stay except: All fares originating in TC1:
   Travel on the last international sector must commence no earlier than
   10 days after commencement of the first international sector
7. MAXIMUM STAY  Return travel from the last stopover point must commence
   no later than 12 months after departure.
"""

from datetime import date

import pytest

from rtw.models import Itinerary, Segment, Severity, Ticket
from rtw.rules.validity import MinimumStayRule, TicketValidityRule, add_months
from rtw.validator import build_context


def _make_itinerary(segments_data, origin="CAI", departure=None):
    ticket = Ticket(type="DONE4", cabin="business", origin=origin, departure=departure)
    segments = [Segment(**s) for s in segments_data]
    return Itinerary(ticket=ticket, segments=segments)


def _run(rule, segs, origin, departure=None):
    itin = _make_itinerary(segs, origin=origin, departure=departure)
    return rule().check(itin, build_context(itin))


def _violations(results):
    return [r for r in results if not r.passed and r.severity == Severity.VIOLATION]


# JFK origin (TC1). Domestic positioning first, then LAX-HND ... LHR-JFK.
def _jfk_trip(d_dom, d_first_intl, d_mid, d_last_intl):
    return [
        {"from": "JFK", "to": "LAX", "carrier": "AA", "date": d_dom, "type": "stopover"},
        {"from": "LAX", "to": "HND", "carrier": "JL", "date": d_first_intl, "type": "stopover"},
        {"from": "HND", "to": "LHR", "carrier": "JL", "date": d_mid, "type": "stopover"},
        {"from": "LHR", "to": "JFK", "carrier": "BA", "date": d_last_intl, "type": "final"},
    ]


class TestMinimumStay:
    def test_reference(self):
        assert MinimumStayRule.rule_reference == "Rule 3015 6"

    def test_tc1_exactly_10_days_passes(self):
        results = _run(
            MinimumStayRule,
            _jfk_trip("2027-06-01", "2027-06-05", "2027-06-09", "2027-06-15"),
            "JFK",
        )
        assert all(r.passed for r in results)

    def test_tc1_9_days_between_international_sectors_fails(self):
        """The first flight is domestic (1 Jun); the first international sector
        is 5 Jun and the last 14 Jun: 9 days. Measured from the first flight it
        would look like 13 days (audit F31/F53)."""
        results = _run(
            MinimumStayRule,
            _jfk_trip("2027-06-01", "2027-06-05", "2027-06-09", "2027-06-14"),
            "JFK",
        )
        violations = _violations(results)
        assert len(violations) == 1
        assert "9 days" in violations[0].message
        assert violations[0].segments_involved == [1, 3]

    def test_tc2_origin_has_no_minimum_stay(self):
        """An 8-day London-origin trip is legal: paragraph 6 binds TC1 origins
        only (audit F26/F52)."""
        segs = [
            {"from": "LHR", "to": "JFK", "carrier": "BA", "date": "2027-04-01", "type": "stopover"},
            {"from": "JFK", "to": "LAX", "carrier": "AA", "date": "2027-04-03", "type": "stopover"},
            {"from": "LAX", "to": "HND", "carrier": "JL", "date": "2027-04-05", "type": "stopover"},
            {"from": "HND", "to": "LHR", "carrier": "JL", "date": "2027-04-09", "type": "final"},
        ]
        results = _run(MinimumStayRule, segs, "LHR")
        assert all(r.passed for r in results)
        assert "does not originate in TC1" in results[0].message

    @pytest.mark.parametrize("origin", ["SYD", "NRT", "JNB", "CAI"])
    def test_other_origins_have_no_minimum_stay(self, origin):
        segs = [
            {"from": origin, "to": "LHR", "carrier": "BA", "date": "2027-04-01"},
            {"from": "LHR", "to": origin, "carrier": "BA", "date": "2027-04-02"},
        ]
        assert all(r.passed for r in _run(MinimumStayRule, segs, origin))

    def test_south_america_origin_is_tc1(self):
        segs = [
            {"from": "GRU", "to": "MIA", "carrier": "AA", "date": "2027-04-01"},
            {"from": "MIA", "to": "GRU", "carrier": "AA", "date": "2027-04-05"},
        ]
        assert len(_violations(_run(MinimumStayRule, segs, "GRU"))) == 1

    def test_open_dated_last_international_sector_is_not_a_violation(self):
        """5(a) allows later segments to be open-dated: an undated last
        international sector cannot fail paragraph 6 (audit F63)."""
        segs = _jfk_trip("2027-03-01", "2027-03-04", None, None)
        results = _run(MinimumStayRule, segs, "JFK")
        assert all(r.passed for r in results)
        assert results[0].severity == Severity.INFO
        assert "no date" in results[0].message

    def test_trailing_od_surface_is_not_an_international_sector(self):
        """The origin-destination surface sector is not part of the journey."""
        segs = [
            {"from": "JFK", "to": "LHR", "carrier": "BA", "date": "2027-06-01", "type": "stopover"},
            {"from": "LHR", "to": "HKG", "carrier": "CX", "date": "2027-06-05", "type": "stopover"},
            {"from": "HKG", "to": "YVR", "carrier": "CX", "date": "2027-06-08", "type": "final"},
            {"from": "YVR", "to": "JFK", "type": "surface", "date": "2027-06-20"},
        ]
        violations = _violations(_run(MinimumStayRule, segs, "JFK"))
        assert len(violations) == 1
        assert "7 days" in violations[0].message

    def test_usa_canada_counts_as_international_for_paragraph_6(self):
        """The USA-Canada 'not international' note sits in 4(f), not in 6."""
        segs = [
            {"from": "YYZ", "to": "JFK", "carrier": "AA", "date": "2027-06-01", "type": "transit"},
            {"from": "JFK", "to": "LHR", "carrier": "BA", "date": "2027-06-02", "type": "stopover"},
            {"from": "LHR", "to": "JFK", "carrier": "BA", "date": "2027-06-08", "type": "transit"},
            {"from": "JFK", "to": "YYZ", "carrier": "AA", "date": "2027-06-11", "type": "final"},
        ]
        results = _run(MinimumStayRule, segs, "YYZ")
        assert all(r.passed for r in results)
        assert "10 days" in results[0].message


class TestAddMonths:
    @pytest.mark.parametrize(
        "start,expected",
        [
            (date(2027, 6, 15), date(2028, 6, 15)),
            (date(2028, 2, 29), date(2029, 2, 28)),
            (date(2027, 1, 31), date(2028, 1, 31)),
        ],
    )
    def test_twelve_calendar_months(self, start, expected):
        assert add_months(start, 12) == expected

    def test_one_month_end_of_month(self):
        assert add_months(date(2027, 1, 31), 1) == date(2027, 2, 28)


class TestMaximumStay:
    def test_reference(self):
        assert TicketValidityRule.rule_reference == "Rule 3015 7"

    def test_180_days_passes(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ", "date": "2025-03-01", "type": "stopover"},
            {"from": "AMM", "to": "DOH", "carrier": "QR", "date": "2025-06-01", "type": "stopover"},
            {"from": "DOH", "to": "CAI", "carrier": "QR", "date": "2025-08-28", "type": "final"},
        ]
        assert all(r.passed for r in _run(TicketValidityRule, segs, "CAI"))

    def test_exactly_12_months_across_29_february_passes(self):
        """15 Jun 2027 to 15 Jun 2028 is 366 days but exactly 12 calendar
        months (audit F32/F54)."""
        segs = [
            {"from": "LHR", "to": "JFK", "carrier": "BA", "date": "2027-06-15", "type": "stopover"},
            {"from": "JFK", "to": "LHR", "carrier": "BA", "date": "2028-06-15", "type": "final"},
        ]
        results = _run(TicketValidityRule, segs, "LHR")
        assert all(r.passed for r in results)
        assert "2028-06-15" in results[0].message

    def test_one_day_over_12_months_fails(self):
        segs = [
            {"from": "LHR", "to": "JFK", "carrier": "BA", "date": "2027-06-15", "type": "stopover"},
            {"from": "JFK", "to": "LHR", "carrier": "BA", "date": "2028-06-16", "type": "final"},
        ]
        violations = _violations(_run(TicketValidityRule, segs, "LHR"))
        assert len(violations) == 1
        assert violations[0].segments_involved == [1]

    def test_366_days_non_leap_fails(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ", "date": "2025-01-01", "type": "stopover"},
            {"from": "AMM", "to": "DOH", "carrier": "QR", "date": "2025-06-15", "type": "stopover"},
            {"from": "DOH", "to": "CAI", "carrier": "QR", "date": "2026-01-02", "type": "final"},
        ]
        assert len(_violations(_run(TicketValidityRule, segs, "CAI"))) == 1

    def test_measured_from_last_stopover_not_last_flight(self):
        """Leave the last stopover on the 12-month date, connect home the next
        day: return travel commenced in time."""
        segs = [
            {"from": "LHR", "to": "HKG", "carrier": "CX", "date": "2027-01-10", "type": "stopover"},
            {"from": "HKG", "to": "LAX", "carrier": "CX", "date": "2027-06-01", "type": "stopover"},
            {"from": "LAX", "to": "JFK", "carrier": "AA", "date": "2028-01-10", "type": "transit"},
            {"from": "JFK", "to": "LHR", "carrier": "BA", "date": "2028-01-11", "type": "final"},
        ]
        results = _run(TicketValidityRule, segs, "LHR")
        assert all(r.passed for r in results)
        assert "LAX" in results[0].message

    def test_final_arrival_typed_stopover_is_not_the_last_stopover_point(self):
        segs = [
            {"from": "LHR", "to": "HKG", "carrier": "CX", "date": "2027-01-10", "type": "stopover"},
            {"from": "HKG", "to": "LHR", "carrier": "CX", "date": "2028-01-10", "type": "stopover"},
        ]
        results = _run(TicketValidityRule, segs, "LHR")
        assert all(r.passed for r in results)
        assert "HKG" in results[0].message

    def test_open_dated_return_is_info(self):
        segs = [
            {"from": "LHR", "to": "HKG", "carrier": "CX", "date": "2027-01-10", "type": "stopover"},
            {"from": "HKG", "to": "LHR", "carrier": "CX", "type": "final"},
        ]
        results = _run(TicketValidityRule, segs, "LHR")
        assert all(r.passed for r in results)
        assert results[0].severity == Severity.INFO
        assert "2028-01-10" in results[0].message

    def test_departure_from_ticket_when_first_flight_undated(self):
        segs = [
            {"from": "LHR", "to": "HKG", "carrier": "CX", "type": "stopover"},
            {"from": "HKG", "to": "LHR", "carrier": "CX", "date": "2028-02-01", "type": "final"},
        ]
        results = _run(TicketValidityRule, segs, "LHR", departure="2027-01-10")
        assert len(_violations(results)) == 1

    def test_no_dates_is_info(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ", "type": "stopover"},
            {"from": "AMM", "to": "CAI", "carrier": "RJ", "type": "final"},
        ]
        results = _run(TicketValidityRule, segs, "CAI")
        assert all(r.passed for r in results)
        assert results[0].severity == Severity.INFO

    def test_v3_fixture_passes(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        assert all(r.passed for r in TicketValidityRule().check(itin, ctx))
        assert all(r.passed for r in MinimumStayRule().check(itin, ctx))
