"""Surface sectors: same-city airport changes (Rule 3015 4(h)) and the split
of an itinerary into origin-destination surface and the flown journey (4(c))."""

from rtw.models import Itinerary, Segment, Severity, Ticket
from rtw.rules.origin import journey_ends, od_surface_indices, od_surface_problems
from rtw.rules.surface import SameCityResolutionRule
from rtw.validator import build_context


def _itin(segs, origin="LHR"):
    return Itinerary(
        ticket=Ticket(type="DONE3", cabin="business", origin=origin),
        segments=[Segment(**s) for s in segs],
    )


class TestSameCityResolution:
    def test_airport_change_uses_a_segment_only(self):
        """4(h): an airport change is a surface segment between 2 airports and
        uses one of the 16; the per-continent caps cover flights only, so the
        message must not claim it counts toward a continent's limit."""
        itin = _itin(
            [
                {"from": "LHR", "to": "NRT", "carrier": "JL"},
                {"from": "HND", "to": "JFK", "carrier": "JL"},
                {"from": "JFK", "to": "LHR", "carrier": "BA"},
            ]
        )
        results = SameCityResolutionRule().check(itin, build_context(itin))
        assert len(results) == 1
        r = results[0]
        assert not r.passed and r.severity == Severity.WARNING
        assert r.rule_reference == "Rule 3015 4(h)"
        assert "16 segments" in r.message
        assert "limit" not in r.message
        assert r.segments_involved == [0, 1]

    def test_no_change_passes(self):
        itin = _itin(
            [
                {"from": "LHR", "to": "NRT", "carrier": "JL"},
                {"from": "NRT", "to": "JFK", "carrier": "JL"},
                {"from": "JFK", "to": "LHR", "carrier": "BA"},
            ]
        )
        results = SameCityResolutionRule().check(itin, build_context(itin))
        assert all(r.passed for r in results)


class TestJourneyEnds:
    def test_all_flown(self):
        segs = [Segment(**{"from": "LHR", "to": "JFK"}), Segment(**{"from": "JFK", "to": "LHR"})]
        ends = journey_ends(segs)
        assert (ends.first_flown, ends.last_flown) == (0, 1)
        assert ends.od_surface == []

    def test_intermediate_surface_is_core(self):
        segs = [
            Segment(**{"from": "LHR", "to": "BKK"}),
            Segment(**{"from": "BKK", "to": "SIN", "type": "surface"}),
            Segment(**{"from": "SIN", "to": "LHR"}),
        ]
        assert od_surface_indices(segs) == set()
        assert list(journey_ends(segs).core()) == [0, 1, 2]

    def test_trailing_surface_is_od(self):
        segs = [
            Segment(**{"from": "LHR", "to": "JFK"}),
            Segment(**{"from": "JFK", "to": "EDI"}),
            Segment(**{"from": "EDI", "to": "LHR", "type": "surface"}),
        ]
        assert od_surface_indices(segs) == {2}

    def test_no_flights(self):
        segs = [Segment(**{"from": "EDI", "to": "LHR", "type": "surface"})]
        ends = journey_ends(segs)
        assert not ends.has_flights
        assert list(ends.core()) == []

    def test_problems_name_each_bad_point(self):
        itin = _itin(
            [
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "CDG", "carrier": "AA"},
                {"from": "CDG", "to": "LHR", "type": "surface"},
            ]
        )
        assert [p.point for p in od_surface_problems(itin)] == ["CDG"]
