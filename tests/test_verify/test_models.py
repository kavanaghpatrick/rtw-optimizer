"""Tests for D-class verification models."""

import datetime

import pytest

from rtw.verify.models import (
    AlternateDateResult,
    DClassResult,
    DClassStatus,
    FlightAvailability,
    SegmentVerification,
    VerifyResult,
)


class TestDClassStatus:
    def test_all_statuses(self):
        assert set(DClassStatus) == {
            DClassStatus.AVAILABLE,
            DClassStatus.NOT_AVAILABLE,
            DClassStatus.UNKNOWN,
            DClassStatus.ERROR,
            DClassStatus.CACHED,
        }


class TestDClassResult:
    def test_available(self):
        r = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=5,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
        )
        assert r.available is True
        assert r.display_code == "D5"
        assert r.seats == 5

    def test_not_available(self):
        r = DClassResult(
            status=DClassStatus.NOT_AVAILABLE,
            seats=0,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
        )
        assert r.available is False
        assert r.display_code == "D0"

    def test_unknown(self):
        r = DClassResult(
            status=DClassStatus.UNKNOWN,
            seats=0,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
        )
        assert r.available is False
        assert r.display_code == "D?"

    def test_error(self):
        r = DClassResult(
            status=DClassStatus.ERROR,
            seats=0,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
            error_message="timeout",
        )
        assert r.available is False
        assert r.display_code == "D!"

    def test_serialization_roundtrip(self):
        r = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=9,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
            flight_number="CX252",
            from_cache=True,
            alternate_dates=[
                AlternateDateResult(date=datetime.date(2026, 3, 11), seats=7, offset_days=1),
            ],
        )
        data = r.model_dump(mode="json")
        r2 = DClassResult.model_validate(data)
        assert r2.status == DClassStatus.AVAILABLE
        assert r2.seats == 9
        assert r2.carrier == "CX"
        assert r2.flight_number == "CX252"
        assert r2.from_cache is True
        assert len(r2.alternate_dates) == 1
        assert r2.alternate_dates[0].seats == 7

    def test_best_alternate_none(self):
        r = DClassResult(
            status=DClassStatus.NOT_AVAILABLE,
            seats=0,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
        )
        assert r.best_alternate is None

    def test_best_alternate(self):
        r = DClassResult(
            status=DClassStatus.NOT_AVAILABLE,
            seats=0,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
            alternate_dates=[
                AlternateDateResult(date=datetime.date(2026, 3, 8), seats=0, offset_days=-2),
                AlternateDateResult(date=datetime.date(2026, 3, 11), seats=3, offset_days=1),
                AlternateDateResult(date=datetime.date(2026, 3, 12), seats=9, offset_days=2),
            ],
        )
        best = r.best_alternate
        assert best is not None
        assert best.seats == 9
        assert best.offset_days == 2


class TestAlternateDateResult:
    def test_valid(self):
        a = AlternateDateResult(date=datetime.date(2026, 3, 11), seats=5, offset_days=1)
        assert a.seats == 5
        assert a.offset_days == 1

    def test_seats_bounds(self):
        with pytest.raises(Exception):
            AlternateDateResult(date=datetime.date(2026, 3, 11), seats=10, offset_days=1)


