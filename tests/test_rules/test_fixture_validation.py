"""Parametrized tests for challenge and rule fixtures.

Each fixture was designed to test specific validation scenarios.
This file ensures they produce the expected rule results when run
through the full Validator.
"""

import yaml
import pytest
from pathlib import Path

from rtw.models import Itinerary, Severity
from rtw.validator import Validator

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


def _load(name: str) -> Itinerary:
    with open(FIXTURES_DIR / name) as f:
        data = yaml.safe_load(f)
    return Itinerary(**data)


def _results_by_rule(report, rule_id: str):
    """Return all results for a given rule_id."""
    return [r for r in report.results if r.rule_id == rule_id]


def _violations_by_rule(report, rule_id: str):
    """Return violation-severity failures for a given rule_id."""
    return [
        r
        for r in report.results
        if r.rule_id == rule_id and not r.passed and r.severity == Severity.VIOLATION
    ]


def _warnings_by_rule(report, rule_id: str):
    """Return warning-severity failures for a given rule_id."""
    return [
        r
        for r in report.results
        if r.rule_id == rule_id and not r.passed and r.severity == Severity.WARNING
    ]


def _infos_by_rule(report, rule_id: str):
    """Return INFO-severity results (passed=True) for a given rule_id."""
    return [
        r
        for r in report.results
        if r.rule_id == rule_id and r.passed and r.severity == Severity.INFO
    ]


@pytest.fixture(scope="module")
def validator():
    return Validator()


# ---------------------------------------------------------------------------
# Challenge Fixtures
# ---------------------------------------------------------------------------


