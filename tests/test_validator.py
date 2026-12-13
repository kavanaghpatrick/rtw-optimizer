"""Integration tests for the RTW Validator — runs ALL rules against fixtures."""

import pytest

from rtw.models import (
    Continent,
    Itinerary,
    RuleResult,
    Segment,
    Severity,
    TariffConference,
    Ticket,
    ValidationReport,
)
from rtw.rules.base import get_registered_rules
from rtw.validator import Validator, build_context

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _build_itinerary(raw: dict) -> Itinerary:
    """Build an Itinerary model from raw YAML dict."""
    return Itinerary(**raw)


def _make_minimal_valid_itinerary() -> Itinerary:
    """A clearly INVALID itinerary for negative-testing (too few segments, etc.)."""
    return Itinerary(
        ticket=Ticket(type="DONE4", cabin="business", origin="CAI"),
        segments=[
            Segment(**{"from": "CAI", "to": "LHR", "carrier": "BA", "type": "stopover"}),
            Segment(**{"from": "LHR", "to": "CAI", "carrier": "BA", "type": "final"}),
        ],
    )


def _make_bad_direction_itinerary() -> Itinerary:
    """An itinerary that backtracks (TC reversal) to trigger direction violation."""
    return Itinerary(
        ticket=Ticket(type="DONE4", cabin="business", origin="LHR"),
        segments=[
            # LHR -> NRT (TC2 -> TC3)
            Segment(**{"from": "LHR", "to": "NRT", "carrier": "BA", "type": "stopover"}),
            # NRT -> SYD (TC3 -> TC3, within zone)
            Segment(**{"from": "NRT", "to": "SYD", "carrier": "QF", "type": "stopover"}),
            # SYD -> SFO (TC3 -> TC1)
            Segment(**{"from": "SYD", "to": "SFO", "carrier": "QF", "type": "stopover"}),
            # SFO -> NRT (TC1 -> TC3) — REVERSAL!
            Segment(**{"from": "SFO", "to": "NRT", "carrier": "AA", "type": "stopover"}),
            # NRT -> LHR (TC3 -> TC2)
            Segment(**{"from": "NRT", "to": "LHR", "carrier": "BA", "type": "final"}),
        ],
    )


# ---------------------------------------------------------------------------
# Test: rule discovery
# ---------------------------------------------------------------------------


class TestRuleDiscovery:
    """Verify rule auto-discovery picks up all registered rules."""

    def test_all_rules_registered(self):
        """Validator imports trigger registration of all rule classes."""
        Validator()  # triggers rule registration via imports
        rules = get_registered_rules()
        # We expect at least 15 rules across all modules
        assert len(rules) >= 15, (
            f"Expected >=15 registered rules, got {len(rules)}: "
            f"{[r.rule_id for r in (r() for r in rules)]}"
        )

    def test_each_rule_has_required_attrs(self):
        """Every registered rule class must have rule_id, rule_name, rule_reference."""
        Validator()  # triggers rule registration via imports
        for rule_cls in get_registered_rules():
            rule = rule_cls()
            assert hasattr(rule, "rule_id"), f"{rule_cls.__name__} missing rule_id"
            assert hasattr(rule, "rule_name"), f"{rule_cls.__name__} missing rule_name"
            assert hasattr(rule, "rule_reference"), f"{rule_cls.__name__} missing rule_reference"
            assert callable(getattr(rule, "check", None)), f"{rule_cls.__name__} missing check()"

    def test_no_duplicate_rule_ids(self):
        """No two rules should share the same rule_id."""
        Validator()  # triggers rule registration via imports
        ids = [r().rule_id for r in get_registered_rules()]
        assert len(ids) == len(set(ids)), (
            f"Duplicate rule_ids: {[x for x in ids if ids.count(x) > 1]}"
        )


# ---------------------------------------------------------------------------
# Test: V3 fixture passes all rules
# ---------------------------------------------------------------------------


