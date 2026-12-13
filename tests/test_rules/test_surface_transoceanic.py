"""Rule 3015 4(g): intermediate surface sectors are permitted; transoceanic
surface sectors between TC1-TC2 and TC1-TC3 are not, except that travel
originating in the South West Pacific may include one."""

from rtw.models import Itinerary, Ticket, Segment, Severity
from rtw.rules.surface import TransoceanicSurfaceRule
from rtw.validator import build_context


def _make_itinerary(segments_data, origin="CAI"):
    ticket = Ticket(type="DONE4", cabin="business", origin=origin)
    segments = [Segment(**s) for s in segments_data]
    return Itinerary(ticket=ticket, segments=segments)


class TestTransoceanicSurface:
    def test_jfk_surface_lhr_violation(self):
        """JFK-surface-LHR = TC1->TC2 surface = VIOLATION."""
        segs = [
            {"from": "CAI", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "LHR", "type": "surface"},  # Transoceanic!
            {"from": "LHR", "to": "CAI", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = TransoceanicSurfaceRule().check(itin, ctx)
        violations = [r for r in results if r.severity == Severity.VIOLATION]
        assert len(violations) >= 1
        assert violations[0].segments_involved is not None

    def test_ist_surface_bkk_passes(self):
        """IST-surface-BKK = TC2->TC3 surface = NOT restricted, PASS."""
        segs = [
            {"from": "CAI", "to": "IST", "carrier": "TK"},
            {"from": "IST", "to": "BKK", "type": "surface"},  # TC2->TC3, allowed
            {"from": "BKK", "to": "NRT", "carrier": "JL"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = TransoceanicSurfaceRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_swp_origin_one_exempt(self):
        """SWP origin + 1 transoceanic surface = permitted by the 4(g)
        EXCEPTION, so it passes (INFO), with no warning."""
        segs = [
            {"from": "SYD", "to": "LAX", "carrier": "QF"},
            {"from": "LAX", "to": "JFK", "type": "surface"},  # TC1 internal, not transoceanic
            {"from": "JFK", "to": "LHR", "type": "surface"},  # TC1->TC2, transoceanic!
            {"from": "LHR", "to": "SYD", "carrier": "QF"},
        ]
        itin = _make_itinerary(segs, origin="SYD")
        ctx = build_context(itin)
        results = TransoceanicSurfaceRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert [r.severity for r in results] == [Severity.INFO]
        assert results[0].segments_involved == [2]

    def test_swp_origin_two_violation(self):
        """SWP origin + 2 intermediate transoceanic surfaces = VIOLATION."""
        segs = [
            {"from": "SYD", "to": "NRT", "carrier": "QF"},
            {"from": "NRT", "to": "LAX", "type": "surface"},  # TC3->TC1, transoceanic
            {"from": "LAX", "to": "JFK", "carrier": "AA"},
            {"from": "JFK", "to": "LHR", "type": "surface"},  # TC1->TC2, transoceanic
            {"from": "LHR", "to": "SYD", "carrier": "QF"},
        ]
        itin = _make_itinerary(segs, origin="SYD")
        ctx = build_context(itin)
        results = TransoceanicSurfaceRule().check(itin, ctx)
        violations = [r for r in results if r.severity == Severity.VIOLATION]
        assert len(violations) >= 1

    def test_flown_tc1_tc2_not_affected(self):
        """Flown JFK->LHR = not a surface sector, not affected."""
        segs = [
            {"from": "CAI", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "LHR", "carrier": "BA"},  # Flown, not surface
            {"from": "LHR", "to": "CAI", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = TransoceanicSurfaceRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_tc2_tc3_surface_passes(self):
        """TC2<->TC3 surface = NOT restricted."""
        segs = [
            {"from": "CAI", "to": "DOH", "carrier": "QR"},
            {"from": "DOH", "to": "NRT", "type": "surface"},  # TC2->TC3, allowed
            {"from": "NRT", "to": "SYD", "carrier": "QF"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = TransoceanicSurfaceRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_tc1_tc3_surface_violation(self):
        """LAX-surface-NRT = TC1->TC3 (Pacific) = VIOLATION."""
        segs = [
            {"from": "CAI", "to": "LAX", "carrier": "BA"},
            {"from": "LAX", "to": "NRT", "type": "surface"},  # TC1->TC3, transoceanic!
            {"from": "NRT", "to": "LHR", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = TransoceanicSurfaceRule().check(itin, ctx)
        violations = [r for r in results if r.severity == Severity.VIOLATION]
        assert len(violations) >= 1

    def test_no_surface_sectors_passes(self):
        """No surface sectors at all = PASS."""
        segs = [
            {"from": "CAI", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "CAI", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = TransoceanicSurfaceRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert any("No transoceanic" in r.message for r in results)

    def test_segments_involved_populated(self):
        """segments_involved has correct indices for transoceanic surface."""
        segs = [
            {"from": "CAI", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "LHR", "type": "surface"},  # index 1, transoceanic
            {"from": "LHR", "to": "CAI", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs)
        ctx = build_context(itin)
        results = TransoceanicSurfaceRule().check(itin, ctx)
        violations = [r for r in results if r.severity == Severity.VIOLATION]
        assert violations[0].segments_involved == [1]

    def test_reference_is_4g(self):
        assert TransoceanicSurfaceRule.rule_reference == "Rule 3015 4(g)"

    def test_trailing_od_surface_not_counted(self):
        """Surface after the last flight is the 4(c) origin-destination surface
        sector (checked by return_to_origin), not an intermediate one."""
        segs = [
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "LAX", "carrier": "CX"},
            {"from": "LAX", "to": "JFK", "carrier": "AA"},
            {"from": "JFK", "to": "LHR", "type": "surface"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        results = TransoceanicSurfaceRule().check(itin, build_context(itin))
        assert all(r.passed for r in results)

    def test_intermediate_within_continent_passes(self):
        """BKK->SIN by train: an ordinary intermediate surface sector."""
        segs = [
            {"from": "LHR", "to": "BKK", "carrier": "BA"},
            {"from": "BKK", "to": "SIN", "type": "surface"},
            {"from": "SIN", "to": "LHR", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        results = TransoceanicSurfaceRule().check(itin, build_context(itin))
        assert all(r.passed for r in results)

    def test_unlisted_transatlantic_gap_same_verdict_as_listed(self):
        """Arrive JFK, next flight leaves MAN: the unlisted JFK->MAN change of
        airport is a surface segment (4(h)) across the Atlantic, so 4(g) fails
        exactly as it does when JFK->MAN is written as a surface sector."""
        unlisted = [
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "LAX", "carrier": "CX"},
            {"from": "LAX", "to": "JFK", "carrier": "AA"},
            {"from": "MAN", "to": "LHR", "carrier": "BA"},
        ]
        listed = unlisted[:3] + [{"from": "JFK", "to": "MAN", "type": "surface"}] + unlisted[3:]
        verdicts = []
        for segs in (unlisted, listed):
            itin = _make_itinerary(segs, origin="LHR")
            results = TransoceanicSurfaceRule().check(itin, build_context(itin))
            violations = [r for r in results if not r.passed and r.severity == Severity.VIOLATION]
            assert len(violations) == 1
            assert "JFK->MAN" in violations[0].message
            verdicts.append(violations[0].message.split(" ")[0])
        assert verdicts == ["1", "1"]

    def test_unlisted_gap_is_the_one_swp_surface_sector(self):
        """SWP origin: an unlisted Pacific airport change is the one transoceanic
        surface sector the 4(g) EXCEPTION allows (INFO, not a violation)."""
        segs = [
            {"from": "SYD", "to": "AKL", "carrier": "QF"},
            {"from": "LAX", "to": "JFK", "carrier": "AA"},
            {"from": "JFK", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "SYD", "carrier": "QF"},
        ]
        itin = _make_itinerary(segs, origin="SYD")
        results = TransoceanicSurfaceRule().check(itin, build_context(itin))
        assert len(results) == 1 and results[0].passed
        assert results[0].severity == Severity.INFO
        assert "AKL->LAX (not listed)" in results[0].message