class TestChallengeFixtures:
    """Tests for the 7 challenge fixtures."""

    def test_challenge_au_transcon_gauntlet(self, validator):
        """SYD origin, DONE4. The Rule 3015 4(l) Perth set (PER - BNE/CBR/CNS/SYD/MEL)
        is flown twice (SYD-PER, MEL-PER) -> VIOLATION.
        PER->DOH triggers implicit Asia (SWP->EU_ME, Rule 3015 0).
        Open jaw SYD->MEL (both AU) is permitted (Rule 3015 4(c)).
        """
        report = validator.validate(_load("challenge_au_transcon_gauntlet.yaml"))

        # 4(l): the Perth set is flown twice; only one flight per set
        au_violations = _violations_by_rule(report, "transcontinental_au")
        assert len(au_violations) >= 1
        assert any("Perth (PER - BNE/CBR/CNS/SYD/MEL)" in v.message for v in au_violations)

        # Implicit Asia detected (PER->DOH is SWP->EU_ME)
        asia_infos = _infos_by_rule(report, "implicit_asia")
        assert len(asia_infos) >= 1
        assert any("Asia" in r.message for r in asia_infos)

        # Open jaw SYD->MEL permitted: within the country of origin (4(c)a)
        return_results = _results_by_rule(report, "return_to_origin")
        assert return_results
        assert all(r.passed for r in return_results)

    def test_challenge_us_exception_stress(self, validator):
        """JFK origin, DONE4. Uses US exceptions throughout.
        JFK->LAX = US transcon (only 1, within limit).
        YYZ->JFK = CA->US exempt from intl arrival count.
        Should pass on country rules (US exception allows transit).
        """
        report = validator.validate(_load("challenge_us_exception_stress.yaml"))

        # US transcon: only 1 (JFK->LAX), should pass
        us_transcon = _results_by_rule(report, "transcontinental_us")
        assert all(r.passed for r in us_transcon)

        # Origin country intl limit: US-origin with CA exemption -> should pass
        intl_limit = _violations_by_rule(report, "origin_country_intl_limit")
        assert len(intl_limit) == 0

        # Never passes back through the point of origin (Rule 3015 4(d))
        assert _violations_by_rule(report, "via_origin") == []

        # Return to origin: JFK->JFK
        return_results = _results_by_rule(report, "return_to_origin")
        assert all(r.passed for r in return_results)

    def test_challenge_doh_double_count(self, validator):
        """CAI origin, DONE3. Explicit Asia visit via NRT, then SYD->DOH
        triggers implicit Asia. Asia should NOT be double-counted.
        NRT/HND = same-city group (Tokyo).
        No ocean crossings -> ocean_crossings fails (Rule 3015 4(a)).
        """
        report = validator.validate(_load("challenge_doh_double_count.yaml"))

        # Implicit Asia detected (SYD->DOH = SWP->EU_ME)
        asia_infos = _infos_by_rule(report, "implicit_asia")
        assert len(asia_infos) >= 1

        # Same-city resolution: NRT/HND = Tokyo
        same_city = _results_by_rule(report, "same_city_resolution")
        assert any("NRT" in r.message and "HND" in r.message for r in same_city)

        # Ocean crossings fail: no Atlantic or Pacific crossing at all
        ocean_violations = _violations_by_rule(report, "ocean_crossings")
        assert len(ocean_violations) >= 1

    def test_challenge_jq_s7_open_jaw(self, validator):
        """NBO origin, DONE4, plating_carrier=IB.
        S7 = ineligible carrier -> VIOLATION (Rule 3015 0, 4(j)).
        QF-marketed, JQ-operated flight is a permitted codeshare (4(j)), but
        IB stock cannot be used with it -> qf_jq_codeshare VIOLATION (Rule 3015 15).
        Open jaw NBO->JNB = within Africa -> permitted (4(c)).
        """
        report = validator.validate(_load("challenge_jq_s7_open_jaw.yaml"))

        # Overall should fail (S7 violation)
        assert not report.passed

        # S7 ineligible carrier violation
        carrier_violations = _violations_by_rule(report, "eligible_carriers")
        assert len(carrier_violations) >= 1
        assert any("S7" in v.message for v in carrier_violations)

        # Rule 3015 15: "IB/WY stock cannot be utilized" with JQ-operated QF
        jq_violations = _violations_by_rule(report, "qf_jq_codeshare")
        assert len(jq_violations) >= 1
        assert any("IB" in v.message for v in jq_violations)

        # Open jaw NBO->JNB permitted: within Africa (4(c)f)
        return_results = _results_by_rule(report, "return_to_origin")
        assert return_results
        assert all(r.passed for r in return_results)

        # Implicit Asia detected (MEL->DOH = SWP->EU_ME)
        asia_infos = _infos_by_rule(report, "implicit_asia")
        assert len(asia_infos) >= 1

    def test_challenge_uk_country_trap(self, validator):
        """LHR origin, DONE4. HKG->MAN and MAN->DOH are a second international
        arrival into and departure from the UK -> origin_country_intl_limit
        VIOLATION (Rule 3015 4(f): one of each for the country of origin).
        MAN is not the point of origin (London), so 4(d) is not broken.
        CDG->LGW final: LGW/LHR = same-city LON -> returns to origin.
        """
        report = validator.validate(_load("challenge_uk_country_trap.yaml"))

        intl_violations = _violations_by_rule(report, "origin_country_intl_limit")
        assert any("2 international departures" in v.message for v in intl_violations)
        assert any("2 international arrivals" in v.message for v in intl_violations)
        assert _violations_by_rule(report, "via_origin") == []

        # Returns to origin: LGW is same-city as LHR (LON group)
        return_results = _results_by_rule(report, "return_to_origin")
        assert all(r.passed for r in return_results)

    def test_challenge_transoceanic_surface(self, validator):
        """SYD origin, DONE4. Two transoceanic surface sectors:
        AKL->LAX (TC3->TC1) and JFK->LHR (TC1->TC2). Rule 3015 4(g) lets a
        South West Pacific origin use one, so two -> VIOLATION.
        IST->BKK (TC2->TC3) is not a 4(g) transoceanic sector.
        A transoceanic surface sector still counts as that ocean's crossing
        for 4(a), so ocean_crossings passes (one Pacific, one Atlantic).
        """
        report = validator.validate(_load("challenge_transoceanic_surface.yaml"))

        # 4(g): 2 detected, SWP origin allows at most 1 -> VIOLATION
        surface_violations = _violations_by_rule(report, "transoceanic_surface")
        assert len(surface_violations) >= 1
        assert any("2 transoceanic surface sectors" in v.message for v in surface_violations)

        # 4(a): the surface sectors are the Pacific and Atlantic crossings
        assert _violations_by_rule(report, "ocean_crossings") == []
        ocean = _results_by_rule(report, "ocean_crossings")
        assert any("Pacific crossing: 1" in r.message for r in ocean)
        assert any("Atlantic crossing: 1" in r.message for r in ocean)

    def test_challenge_maldives_edge(self, validator):
        """MLE origin, DONE4. Open jaw MLE->CMB = Maldives-Sri Lanka, a
        permitted origin-destination surface segment (Rule 3015 4(c)g) -> PASS.
        DOH->CMB = EU_ME->Asia, NOT EU_ME->SWP, so no implicit Asia trigger.
        """
        report = validator.validate(_load("challenge_maldives_edge.yaml"))

        # Open jaw MLE->CMB: Maldives - Sri Lanka -> permitted (4(c)g)
        return_results = _results_by_rule(report, "return_to_origin")
        assert return_results
        assert all(r.passed for r in return_results)

        # No implicit Asia: DOH->CMB is EU_ME->Asia, not EU_ME->SWP
        asia_results = _results_by_rule(report, "implicit_asia")
        # Should pass with "No implicit continent visits detected"
        assert all(r.passed for r in asia_results)
        # Should NOT have an INFO about SWP<->EU_ME flights
        asia_infos = _infos_by_rule(report, "implicit_asia")
        assert len(asia_infos) == 0


