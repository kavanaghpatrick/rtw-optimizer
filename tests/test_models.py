"""Tests for RTW domain models."""

import pytest
from pydantic import ValidationError

from rtw.models import (
    TicketType,
    SegmentType,
    Continent,
    TariffConference,
    NTPMethod,
    Severity,
    CONTINENT_TO_TC,
    Ticket,
    Segment,
    Itinerary,
    RuleResult,
    ValidationReport,
    NTPEstimate,
    CostEstimate,
    SegmentValue,
)


# --- Ticket Tests ---


class TestTicket:
    def test_origin_uppercase(self):
        t = Ticket(type="DONE4", cabin="business", origin="cai")
        assert t.origin == "CAI"

    def test_invalid_origin_length(self):
        with pytest.raises(ValidationError):
            Ticket(type="DONE4", cabin="business", origin="CA")

    def test_invalid_origin_too_long(self):
        with pytest.raises(ValidationError):
            Ticket(type="DONE4", cabin="business", origin="CAIR")

    def test_passengers_range(self):
        t = Ticket(type="DONE4", cabin="business", origin="CAI", passengers=9)
        assert t.passengers == 9
        with pytest.raises(ValidationError):
            Ticket(type="DONE4", cabin="business", origin="CAI", passengers=0)
        with pytest.raises(ValidationError):
            Ticket(type="DONE4", cabin="business", origin="CAI", passengers=10)

    def test_num_continents(self):
        assert Ticket(type="DONE3", cabin="business", origin="CAI").num_continents == 3
        assert Ticket(type="DONE4", cabin="business", origin="CAI").num_continents == 4
        assert Ticket(type="DONE5", cabin="business", origin="CAI").num_continents == 5
        assert Ticket(type="DONE6", cabin="business", origin="CAI").num_continents == 6

    def test_fare_prefix(self):
        assert Ticket(type="DONE4", cabin="business", origin="CAI").fare_prefix == "D"
        assert Ticket(type="LONE4", cabin="economy", origin="CAI").fare_prefix == "L"
        assert Ticket(type="AONE4", cabin="first", origin="CAI").fare_prefix == "A"

    def test_fare_basis(self):
        """fare_basis equals the ticket type verbatim (the filed OWE fare basis)."""
        assert Ticket(type="DONE4", cabin="business", origin="CAI").fare_basis == "DONE4"
        assert Ticket(type="AONE3", cabin="first", origin="CAI").fare_basis == "AONE3"
        assert Ticket(type="LONE5", cabin="economy", origin="OSL").fare_basis == "LONE5"

    def test_plating_carrier_uppercase(self):
        t = Ticket(type="DONE4", cabin="business", origin="CAI", plating_carrier="aa")
        assert t.plating_carrier == "AA"