class TestVerifyResult:
    def _make_result(self, statuses):
        """Helper: build VerifyResult with given D-class statuses."""
        segments = []
        for i, (stype, status, seats) in enumerate(statuses):
            dclass = None
            if status is not None:
                flights = []
                if status == DClassStatus.AVAILABLE and seats > 0:
                    flights = [
                        FlightAvailability(
                            carrier="CX",
                            origin="LHR",
                            destination="HKG",
                            seats=seats,
                            stops=0,
                        )
                    ]
                dclass = DClassResult(
                    status=status,
                    seats=seats,
                    carrier="CX",
                    origin="LHR",
                    destination="HKG",
                    target_date=datetime.date(2026, 3, 10),
                    flights=flights,
                )
            segments.append(
                SegmentVerification(
                    index=i,
                    segment_type=stype,
                    origin="LHR",
                    destination="HKG",
                    carrier="CX",
                    dclass=dclass,
                )
            )
        return VerifyResult(option_id=1, segments=segments)

    def test_all_available(self):
        r = self._make_result(
            [
                ("FLOWN", DClassStatus.AVAILABLE, 9),
                ("FLOWN", DClassStatus.AVAILABLE, 5),
                ("FLOWN", DClassStatus.AVAILABLE, 3),
            ]
        )
        assert r.confirmed == 3
        assert r.total_flown == 3
        assert r.percentage == 100.0
        assert r.fully_bookable is True

    def test_partial_available(self):
        r = self._make_result(
            [
                ("FLOWN", DClassStatus.AVAILABLE, 9),
                ("FLOWN", DClassStatus.NOT_AVAILABLE, 0),
                ("FLOWN", DClassStatus.AVAILABLE, 3),
            ]
        )
        assert r.confirmed == 2
        assert r.total_flown == 3
        assert r.percentage == pytest.approx(66.67, abs=0.1)
        assert r.fully_bookable is False

    def test_surface_segments_excluded(self):
        r = self._make_result(
            [
                ("FLOWN", DClassStatus.AVAILABLE, 9),
                ("SURFACE", None, 0),
                ("FLOWN", DClassStatus.AVAILABLE, 5),
            ]
        )
        assert r.confirmed == 2
        assert r.total_flown == 2
        assert r.percentage == 100.0
        assert r.fully_bookable is True

    def test_empty_vacuously_true(self):
        r = VerifyResult(option_id=1, segments=[])
        assert r.confirmed == 0
        assert r.total_flown == 0
        assert r.percentage == 0.0
        assert r.fully_bookable is True

    def test_all_surface_vacuously_true(self):
        r = self._make_result(
            [
                ("SURFACE", None, 0),
                ("SURFACE", None, 0),
            ]
        )
        assert r.total_flown == 0
        assert r.fully_bookable is True


class TestFlightAvailability:
    def test_basic_creation(self):
        f = FlightAvailability(
            carrier="CX",
            flight_number="CX252",
            origin="LHR",
            destination="HKG",
            depart_time="03/10/26 11:00 AM",
            arrive_time="03/11/26 7:00 AM",
            aircraft="77W",
            seats=9,
            booking_class="D",
            stops=0,
        )
        assert f.carrier == "CX"
        assert f.flight_number == "CX252"
        assert f.seats == 9
        assert f.stops == 0

    def test_defaults(self):
        f = FlightAvailability()
        assert f.carrier is None
        assert f.flight_number is None
        assert f.seats == 0
        assert f.booking_class == "D"
        assert f.stops == 0

    def test_seats_bounds(self):
        with pytest.raises(Exception):
            FlightAvailability(seats=10)
        with pytest.raises(Exception):
            FlightAvailability(seats=-1)

    def test_serialization_roundtrip(self):
        f = FlightAvailability(
            carrier="QF",
            flight_number="QF11",
            seats=6,
            aircraft="388",
        )
        data = f.model_dump(mode="json")
        f2 = FlightAvailability.model_validate(data)
        assert f2.carrier == "QF"
        assert f2.flight_number == "QF11"
        assert f2.seats == 6