class TestV3Integration:
    """The V3 reference routing must pass all rules (no violations)."""

    def test_v3_passes_validation(self, v3_itinerary):
        """V3 fixture should produce zero violations."""
        itin = _build_itinerary(v3_itinerary)
        validator = Validator()
        report = validator.validate(itin)

        violations = report.violations
        if violations:
            details = "\n".join(f"  [{v.rule_id}] {v.message}" for v in violations)
            pytest.fail(f"V3 fixture has {len(violations)} violation(s):\n{details}")

        assert report.passed is True

    def test_v3_has_no_violations(self, v3_itinerary):
        """V3 has no violations; origin continent stopovers are at the 2/2 limit."""
        itin = _build_itinerary(v3_itinerary)
        validator = Validator()
        report = validator.validate(itin)

        assert report.violation_count == 0
        origin = [r for r in report.results if r.rule_id == "origin_continent_stopovers"]
        assert origin and all(r.passed for r in origin)

    def test_v3_segment_count(self, v3_itinerary):
        """V3 has 16 segments and no airport changes — exactly at the maximum."""
        itin = _build_itinerary(v3_itinerary)
        assert len(itin.segments) == 16
        ctx = build_context(itin)
        assert ctx.implicit_surface_count == 0
        report = Validator().validate(itin)
        seg = [r for r in report.results if r.rule_id == "segment_count"]
        assert seg and all(r.passed for r in seg)
        assert seg[0].message == "16 segments (limit: 16)."

    def test_v3_same_city_gaps_count_as_18(self, v3_same_city_itinerary):
        """16 listed + NRT->HND + TSA->TPE airport changes = 18 segments.

        Rule 3015 4(h) counts "surface segments between any 2 airports" toward
        the 16, but caps only "free flight segments" per continent, so the two
        airport changes do not count toward Asia's limit of 4.
        """
        itin = _build_itinerary(v3_same_city_itinerary)
        report = Validator().validate(itin)
        seg = [r for r in report.results if r.rule_id == "segment_count"]
        assert len(seg) == 1
        assert not seg[0].passed
        assert seg[0].severity == Severity.VIOLATION
        assert seg[0].message.startswith(
            "16 listed + 2 unlisted surface segments "
            "(NRT->HND airport change, TSA->TPE airport change) = 18 segments"
        )
        asia = [
            r for r in report.results
            if r.rule_id == "per_continent_limit" and r.message.startswith("Asia")
        ]
        assert len(asia) == 1 and asia[0].passed
        assert asia[0].message == "Asia: 3/4 flights within the continent."

    def test_v3_context_build(self, v3_itinerary):
        """build_context produces correct data for V3."""
        itin = _build_itinerary(v3_itinerary)
        ctx = build_context(itin)

        # Origin is CAI = EU_ME
        from rtw.models import Continent, TariffConference

        assert ctx.origin_continent == Continent.EU_ME
        assert ctx.origin_tc == TariffConference.TC2

        # Should visit 4 continents for DONE4
        assert len(ctx.continents_visited) == 4

        # Flies NRT in/out and TPE in/out: no same-city airport changes
        assert len(ctx.same_city_pairs) == 0

    def test_v3_all_rule_ids_present(self, v3_itinerary):
        """Every registered rule should produce at least one result."""
        itin = _build_itinerary(v3_itinerary)
        validator = Validator()
        report = validator.validate(itin)

        result_rule_ids = {r.rule_id for r in report.results}
        registered_rule_ids = {r().rule_id for r in get_registered_rules()}

        missing = registered_rule_ids - result_rule_ids
        assert not missing, f"Rules produced no results: {missing}"


# ---------------------------------------------------------------------------
# Test: clearly invalid itinerary
# ---------------------------------------------------------------------------


class TestInvalidItinerary:
    """An invalid itinerary should trigger specific violations."""

    def test_too_few_segments(self):
        """Only 2 segments — must violate segment_count."""
        itin = _make_minimal_valid_itinerary()
        validator = Validator()
        report = validator.validate(itin)

        assert report.passed is False
        violation_ids = {v.rule_id for v in report.violations}
        assert "segment_count" in violation_ids

    def test_missing_ocean_crossings(self):
        """LHR->CAI has no Pacific/Atlantic ocean crossing."""
        itin = _make_minimal_valid_itinerary()
        validator = Validator()
        report = validator.validate(itin)

        violation_ids = {v.rule_id for v in report.violations}
        assert "ocean_crossings" in violation_ids

    def test_direction_reversal(self):
        """Backtracking itinerary should trigger direction_of_travel violation."""
        itin = _make_bad_direction_itinerary()
        validator = Validator()
        report = validator.validate(itin)

        violation_ids = {v.rule_id for v in report.violations}
        assert "direction_of_travel" in violation_ids, (
            f"Expected direction_of_travel violation, got: {violation_ids}"
        )


# ---------------------------------------------------------------------------
# Test: full validate() flow
# ---------------------------------------------------------------------------


class TestValidateFlow:
    """End-to-end validate() returns a well-formed ValidationReport."""

    def test_report_structure(self, v3_itinerary):
        """validate() returns a ValidationReport with itinerary and results."""
        itin = _build_itinerary(v3_itinerary)
        validator = Validator()
        report = validator.validate(itin)

        assert isinstance(report, ValidationReport)
        assert report.itinerary is itin
        assert len(report.results) > 0

    def test_all_results_are_rule_results(self, v3_itinerary):
        """Every result is a RuleResult with correct fields."""
        itin = _build_itinerary(v3_itinerary)
        validator = Validator()
        report = validator.validate(itin)

        for r in report.results:
            assert isinstance(r, RuleResult)
            assert isinstance(r.rule_id, str) and len(r.rule_id) > 0
            assert isinstance(r.rule_name, str) and len(r.rule_name) > 0
            assert isinstance(r.passed, bool)
            assert isinstance(r.message, str) and len(r.message) > 0
            assert r.severity in (Severity.VIOLATION, Severity.WARNING, Severity.INFO)

    def test_validate_idempotent(self, v3_itinerary):
        """Running validate twice produces same result counts."""
        itin = _build_itinerary(v3_itinerary)
        validator = Validator()
        report1 = validator.validate(itin)
        report2 = validator.validate(itin)

        assert report1.violation_count == report2.violation_count
        assert report1.warning_count == report2.warning_count
        assert len(report1.results) == len(report2.results)

    def test_34000nm_cap_not_enforced(self, v3_itinerary):
        """Verify there is NO distance cap rule — oneworld Explorer has no 34,000nm limit."""
        itin = _build_itinerary(v3_itinerary)
        validator = Validator()
        report = validator.validate(itin)

        # No rule should reference a distance/mileage cap
        for r in report.results:
            assert "34,000" not in r.message, f"Rule {r.rule_id} mentions 34,000nm cap"
            assert "34000" not in r.message, f"Rule {r.rule_id} mentions 34000nm cap"
            assert "mileage cap" not in r.message.lower(), f"Rule {r.rule_id} mentions mileage cap"

        # No registered rule should have "distance_cap" or "mileage" in its rule_id
        all_ids = {r().rule_id for r in get_registered_rules()}
        assert "distance_cap" not in all_ids
        assert "mileage_cap" not in all_ids


