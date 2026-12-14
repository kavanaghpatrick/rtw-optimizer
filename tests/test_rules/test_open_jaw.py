"""Rule 3015 4(c): return to the point of origin, and origin-destination
surface sectors (written as an open jaw or as leading/trailing surface).

    (c) Travel may originate at any point for which fares are published and
        must terminate at the same point, except that origin-destination
        surface segments are permitted as follows: a. within the country of
        origin b. within the Middle East c. between the United States and
        Canada d. between HKG and China e. between Malaysia and SIN
        f. within Africa g. between Maldives and Sri Lanka/India
"""

import pytest

from rtw.models import Itinerary, Segment, Severity, Ticket
from rtw.rules.validity import ReturnToOriginRule
from rtw.validator import Validator, build_context


def _make_itinerary(segments_data, origin="LHR"):
    ticket = Ticket(type="DONE4", cabin="business", origin=origin)
    segments = [Segment(**s) for s in segments_data]
    return Itinerary(ticket=ticket, segments=segments)


def _check(segs, origin):
    itin = _make_itinerary(segs, origin=origin)
    return ReturnToOriginRule().check(itin, build_context(itin))


def _violations(results):
    return [r for r in results if not r.passed and r.severity == Severity.VIOLATION]


class TestPermittedPairs:
    """Each of 4(c) a-g, written as an open jaw."""

    @pytest.mark.parametrize(
        "origin,segs,clause",
        [
            # a. within the country of origin
            ("LHR", [("LHR", "JFK", "BA"), ("JFK", "MAN", "AA")], "a"),
            # b. within the Middle East
            ("CAI", [("CAI", "AMM", "RJ"), ("AMM", "DOH", "QR")], "b"),
            # Paragraph 0: "Middle East (including Egypt, Libya and Sudan)"
            ("DOH", [("DOH", "LHR", "QR"), ("LHR", "KRT", "BA")], "b"),
            ("AMM", [("AMM", "LHR", "RJ"), ("LHR", "TIP", "BA")], "b"),
            # c. between the United States and Canada
            ("JFK", [("JFK", "LHR", "BA"), ("LHR", "YYZ", "BA")], "c"),
            # d. between HKG and China
            ("HKG", [("HKG", "NRT", "CX"), ("NRT", "PVG", "JL")], "d"),
            # e. between Malaysia and SIN
            ("KUL", [("KUL", "NRT", "MH"), ("NRT", "SIN", "JL")], "e"),
            # f. within Africa
            ("JNB", [("JNB", "LHR", "BA"), ("LHR", "NBO", "BA")], "f"),
            # g. between Maldives and Sri Lanka/India
            ("MLE", [("MLE", "NRT", "UL"), ("NRT", "CMB", "UL")], "g"),
            ("MLE", [("MLE", "NRT", "UL"), ("NRT", "DEL", "JL")], "g"),
        ],
    )
    def test_permitted(self, origin, segs, clause):
        data = [{"from": f, "to": t, "carrier": c} for f, t, c in segs]
        results = _check(data, origin)
        assert all(r.passed for r in results), (clause, [r.message for r in results])
        assert "permitted" in results[0].message

    def test_different_country_violation(self):
        """LHR->CDG: UK/France is not on the 4(c) list."""
        results = _check(
            [
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "CDG", "carrier": "AA"},
            ],
            "LHR",
        )
        violations = _violations(results)
        assert len(violations) == 1
        assert "CDG" in violations[0].message
        assert violations[0].rule_reference == "Rule 3015 4(c)"
        # The fix must not suggest adding a surface sector to close the gap.
        assert "surface" not in violations[0].fix_suggestion.lower()

    @pytest.mark.parametrize(
        "origin,end",
        [
            ("JNB", "CAI"),  # Egypt is the Middle East zone, not Africa
            ("AMM", "IST"),  # Turkey is the Europe zone, not the Middle East
            ("SYD", "AKL"),  # Australia-New Zealand is not on the list
            ("SIN", "BKK"),  # only Malaysia-SIN is listed
        ],
    )
    def test_unlisted_pairs_fail(self, origin, end):
        results = _check(
            [
                {"from": origin, "to": "LHR", "carrier": "BA"},
                {"from": "LHR", "to": end, "carrier": "BA"},
            ],
            origin,
        )
        assert len(_violations(results)) == 1

    def test_unknown_airport_is_not_permitted(self):
        results = _check(
            [
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "ZZZ", "carrier": "BA"},
            ],
            "LHR",
        )
        assert len(_violations(results)) == 1


class TestReturnToOrigin:
    def test_exact_return(self):
        results = _check(
            [
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "LHR", "carrier": "BA"},
            ],
            "LHR",
        )
        assert all(r.passed for r in results)
        assert "same point" in results[0].message

    def test_same_city_return(self):
        """Out of LHR, back into LGW: the same point (London)."""
        results = _check(
            [
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "LGW", "carrier": "BA"},
            ],
            "LHR",
        )
        assert all(r.passed for r in results)

    def test_v3_fixture_passes(self, v3_itinerary):
        itin = Itinerary(**v3_itinerary)
        results = ReturnToOriginRule().check(itin, build_context(itin))
        assert all(r.passed for r in results)