class TestDClassResultWithFlights:
    def _make_flights(self):
        return [
            FlightAvailability(
                carrier="CX",
                flight_number="CX252",
                seats=9,
                origin="LHR",
                destination="HKG",
                depart_time="03/10/26 11:00 AM",
            ),
            FlightAvailability(
                carrier="CX",
                flight_number="CX254",
                seats=6,
                origin="LHR",
                destination="HKG",
                depart_time="03/10/26 10:05 PM",
            ),
            FlightAvailability(
                carrier="CX",
                flight_number="CX256",
                seats=0,
                origin="LHR",
                destination="HKG",
                depart_time="03/10/26 8:15 PM",
            ),
            FlightAvailability(
                carrier="BA",
                flight_number="BA708",
                seats=9,
                origin="LHR",
                destination="HKG",
                depart_time="03/10/26 6:30 AM",
            ),
        ]

    def test_flight_count(self):
        r = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=9,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
            flights=self._make_flights(),
        )
        assert r.flight_count == 4

    def test_available_count(self):
        r = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=9,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
            flights=self._make_flights(),
        )
        assert r.available_count == 3  # CX252(9), CX254(6), BA708(9)

    def test_available_flights_sorted(self):
        r = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=9,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
            flights=self._make_flights(),
        )
        avail = r.available_flights
        assert len(avail) == 3
        # Sorted by seats desc, then departure time string asc
        assert avail[0].seats == 9
        assert avail[1].seats == 9
        assert avail[2].seats == 6
        assert avail[2].flight_number == "CX254"  # D6 last
        # D0 flight (CX256) should be excluded
        assert all(f.seats > 0 for f in avail)

    def test_display_code_with_flights(self):
        r = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=9,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
            flights=self._make_flights(),
        )
        assert r.display_code == "D9 (3 ns)"

    def test_display_code_no_flights(self):
        r = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=9,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
        )
        assert r.display_code == "D9"

    def test_display_code_all_d0(self):
        flights = [
            FlightAvailability(
                carrier="CX", flight_number="CX252", seats=0, origin="LHR", destination="HKG"
            ),
            FlightAvailability(
                carrier="CX", flight_number="CX254", seats=0, origin="LHR", destination="HKG"
            ),
        ]
        r = DClassResult(
            status=DClassStatus.NOT_AVAILABLE,
            seats=0,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
            flights=flights,
        )
        assert r.display_code == "D0* (0 conn)"

    def test_serialization_with_flights(self):
        r = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=9,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
            flights=self._make_flights(),
        )
        data = r.model_dump(mode="json")
        r2 = DClassResult.model_validate(data)
        assert r2.flight_count == 4
        assert r2.available_count == 3
        assert r2.flights[0].flight_number == "CX252"


class TestBookingClassDisplay:
    """Test display_code with different booking classes.

    H on AA is now the fallback class (D is primary), so these exercise
    display_code rendering for a fallback-class result.
    """

    def test_h_class_available(self):
        r = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=9,
            carrier="AA",
            origin="JFK",
            destination="LHR",
            target_date=datetime.date(2026, 3, 10),
            booking_class="H",
        )
        assert r.display_code == "H9"

    def test_h_class_not_available(self):
        r = DClassResult(
            status=DClassStatus.NOT_AVAILABLE,
            seats=0,
            carrier="AA",
            origin="JFK",
            destination="LHR",
            target_date=datetime.date(2026, 3, 10),
            booking_class="H",
        )
        assert r.display_code == "H0"

    def test_h_class_unknown(self):
        r = DClassResult(
            status=DClassStatus.UNKNOWN,
            seats=0,
            carrier="AA",
            origin="JFK",
            destination="LHR",
            target_date=datetime.date(2026, 3, 10),
            booking_class="H",
        )
        assert r.display_code == "H?"

    def test_h_class_error(self):
        r = DClassResult(
            status=DClassStatus.ERROR,
            seats=0,
            carrier="AA",
            origin="JFK",
            destination="LHR",
            target_date=datetime.date(2026, 3, 10),
            booking_class="H",
            error_message="timeout",
        )
        assert r.display_code == "H!"

    def test_h_class_with_flights(self):
        flights = [
            FlightAvailability(
                carrier="AA",
                flight_number="AA100",
                seats=9,
                origin="JFK",
                destination="LHR",
                booking_class="H",
            ),
            FlightAvailability(
                carrier="AA",
                flight_number="AA106",
                seats=0,
                origin="JFK",
                destination="LHR",
                booking_class="H",
            ),
        ]
        r = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=9,
            carrier="AA",
            origin="JFK",
            destination="LHR",
            target_date=datetime.date(2026, 3, 10),
            booking_class="H",
            flights=flights,
        )
        assert r.display_code == "H9 (1 ns)"

    def test_default_booking_class_is_d(self):
        r = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=5,
            carrier="CX",
            origin="LHR",
            destination="HKG",
            target_date=datetime.date(2026, 3, 10),
        )
        assert r.booking_class == "D"
        assert r.display_code == "D5"

    def test_booking_class_serialization_roundtrip(self):
        r = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=9,
            carrier="AA",
            origin="JFK",
            destination="LHR",
            target_date=datetime.date(2026, 3, 10),
            booking_class="H",
        )
        data = r.model_dump(mode="json")
        r2 = DClassResult.model_validate(data)
        assert r2.booking_class == "H"
        assert r2.display_code == "H9"

    def test_flight_availability_h_class(self):
        f = FlightAvailability(
            carrier="AA",
            flight_number="AA100",
            seats=9,
            booking_class="H",
        )
        assert f.booking_class == "H"


