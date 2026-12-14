"""Tests for the Rule 3015 4(h) segment counting rules."""

from rtw.models import Continent, Itinerary, Segment, Severity, Ticket
from rtw.rules.segments import PerContinentLimitRule, SegmentConnectivityRule, SegmentCountRule
from rtw.validator import build_context


def _make_itinerary(segments_data: list[dict], ticket_type="DONE4") -> Itinerary:
    """Helper to build itinerary from segment dicts."""
    ticket = Ticket(type=ticket_type, cabin="business", origin="CAI")
    segments = [Segment(**s) for s in segments_data]
    return Itinerary(ticket=ticket, segments=segments)


class TestSegmentCount:
    def test_valid_16_segments(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = SegmentCountRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_too_many_segments(self):
        # 18 connected segments: CAI-AMM-CAI eight times, then CAI-DOH-CAI
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
            {"from": "AMM", "to": "CAI", "carrier": "RJ"},
        ] * 8 + [
            {"from": "CAI", "to": "DOH", "carrier": "QR"},
            {"from": "DOH", "to": "CAI", "carrier": "QR"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        assert ctx.implicit_surface_count == 0
        results = SegmentCountRule().check(itin, ctx)
        assert not results[0].passed
        assert results[0].message == (
            "18 segments exceeds maximum of 16 (including surface segments)."
        )

    def test_too_few_segments(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
            {"from": "AMM", "to": "CAI", "carrier": "RJ"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = SegmentCountRule().check(itin, ctx)
        assert not results[0].passed
        assert results[0].message == "Only 2 segments — minimum is 3."

    def test_minimum_3_passes(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
            {"from": "AMM", "to": "DOH", "carrier": "QR"},
            {"from": "DOH", "to": "CAI", "carrier": "QR"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = SegmentCountRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert results[0].message == "3 segments (limit: 16)."


class TestImplicitSurfaceSectors:
    """Rule 3015 4(h): the 16 includes "surface segments between any 2 airports",
    listed or not; the per-continent limits count "free flight segments" only."""

    @staticmethod
    def _fifteen_with_two_gaps() -> Itinerary:
        # 15 listed segments; NRT->HND (Tokyo) and JFK->LGA (New York) gaps
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
            {"from": "AMM", "to": "DOH", "carrier": "QR"},
            {"from": "DOH", "to": "NRT", "carrier": "QR"},
            {"from": "HND", "to": "TPE", "carrier": "JL"},
            {"from": "TPE", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "SIN", "carrier": "CX"},
            {"from": "SIN", "to": "NAN", "carrier": "FJ"},
            {"from": "NAN", "to": "SFO", "carrier": "FJ"},
            {"from": "SFO", "to": "JFK", "carrier": "AA"},
            {"from": "LGA", "to": "ORD", "carrier": "AA"},
            {"from": "ORD", "to": "DFW", "carrier": "AA"},
            {"from": "DFW", "to": "MIA", "carrier": "AA"},
            {"from": "MIA", "to": "MEX", "carrier": "AA"},
            {"from": "MEX", "to": "MAD", "carrier": "IB"},
            {"from": "MAD", "to": "CAI", "carrier": "IB"},
        ]
        return _make_itinerary(segs)

    def test_15_listed_plus_2_gaps_fails_with_17(self):
        itin = self._fifteen_with_two_gaps()
        assert len(itin.segments) == 15
        ctx = build_context(itin)
        assert ctx.implicit_surface_count == 2
        assert ctx.segment_total == 17
        results = SegmentCountRule().check(itin, ctx)
        assert len(results) == 1
        assert not results[0].passed
        assert results[0].severity == Severity.VIOLATION
        assert results[0].rule_reference == "Rule 3015 4(h)"
        assert results[0].message.startswith(
            "15 listed + 2 unlisted surface segments "
            "(NRT->HND airport change, JFK->LGA airport change) = 17 segments"
        )
        assert "same airport" in results[0].fix_suggestion

    def test_gaps_do_not_count_toward_their_continent(self):
        """4(h) caps free FLIGHT segments within each continent."""
        ctx = build_context(self._fifteen_with_two_gaps())
        # Asia flights: HND-TPE, TPE-HKG, HKG-SIN (the NRT/HND change is surface)
        assert ctx.segments_per_continent[Continent.ASIA] == 3
        # N_America flights: SFO-JFK, LGA-ORD, ORD-DFW, DFW-MIA, MIA-MEX
        assert ctx.segments_per_continent[Continent.N_AMERICA] == 5

    def test_asia_four_flights_plus_airport_changes_within_limit(self):
        # 4 Asia flights + 2 airport changes: still 4 flights, so within the limit
        segs = [
            {"from": "CAI", "to": "NRT", "carrier": "QR"},
            {"from": "HND", "to": "TSA", "carrier": "JL"},
            {"from": "TPE", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "SIN", "carrier": "CX"},
            {"from": "SIN", "to": "KUL", "carrier": "MH"},
            {"from": "KUL", "to": "CAI", "carrier": "QR"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        assert ctx.segments_per_continent[Continent.ASIA] == 4
        assert ctx.same_city_pairs == [(0, 1), (1, 2)]
        assert ctx.segment_total == 8
        results = PerContinentLimitRule().check(itin, ctx)
        asia = [r for r in results if r.message.startswith("Asia")]
        assert len(asia) == 1 and asia[0].passed
        assert asia[0].message == "Asia: 4/4 flights within the continent."

    def test_asia_five_flights_fails(self):
        segs = [
            {"from": "CAI", "to": "NRT", "carrier": "QR"},
            {"from": "NRT", "to": "TPE", "carrier": "JL"},
            {"from": "TPE", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "SIN", "carrier": "CX"},
            {"from": "SIN", "to": "KUL", "carrier": "MH"},
            {"from": "KUL", "to": "BKK", "carrier": "MH"},
            {"from": "BKK", "to": "CAI", "carrier": "QR"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        assert ctx.segments_per_continent[Continent.ASIA] == 5
        asia = [r for r in PerContinentLimitRule().check(itin, ctx) if r.message.startswith("Asia")]
        assert not asia[0].passed and asia[0].severity == Severity.VIOLATION
        assert asia[0].message == "Asia: 5 flights within the continent exceeds limit of 4."
        assert asia[0].rule_reference == "Rule 3015 4(h)"

    def test_explicit_surface_not_counted_toward_continent(self):
        segs = [
            {"from": "CAI", "to": "NRT", "carrier": "QR"},
            {"from": "NRT", "to": "KIX", "type": "surface"},
            {"from": "KIX", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "SIN", "carrier": "CX"},
            {"from": "SIN", "to": "BKK", "carrier": "QR"},
            {"from": "BKK", "to": "KUL", "carrier": "MH"},
            {"from": "KUL", "to": "CAI", "carrier": "QR"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        # KIX-HKG + HKG-SIN + SIN-BKK + BKK-KUL = 4 flights; the NRT-KIX train is not a flight
        assert ctx.segments_per_continent[Continent.ASIA] == 4
        assert all(r.passed for r in PerContinentLimitRule().check(itin, ctx))
        # ... but it is one of the 16
        assert SegmentCountRule().check(itin, ctx)[0].message == "7 segments (limit: 16)."

    def test_explicit_nrt_hnd_surface_not_double_counted(self):
        segs = [
            {"from": "CAI", "to": "NRT", "carrier": "QR"},
            {"from": "NRT", "to": "HND", "type": "surface"},
            {"from": "HND", "to": "SIN", "carrier": "JL"},
            {"from": "SIN", "to": "CAI", "carrier": "QR"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        assert ctx.same_city_pairs == []
        assert ctx.implicit_surface_count == 0
        assert ctx.segments_per_continent.get(Continent.ASIA, 0) == 1  # HND-SIN only
        results = SegmentCountRule().check(itin, ctx)
        assert results[0].passed
        assert results[0].message == "4 segments (limit: 16)."

    def test_listed_and_unlisted_airport_change_count_the_same(self):
        listed = _make_itinerary(
            [
                {"from": "CAI", "to": "NRT", "carrier": "QR"},
                {"from": "NRT", "to": "HND", "type": "surface"},
                {"from": "HND", "to": "SIN", "carrier": "JL"},
                {"from": "SIN", "to": "CAI", "carrier": "QR"},
            ]
        )
        unlisted = _make_itinerary(
            [
                {"from": "CAI", "to": "NRT", "carrier": "QR"},
                {"from": "HND", "to": "SIN", "carrier": "JL"},
                {"from": "SIN", "to": "CAI", "carrier": "QR"},
            ]
        )
        a, b = build_context(listed), build_context(unlisted)
        assert a.segment_total == b.segment_total == 4
        assert a.segments_per_continent == b.segments_per_continent

    def test_different_city_gap_counts_toward_16(self):
        """Arrive JFK, leave PHL: an unlisted surface segment between 2 airports."""
        segs = [
            {"from": "CAI", "to": "MAD", "carrier": "IB"},
            {"from": "MAD", "to": "JFK", "carrier": "IB"},
            {"from": "PHL", "to": "MIA", "carrier": "AA"},
            {"from": "MIA", "to": "CAI", "carrier": "AA"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        assert ctx.airport_gaps == [(1, 2)]
        assert ctx.same_city_pairs == []
        assert ctx.segment_total == 5
        msg = SegmentCountRule().check(itin, ctx)[0].message
        assert msg == (
            "4 listed + 1 unlisted surface segment (JFK->PHL airport change) "
            "= 5 segments (limit: 16)."
        )

    def test_gap_counts_toward_minimum_3(self):
        # 2 listed + 1 airport change = 3 segments
        segs = [
            {"from": "CAI", "to": "NRT", "carrier": "QR"},
            {"from": "HND", "to": "CAI", "carrier": "JL"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = SegmentCountRule().check(itin, ctx)
        assert results[0].passed
        assert results[0].message.startswith("2 listed + 1 unlisted surface segment")
        assert "= 3 segments" in results[0].message

    def test_return_to_other_airport_in_origin_city_not_counted(self):
        # Out of LHR, back into LGW: the journey terminates at the same point
        # (London), so there is no origin-destination surface segment (4(c)).
        ticket = Ticket(type="DONE4", cabin="business", origin="LHR")
        segs = [
            Segment(**{"from": "LHR", "to": "JFK", "carrier": "BA"}),
            Segment(**{"from": "JFK", "to": "LAX", "carrier": "AA"}),
            Segment(**{"from": "LAX", "to": "LGW", "carrier": "BA"}),
        ]
        itin = Itinerary(ticket=ticket, segments=segs)
        ctx = build_context(itin)
        assert ctx.implicit_surface_count == 0
        assert ctx.od_surfaces == []
        results = SegmentCountRule().check(itin, ctx)
        assert results[0].message == "3 segments (limit: 16)."


class TestOriginDestinationSurface:
    """4(c) origin-destination surface segment: counted toward the 16 (4(h)),
    the same whether it is listed or the trip is written as an open jaw."""

    @staticmethod
    def _trip(listed: bool) -> Itinerary:
        segs = [
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "NRT", "carrier": "CX"},
            {"from": "NRT", "to": "JFK", "carrier": "JL"},
            {"from": "JFK", "to": "EDI", "carrier": "AA", "type": "stopover"},
        ]
        if listed:
            segs.append({"from": "EDI", "to": "LHR", "type": "surface"})
        ticket = Ticket(type="DONE3", cabin="business", origin="LHR")
        return Itinerary(ticket=ticket, segments=[Segment(**s) for s in segs])

    def test_open_jaw_counts_od_surface(self):
        itin = self._trip(listed=False)
        ctx = build_context(itin)
        assert ctx.segment_total == 5
        assert len(ctx.od_surfaces) == 1
        od = ctx.od_surfaces[0]
        assert (od.from_airport, od.to_airport, od.is_listed) == ("EDI", "LHR", False)
        msg = SegmentCountRule().check(itin, ctx)[0].message
        assert msg == (
            "4 listed + 1 unlisted surface segment (EDI->LHR origin-destination) "
            "= 5 segments (limit: 16)."
        )

    def test_listed_od_surface_counts_the_same(self):
        open_jaw = build_context(self._trip(listed=False))
        listed = build_context(self._trip(listed=True))
        assert listed.segment_total == open_jaw.segment_total == 5
        assert listed.segments_per_continent == open_jaw.segments_per_continent
        assert listed.continents_visited == open_jaw.continents_visited
        assert listed.tc_sequence == open_jaw.tc_sequence
        assert listed.stopovers_per_continent == open_jaw.stopovers_per_continent
        assert listed.od_surfaces[0].is_listed and listed.od_surfaces[0].segment_index == 4

    def test_destination_is_not_a_stopover_either_way(self):
        for listed in (False, True):
            ctx = build_context(self._trip(listed))
            assert ctx.destination_index == 3  # JFK-EDI
            assert 3 not in ctx.stopover_indices

    def test_leading_listed_surface_from_origin_is_od(self):
        ticket = Ticket(type="DONE3", cabin="business", origin="EDI")
        segs = [
            {"from": "EDI", "to": "LHR", "type": "surface"},
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "NRT", "carrier": "CX"},
            {"from": "NRT", "to": "JFK", "carrier": "JL"},
            {"from": "JFK", "to": "EDI", "carrier": "AA"},
        ]
        ctx = build_context(Itinerary(ticket=ticket, segments=[Segment(**s) for s in segs]))
        assert ctx.segment_total == 5
        assert [leg.segment_index for leg in ctx.od_surfaces] == [0]


class TestPerContinentLimit:
    def test_v3_passes(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = PerContinentLimitRule().check(itin, ctx)
        violations = [r for r in results if not r.passed and r.severity == Severity.VIOLATION]
        assert len(violations) == 0

    def test_5_eu_me_segments_fails(self):
        # 5 segments all in EU/ME should fail (limit is 4)
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
            {"from": "AMM", "to": "DOH", "carrier": "QR"},
            {"from": "DOH", "to": "IST", "carrier": "QR"},
            {"from": "IST", "to": "MAD", "carrier": "IB"},
            {"from": "MAD", "to": "CAI", "carrier": "IB"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = PerContinentLimitRule().check(itin, ctx)
        eu_me_results = [r for r in results if "EU_ME" in r.message]
        assert any(not r.passed for r in eu_me_results)

    def test_na_allows_6(self):
        # 6 segments in NA should be fine (limit is 6)
        segs = [
            {"from": "JFK", "to": "LAX", "carrier": "AA"},
            {"from": "LAX", "to": "SFO", "carrier": "AA"},
            {"from": "SFO", "to": "DFW", "carrier": "AA"},
            {"from": "DFW", "to": "MIA", "carrier": "AA"},
            {"from": "MIA", "to": "MCO", "carrier": "AA"},
            {"from": "MCO", "to": "JFK", "carrier": "AA"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = PerContinentLimitRule().check(itin, ctx)
        na_results = [r for r in results if "N_America" in r.message]
        assert all(r.passed for r in na_results)


class TestSegmentConnectivity:
    def test_connected_chain_passes(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
            {"from": "AMM", "to": "DOH", "carrier": "QR"},
            {"from": "DOH", "to": "CAI", "carrier": "QR"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = SegmentConnectivityRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert "All segments connected" in results[0].message

    def test_gap_detected(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
            {"from": "DOH", "to": "CAI", "carrier": "QR"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = SegmentConnectivityRule().check(itin, ctx)
        assert any(not r.passed for r in results)
        assert any(r.severity == Severity.WARNING for r in results)
        assert results[0].rule_reference == "Rule 3015 4(h)"
        assert "AMM->DOH" in results[0].message

    def test_same_city_group_ok(self):
        # NRT and HND are both in the TYO same-city group
        segs = [
            {"from": "CAI", "to": "NRT", "carrier": "QR"},
            {"from": "HND", "to": "SIN", "carrier": "JL"},
            {"from": "SIN", "to": "CAI", "carrier": "QR"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = SegmentConnectivityRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert "All segments connected" in results[0].message

    def test_gap_before_surface_sector_flagged_and_counted(self):
        # Arrive AMM, then a listed surface sector from DOH: the AMM->DOH move
        # is itself an unlisted surface segment (4(h)).
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
            {"from": "DOH", "to": "NRT", "carrier": "QR", "type": "surface"},
            {"from": "NRT", "to": "CAI", "carrier": "JL"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = SegmentConnectivityRule().check(itin, ctx)
        assert len(results) == 1
        assert not results[0].passed and results[0].severity == Severity.WARNING
        assert "AMM->DOH" in results[0].message
        assert ctx.segment_total == 4

    def test_single_segment_passes(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = SegmentConnectivityRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert results[0].message == "All segments connected."

    def test_v3_passes(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = SegmentConnectivityRule().check(itin, ctx)
        assert all(r.passed for r in results)
