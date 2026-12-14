"""Rule 3015 4(f) (country of origin counts) and 4(d) (not via the point of
origin). The old "no mid-journey return to the origin country" ban is not in
the 27 FEB 2026 filing and was removed."""

from rtw.models import Itinerary, Ticket, Segment, Severity
from rtw.rules.country import OriginCountryIntlLimitRule, ViaPointOfOriginRule
from rtw.validator import Validator, build_context


def _make_itinerary(segments_data, origin="SYD", ticket_type="DONE4"):
    ticket = Ticket(type=ticket_type, cabin="business", origin=origin)
    segments = [Segment(**s) for s in segments_data]
    return Itinerary(ticket=ticket, segments=segments)


class TestOriginCountryIntlLimit:
    def test_au_one_dep_one_arr_passes(self):
        """AU origin: 1 intl departure + 1 intl arrival = PASS."""
        segs = [
            {"from": "SYD", "to": "NRT", "carrier": "QF"},  # intl departure from AU
            {"from": "NRT", "to": "LAX", "carrier": "JL"},
            {"from": "LAX", "to": "SYD", "carrier": "QF"},  # intl arrival into AU
        ]
        itin = _make_itinerary(segs, origin="SYD")
        ctx = build_context(itin)
        results = OriginCountryIntlLimitRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_au_two_intl_departures_violation(self):
        """AU origin: 2 intl departures = VIOLATION."""
        segs = [
            {"from": "SYD", "to": "NRT", "carrier": "QF"},  # 1st intl dep
            {"from": "NRT", "to": "SYD", "carrier": "QF"},  # intl arrival
            {"from": "SYD", "to": "LAX", "carrier": "QF"},  # 2nd intl dep
            {"from": "LAX", "to": "SYD", "carrier": "QF"},
        ]
        itin = _make_itinerary(segs, origin="SYD")
        ctx = build_context(itin)
        results = OriginCountryIntlLimitRule().check(itin, ctx)
        violations = [r for r in results if r.severity == Severity.VIOLATION]
        assert len(violations) >= 1
        assert "departure" in violations[0].message.lower()

    def test_us_two_dep_one_transit_passes(self):
        """US origin: 2 intl deps + 2 intl arrivals, JFK is a transfer
        (arrival leg LHR-JFK is TRANSIT) = PASS on both 4(f) limits.
        (Transferring at JFK itself is 'via the point of origin', which 4(d)
        forbids separately; see TestViaPointOfOrigin.)"""
        segs = [
            {"from": "JFK", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "JFK", "carrier": "BA", "type": "transit"},  # US transfer
            {"from": "JFK", "to": "NRT", "carrier": "JL"},  # 2nd intl dep
            {"from": "NRT", "to": "JFK", "carrier": "JL"},
        ]
        itin = _make_itinerary(segs, origin="JFK")
        ctx = build_context(itin)
        results = OriginCountryIntlLimitRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_us_transit_at_foreign_destination_does_not_qualify(self):
        """A TRANSIT type on a departure leg describes the stop abroad (LHR),
        not a US transfer, so the exception does not apply."""
        segs = [
            {"from": "JFK", "to": "LHR", "carrier": "BA", "type": "transit"},
            {"from": "LHR", "to": "JFK", "carrier": "BA", "type": "stopover"},  # US stopover
            {"from": "JFK", "to": "NRT", "carrier": "JL"},
            {"from": "NRT", "to": "JFK", "carrier": "JL"},
        ]
        itin = _make_itinerary(segs, origin="JFK")
        ctx = build_context(itin)
        results = OriginCountryIntlLimitRule().check(itin, ctx)
        violations = [r for r in results if r.severity == Severity.VIOLATION]
        assert any("departure" in r.message.lower() for r in violations)
        assert any("arrival" in r.message.lower() for r in violations)

    def test_us_transfer_via_domestic_connection_passes(self):
        """HKG-LAX(transit)-DFW(transit)-MEX: domestic connection inside the
        transfer chain still counts as a transfer without stopover."""
        segs = [
            {"from": "JFK", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "LAX", "carrier": "CX", "type": "transit"},
            {"from": "LAX", "to": "DFW", "carrier": "AA", "type": "transit"},
            {"from": "DFW", "to": "MEX", "carrier": "AA"},
            {"from": "MEX", "to": "JFK", "carrier": "AA", "type": "final"},
        ]
        itin = _make_itinerary(segs, origin="JFK", ticket_type="DONE3")
        ctx = build_context(itin)
        results = OriginCountryIntlLimitRule().check(itin, ctx)
        assert all(r.passed for r in results)
        assert "2/2 departures" in results[0].message
        assert "2/2 arrivals" in results[0].message

    def test_us_domestic_stopover_in_chain_violation(self):
        """HKG-LAX(transit)-DFW(stopover)-MEX: stopover in the US breaks the
        transfer, so limits stay at 1."""
        segs = [
            {"from": "JFK", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "LAX", "carrier": "CX", "type": "transit"},
            {"from": "LAX", "to": "DFW", "carrier": "AA", "type": "stopover"},
            {"from": "DFW", "to": "MEX", "carrier": "AA"},
            {"from": "MEX", "to": "JFK", "carrier": "AA", "type": "final"},
        ]
        itin = _make_itinerary(segs, origin="JFK", ticket_type="DONE3")
        ctx = build_context(itin)
        results = OriginCountryIntlLimitRule().check(itin, ctx)
        violations = [r for r in results if r.severity == Severity.VIOLATION]
        assert any("limit is 1" in r.message for r in violations)

    def test_non_us_origin_no_transfer_exception(self):
        """The transfer exception is US-only: LHR origin with a UK transfer
        still has a limit of 1 arrival."""
        segs = [
            {"from": "LHR", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "LHR", "carrier": "BA", "type": "transit"},
            {"from": "LHR", "to": "NRT", "carrier": "JL"},
            {"from": "NRT", "to": "LHR", "carrier": "JL"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        ctx = build_context(itin)
        results = OriginCountryIntlLimitRule().check(itin, ctx)
        violations = [r for r in results if r.severity == Severity.VIOLATION]
        assert any("arrival" in r.message.lower() for r in violations)

    def test_us_ca_not_international(self):
        """US<->CA movements are NOT international."""
        segs = [
            {"from": "JFK", "to": "YYZ", "carrier": "AA"},  # US->CA = exempt
            {"from": "YYZ", "to": "JFK", "carrier": "AA"},  # CA->US = exempt
            {"from": "JFK", "to": "LHR", "carrier": "BA"},  # 1 intl dep
            {"from": "LHR", "to": "JFK", "carrier": "BA"},  # 1 intl arrival
        ]
        itin = _make_itinerary(segs, origin="JFK")
        ctx = build_context(itin)
        results = OriginCountryIntlLimitRule().check(itin, ctx)
        assert all(r.passed for r in results)

    def test_four_transfers_passes(self):
        """4 international transfers from one country = PASS (at limit)."""
        segs = [
            {"from": "LHR", "to": "CDG", "carrier": "BA"},
            {"from": "CDG", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "FRA", "carrier": "BA"},
            {"from": "FRA", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "MAD", "carrier": "BA"},
            {"from": "MAD", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "FCO", "carrier": "BA"},
            {"from": "FCO", "to": "LHR", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        ctx = build_context(itin)
        results = OriginCountryIntlLimitRule().check(itin, ctx)
        transfer_violations = [
            r
            for r in results
            if r.severity == Severity.VIOLATION and "transfer" in r.message.lower()
        ]
        assert len(transfer_violations) == 0

    def test_five_transfers_violation(self):
        """5 international transfers from one country = VIOLATION."""
        segs = [
            {"from": "LHR", "to": "CDG", "carrier": "BA"},
            {"from": "CDG", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "FRA", "carrier": "BA"},
            {"from": "FRA", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "MAD", "carrier": "BA"},
            {"from": "MAD", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "FCO", "carrier": "BA"},
            {"from": "FCO", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "AMS", "carrier": "BA"},
            {"from": "AMS", "to": "LHR", "carrier": "BA"},
        ]
        itin = _make_itinerary(segs, origin="LHR")
        ctx = build_context(itin)
        results = OriginCountryIntlLimitRule().check(itin, ctx)
        transfer_violations = [
            r
            for r in results
            if r.severity == Severity.VIOLATION and "transfer" in r.message.lower()
        ]
        assert len(transfer_violations) >= 1

    def test_segments_involved_populated(self):
        """segments_involved populated on violation."""
        segs = [
            {"from": "SYD", "to": "NRT", "carrier": "QF"},
            {"from": "NRT", "to": "SYD", "carrier": "QF"},
            {"from": "SYD", "to": "LAX", "carrier": "QF"},
            {"from": "LAX", "to": "SYD", "carrier": "QF"},
        ]
        itin = _make_itinerary(segs, origin="SYD")
        ctx = build_context(itin)
        results = OriginCountryIntlLimitRule().check(itin, ctx)
        violations = [r for r in results if r.severity == Severity.VIOLATION]
        assert any(
            r.segments_involved is not None and len(r.segments_involved) > 0 for r in violations
        )

    def test_surface_sectors_excluded(self):
        """Surface sectors not counted as international."""
        segs = [
            {"from": "SYD", "to": "NRT", "type": "surface"},  # surface, not counted
            {"from": "NRT", "to": "LAX", "carrier": "JL"},
            {"from": "LAX", "to": "SYD", "carrier": "QF"},  # only real intl dep from AU
        ]
        itin = _make_itinerary(segs, origin="SYD")
        ctx = build_context(itin)
        results = OriginCountryIntlLimitRule().check(itin, ctx)
        # Only 1 counted intl arrival (LAX->SYD), 0 counted departures
        dep_violations = [
            r
            for r in results
            if r.severity == Severity.VIOLATION and "departure" in r.message.lower()
        ]
        assert len(dep_violations) == 0


class TestOriginCountryIntlLimitMore:
    def test_reference(self):
        assert OriginCountryIntlLimitRule.rule_reference == "Rule 3015 4(f)"

    def test_us_exception_at_another_us_city_passes(self):
        """DFW origin; HND-LAX is a transfer without stopover onto LAX-MEX:
        two international departures and arrivals are permitted."""
        segs = [
            {"from": "DFW", "to": "LHR", "carrier": "AA", "type": "stopover"},
            {"from": "LHR", "to": "HND", "carrier": "JL", "type": "stopover"},
            {"from": "HND", "to": "LAX", "carrier": "JL", "type": "transit"},
            {"from": "LAX", "to": "MEX", "carrier": "AA", "type": "stopover"},
            {"from": "MEX", "to": "DFW", "carrier": "AA", "type": "final"},
        ]
        itin = _make_itinerary(segs, origin="DFW", ticket_type="DONE3")
        results = OriginCountryIntlLimitRule().check(itin, build_context(itin))
        assert all(r.passed for r in results)
        assert "2/2 departures" in results[0].message

    def test_canada_origin_visiting_vancouver_mid_trip_passes(self):
        """Toronto origin, mid-trip stopover in Vancouver: 1 international
        departure, 0 international arrivals (SEA-YVR and JFK-YYZ are USA-Canada,
        not international). Legal; the old origin-country ban rejected it."""
        segs = [
            {"from": "YYZ", "to": "LHR", "carrier": "BA", "type": "stopover"},
            {"from": "LHR", "to": "HKG", "carrier": "CX", "type": "stopover"},
            {"from": "HKG", "to": "SEA", "carrier": "CX", "type": "transit"},
            {"from": "SEA", "to": "YVR", "carrier": "AS", "type": "stopover"},
            {"from": "YVR", "to": "LAX", "carrier": "AS", "type": "transit"},
            {"from": "LAX", "to": "JFK", "carrier": "AA", "type": "stopover"},
            {"from": "JFK", "to": "YYZ", "carrier": "AA", "type": "final"},
        ]
        itin = _make_itinerary(segs, origin="YYZ", ticket_type="DONE3")
        results = OriginCountryIntlLimitRule().check(itin, build_context(itin))
        assert all(r.passed for r in results)
        assert "1/1 departures, 0/1 arrivals" in results[0].message
        report = Validator().validate(itin)
        assert not [r for r in report.results if r.rule_id == "origin_country_return"]
        assert not [
            r for r in report.violations if r.rule_id in ("via_origin", "origin_country_intl_limit")
        ]


class TestViaPointOfOrigin:
    def _check(self, segs, origin):
        itin = _make_itinerary(segs, origin=origin)
        return ViaPointOfOriginRule().check(itin, build_context(itin))

    def test_reference(self):
        assert ViaPointOfOriginRule.rule_reference == "Rule 3015 4(d)"

    def test_domestic_side_trip_back_through_origin_fails(self):
        """LHR-EDI (stopover), EDI-LHR, LHR-JFK...: passes back through London
        (audit F16 repro 06)."""
        segs = [
            {"from": "LHR", "to": "EDI", "carrier": "BA", "type": "stopover"},
            {"from": "EDI", "to": "LHR", "carrier": "BA", "type": "transit"},
            {"from": "LHR", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "LAX", "carrier": "AA"},
            {"from": "LAX", "to": "HND", "carrier": "JL"},
            {"from": "HND", "to": "LHR", "carrier": "JL", "type": "final"},
        ]
        results = self._check(segs, "LHR")
        violations = [r for r in results if r.severity == Severity.VIOLATION and not r.passed]
        assert len(violations) == 1
        assert violations[0].segments_involved == [1, 2]

    def test_us_exception_does_not_lift_4d(self):
        """JFK origin connecting back through JFK mid-trip (HKG-JFK transfer,
        JFK-GRU): 4(f) allows the counts, 4(d) still forbids the routing."""
        segs = [
            {"from": "JFK", "to": "LHR", "carrier": "BA"},
            {"from": "LHR", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "JFK", "carrier": "CX", "type": "transit"},
            {"from": "JFK", "to": "GRU", "carrier": "AA"},
            {"from": "GRU", "to": "MIA", "carrier": "AA"},
            {"from": "MIA", "to": "JFK", "carrier": "AA", "type": "final"},
        ]
        itin = _make_itinerary(segs, origin="JFK")
        assert all(r.passed for r in OriginCountryIntlLimitRule().check(itin, build_context(itin)))
        assert any(not r.passed for r in self._check(segs, "JFK"))

    def test_same_city_other_airport_counts(self):
        """Point of origin = city: LGW is London too."""
        segs = [
            {"from": "LHR", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "LGW", "carrier": "BA", "type": "transit"},
            {"from": "LGW", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "LHR", "carrier": "CX", "type": "final"},
        ]
        assert any(not r.passed for r in self._check(segs, "LHR"))

    def test_through_flight_stop_at_origin_counts(self):
        segs = [
            {"from": "SIN", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "LHR", "carrier": "CX"},
            {"from": "LHR", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "LAX", "carrier": "AA"},
            {"from": "LAX", "to": "SYD", "carrier": "QF", "via": "SIN"},
            {"from": "SYD", "to": "SIN", "carrier": "QF", "type": "final"},
        ]
        assert any(not r.passed for r in self._check(segs, "SIN"))

    def test_other_city_in_origin_country_passes(self):
        """Visiting Edinburgh first is not via London."""
        segs = [
            {"from": "LHR", "to": "EDI", "carrier": "BA", "type": "stopover"},
            {"from": "EDI", "to": "DOH", "carrier": "QR", "type": "transit"},
            {"from": "DOH", "to": "HKG", "carrier": "QR"},
            {"from": "HKG", "to": "JFK", "carrier": "CX"},
            {"from": "JFK", "to": "LHR", "carrier": "BA", "type": "final"},
        ]
        assert all(r.passed for r in self._check(segs, "LHR"))

    def test_open_jaw_final_connection_through_origin_fails(self):
        """Ending HKG-LHR (connection), LHR-EDI passes through London."""
        segs = [
            {"from": "LHR", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "LHR", "carrier": "CX", "type": "transit"},
            {"from": "LHR", "to": "EDI", "carrier": "BA", "type": "final"},
        ]
        assert any(not r.passed for r in self._check(segs, "LHR"))

    def test_return_to_origin_at_end_passes(self):
        segs = [
            {"from": "SYD", "to": "NRT", "carrier": "QF"},
            {"from": "NRT", "to": "LAX", "carrier": "JL"},
            {"from": "LAX", "to": "MEL", "carrier": "QF"},
            {"from": "MEL", "to": "SYD", "carrier": "QF", "type": "final"},
        ]
        assert all(r.passed for r in self._check(segs, "SYD"))

    def test_trailing_od_surface_through_origin_city_ignored(self):
        """Surface after the last flight is origin-destination surface, not
        part of the journey."""
        segs = [
            {"from": "LHR", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "LHR", "carrier": "CX"},
            {"from": "LHR", "to": "EDI", "type": "surface"},
        ]
        assert all(r.passed for r in self._check(segs, "LHR"))

    def test_intermediate_surface_through_origin_fails(self):
        segs = [
            {"from": "LHR", "to": "CDG", "carrier": "BA"},
            {"from": "CDG", "to": "LHR", "type": "surface"},
            {"from": "LHR", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "HKG", "carrier": "CX"},
            {"from": "HKG", "to": "LHR", "carrier": "CX", "type": "final"},
        ]
        assert any(not r.passed for r in self._check(segs, "LHR"))

    def test_unknown_origin_does_not_crash(self):
        segs = [
            {"from": "ZZZ", "to": "JFK", "carrier": "BA"},
            {"from": "JFK", "to": "ZZZ", "carrier": "BA"},
        ]
        results = self._check(segs, "ZZZ")
        assert all(r.passed for r in results)