# ---------------------------------------------------------------------------
# Rule Fixtures
# ---------------------------------------------------------------------------


class TestRuleFixtures:
    """Tests for the 7 rule-specific fixtures."""

    def test_rule_4c_open_jaw(self, validator):
        """Open jaw LHR->CDG: UK-France is not one of the origin-destination
        surface segments Rule 3015 4(c) permits -> return_to_origin VIOLATION.
        """
        report = validator.validate(_load("rule_4c_open_jaw.yaml"))

        return_violations = _violations_by_rule(report, "return_to_origin")
        assert len(return_violations) >= 1
        assert any("LHR" in v.message and "CDG" in v.message for v in return_violations)

    def test_rule_4f_country_limit(self, validator):
        """LHR origin: 2 intl departures from UK (LHR->JFK + MAN->CDG) -> VIOLATION.
        Also 2 intl arrivals into UK (DOH->MAN + CDG->LHR) -> VIOLATION.
        """
        report = validator.validate(_load("rule_4f_country_limit.yaml"))

        intl_violations = _violations_by_rule(report, "origin_country_intl_limit")
        assert len(intl_violations) >= 1

        # Should have departure limit violation
        assert any("departure" in v.message.lower() for v in intl_violations)

        # Should have arrival limit violation
        assert any("arrival" in v.message.lower() for v in intl_violations)

    def test_rule_4f_us_transfer_pass(self, validator):
        """JFK-LHR-DOH-HKG-LAX(transit)-MEX-JFK: LAX is a US transfer without
        stopover, so 2 intl departures and 2 intl arrivals are permitted.
        """
        report = validator.validate(_load("rule_4f_us_transfer_pass.yaml"))

        assert _violations_by_rule(report, "origin_country_intl_limit") == []
        intl = _results_by_rule(report, "origin_country_intl_limit")
        assert any("2/2 departures" in r.message and "2/2 arrivals" in r.message for r in intl)

    def test_rule_4f_us_transfer_fail(self, validator):
        """Same route with LAX as a stopover: the US exception does not
        apply, so both limits stay at 1 -> VIOLATION.
        """
        report = validator.validate(_load("rule_4f_us_transfer_fail.yaml"))

        intl_violations = _violations_by_rule(report, "origin_country_intl_limit")
        assert any("departure" in v.message.lower() for v in intl_violations)
        assert any("arrival" in v.message.lower() for v in intl_violations)

    def test_rule_4i_surface_ban(self, validator):
        """LAX->LHR surface = TC1->TC2 = transoceanic surface sector.
        Non-SWP origin (CAI) -> no exception -> VIOLATION (Rule 3015 4(g)).
        The surface sector is still the Atlantic crossing for 4(a), so
        ocean_crossings passes; the problem is reported once, under 4(g).
        """
        report = validator.validate(_load("rule_4i_surface_ban.yaml"))

        surface_violations = _violations_by_rule(report, "transoceanic_surface")
        assert len(surface_violations) >= 1
        assert any("LAX" in v.message and "LHR" in v.message for v in surface_violations)

        assert _violations_by_rule(report, "ocean_crossings") == []
        ocean = _results_by_rule(report, "ocean_crossings")
        assert any("Atlantic crossing: 1" in r.message for r in ocean)

    def test_rule_4j_codeshare(self, validator):
        """SYD origin, plating_carrier=IB.
        JQ (operating_carrier) with QF marketing -> permitted codeshare (4(j)).
        IB plating + JQ-operated QF -> qf_jq_codeshare VIOLATION (Rule 3015 15).
        S7 = ineligible -> eligible_carriers VIOLATION (Rule 3015 0, 4(j)).
        """
        report = validator.validate(_load("rule_4j_codeshare.yaml"))

        # S7 violation
        carrier_violations = _violations_by_rule(report, "eligible_carriers")
        assert len(carrier_violations) >= 1
        assert any("S7" in v.message for v in carrier_violations)

        # Rule 3015 15: IB/WY stock cannot be used with JQ-operated QF flights
        jq_violations = _violations_by_rule(report, "qf_jq_codeshare")
        assert len(jq_violations) >= 1
        assert any("IB" in v.message for v in jq_violations)

    def test_rule_4l_au_transcon(self, validator):
        """SYD origin. SYD->PER + PER->MEL are two flights in the Rule 3015 4(l)
        set PER - BNE/CBR/CNS/SYD/MEL, which allows one -> VIOLATION.
        """
        report = validator.validate(_load("rule_4l_au_transcon.yaml"))

        au_violations = _violations_by_rule(report, "transcontinental_au")
        assert len(au_violations) >= 1
        assert any("Perth (PER - BNE/CBR/CNS/SYD/MEL)" in v.message for v in au_violations)
        # Verify segments involved include both transcon segments
        assert any(len(v.segments_involved) == 2 for v in au_violations)

    def test_rule_s8_citypair(self, validator):
        """CAI origin. DOH->LHR flown twice in the same direction ->
        city_pair_direction VIOLATION (Rule 3015 4(i)).
        """
        report = validator.validate(_load("rule_s8_citypair.yaml"))

        citypair_violations = _violations_by_rule(report, "city_pair_direction")
        assert len(citypair_violations) >= 1
        assert any("DOH" in v.message and "LHR" in v.message for v in citypair_violations)
        # Should identify 2 occurrences
        assert any("2" in v.message for v in citypair_violations)

    def test_rule_implicit_asia(self, validator):
        """SYD origin. SYD->DOH = SWP->EU_ME counts as travelling via Asia
        (Rule 3015 0; implicit_asia INFO). NRT explicitly visits Asia ->
        Asia NOT double-counted. Continents visited include Asia exactly once.
        """
        report = validator.validate(_load("rule_implicit_asia.yaml"))

        # Implicit Asia detected
        asia_infos = _infos_by_rule(report, "implicit_asia")
        assert len(asia_infos) >= 1
        assert any("Asia" in r.message for r in asia_infos)
        assert any("SYD-DOH" in r.message or "SYD" in r.message for r in asia_infos)

        # Continent count: should pass (4 continents for DONE4)
        # SWP, EU_ME, N_America, Asia (implicit or explicit via NRT)
        continent_results = _results_by_rule(report, "continent_count")
        assert all(r.passed for r in continent_results)