class TestTrailingSurface:
    """A surface sector after the last flight is the O-D surface sector."""

    def test_trailing_surface_other_country_fails(self):
        """Flights end in Paris, Eurostar home to London: UK-France is not
        a permitted origin-destination surface sector (audit repro d_)."""
        segs = [
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "NRT", "carrier": "CX"},
            {"from": "NRT", "to": "JFK", "carrier": "JL"},
            {"from": "JFK", "to": "CDG", "carrier": "AA"},
            {"from": "CDG", "to": "LHR", "type": "surface"},
        ]
        violations = _violations(_check(segs, "LHR"))
        assert len(violations) == 1
        assert 3 in violations[0].segments_involved and 4 in violations[0].segments_involved

    def test_trailing_surface_within_country_passes(self):
        segs = [
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "NRT", "carrier": "CX"},
            {"from": "NRT", "to": "JFK", "carrier": "JL"},
            {"from": "JFK", "to": "EDI", "carrier": "AA"},
            {"from": "EDI", "to": "LHR", "type": "surface"},
        ]
        results = _check(segs, "LHR")
        assert all(r.passed for r in results)
        assert "EDI->LHR" in results[0].message

    def test_trailing_surface_us_canada_passes(self):
        segs = [
            {"from": "JFK", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "YVR", "carrier": "CX"},
            {"from": "YVR", "to": "JFK", "type": "surface"},
        ]
        assert all(r.passed for r in _check(segs, "JFK"))

    def test_trailing_surface_chain_through_other_country_fails(self):
        """Every point of the O-D surface must pair with the origin: a chain
        EDI -> DUB -> LHR touches Ireland."""
        segs = [
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "NRT", "carrier": "CX"},
            {"from": "NRT", "to": "JFK", "carrier": "JL"},
            {"from": "JFK", "to": "EDI", "carrier": "AA"},
            {"from": "EDI", "to": "DUB", "type": "surface"},
            {"from": "DUB", "to": "LHR", "type": "surface"},
        ]
        violations = _violations(_check(segs, "LHR"))
        assert len(violations) == 1
        assert "DUB" in violations[0].message


class TestLeadingSurface:
    """A surface sector before the first flight is the O-D surface sector
    too; the first segment need not be flown."""

    def test_leading_surface_within_country_passes(self):
        """Origin EDI, train to London, fly round, fly back to EDI (audit repro e_)."""
        segs = [
            {"from": "EDI", "to": "LHR", "type": "surface"},
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "NRT", "carrier": "CX"},
            {"from": "NRT", "to": "JFK", "carrier": "JL"},
            {"from": "JFK", "to": "EDI", "carrier": "AA"},
        ]
        assert all(r.passed for r in _check(segs, "EDI"))

    def test_leading_surface_other_country_fails(self):
        """Origin CDG, Eurostar to London, fly round, fly back to CDG:
        the fare runs LHR...CDG, and UK-France is not on the list."""
        segs = [
            {"from": "CDG", "to": "LHR", "type": "surface"},
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "NRT", "carrier": "CX"},
            {"from": "NRT", "to": "JFK", "carrier": "JL"},
            {"from": "JFK", "to": "CDG", "carrier": "AA"},
        ]
        violations = _violations(_check(segs, "CDG"))
        assert len(violations) == 1
        assert 0 in violations[0].segments_involved

    def test_leading_surface_hkg_china_passes(self):
        segs = [
            {"from": "CAN", "to": "HKG", "type": "surface"},
            {"from": "HKG", "to": "LHR", "carrier": "CX"},
            {"from": "LHR", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "CAN", "type": "surface"},
        ]
        assert all(r.passed for r in _check(segs, "CAN"))

    def test_no_flights_is_violation(self):
        segs = [
            {"from": "EDI", "to": "LHR", "type": "surface"},
            {"from": "LHR", "to": "EDI", "type": "surface"},
        ]
        assert len(_violations(_check(segs, "EDI"))) == 1


class TestSameVerdictHoweverWritten:
    """4(c): a trip gets the same verdict whether its O-D surface sector is
    an open jaw, a trailing surface segment or a leading surface segment."""

    FLIGHTS = [
        {"from": "LHR", "to": "HKG", "carrier": "CX", "date": "2027-05-01", "type": "stopover"},
        {"from": "HKG", "to": "NRT", "carrier": "CX", "date": "2027-05-06", "type": "stopover"},
        {"from": "NRT", "to": "JFK", "carrier": "JL", "date": "2027-05-12", "type": "stopover"},
    ]

    def _three_forms(self, end):
        last = {"from": "JFK", "to": end, "carrier": "AA", "date": "2027-05-18", "type": "final"}
        open_jaw = _make_itinerary(self.FLIGHTS + [last], origin="LHR")
        trailing = _make_itinerary(
            self.FLIGHTS + [last, {"from": end, "to": "LHR", "type": "surface"}], origin="LHR"
        )
        leading = _make_itinerary(
            [{"from": end, "to": "LHR", "type": "surface"}] + self.FLIGHTS + [last], origin=end
        )
        return open_jaw, trailing, leading

    @pytest.mark.parametrize("end,ok", [("EDI", True), ("CDG", False)])
    def test_same_verdict(self, end, ok):
        validator = Validator()
        verdicts = []
        for itin in self._three_forms(end):
            report = validator.validate(itin)
            failed = {r.rule_id for r in report.violations} & {"return_to_origin"}
            verdicts.append(not failed)
        assert verdicts == [ok, ok, ok]

    def test_no_first_segment_surface_rule(self):
        """The old 'first segment must be flown' ban is not in the filing."""
        _, _, leading = self._three_forms("EDI")
        report = Validator().validate(leading)
        assert not [r for r in report.results if r.rule_id == "first_segment_not_surface"]
        assert not [r for r in report.results if r.rule_id == "open_jaw_pairs"]
