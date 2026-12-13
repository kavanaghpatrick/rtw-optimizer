"""Tests for TranscontinentalAURule: Rule 3015 4(l).

"Within Australia - only one nonstop/single plane service flight is permitted
between any of the following sets of points: BME - BNE/MEL/SYD,
DRW - CBR/MEL/SYD, KTA - BNE/MEL/SYD, PER - BNE/CBR/CNS/SYD/MEL"
(27 FEB 2026; the 2023 Perth/New Zealand "via JNB" exception is gone).
"""

from rtw.models import Itinerary, Segment, Severity, Ticket
from rtw.rules.geography import AU_TRANSCON_SETS, TranscontinentalAURule
from rtw.validator import build_context


def _make_itinerary(segments_data, origin="SYD", ticket_type="DONE4"):
    ticket = Ticket(type=ticket_type, cabin="business", origin=origin)
    segments = [Segment(**s) for s in segments_data]
    return Itinerary(ticket=ticket, segments=segments)


def _results(segs, origin="SYD"):
    itin = _make_itinerary(segs, origin=origin)
    return TranscontinentalAURule().check(itin, build_context(itin))


def _violations(results):
    return [r for r in results if r.severity == Severity.VIOLATION and not r.passed]


def test_sets_are_exactly_as_printed():
    assert AU_TRANSCON_SETS == (
        ("BME", ("BNE", "MEL", "SYD"), "Broome"),
        ("DRW", ("CBR", "MEL", "SYD"), "Darwin"),
        ("KTA", ("BNE", "MEL", "SYD"), "Karratha"),
        ("PER", ("BNE", "CBR", "CNS", "SYD", "MEL"), "Perth"),
    )