# ---------------------------------------------------------------------------
# Test: shared counting context (Rule 3015 4(h), 4(c), 0, 8)
# ---------------------------------------------------------------------------


def _itin(segs, origin="LHR", ticket_type="DONE4"):
    return Itinerary(
        ticket=Ticket(type=ticket_type, cabin="business", origin=origin),
        segments=[Segment(**s) for s in segs],
    )


class TestJourneyLegs:
    def test_connected_round_trip_has_only_listed_legs(self, v3_itinerary):
        ctx = build_context(_build_itinerary(v3_itinerary))
        assert ctx.segment_total == 16
        assert all(leg.is_listed for leg in ctx.legs)
        assert ctx.od_surfaces == []
        # V3 lists one surface sector (JFK->MCO); it is a leg but not a flight
        surface = [leg for leg in ctx.legs if leg.is_surface]
        assert [leg.label for leg in surface] == ["JFK->MCO"]

    def test_unlisted_gap_is_a_surface_leg_in_order(self):
        itin = _itin([
            {"from": "LHR", "to": "JFK", "carrier": "BA"},
            {"from": "PHL", "to": "LAX", "carrier": "AA"},
            {"from": "LAX", "to": "NRT", "carrier": "JL"},
            {"from": "NRT", "to": "LHR", "carrier": "JL", "type": "final"},
        ])
        ctx = build_context(itin)
        assert [leg.label for leg in ctx.legs] == [
            "LHR->JFK", "JFK->PHL", "PHL->LAX", "LAX->NRT", "NRT->LHR",
        ]
        gap = ctx.legs[1]
        assert gap.is_surface and not gap.is_listed and gap.after_index == 0
        assert ctx.segment_total == 5 and ctx.implicit_surface_count == 1

    def test_unlisted_gap_keeps_direction_sequence(self):
        """An unlisted SYD->DXB move is TC3->TC2 travel; without it the
        sequence would lose TC2 and look like a reversal."""
        itin = _itin([
            {"from": "JFK", "to": "LAX", "carrier": "AA"},
            {"from": "LAX", "to": "SYD", "carrier": "QF"},
            {"from": "DXB", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "JFK", "carrier": "BA", "type": "final"},
        ], origin="JFK")
        ctx = build_context(itin)
        assert ctx.tc_sequence == [
            TariffConference.TC1, TariffConference.TC3,
            TariffConference.TC2, TariffConference.TC1,
        ]
        assert ctx.intercontinental_departures[Continent.SWP] == 1
        assert ctx.intercontinental_arrivals[Continent.EU_ME] == 1

    def test_listed_and_unlisted_surface_give_same_context(self):
        base = [
            {"from": "JFK", "to": "LAX", "carrier": "AA"},
            {"from": "LAX", "to": "SYD", "carrier": "QF"},
            {"from": "DXB", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "JFK", "carrier": "BA", "type": "final"},
        ]
        listed = base[:2] + [{"from": "SYD", "to": "DXB", "type": "surface"}] + base[2:]
        a = build_context(_itin(base, origin="JFK"))
        b = build_context(_itin(listed, origin="JFK"))
        for name in ("segment_total", "tc_sequence", "continents_visited",
                     "segments_per_continent", "intercontinental_arrivals",
                     "intercontinental_departures"):
            assert getattr(a, name) == getattr(b, name), name


class TestStopoverContext:
    def test_last_arrival_is_never_a_stopover(self):
        itin = _itin([
            {"from": "LHR", "to": "NRT", "carrier": "JL", "type": "stopover"},
            {"from": "NRT", "to": "LAX", "carrier": "JL", "type": "stopover"},
            {"from": "LAX", "to": "LHR", "carrier": "BA", "type": "stopover"},
        ])
        ctx = build_context(itin)
        assert ctx.destination_index == 2
        assert ctx.stopover_indices == [0, 1]
        assert Continent.EU_ME not in ctx.stopovers_per_continent


class TestRuleModuleDiscovery:
    def test_every_rule_module_is_imported(self):
        import pkgutil
        import sys

        import rtw.rules

        Validator()
        for m in pkgutil.iter_modules(rtw.rules.__path__):
            assert f"rtw.rules.{m.name}" in sys.modules, m.name