class TestFareBasisAndCabin:
    """Rule 3015 0 fare basis table and 18(a): the fare basis letter is the class
    purchased (A = First, D and I = Business, L = Economy)."""

    def test_ione3_is_a_valid_ticket_type(self):
        """0: '3 ... IONE3* /DONE3'; 18(a): 'Business IONE3/DONE*'."""
        t = Ticket(type="IONE3", cabin="business", origin="DEL")
        assert t.type == TicketType.IONE3
        assert t.num_continents == 3
        assert t.fare_prefix == "I"
        assert t.fare_basis == "IONE3"

    def test_only_ione3_exists_for_the_i_letter(self):
        """IONE3 is filed for 3 continents only; there is no IONE4."""
        assert [t.value for t in TicketType if t.value.startswith("I")] == ["IONE3"]
        with pytest.raises(ValidationError):
            Ticket(type="IONE4", origin="DEL")

    @pytest.mark.parametrize(
        "fare,cabin",
        [
            ("AONE3", "first"),
            ("AONE6", "first"),
            ("DONE3", "business"),
            ("DONE5", "business"),
            ("IONE3", "business"),
            ("LONE4", "economy"),
            ("LONE6", "economy"),
        ],
    )
    def test_cabin_derived_from_fare_when_absent(self, fare, cabin):
        assert Ticket(type=fare, origin="LHR").cabin.value == cabin
        assert Ticket(type=fare, cabin=None, origin="LHR").cabin.value == cabin
        assert Ticket(type=fare, cabin=cabin, origin="LHR").cabin.value == cabin

    @pytest.mark.parametrize(
        "fare,cabin",
        [
            ("LONE4", "business"),  # economy fare booked as business D
            ("LONE3", "first"),
            ("AONE4", "business"),  # first fare booked as business D
            ("DONE4", "economy"),
            ("IONE3", "first"),
            ("IONE3", "economy"),
        ],
    )
    def test_conflicting_cabin_is_rejected(self, fare, cabin):
        with pytest.raises(ValidationError, match=f"conflicts with fare basis {fare}"):
            Ticket(type=fare, cabin=cabin, origin="LHR")

    def test_conflict_message_names_the_right_cabin_and_clause(self):
        with pytest.raises(ValidationError) as exc:
            Itinerary.model_validate(
                {
                    "ticket": {"type": "LONE4", "cabin": "business", "origin": "LHR"},
                    "segments": [{"from": "LHR", "to": "JFK", "carrier": "BA"}],
                }
            )
        msg = str(exc.value)
        assert "LONE4 is an economy fare" in msg
        assert "Rule 3015 0 and 18(a)" in msg

    def test_type_and_cabin_case_insensitive(self):
        t = Ticket(type="lone4", cabin="Economy", origin="lhr")
        assert t.type == TicketType.LONE4
        assert t.cabin.value == "economy"

    def test_ticket_type_properties(self):
        expected_column = {"A": "first", "D": "business", "I": "ione3", "L": "economy"}
        for t in TicketType:
            assert t.continents == int(t.value[-1])
            assert t.booking_code_column == expected_column[t.value[0]]
        assert len(TicketType) == 13  # 4 AONE + 4 DONE + IONE3 + 4 LONE

    def test_with_continents_keeps_the_class(self):
        assert TicketType.AONE4.with_continents(5) == TicketType.AONE5
        assert TicketType.LONE6.with_continents(3) == TicketType.LONE3
        assert TicketType.DONE3.with_continents(3) == TicketType.DONE3
        # IONE3 is filed for 3 continents only; other counts are DONE.
        assert TicketType.IONE3.with_continents(3) == TicketType.IONE3
        assert TicketType.IONE3.with_continents(4) == TicketType.DONE4
        assert TicketType.DONE4.with_continents(7) is None
        assert TicketType.AONE3.with_continents(2) is None

    def test_unknown_fare_basis_still_reports_the_type(self):
        with pytest.raises(ValidationError, match="type"):
            Ticket(type="XONE4", origin="LHR")


# --- Segment Tests ---


class TestSegment:
    def test_from_alias(self):
        s = Segment(**{"from": "CAI", "to": "AMM", "carrier": "RJ"})
        assert s.from_airport == "CAI"
        assert s.to_airport == "AMM"

    def test_carrier_uppercase(self):
        s = Segment(**{"from": "CAI", "to": "AMM", "carrier": "rj"})
        assert s.carrier == "RJ"

    def test_airports_uppercase(self):
        s = Segment(**{"from": "cai", "to": "amm"})
        assert s.from_airport == "CAI"
        assert s.to_airport == "AMM"

    def test_surface_properties(self):
        s = Segment(**{"from": "JFK", "to": "MCO", "type": "surface"})
        assert s.is_surface is True
        assert s.is_flown is False
        assert s.is_stopover is False

    def test_stopover_properties(self):
        s = Segment(**{"from": "CAI", "to": "AMM", "carrier": "RJ", "type": "stopover"})
        assert s.is_stopover is True
        assert s.is_flown is True
        assert s.is_surface is False

    def test_transit_properties(self):
        s = Segment(**{"from": "HKG", "to": "SIN", "carrier": "CX", "type": "transit"})
        assert s.is_stopover is False
        assert s.is_flown is True

    def test_default_type_is_stopover(self):
        s = Segment(**{"from": "CAI", "to": "AMM"})
        assert s.type == SegmentType.STOPOVER

    def test_via_default_none(self):
        s = Segment(**{"from": "SYD", "to": "LHR", "carrier": "QF"})
        assert s.via is None
        assert s.has_via is False
        assert s.via_airports == []

    def test_via_string_normalized(self):
        s = Segment(**{"from": "SYD", "to": "LHR", "carrier": "QF", "via": "sin"})
        assert s.via == ["SIN"]
        assert s.has_via is True
        assert s.via_airports == ["SIN"]

    def test_via_list_normalized(self):
        s = Segment(**{"from": "DOH", "to": "ADL", "carrier": "QR", "via": ["sin", "kul"]})
        assert s.via == ["SIN", "KUL"]
        assert s.has_via is True
        assert s.via_airports == ["SIN", "KUL"]

    def test_via_empty_list(self):
        s = Segment(**{"from": "SYD", "to": "LHR", "carrier": "QF", "via": []})
        assert s.has_via is False
        assert s.via_airports == []

    def test_via_preserved_in_model_dump(self):
        s = Segment(**{"from": "SYD", "to": "LHR", "carrier": "QF", "via": "sin"})
        d = s.model_dump(mode="json")
        assert d["via"] == ["SIN"]


