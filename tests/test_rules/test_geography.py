"""Tests for geography rules: Hawaii (Rule 3015 4(b)), Alaska and USA/Canada
transcontinental (4(k)), implied Asia reporting (0)."""

import itertools

from rtw.models import Itinerary, Segment, Severity, Ticket
from rtw.rules.geography import (
    TRANSCON_COLUMN_A,
    TRANSCON_COLUMN_B,
    HawaiiAlaskaRule,
    ImplicitAsiaRule,
    TranscontinentalAURule,
    TranscontinentalUSRule,
    in_alaska,
    in_hawaii,
    is_us_transcontinental,
)
from rtw.validator import build_context


def _make_itinerary(segments_data, origin="CAI"):
    ticket = Ticket(type="DONE4", cabin="business", origin=origin)
    segments = [Segment(**s) for s in segments_data]
    return Itinerary(ticket=ticket, segments=segments)


def _route(route, origin=None, carrier="AA"):
    """Itinerary from a dash-separated airport route, all flown."""
    codes = route.split("-")
    segs = [{"from": a, "to": b, "carrier": carrier} for a, b in itertools.pairwise(codes)]
    return _make_itinerary(segs, origin=origin or codes[0])


def _check(rule_cls, itin):
    return rule_cls().check(itin, build_context(itin))


def _hawaii_results(route, origin=None, carrier="AA"):
    return _check(HawaiiAlaskaRule, _route(route, origin, carrier))


def test_citations_use_filing_paragraphs():
    assert HawaiiAlaskaRule.rule_reference == "Rule 3015 4(b), 4(k)"
    assert TranscontinentalUSRule.rule_reference == "Rule 3015 4(k)"
    assert TranscontinentalAURule.rule_reference == "Rule 3015 4(l)"
    assert ImplicitAsiaRule.rule_reference == "Rule 3015 0"