# ------------------------------------------------------------------
# Nonstop filtering, display codes and connection options
# ------------------------------------------------------------------

_DATE = datetime.date(2026, 9, 15)


def _flight(origin, dest, seats, stops=0, carrier=None, flight_number=None):
    """Build a FlightAvailability for testing."""
    return FlightAvailability(
        carrier=carrier,
        flight_number=flight_number,
        origin=origin,
        destination=dest,
        seats=seats,
        stops=stops,
    )


def _dclass(origin, dest, flights, carrier="QR", status=DClassStatus.AVAILABLE):
    """Build a DClassResult with given flights."""
    best = max((f.seats for f in flights), default=0)
    return DClassResult(
        status=status,
        seats=best,
        carrier=carrier,
        origin=origin,
        destination=dest,
        target_date=_DATE,
        flights=flights,
    )


# ------------------------------------------------------------------
# DClassResult.nonstop_flights
# ------------------------------------------------------------------


class TestNonstopFlights:
    """DClassResult.nonstop_flights property."""

    def test_filters_to_nonstop_only(self):
        dc = _dclass(
            "LAX",
            "HEL",
            [
                _flight("LAX", "HEL", 9, stops=2),  # multi-stop
                _flight("LAX", "JFK", 7, stops=0),  # wrong destination
                _flight("LAX", "HEL", 5, stops=0),  # nonstop — keep
            ],
        )
        ns = dc.nonstop_flights
        assert len(ns) == 1
        assert ns[0].seats == 5
        assert ns[0].stops == 0

    def test_empty_when_no_nonstops(self):
        dc = _dclass(
            "LAX",
            "HEL",
            [
                _flight("LAX", "HEL", 9, stops=2),
                _flight("LAX", "DFW", 7, stops=0),
                _flight("DFW", "HEL", 9, stops=0),
            ],
        )
        assert dc.nonstop_flights == []

    def test_excludes_zero_seat_nonstops(self):
        dc = _dclass(
            "DOH",
            "SYD",
            [
                _flight("DOH", "SYD", 0, stops=0),  # nonstop but sold out
                _flight("DOH", "SYD", 7, stops=1),  # 1-stop with seats
            ],
        )
        assert dc.nonstop_flights == []

    def test_all_nonstops_returned(self):
        dc = _dclass(
            "HND",
            "LAX",
            [
                _flight("HND", "LAX", 7, stops=0),
                _flight("HND", "LAX", 9, stops=0, flight_number="JL16"),
                _flight("HND", "LAX", 3, stops=0),
            ],
        )
        assert len(dc.nonstop_flights) == 3

    def test_empty_flights_list(self):
        dc = _dclass("LHR", "HEL", [])
        assert dc.nonstop_flights == []


# ------------------------------------------------------------------
# DClassResult.has_nonstop / nonstop_seats
# ------------------------------------------------------------------


