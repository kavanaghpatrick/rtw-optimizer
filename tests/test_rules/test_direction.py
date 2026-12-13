"""Tests for direction (Rule 3015 4(b)) and ocean crossing (4(a)) rules."""

from rtw.models import Itinerary, Segment, Ticket
from rtw.rules.direction import CityPairDirectionRule, DirectionOfTravelRule, OceanCrossingRule
from rtw.validator import build_context


def _make_itinerary(segments_data, origin="CAI"):
    ticket = Ticket(type="DONE4", cabin="business", origin=origin)
    segments = [Segment(**s) for s in segments_data]
    return Itinerary(ticket=ticket, segments=segments)


def _ocean(segs, origin="CAI"):
    itin = _make_itinerary(segs, origin=origin)
    results = OceanCrossingRule().check(itin, build_context(itin))
    return {ocean: [r for r in results if ocean in r.message] for ocean in ("Pacific", "Atlantic")}


def test_citations_use_filing_paragraphs():
    assert DirectionOfTravelRule.rule_reference == "Rule 3015 4(b)"
    assert OceanCrossingRule.rule_reference == "Rule 3015 4(a)"
    assert CityPairDirectionRule.rule_reference == "Rule 3015 4(i)"


class TestDirectionOfTravel:
    def test_v3_eastbound_passes(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = DirectionOfTravelRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert any("eastbound" in r.message for r in results)


class TestOceanCrossings:
    def test_v3_both_crossings(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = OceanCrossingRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_missing_pacific(self):
        # Only Atlantic crossing, no Pacific
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
            {"from": "AMM", "to": "JFK", "carrier": "QR"},  # TC2->TC1 Atlantic
            {"from": "JFK", "to": "LHR", "carrier": "BA"},  # TC1->TC2 Atlantic (2nd!)
            {"from": "LHR", "to": "CAI", "carrier": "BA"},
        ]
        assert any(not r.passed for r in _ocean(segs)["Pacific"])

    def test_surface_crossing_counts_as_the_crossing(self):
        """4(a) with 4(g): a transoceanic surface sector is that ocean's crossing.
        Whether it is allowed is TransoceanicSurfaceRule's job, not this rule's."""
        segs = [
            {"from": "CAI", "to": "DOH", "carrier": "QR"},
            {"from": "DOH", "to": "NRT", "carrier": "QR"},  # TC2->TC3
            {"from": "NRT", "to": "LAX", "type": "surface"},  # Pacific by surface
            {"from": "LAX", "to": "LHR", "carrier": "BA"},  # TC1->TC2 Atlantic
            {"from": "LHR", "to": "CAI", "carrier": "BA"},
        ]
        pacific = _ocean(segs)["Pacific"]
        assert [r.passed for r in pacific] == [True]
        assert "NRT-LAX by surface" in pacific[0].message
        assert pacific[0].segments_involved == [2]

    def test_swp_origin_pacific_by_surface_passes(self):
        """4(g) EXCEPTION: SWP origin crossing the Pacific by sea (AKL->LAX)."""
        segs = [
            {"from": "SYD", "to": "AKL", "carrier": "QF"},
            {"from": "AKL", "to": "LAX", "type": "surface"},
            {"from": "LAX", "to": "JFK", "carrier": "AA"},
            {"from": "JFK", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "SYD", "carrier": "CX"},
        ]
        oceans = _ocean(segs, origin="SYD")
        assert all(r.passed for rs in oceans.values() for r in rs)

    def test_swp_origin_atlantic_by_surface_passes(self):
        """4(g) EXCEPTION: SWP origin crossing the Atlantic by ship (JFK->LHR)."""
        segs = [
            {"from": "SYD", "to": "LAX", "carrier": "QF"},
            {"from": "LAX", "to": "JFK", "carrier": "AA"},
            {"from": "JFK", "to": "LHR", "type": "surface"},
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "SYD", "carrier": "CX"},
        ]
        oceans = _ocean(segs, origin="SYD")
        assert all(r.passed for rs in oceans.values() for r in rs)

    def test_listed_and_unlisted_surface_give_the_same_answer(self):
        """Ending at JFK on a London ticket implies a JFK->LHR surface segment;
        the ocean count must not depend on whether it is written out."""
        base = [
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "SYD", "carrier": "CX"},
            {"from": "SYD", "to": "LAX", "carrier": "QF"},
            {"from": "LAX", "to": "JFK", "carrier": "AA"},
        ]
        listed = _ocean([*base, {"from": "JFK", "to": "LHR", "type": "surface"}], origin="LHR")
        unlisted = _ocean(base, origin="LHR")
        for ocean in ("Pacific", "Atlantic"):
            assert [r.passed for r in listed[ocean]] == [r.passed for r in unlisted[ocean]]
        assert "JFK-LHR by surface (not listed)" in unlisted["Atlantic"][0].message

    def test_flown_plus_surface_crossing_is_two_crossings(self):
        """A surface crossing of an ocean already flown is a second crossing."""
        segs = [
            {"from": "SYD", "to": "LAX", "carrier": "QF"},  # Pacific, flown
            {"from": "LAX", "to": "AKL", "type": "surface"},  # Pacific again, by sea
            {"from": "AKL", "to": "SYD", "carrier": "QF"},
        ]
        pacific = _ocean(segs, origin="SYD")["Pacific"]
        assert len(pacific) == 1 and not pacific[0].passed
        assert "2 Pacific crossings" in pacific[0].message
        assert pacific[0].segments_involved == [0, 1]