class TestHawaiiAlaska:
    def test_v3_passes(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        assert all(r.passed for r in _check(HawaiiAlaskaRule, itin))

    def test_hawaii_backtrack_fails(self):
        results = _hawaii_results("LAX-HNL-LAX-HNL")
        assert any(not r.passed for r in results)

    def test_hawaii_reentry_fixture_still_fails(self, hawaii_backtrack_itinerary):
        """SYD-HNL-SFO-HNL: Hawaii -> mainland -> Hawaii is backtracking."""
        itin = Itinerary(**hawaii_backtrack_itinerary)
        results = _check(HawaiiAlaskaRule, itin)
        failed = [r for r in results if not r.passed]
        assert len(failed) == 1
        assert "HNL-SFO-HNL" in failed[0].message
        assert "backtracking" in failed[0].message


class TestHawaiiBacktracking:
    """Rule 3015 4(b): "Backtracking between Hawaii and other points in North
    America is not permitted." """

    def test_mainland_hawaii_mainland_fails(self):
        results = _hawaii_results("LAX-HNL-SFO")
        assert any(not r.passed and "backtracking" in r.message for r in results)

    def test_side_trip_with_interisland_hop_fails(self):
        results = _hawaii_results("LAX-HNL-OGG-SFO")
        failures = [r for r in results if not r.passed]
        assert len(failures) == 1
        assert "LAX-HNL-OGG-SFO" in failures[0].message
        assert failures[0].segments_involved == [0, 1, 2]

    def test_full_rtw_with_hawaii_side_trip_fails(self):
        results = _hawaii_results("LHR-JFK-LAX-HNL-SFO-NRT-HKG-LHR")
        failures = [r for r in results if not r.passed]
        assert len(failures) == 1
        assert failures[0].segments_involved == [2, 3]

    def test_canada_or_alaska_side_trip_fails(self):
        assert any(not r.passed for r in _hawaii_results("YVR-HNL-ANC"))

    def test_hawaii_origin_mainland_and_back_fails(self):
        """HNL -> SFO -> HNL goes back to Hawaii: backtracking (missed before)."""
        results = _hawaii_results("HNL-SFO-HNL-NRT")
        assert any(not r.passed and "HNL-SFO-HNL" in r.message for r in results)

    def test_hawaii_origin_round_the_world_passes(self):
        results = _hawaii_results("HNL-LAX-JFK-LHR-NRT-HNL")
        assert all(r.passed for r in results)

    def test_asia_to_hawaii_to_mainland_passes(self):
        assert all(r.passed for r in _hawaii_results("NRT-HNL-LAX"))

    def test_mainland_to_hawaii_to_asia_passes(self):
        assert all(r.passed for r in _hawaii_results("LAX-HNL-NRT"))

    def test_na_origin_home_via_hawaii_passes(self):
        # Starts in North America, returns home via Hawaii: the first and last
        # mainland stops are separated by other continents, not a backtrack.
        assert all(r.passed for r in _hawaii_results("LAX-LHR-DOH-HKG-NRT-HNL-LAX"))

    def test_interisland_within_transpacific_passes(self):
        assert all(r.passed for r in _hawaii_results("NRT-HNL-OGG-LAX"))

    def test_hawaii_airports_from_state_data(self):
        """Every Hawaii airport counts, not just a hand-picked list."""
        assert in_hawaii("MUE") and in_hawaii("HNM") and in_hawaii("HNL")
        assert not in_hawaii("LAX") and not in_hawaii("ANC") and not in_hawaii("NRT")
        results = _hawaii_results("LAX-MUE-SFO")
        assert any(not r.passed for r in results)

    def test_backtrack_by_surface_fails(self):
        """Surface sectors are travel too."""
        itin = _make_itinerary(
            [
                {"from": "LAX", "to": "HNL", "carrier": "AA"},
                {"from": "HNL", "to": "SFO", "type": "surface"},
            ],
            origin="LAX",
        )
        assert any(not r.passed for r in _check(HawaiiAlaskaRule, itin))


class TestTranscontinentalUS:
    """Rule 3015 4(k): one flight between a column A state and a column B state."""

    def test_v3_passes(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        assert all(r.passed for r in _check(TranscontinentalUSRule, itin))

    def test_two_transcon_fails(self):
        results = _check(TranscontinentalUSRule, _route("JFK-LAX-JFK"))
        assert any(not r.passed for r in results)

    def test_columns_match_filing(self):
        assert TRANSCON_COLUMN_A == {"Arizona", "California", "Nevada", "Oregon", "Washington"}
        assert len(TRANSCON_COLUMN_B) == 17  # 16 states + Washington DC
        assert {"Kentucky", "District of Columbia", "Michigan"} <= TRANSCON_COLUMN_B

    def test_every_airport_classified_by_state(self):
        """Airports the old hand-picked lists missed are now classified."""
        assert is_us_transcontinental("PSP", "SAV")  # California - Georgia
        assert is_us_transcontinental("HPN", "GEG")  # New York - Washington
        assert is_us_transcontinental("SEA", "DCA")  # Washington - DC
        assert is_us_transcontinental("PHX", "SDF")  # Arizona - Kentucky

    def test_outside_both_columns_not_counted(self):
        assert not is_us_transcontinental("LAX", "DFW")  # Texas
        assert not is_us_transcontinental("DFW", "JFK")
        assert not is_us_transcontinental("SEA", "ORD")  # Illinois
        assert not is_us_transcontinental("JFK", "MIA")  # B - B
        assert not is_us_transcontinental("LAX", "SEA")  # A - A
        assert not is_us_transcontinental("HNL", "JFK")  # Hawaii is in neither column
        assert not is_us_transcontinental("ANC", "JFK")  # nor is Alaska
        assert not is_us_transcontinental("YVR", "YYZ")  # Canada has no columns

    def test_unlisted_airports_counted(self):
        results = _check(TranscontinentalUSRule, _route("LHR-JFK-LAX-PSP-SAV-LAX-HND"))
        failed = [r for r in results if not r.passed]
        assert len(failed) == 1
        assert failed[0].segments_involved == [1, 3, 4]
        assert "3 transcontinental" in failed[0].message

    def test_via_texas_passes(self):
        results = _check(TranscontinentalUSRule, _route("LAX-DFW-JFK-LAX"))
        assert all(r.passed for r in results)

    def test_surface_not_counted(self):
        itin = _make_itinerary(
            [
                {"from": "JFK", "to": "LAX", "carrier": "AA"},
                {"from": "LAX", "to": "BOS", "type": "surface"},
            ],
            origin="JFK",
        )
        assert all(r.passed for r in _check(TranscontinentalUSRule, itin))


class TestAlaskaFlightLimits:
    """Rule 3015 4(k): "only one flight to State of Alaska and one flight from
    State of Alaska permitted." """

    def test_one_to_one_from_alaska_passes(self):
        assert all(r.passed for r in _hawaii_results("SEA-ANC-SEA"))

    def test_flights_within_alaska_not_counted(self):
        """SEA-ANC-FAI-SEA: ANC-FAI is inside the state, neither to nor from it."""
        results = _hawaii_results("SEA-ANC-FAI-SEA")
        assert all(r.passed for r in results)
        assert "1/1 in, 1/1 out" in results[0].message

    def test_milk_run_passes(self):
        """SEA-KTN-WRG-PSG-JNU then JNU-SEA: one flight in, one out."""
        assert all(r.passed for r in _hawaii_results("SEA-KTN-WRG-PSG-JNU-SEA", carrier="AS"))

    def test_two_flights_to_alaska_fails(self):
        results = _hawaii_results("SEA-ANC-SEA-FAI-SEA")
        failed = [r for r in results if not r.passed]
        assert any("2 flights TO Alaska" in r.message for r in failed)
        assert any("2 flights FROM Alaska" in r.message for r in failed)

    def test_two_flights_from_alaska_fails(self):
        results = _hawaii_results("SEA-ANC-SEA-ANC-LAX")
        assert any(not r.passed and "FROM Alaska" in r.message for r in results)

    def test_every_alaska_airport_counts(self):
        """BET, OME, ADQ were not on the old five-airport list."""
        assert in_alaska("BET") and in_alaska("OME") and in_alaska("ADQ")
        results = _hawaii_results("SEA-ANC-SEA-ADQ")
        assert any(not r.passed and "2 flights TO Alaska" in r.message for r in results)

    def test_no_alaska_segments_passes(self):
        assert all(r.passed for r in _hawaii_results("JFK-LAX-JFK"))

    def test_surface_to_alaska_not_counted(self):
        segs = [
            {"from": "SEA", "to": "ANC", "type": "surface"},  # not a flight
            {"from": "ANC", "to": "SEA", "carrier": "AS"},
        ]
        itin = _make_itinerary(segs, origin="SEA")
        assert all(r.passed for r in _check(HawaiiAlaskaRule, itin))


class TestImplicitAsiaReporting:
    """ImplicitAsiaRule reports what the validator context decided (0)."""

    def test_surface_sector_reported(self):
        segs = [
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "SYD", "carrier": "CX"},
            {"from": "SYD", "to": "LHR", "type": "surface"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        ctx = build_context(itin)
        results = ImplicitAsiaRule().check(itin, ctx)
        assert results[0].severity == Severity.INFO
        assert "SYD-LHR (surface)" in results[0].message
        assert results[0].segments_involved == [2]

    def test_agrees_with_context(self):
        itin = _route("LHR-DOH-SYD-LAX-LHR", carrier="QR")
        ctx = build_context(itin)
        results = ImplicitAsiaRule().check(itin, ctx)
        assert bool(ctx.implicit_continents) == (results[0].severity == Severity.INFO)
        assert "DOH-SYD" in results[0].message