class TestHasNonstop:
    def test_true_when_nonstop_exists(self):
        dc = _dclass(
            "DOH",
            "SYD",
            [
                _flight("DOH", "SYD", 9, stops=0),
            ],
        )
        assert dc.has_nonstop is True

    def test_false_when_connections_only(self):
        dc = _dclass(
            "LAX",
            "HEL",
            [
                _flight("LAX", "HEL", 9, stops=2),
            ],
        )
        assert dc.has_nonstop is False

    def test_false_when_no_flights(self):
        dc = _dclass("LHR", "JFK", [])
        assert dc.has_nonstop is False


class TestNonstopSeats:
    def test_returns_best_nonstop(self):
        dc = _dclass(
            "HND",
            "LAX",
            [
                _flight("HND", "LAX", 7, stops=0),
                _flight("HND", "LAX", 9, stops=0),
                _flight("HND", "LAX", 3, stops=0),
            ],
        )
        assert dc.nonstop_seats == 9

    def test_zero_when_no_nonstops(self):
        dc = _dclass(
            "LAX",
            "HEL",
            [
                _flight("LAX", "HEL", 9, stops=2),
            ],
        )
        assert dc.nonstop_seats == 0

    def test_ignores_connection_seats(self):
        dc = _dclass(
            "LAX",
            "HEL",
            [
                _flight("LAX", "HEL", 9, stops=2),  # connection D9
                _flight("LAX", "HEL", 3, stops=0),  # nonstop D3
            ],
        )
        assert dc.nonstop_seats == 3


# ------------------------------------------------------------------
# DClassResult.display_code
# ------------------------------------------------------------------


class TestDisplayCode:
    def test_nonstop_shows_ns(self):
        dc = _dclass(
            "DOH",
            "SYD",
            [
                _flight("DOH", "SYD", 9, stops=0),
                _flight("DOH", "SYD", 7, stops=0),
            ],
        )
        assert dc.display_code == "D9 (2 ns)"

    def test_connection_only_shows_star(self):
        dc = _dclass(
            "LAX",
            "HEL",
            [
                _flight("LAX", "HEL", 9, stops=2),
                _flight("LAX", "DFW", 5, stops=0),
                _flight("DFW", "HEL", 9, stops=0),
            ],
        )
        assert "*" in dc.display_code
        assert "conn" in dc.display_code

    def test_error_shows_bang(self):
        dc = DClassResult(
            status=DClassStatus.ERROR,
            carrier="QR",
            origin="DOH",
            destination="SYD",
            target_date=_DATE,
        )
        assert dc.display_code == "D!"

    def test_unknown_shows_question(self):
        dc = DClassResult(
            status=DClassStatus.UNKNOWN,
            carrier="QR",
            origin="DOH",
            destination="SYD",
            target_date=_DATE,
        )
        assert dc.display_code == "D?"

    def test_no_flights_shows_bare_seats(self):
        dc = DClassResult(
            status=DClassStatus.AVAILABLE,
            seats=5,
            carrier="QR",
            origin="DOH",
            destination="SYD",
            target_date=_DATE,
        )
        assert dc.display_code == "D5"


# ------------------------------------------------------------------
# VerifyResult.confirmed (nonstop-only)
# ------------------------------------------------------------------


def _seg(origin, dest, carrier, dclass_result):
    """Build a SegmentVerification for testing."""
    seg = SegmentVerification(
        index=0,
        segment_type="FLOWN",
        origin=origin,
        destination=dest,
        carrier=carrier,
    )
    seg.dclass = dclass_result
    return seg