# ---------------------------------------------------------------------------
# Via Through-Flight Fixtures
# ---------------------------------------------------------------------------


class TestViaFixtures:
    """Tests for through-flight via-stop counting."""

    def test_via_through_flight_full_pipeline(self, validator):
        """via_through_flight.yaml: DONE5 with via: SIN on NRT-SYD.
        Asia counted from NRT segment + reinforced by via SIN.
        5 continents -> DONE5 passes continent count (Rule 3015 0).
        """
        report = validator.validate(_load("via_through_flight.yaml"))

        # Continent count passes (5 continents)
        continent_results = _results_by_rule(report, "continent_count")
        assert all(r.passed for r in continent_results)

        # Return to origin: LHR->LHR
        return_results = _results_by_rule(report, "return_to_origin")
        assert all(r.passed for r in return_results)

        # Overall should pass (no violations)
        assert report.passed


# ---------------------------------------------------------------------------
# Fixtures presented as legal tickets
# ---------------------------------------------------------------------------


class TestLegalFixtures:
    """Fixtures other tests use as ordinary, legal tickets must validate clean."""

    def test_done3_cai_eastbound_is_legal(self, validator):
        """done3_cai_eastbound.yaml feeds the DONE3 cost tests, so it must be a
        legal DONE3: one crossing of each ocean (4(a)) and a continuous
        TC2-TC3-TC1-TC2 direction (4(b))."""
        report = validator.validate(_load("done3_cai_eastbound.yaml"))
        assert report.passed, [r.message for r in report.violations]
        assert report.warning_count == 0