class TestTranscontinentalAU:
    def test_single_syd_per_passes(self):
        """Single SYD-PER = PASS with INFO severity."""
        results = _results(
            [
                {"from": "SYD", "to": "PER", "carrier": "QF"},
                {"from": "PER", "to": "SIN", "carrier": "QF"},
            ]
        )
        assert all(r.passed for r in results)
        info_results = [r for r in results if r.severity == Severity.INFO]
        assert len(info_results) == 1
        assert "Perth" in info_results[0].message

    def test_syd_per_mel_per_violation(self):
        """SYD-PER + PER-MEL + MEL-PER = 3 flights in the Perth set."""
        violations = _violations(
            _results(
                [
                    {"from": "SYD", "to": "PER", "carrier": "QF"},
                    {"from": "PER", "to": "MEL", "carrier": "QF"},
                    {"from": "MEL", "to": "PER", "carrier": "QF"},
                ]
            )
        )
        assert len(violations) == 1
        assert violations[0].segments_involved == [0, 1, 2]

    def test_cbr_drw_syd_drw_violation(self):
        """CBR-DRW + DRW-SYD + SYD-DRW = VIOLATION (Darwin set)."""
        violations = _violations(
            _results(
                [
                    {"from": "CBR", "to": "DRW", "carrier": "QF"},
                    {"from": "DRW", "to": "SYD", "carrier": "QF"},
                    {"from": "SYD", "to": "DRW", "carrier": "QF"},
                ],
                origin="CBR",
            )
        )
        assert len(violations) == 1
        assert "Darwin" in violations[0].message

    def test_different_sets_both_pass(self):
        """SYD-PER (Perth set) + MEL-DRW (Darwin set) = one flight in each."""
        results = _results(
            [
                {"from": "SYD", "to": "PER", "carrier": "QF"},
                {"from": "PER", "to": "SIN", "carrier": "QF"},
                {"from": "SIN", "to": "MEL", "carrier": "QF"},
                {"from": "MEL", "to": "DRW", "carrier": "QF"},
            ]
        )
        assert all(r.passed for r in results)

    def test_reverse_direction_counted(self):
        """PER-SYD and SYD-PER are both in the Perth set."""
        violations = _violations(
            _results(
                [
                    {"from": "PER", "to": "SYD", "carrier": "QF"},
                    {"from": "SYD", "to": "PER", "carrier": "QF"},
                ],
                origin="PER",
            )
        )
        assert len(violations) == 1

    def test_per_origin_with_jnb_not_exempt(self):
        """The 2023 Perth-origin JNB exception is not in the 2026 filing."""
        violations = _violations(
            _results(
                [
                    {"from": "PER", "to": "SYD", "carrier": "QF"},
                    {"from": "SYD", "to": "LAX", "carrier": "QF"},
                    {"from": "LAX", "to": "JFK", "carrier": "AA"},
                    {"from": "JFK", "to": "LHR", "carrier": "BA"},
                    {"from": "LHR", "to": "JNB", "carrier": "BA"},
                    {"from": "JNB", "to": "SYD", "carrier": "QF"},
                    {"from": "SYD", "to": "PER", "carrier": "QF"},
                ],
                origin="PER",
            )
        )
        assert len(violations) == 1
        assert violations[0].segments_involved == [0, 6]

    def test_nz_origin_with_jnb_not_exempt(self):
        """The 2023 New Zealand-origin JNB exception is not in the 2026 filing."""
        violations = _violations(
            _results(
                [
                    {"from": "AKL", "to": "SYD", "carrier": "QF"},
                    {"from": "SYD", "to": "PER", "carrier": "QF"},
                    {"from": "PER", "to": "SYD", "carrier": "QF"},
                    {"from": "SYD", "to": "JNB", "carrier": "QF"},
                ],
                origin="AKL",
            )
        )
        assert len(violations) == 1

    def test_surface_sector_excluded(self):
        """Surface SYD-PER is not a flight; only flown MEL-PER counts."""
        results = _results(
            [
                {"from": "SYD", "to": "PER", "type": "surface"},
                {"from": "PER", "to": "SIN", "carrier": "QF"},
                {"from": "SIN", "to": "MEL", "carrier": "QF"},
                {"from": "MEL", "to": "PER", "carrier": "QF"},
            ]
        )
        assert all(r.passed for r in results)

    def test_broome_and_karratha_are_separate_sets(self):
        """BNE-BME (Broome set) + MEL-KTA (Karratha set): one flight in each."""
        results = _results(
            [
                {"from": "BNE", "to": "BME", "carrier": "QF"},
                {"from": "BME", "to": "PER", "carrier": "QF"},
                {"from": "PER", "to": "KTA", "carrier": "QF"},
                {"from": "KTA", "to": "MEL", "carrier": "QF"},
            ],
            origin="BNE",
        )
        assert all(r.passed for r in results)
        messages = " ".join(r.message for r in results)
        assert "Broome" in messages and "Karratha" in messages

    def test_two_flights_in_broome_set_violation(self):
        violations = _violations(
            _results(
                [
                    {"from": "BNE", "to": "BME", "carrier": "QF"},
                    {"from": "BME", "to": "MEL", "carrier": "QF"},
                ],
                origin="BNE",
            )
        )
        assert len(violations) == 1
        assert "Broome" in violations[0].message

    def test_pairs_outside_the_printed_sets_not_counted(self):
        """BNE-DRW (BNE is not in the Darwin set), PER-ADL, PER-DRW and KTA-PER
        are not limited by 4(l), even when flown twice."""
        results = _results(
            [
                {"from": "BNE", "to": "DRW", "carrier": "QF"},
                {"from": "DRW", "to": "BNE", "carrier": "QF"},
                {"from": "BNE", "to": "PER", "carrier": "QF"},
                {"from": "PER", "to": "ADL", "carrier": "QF"},
                {"from": "ADL", "to": "PER", "carrier": "QF"},
                {"from": "PER", "to": "DRW", "carrier": "QF"},
            ],
            origin="BNE",
        )
        assert all(r.passed for r in results)

    def test_no_au_segments_passes(self):
        results = _results(
            [
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "NRT", "carrier": "JL"},
            ],
            origin="LHR",
        )
        assert all(r.passed for r in results)
        assert any("No AU transcontinental" in r.message for r in results)