# --- Itinerary Tests ---


class TestItinerary:
    def test_min_one_segment(self):
        t = Ticket(type="DONE4", cabin="business", origin="CAI")
        s = Segment(**{"from": "CAI", "to": "AMM", "carrier": "RJ"})
        itin = Itinerary(ticket=t, segments=[s])
        assert len(itin.segments) == 1

    def test_empty_segments_rejected(self):
        t = Ticket(type="DONE4", cabin="business", origin="CAI")
        with pytest.raises(ValidationError):
            Itinerary(ticket=t, segments=[])

    def test_flown_segments_excludes_surface(self):
        t = Ticket(type="DONE4", cabin="business", origin="CAI")
        segments = [
            Segment(**{"from": "CAI", "to": "AMM", "carrier": "RJ", "type": "stopover"}),
            Segment(**{"from": "JFK", "to": "MCO", "type": "surface"}),
            Segment(**{"from": "MCO", "to": "MIA", "carrier": "AA", "type": "transit"}),
        ]
        itin = Itinerary(ticket=t, segments=segments)
        assert len(itin.segments) == 3
        assert len(itin.flown_segments) == 2
        assert len(itin.surface_segments) == 1
        assert len(itin.stopovers) == 1

    def _itin(self, segments, origin="LHR"):
        return Itinerary.model_validate(
            {"ticket": {"type": "DONE4", "origin": origin}, "segments": segments}
        )

    def test_last_leg_default_type_is_not_a_stopover(self):
        """Rule 3015 8: the arrival at the end of the journey is not a stopover,
        even when the last leg has no type (default stopover)."""
        itin = self._itin(
            [
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "LHR", "carrier": "BA"},
            ]
        )
        assert itin.journey_end_index == 1
        assert [s.to_airport for s in itin.stopovers] == ["JFK"]
        # The YAML label itself is kept as written.
        assert itin.segments[-1].type == SegmentType.STOPOVER

    def test_last_leg_typed_stopover_not_counted(self):
        itin = self._itin(
            [
                {"from": "LHR", "to": "JFK", "carrier": "BA", "type": "stopover"},
                {"from": "JFK", "to": "LAX", "carrier": "AA", "type": "stopover"},
                {"from": "LAX", "to": "LHR", "carrier": "BA", "type": "stopover"},
            ]
        )
        assert [s.to_airport for s in itin.stopovers] == ["JFK", "LAX"]

    def test_trailing_surface_sector_ends_journey_at_last_flight(self):
        """An open jaw counts the same with or without its origin-destination
        surface sector (Rule 3015 4(c)): the last flight's arrival ends the
        journey and is not a stopover."""
        with_surface = self._itin(
            [
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "MAN", "carrier": "AA"},
                {"from": "MAN", "to": "LHR", "type": "surface"},
            ]
        )
        open_jaw = self._itin(
            [
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "MAN", "carrier": "AA"},
            ]
        )
        assert with_surface.journey_end_index == 1
        assert open_jaw.journey_end_index == 1
        assert [s.to_airport for s in with_surface.stopovers] == ["JFK"]
        assert [s.to_airport for s in open_jaw.stopovers] == ["JFK"]

    def test_v3_fixture_loads(self, v3_itinerary):
        """Test that the V3 fixture YAML can be parsed into models."""
        itin = Itinerary(**v3_itinerary)
        assert itin.ticket.type == TicketType.DONE4
        assert itin.ticket.origin == "CAI"
        assert len(itin.segments) == 16
        assert len(itin.surface_segments) == 1
        assert len(itin.flown_segments) == 15


