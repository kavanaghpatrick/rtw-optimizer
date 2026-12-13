"""Tests for the stopover rules, Rule 3015 8 (27 FEB 2026 filing).

Paragraph 8: "Permitted. NOTE: 1. Minimum 2 stopovers required 2. Maximum 2
stopovers permitted in the continent of origin". Nothing else limits
stopovers, and the arrival that ends the journey is never a stopover.
"""

from rtw.models import Itinerary, Segment, Severity, Ticket
from rtw.rules.base import get_registered_rules
from rtw.rules.stopovers import (
    MinimumStopoverRule,
    OriginContinentStopoverRule,
    journey_end_index,
    stopover_indices,
)
from rtw.rules.surface import SameCityResolutionRule
from rtw.validator import Validator, build_context


def _make_itinerary(segments_data, origin="CAI"):
    ticket = Ticket(type="DONE4", cabin="business", origin=origin)
    segments = [Segment(**s) for s in segments_data]
    return Itinerary(ticket=ticket, segments=segments)


class TestMinimumStopovers:
    def test_v3_passes(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = MinimumStopoverRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_zero_stopovers_fails(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ", "type": "transit"},
            {"from": "AMM", "to": "DOH", "carrier": "QR", "type": "transit"},
            {"from": "DOH", "to": "CAI", "carrier": "QR", "type": "final"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = MinimumStopoverRule().check(itin, ctx)
        assert any(not r.passed for r in results)


class TestOriginContinentStopovers:
    def test_v3_at_origin_continent_limit(self, v3_itinerary):
        """V3 has AMM, DOH as EU/ME stopovers (MAD is a transit) — 2/2 passes."""
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = OriginContinentStopoverRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert any("2/2" in r.message for r in results)

    def test_v3_with_mad_stopover_violates(self, v3_itinerary):
        """Making MAD a stopover gives 3 EU/ME stopovers — Rule 3015 8 note 2."""
        itin = Itinerary(**v3_itinerary)
        mad_idx = next(i for i, s in enumerate(itin.segments) if s.to_airport == "MAD")
        itin.segments[mad_idx].type = "stopover"
        ctx = build_context(itin)
        results = OriginContinentStopoverRule().check(itin, ctx)
        violations = [r for r in results if not r.passed and r.severity == Severity.VIOLATION]
        assert len(violations) == 1
        assert "3 stopovers in origin continent EU_ME (limit: 2)" in violations[0].message
        assert mad_idx in violations[0].segments_involved
        assert len(violations[0].segments_involved) == 3


class TestSameCityResolution:
    def test_detects_same_city_airport_changes(self, v3_same_city_itinerary):
        itin = Itinerary(**v3_same_city_itinerary)
        ctx = build_context(itin)
        results = SameCityResolutionRule().check(itin, ctx)
        flagged = [r for r in results if "airport change" in r.message]
        assert len(flagged) == 2  # NRT->HND and TSA->TPE
        for r in flagged:
            # Rule 3015 4(h): the airport change is a surface sector using one of
            # the 16 segments (but not a free flight segment of any continent)
            assert not r.passed
            assert r.severity == Severity.WARNING
            assert "surface sector" in r.message
            assert "16 segments" in r.message
            assert "same airport" in r.fix_suggestion
        msgs = " ".join(r.message for r in flagged)
        assert "NRT->HND" in msgs and "TSA->TPE" in msgs

    def test_v3_has_no_airport_changes(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        ctx = build_context(itin)
        results = SameCityResolutionRule().check(itin, ctx)
        assert len(results) == 1
        assert results[0].passed


class TestMinimumStopoverBoundary:
    def test_exactly_one_stopover_fails(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ", "type": "stopover"},
            {"from": "AMM", "to": "DOH", "carrier": "QR", "type": "transit"},
            {"from": "DOH", "to": "CAI", "carrier": "QR", "type": "final"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = MinimumStopoverRule().check(itin, ctx)
        assert any(not r.passed for r in results)
        assert any("Only 1 stopover " in r.message for r in results)

    def test_exactly_two_stopovers_passes(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ", "type": "stopover"},
            {"from": "AMM", "to": "DOH", "carrier": "QR", "type": "stopover"},
            {"from": "DOH", "to": "CAI", "carrier": "QR", "type": "final"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = MinimumStopoverRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert any("2 stopovers" in r.message for r in results)

    def test_many_stopovers_passes(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ", "type": "stopover"},
            {"from": "AMM", "to": "DOH", "carrier": "QR", "type": "stopover"},
            {"from": "DOH", "to": "NRT", "carrier": "QR", "type": "stopover"},
            {"from": "NRT", "to": "SYD", "carrier": "QF", "type": "stopover"},
            {"from": "SYD", "to": "LAX", "carrier": "QF", "type": "stopover"},
            {"from": "LAX", "to": "LHR", "carrier": "BA", "type": "stopover"},
            {"from": "LHR", "to": "CAI", "carrier": "BA", "type": "final"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = MinimumStopoverRule().check(itin, ctx)
        assert all(r.passed for r in results)


class TestOriginContinentStopoverExpanded:
    def test_zero_stopovers_in_origin_continent(self):
        # No stopovers in EU_ME (CAI origin) — LHR is transit, not stopover
        segs = [
            {"from": "CAI", "to": "NRT", "carrier": "QR", "type": "transit"},
            {"from": "NRT", "to": "LAX", "carrier": "JL", "type": "stopover"},
            {"from": "LAX", "to": "LHR", "carrier": "BA", "type": "transit"},
            {"from": "LHR", "to": "CAI", "carrier": "BA", "type": "final"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = OriginContinentStopoverRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert any("0/2" in r.message for r in results)

    def test_one_stopover_in_origin_continent(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ", "type": "stopover"},
            {"from": "AMM", "to": "NRT", "carrier": "QR", "type": "stopover"},
            {"from": "NRT", "to": "LAX", "carrier": "JL", "type": "stopover"},
            {"from": "LAX", "to": "LHR", "carrier": "BA", "type": "transit"},
            {"from": "LHR", "to": "CAI", "carrier": "BA", "type": "final"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = OriginContinentStopoverRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert any("1/2" in r.message for r in results)

    def test_two_stopovers_in_origin_continent(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ", "type": "stopover"},
            {"from": "AMM", "to": "DOH", "carrier": "QR", "type": "stopover"},
            {"from": "DOH", "to": "NRT", "carrier": "QR", "type": "stopover"},
            {"from": "NRT", "to": "LAX", "carrier": "JL", "type": "stopover"},
            {"from": "LAX", "to": "LHR", "carrier": "BA", "type": "transit"},
            {"from": "LHR", "to": "CAI", "carrier": "BA", "type": "final"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = OriginContinentStopoverRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert any("2/2" in r.message for r in results)

    def test_three_stopovers_in_origin_violates(self):
        segs = [
            {"from": "CAI", "to": "AMM", "carrier": "RJ", "type": "stopover"},
            {"from": "AMM", "to": "DOH", "carrier": "QR", "type": "stopover"},
            {"from": "DOH", "to": "IST", "carrier": "QR", "type": "stopover"},
            {"from": "IST", "to": "NRT", "carrier": "BA", "type": "stopover"},
            {"from": "NRT", "to": "LAX", "carrier": "JL", "type": "stopover"},
            {"from": "LAX", "to": "LHR", "carrier": "BA", "type": "transit"},
            {"from": "LHR", "to": "CAI", "carrier": "BA", "type": "final"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = OriginContinentStopoverRule().check(itin, ctx)
        violations = [r for r in results if not r.passed and r.severity == Severity.VIOLATION]
        assert len(violations) == 1
        assert "3 stopovers in origin continent EU_ME (limit: 2)" in violations[0].message
        assert violations[0].segments_involved == [0, 1, 2]
        assert "transits" in violations[0].fix_suggestion

    def test_unknown_origin_passes_with_info(self):
        segs = [
            {"from": "ZZZ", "to": "JFK", "carrier": "AA", "type": "stopover"},
            {"from": "JFK", "to": "ZZZ", "carrier": "AA", "type": "final"},
        ]
        itin = _make_itinerary(segs, origin="ZZZ")
        ctx = build_context(itin)
        results = OriginContinentStopoverRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert any("Cannot determine" in r.message for r in results)


class TestRuleReferences:
    def test_both_rules_cite_paragraph_8(self):
        assert MinimumStopoverRule.rule_reference == "Rule 3015 8"
        assert OriginContinentStopoverRule.rule_reference == "Rule 3015 8"

    def test_invented_stopover_caps_are_gone(self):
        """Paragraph 8 has no per-direction origin-country limit and no
        same-city visit cap, so neither rule may be registered."""
        Validator()  # imports every rule module
        ids = {cls.rule_id for cls in get_registered_rules()}
        assert "origin_country_stopover_direction" not in ids
        assert "same_city_visit_limit" not in ids
        assert {"minimum_stopovers", "origin_continent_stopovers"} <= ids


class TestOriginCountryStopoversAreLegal:
    """Two stopovers in the origin country on the same leg are legal: the only
    origin limit in paragraph 8 is 2 stopovers in the continent of origin."""

    def _validate(self, segs, origin, ticket_type):
        itin = Itinerary(
            ticket=Ticket(type=ticket_type, cabin="business", origin=origin),
            segments=[Segment(**s) for s in segs],
        )
        return Validator().validate(itin)

    def test_usa_origin_two_outbound_stopovers(self):
        report = self._validate(
            [
                {"from": "JFK", "to": "ORD", "carrier": "AA", "date": "2027-03-01", "type": "stopover"},
                {"from": "ORD", "to": "LAX", "carrier": "AA", "date": "2027-03-04", "type": "stopover"},
                {"from": "LAX", "to": "HND", "carrier": "JL", "date": "2027-03-07", "type": "stopover"},
                {"from": "HND", "to": "LHR", "carrier": "JL", "date": "2027-03-14", "type": "stopover"},
                {"from": "LHR", "to": "JFK", "carrier": "BA", "date": "2027-03-20", "type": "final"},
            ],
            "JFK",
            "DONE3",
        )
        stop_ids = {"minimum_stopovers", "origin_continent_stopovers"}
        assert not [r for r in report.violations if r.rule_id in stop_ids]
        origin = [r for r in report.results if r.rule_id == "origin_continent_stopovers"]
        assert "2/2" in origin[0].message

    def test_australia_origin_two_outbound_stopovers(self):
        report = self._validate(
            [
                {"from": "SYD", "to": "MEL", "carrier": "QF", "date": "2027-03-01", "type": "stopover"},
                {"from": "MEL", "to": "BNE", "carrier": "QF", "date": "2027-03-05", "type": "stopover"},
                {"from": "BNE", "to": "LAX", "carrier": "QF", "date": "2027-03-09", "type": "stopover"},
                {"from": "LAX", "to": "JFK", "carrier": "AA", "date": "2027-03-14", "type": "stopover"},
                {"from": "JFK", "to": "LHR", "carrier": "BA", "date": "2027-03-19", "type": "stopover"},
                {"from": "LHR", "to": "HKG", "carrier": "CX", "date": "2027-03-24", "type": "stopover"},
                {"from": "HKG", "to": "SYD", "carrier": "CX", "date": "2027-03-29", "type": "final"},
            ],
            "SYD",
            "DONE4",
        )
        stop_ids = {"minimum_stopovers", "origin_continent_stopovers"}
        assert not [r for r in report.violations if r.rule_id in stop_ids]


class TestJourneyEndIsNotAStopover:
    """The arrival that ends the journey never counts toward either note of
    paragraph 8, whatever the YAML ``type`` says (default type is stopover)."""

    def test_rules_exclude_end_even_if_retyped_after_loading(self):
        """The model re-types the last leg ``final`` on load; the rules must
        still ignore it if it is set back to ``stopover`` afterwards."""
        segs = [
            {"from": "LHR", "to": "HND", "carrier": "JL", "type": "stopover"},
            {"from": "HND", "to": "LAX", "carrier": "JL", "type": "transit"},
            {"from": "LAX", "to": "LHR", "carrier": "BA", "type": "final"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        itin.segments[2].type = "stopover"
        assert stopover_indices(itin) == [0]
        results = MinimumStopoverRule().check(itin, build_context(itin))
        assert results[0].passed is False

    def test_end_index_is_last_segment(self):
        segs = [
            {"from": "LHR", "to": "HND", "carrier": "JL", "type": "stopover"},
            {"from": "HND", "to": "LAX", "carrier": "JL", "type": "stopover"},
            {"from": "LAX", "to": "LHR", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        assert journey_end_index(itin) == 2
        assert stopover_indices(itin) == [0, 1]

    def test_untyped_final_leg_does_not_satisfy_minimum(self):
        """One real stopover (HND); the untyped home leg must not be the second."""
        segs = [
            {"from": "LHR", "to": "HND", "carrier": "JL", "type": "stopover"},
            {"from": "HND", "to": "LAX", "carrier": "JL", "type": "transit"},
            {"from": "LAX", "to": "JFK", "carrier": "AA", "type": "transit"},
            {"from": "JFK", "to": "LHR", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        results = MinimumStopoverRule().check(itin, build_context(itin))
        assert results[0].passed is False
        assert "Only 1 stopover " in results[0].message

    def test_stopover_typed_final_leg_not_counted_in_origin_continent(self):
        """MAD and DOH are the 2 origin-continent stopovers; the arrival home
        at LHR typed stopover must not make it 3."""
        segs = [
            {"from": "LHR", "to": "MAD", "carrier": "IB", "type": "stopover"},
            {"from": "MAD", "to": "DOH", "carrier": "QR", "type": "stopover"},
            {"from": "DOH", "to": "HND", "carrier": "QR", "type": "stopover"},
            {"from": "HND", "to": "LAX", "carrier": "JL", "type": "transit"},
            {"from": "LAX", "to": "JFK", "carrier": "AA", "type": "transit"},
            {"from": "JFK", "to": "LHR", "carrier": "BA", "type": "stopover"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        results = OriginContinentStopoverRule().check(itin, build_context(itin))
        assert all(r.passed for r in results)
        assert "2/2" in results[0].message

    def test_trailing_surface_sector_ends_journey_at_last_flight(self):
        """Written-out origin-destination surface sector (4(c)): the last
        flight's arrival (MAN) is the destination, as in the open-jaw form."""
        segs = [
            {"from": "LHR", "to": "MAD", "carrier": "IB", "type": "stopover"},
            {"from": "MAD", "to": "DOH", "carrier": "QR", "type": "stopover"},
            {"from": "DOH", "to": "HND", "carrier": "QR", "type": "stopover"},
            {"from": "HND", "to": "JFK", "carrier": "JL", "type": "transit"},
            {"from": "JFK", "to": "MAN", "carrier": "AA", "type": "stopover"},
            {"from": "MAN", "to": "LHR", "type": "surface"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        assert journey_end_index(itin) == 4
        assert stopover_indices(itin) == [0, 1, 2]
        results = OriginContinentStopoverRule().check(itin, build_context(itin))
        assert all(r.passed for r in results)
        assert "2/2" in results[0].message

    def test_same_counts_as_open_jaw_form(self):
        surface_form = _make_itinerary(
            [
                {"from": "LHR", "to": "HND", "carrier": "JL", "type": "stopover"},
                {"from": "HND", "to": "JFK", "carrier": "JL", "type": "stopover"},
                {"from": "JFK", "to": "MAN", "carrier": "AA", "type": "stopover"},
                {"from": "MAN", "to": "LHR", "type": "surface"},
            ],
            origin="LHR",
        )
        open_jaw_form = _make_itinerary(
            [
                {"from": "LHR", "to": "HND", "carrier": "JL", "type": "stopover"},
                {"from": "HND", "to": "JFK", "carrier": "JL", "type": "stopover"},
                {"from": "JFK", "to": "MAN", "carrier": "AA", "type": "final"},
            ],
            origin="LHR",
        )
        assert len(stopover_indices(surface_form)) == len(stopover_indices(open_jaw_form)) == 2

    def test_mid_journey_surface_does_not_move_the_end(self):
        segs = [
            {"from": "LHR", "to": "NRT", "carrier": "JL", "type": "stopover"},
            {"from": "NRT", "to": "HND", "type": "surface"},
            {"from": "HND", "to": "LAX", "carrier": "JL", "type": "stopover"},
            {"from": "LAX", "to": "LHR", "carrier": "BA", "type": "final"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        assert journey_end_index(itin) == 3
        assert stopover_indices(itin) == [0, 2]