class TestDirectionOfTravelExpanded:
    def test_westbound_passes(self):
        # TC2->TC1->TC3->TC2 = westbound
        segs = [
            {"from": "CAI", "to": "LHR", "carrier": "BA"},         # TC2 intra
            {"from": "LHR", "to": "JFK", "carrier": "BA"},         # TC2->TC1
            {"from": "JFK", "to": "LAX", "carrier": "AA"},         # TC1 intra
            {"from": "LAX", "to": "NRT", "carrier": "JL"},         # TC1->TC3
            {"from": "NRT", "to": "SIN", "carrier": "JL"},         # TC3 intra
            {"from": "SIN", "to": "DOH", "carrier": "QR"},         # TC3->TC2
            {"from": "DOH", "to": "CAI", "carrier": "QR"},         # TC2 intra
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = DirectionOfTravelRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert any("westbound" in r.message for r in results)

    def test_eastbound_reversal_fails(self):
        # Start eastbound (TC2->TC3), then reverse (TC3->TC2)
        segs = [
            {"from": "CAI", "to": "DOH", "carrier": "QR"},        # TC2 intra
            {"from": "DOH", "to": "NRT", "carrier": "QR"},        # TC2->TC3 (eastbound)
            {"from": "NRT", "to": "SIN", "carrier": "JL"},        # TC3 intra
            {"from": "SIN", "to": "LHR", "carrier": "BA"},        # TC3->TC2 (REVERSAL for eastbound!)
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = DirectionOfTravelRule().check(itin, ctx)
        assert any(not r.passed for r in results)
        assert any("reversal" in r.message.lower() for r in results)

    def test_surface_reversal_fails(self):
        """A surface sector is travel too: going back across a TC boundary by
        surface breaks the continuous forward direction."""
        segs = [
            {"from": "LHR", "to": "NRT", "carrier": "JL"},        # TC2->TC3 (eastbound)
            {"from": "NRT", "to": "LAX", "carrier": "JL"},        # TC3->TC1
            {"from": "LAX", "to": "SYD", "type": "surface"},      # TC1->TC3 back, by sea
            {"from": "SYD", "to": "LHR", "carrier": "QF"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        results = DirectionOfTravelRule().check(itin, build_context(itin))
        assert any(not r.passed and "reversal" in r.message.lower() for r in results)

    def test_backtracking_between_continents_of_one_tc_passes(self):
        """Asia -> SWP -> Asia stays in TC3: not a TC change, so 4(b) is met
        (4(e) limits it separately)."""
        segs = [
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "SYD", "carrier": "CX"},
            {"from": "SYD", "to": "SIN", "carrier": "QF"},
            {"from": "SIN", "to": "NRT", "carrier": "JL"},
            {"from": "NRT", "to": "LAX", "carrier": "JL"},
            {"from": "LAX", "to": "LHR", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        results = DirectionOfTravelRule().check(itin, build_context(itin))
        assert all(r.passed for r in results)

    def test_single_tc_zone_passes(self):
        # All within TC2
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
            {"from": "AMM", "to": "DOH", "carrier": "QR"},
            {"from": "DOH", "to": "LHR", "carrier": "QR"},
            {"from": "LHR", "to": "CAI", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = DirectionOfTravelRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_insufficient_tc_transitions(self):
        # Only 1 segment, no TC transitions possible
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = DirectionOfTravelRule().check(itin, ctx)
        assert all(r.passed for r in results)


class TestOceanCrossingsExpanded:
    def test_two_pacific_crossings_fails(self):
        segs = [
            {"from": "LHR", "to": "JFK", "carrier": "BA"},        # TC2->TC1 Atlantic
            {"from": "JFK", "to": "NRT", "carrier": "JL"},        # TC1->TC3 Pacific #1
            {"from": "NRT", "to": "SYD", "carrier": "QF"},        # TC3 intra
            {"from": "SYD", "to": "LAX", "carrier": "QF"},        # TC3->TC1 Pacific #2!
            {"from": "LAX", "to": "LHR", "carrier": "BA"},        # TC1->TC2 Atlantic #2
        ]
        pacific_fails = [r for r in _ocean(segs)["Pacific"] if not r.passed]
        assert len(pacific_fails) >= 1

    def test_two_atlantic_crossings_fails(self):
        segs = [
            {"from": "LHR", "to": "JFK", "carrier": "BA"},        # TC2->TC1 Atlantic #1
            {"from": "JFK", "to": "LHR", "carrier": "BA"},        # TC1->TC2 Atlantic #2
            {"from": "LHR", "to": "NRT", "carrier": "BA"},        # TC2->TC3
            {"from": "NRT", "to": "LAX", "carrier": "JL"},        # TC3->TC1 Pacific
        ]
        atlantic_fails = [r for r in _ocean(segs)["Atlantic"] if not r.passed]
        assert len(atlantic_fails) >= 1

    def test_no_crossings_at_all_fails(self):
        # All within TC2
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
            {"from": "AMM", "to": "DOH", "carrier": "QR"},
            {"from": "DOH", "to": "LHR", "carrier": "QR"},
            {"from": "LHR", "to": "CAI", "carrier": "BA"},
        ]
        oceans = _ocean(segs)
        fails = [r for rs in oceans.values() for r in rs if not r.passed]
        assert len(fails) == 2  # Both Pacific and Atlantic missing

    def test_missing_atlantic_only(self):
        # Only Pacific, no Atlantic
        segs = [
            {"from": "NRT", "to": "SIN", "carrier": "JL"},        # TC3 intra
            {"from": "SIN", "to": "SYD", "carrier": "QF"},        # TC3 intra
            {"from": "SYD", "to": "LAX", "carrier": "QF"},        # TC3->TC1 Pacific
            {"from": "LAX", "to": "NRT", "carrier": "JL"},        # TC1->TC3 Pacific #2
        ]
        atlantic_fails = [r for r in _ocean(segs, origin="NRT")["Atlantic"] if not r.passed]
        assert len(atlantic_fails) >= 1

    def test_south_atlantic_and_south_pacific_count(self):
        """TC1<->TC2 is the Atlantic and TC1<->TC3 the Pacific wherever flown."""
        segs = [
            {"from": "JNB", "to": "GRU", "type": "surface"},      # TC2->TC1 (South Atlantic)
            {"from": "GRU", "to": "SCL", "type": "surface"},
            {"from": "SCL", "to": "SYD", "carrier": "QF"},        # TC1->TC3 (South Pacific)
        ]
        oceans = _ocean(segs, origin="JNB")
        assert [r.passed for r in oceans["Atlantic"]] == [True]
        assert [r.passed for r in oceans["Pacific"]] == [True]
