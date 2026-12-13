"""A leading surface sector (before the first flight) is the origin-destination
surface sector of Rule 3015 4(c), not a violation in itself.

The old ban on a surface first segment is not in the filing and was removed;
4(c) decides instead.
"""

from rtw.models import Itinerary, Segment, Severity, Ticket
from rtw.rules.country import ViaPointOfOriginRule
from rtw.rules.origin import journey_ends, od_surface_indices
from rtw.rules.surface import TransoceanicSurfaceRule
from rtw.validator import Validator, build_context

L6_RULES = {
    "return_to_origin",
    "via_origin",
    "origin_country_intl_limit",
    "transoceanic_surface",
    "minimum_stay",
    "ticket_validity",
}


def _make_itinerary(segments_data, origin):
    ticket = Ticket(type="DONE3", cabin="business", origin=origin)
    return Itinerary(ticket=ticket, segments=[Segment(**s) for s in segments_data])


LEADING_EDI = [
    {"from": "EDI", "to": "LHR", "type": "surface", "date": "2027-03-01"},
    {"from": "LHR", "to": "HKG", "carrier": "CX", "date": "2027-03-02", "type": "stopover"},
    {"from": "HKG", "to": "NRT", "carrier": "CX", "date": "2027-03-06", "type": "stopover"},
    {"from": "NRT", "to": "JFK", "carrier": "JL", "date": "2027-03-12", "type": "stopover"},
    {"from": "JFK", "to": "EDI", "carrier": "AA", "date": "2027-03-18", "type": "final"},
]


class TestLeadingSurface:
    def test_split(self):
        segs = [Segment(**s) for s in LEADING_EDI]
        ends = journey_ends(segs)
        assert ends.first_flown == 1 and ends.last_flown == 4
        assert ends.leading_surface == [0] and ends.trailing_surface == []
        assert od_surface_indices(segs) == {0}
        assert list(ends.core()) == [1, 2, 3, 4]

    def test_no_lane_rule_violates(self):
        """Origin EDI, train to London, fly round the world, fly home to EDI:
        a permitted 4(c)a origin-destination surface sector."""
        report = Validator().validate(_make_itinerary(LEADING_EDI, "EDI"))
        bad = {r.rule_id for r in report.violations} & L6_RULES
        assert bad == set(), [r.message for r in report.violations]
        assert not [r for r in report.results if r.rule_id == "first_segment_not_surface"]

    def test_point_of_origin_is_first_flight(self):
        """4(d): with a leading surface sector the fare starts at the first
        flight (LHR), so passing LHR again later is 'via the point of origin'."""
        segs = LEADING_EDI[:-1] + [
            {"from": "JFK", "to": "LHR", "carrier": "BA", "type": "transit"},
            {"from": "LHR", "to": "EDI", "carrier": "BA", "type": "final"},
        ]
        itin = _make_itinerary(segs, "EDI")
        results = ViaPointOfOriginRule().check(itin, build_context(itin))
        assert any(not r.passed and r.severity == Severity.VIOLATION for r in results)

    def test_leading_transoceanic_surface_is_not_4g(self):
        """A leading surface sector is origin-destination surface (4(c)),
        not an intermediate surface sector, so 4(g) ignores it."""
        segs = [
            {"from": "JFK", "to": "LHR", "type": "surface"},
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "JFK", "carrier": "CX"},
        ]
        itin = _make_itinerary(segs, "JFK")
        results = TransoceanicSurfaceRule().check(itin, build_context(itin))
        assert all(r.passed for r in results)
