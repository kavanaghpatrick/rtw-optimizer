"""Tests for rtw.airports shared module."""

from rtw.airports import airports_db, get_subdivision


class TestAirportsDB:
    def test_airports_db_is_populated(self):
        """Airport database should have 5000+ entries."""
        assert len(airports_db) > 5000

    def test_airports_db_contains_common_codes(self):
        """Database should contain major hub codes."""
        for code in ["JFK", "LHR", "NRT", "SYD", "CAI"]:
            assert code in airports_db, f"{code} missing from airports_db"


class TestGetSubdivision:
    def test_us_states(self):
        assert get_subdivision("ANC") == "Alaska"
        assert get_subdivision("PSP") == "California"
        assert get_subdivision("SAV") == "Georgia"
        assert get_subdivision("IAD") == "District of Columbia"

    def test_other_countries(self):
        assert get_subdivision("YVR") == "British Columbia"

    def test_case_insensitive(self):
        assert get_subdivision("anc") == "Alaska"

    def test_unknown_and_blank(self):
        assert get_subdivision("ZZZ") is None
        assert get_subdivision("GUM") is None  # airportsdata has no subd for Guam