class TestVerifyResultConfirmed:
    def test_counts_nonstop_only(self):
        result = VerifyResult(
            option_id=1,
            segments=[
                _seg(
                    "DOH",
                    "SYD",
                    "QR",
                    _dclass(
                        "DOH",
                        "SYD",
                        [
                            _flight("DOH", "SYD", 9, stops=0),  # nonstop
                        ],
                    ),
                ),
                _seg(
                    "LAX",
                    "HEL",
                    "AY",
                    _dclass(
                        "LAX",
                        "HEL",
                        [
                            _flight("LAX", "HEL", 9, stops=2),  # connection only
                        ],
                    ),
                ),
            ],
        )
        assert result.confirmed == 1
        assert result.confirmed_any == 2
        assert result.fully_bookable is False

    def test_all_nonstop(self):
        result = VerifyResult(
            option_id=1,
            segments=[
                _seg(
                    "LHR",
                    "HEL",
                    "AY",
                    _dclass(
                        "LHR",
                        "HEL",
                        [
                            _flight("LHR", "HEL", 9, stops=0),
                        ],
                    ),
                ),
                _seg(
                    "HEL",
                    "DOH",
                    "QR",
                    _dclass(
                        "HEL",
                        "DOH",
                        [
                            _flight("HEL", "DOH", 9, stops=0),
                        ],
                    ),
                ),
            ],
        )
        assert result.confirmed == 2
        assert result.fully_bookable is True

    def test_connection_only_segments(self):
        conn_dc = _dclass(
            "LAX",
            "HEL",
            [
                _flight("LAX", "HEL", 9, stops=2),
            ],
        )
        result = VerifyResult(
            option_id=1,
            segments=[
                _seg(
                    "DOH",
                    "SYD",
                    "QR",
                    _dclass(
                        "DOH",
                        "SYD",
                        [
                            _flight("DOH", "SYD", 9, stops=0),
                        ],
                    ),
                ),
                _seg("LAX", "HEL", "AY", conn_dc),
            ],
        )
        conn_segs = result.connection_only_segments
        assert len(conn_segs) == 1
        assert conn_segs[0].origin == "LAX"
        assert conn_segs[0].destination == "HEL"

    def test_surface_segments_ignored(self):
        surface_seg = SegmentVerification(
            index=0,
            segment_type="SURFACE",
            origin="NRT",
            destination="HND",
        )
        result = VerifyResult(
            option_id=1,
            segments=[
                surface_seg,
                _seg(
                    "HND",
                    "LAX",
                    "JL",
                    _dclass(
                        "HND",
                        "LAX",
                        [
                            _flight("HND", "LAX", 9, stops=0),
                        ],
                    ),
                ),
            ],
        )
        assert result.total_flown == 1
        assert result.confirmed == 1


# ------------------------------------------------------------------
# Connection options: only complete origin->destination chains count
# ------------------------------------------------------------------


class TestConnectionOptions:
    def test_leg_seats_without_complete_chain_do_not_count(self):
        """Nonstop D0, SIN-BKK D9 but BKK-HKG D0: no bookable connection."""
        dc = _dclass(
            "SIN",
            "HKG",
            [
                _flight("SIN", "HKG", 0, stops=0),
                _flight("SIN", "BKK", 9, stops=0),
                _flight("BKK", "HKG", 0, stops=0),
            ],
            carrier="CX",
            status=DClassStatus.NOT_AVAILABLE,
        )
        assert dc.has_nonstop is False
        assert len(dc.connection_options) == 1
        assert dc.available_connections == []
        assert dc.connection_seats == 0
        assert dc.display_code == "D0* (0 conn)"

    def test_connection_limited_by_lowest_leg(self):
        dc = _dclass(
            "LHR",
            "HKG",
            [
                _flight("LHR", "HKG", 0, stops=0),
                _flight("LHR", "BRU", 9, stops=0),
                _flight("BRU", "HKG", 4, stops=0),
            ],
            carrier="CX",
            status=DClassStatus.NOT_AVAILABLE,
        )
        assert dc.connection_seats == 4
        assert dc.display_code == "D4* (1 conn)"

    def test_unrelated_leg_never_counts(self):
        dc = _dclass(
            "LHR",
            "HKG",
            [
                _flight("LHR", "HKG", 0, stops=0),
                _flight("BRU", "MUC", 9, stops=0),
            ],
            carrier="CX",
            status=DClassStatus.NOT_AVAILABLE,
        )
        assert dc.connection_options == []
        result = VerifyResult(option_id=1, segments=[_seg("LHR", "HKG", "CX", dc)])
        assert result.connection_only_segments == []
        assert result.confirmed_any == 0