# --- Enum Tests ---


class TestEnums:
    def test_ticket_type_values(self):
        assert TicketType.DONE4.value == "DONE4"
        assert TicketType.LONE5.value == "LONE5"
        assert TicketType.IONE3.value == "IONE3"

    def test_continent_to_tc(self):
        assert CONTINENT_TO_TC[Continent.EU_ME] == TariffConference.TC2
        assert CONTINENT_TO_TC[Continent.ASIA] == TariffConference.TC3
        assert CONTINENT_TO_TC[Continent.N_AMERICA] == TariffConference.TC1


# --- Result Model Tests ---


class TestResults:
    def test_rule_result_construction(self):
        r = RuleResult(
            rule_id="segment_count",
            rule_name="Segment Count",
            passed=True,
            message="OK",
        )
        assert r.passed is True
        assert r.severity == Severity.VIOLATION

    def test_validation_report_passed(self):
        t = Ticket(type="DONE4", cabin="business", origin="CAI")
        s = Segment(**{"from": "CAI", "to": "AMM", "carrier": "RJ"})
        itin = Itinerary(ticket=t, segments=[s])
        report = ValidationReport(
            itinerary=itin,
            results=[
                RuleResult(rule_id="r1", rule_name="R1", passed=True, message="OK"),
                RuleResult(rule_id="r2", rule_name="R2", passed=True, message="OK"),
            ],
        )
        assert report.passed is True
        assert report.violation_count == 0

    def test_validation_report_failed(self):
        t = Ticket(type="DONE4", cabin="business", origin="CAI")
        s = Segment(**{"from": "CAI", "to": "AMM", "carrier": "RJ"})
        itin = Itinerary(ticket=t, segments=[s])
        report = ValidationReport(
            itinerary=itin,
            results=[
                RuleResult(rule_id="r1", rule_name="R1", passed=True, message="OK"),
                RuleResult(
                    rule_id="r2",
                    rule_name="R2",
                    passed=False,
                    message="Failed",
                    severity=Severity.VIOLATION,
                ),
            ],
        )
        assert report.passed is False
        assert report.violation_count == 1

    def test_warning_does_not_fail_report(self):
        t = Ticket(type="DONE4", cabin="business", origin="CAI")
        s = Segment(**{"from": "CAI", "to": "AMM", "carrier": "RJ"})
        itin = Itinerary(ticket=t, segments=[s])
        report = ValidationReport(
            itinerary=itin,
            results=[
                RuleResult(rule_id="r1", rule_name="R1", passed=True, message="OK"),
                RuleResult(
                    rule_id="r2",
                    rule_name="R2",
                    passed=False,
                    message="Warn",
                    severity=Severity.WARNING,
                ),
            ],
        )
        assert report.passed is True  # Warnings don't cause failure
        assert report.warning_count == 1

    def test_ntp_estimate(self):
        n = NTPEstimate(
            segment_index=0,
            route="DOH-NRT",
            carrier="QR",
            distance_miles=5183,
            method=NTPMethod.DISTANCE,
            rate=50,
            estimated_ntp=2592,
            confidence="calculated",
        )
        assert n.estimated_ntp == 2592

    def test_cost_estimate(self):
        c = CostEstimate(
            origin="CAI",
            ticket_type=TicketType.DONE4,
            base_fare_usd=4000,
            total_yq_usd=1800,
            total_per_person_usd=5800,
            total_all_pax_usd=11600,
            passengers=2,
            plating_carrier="AA",
        )
        assert c.total_all_pax_usd == 11600

    def test_segment_value(self):
        sv = SegmentValue(
            segment_index=2,
            route="DOH-NRT",
            carrier="QR",
            estimated_j_cost_usd=3000,
            verdict="Excellent",
        )
        assert sv.verdict == "Excellent"
