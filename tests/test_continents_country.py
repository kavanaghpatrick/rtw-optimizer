"""Tests for country helpers, the Europe-Middle East zones (Rule 3015 0) and
the origin-destination surface sector list (Rule 3015 4(c))."""

from rtw.continents import (
    AFRICA_COUNTRIES,
    EUROPE_ZONE,
    EUROPE_ZONE_COUNTRIES,
    MIDDLE_EAST_COUNTRIES,
    MIDDLE_EAST_ZONE,
    check_open_jaw_permitted,
    get_country,
    get_country_name,
    get_eu_me_zone,
    get_us_state,
    is_in_us_state,
)


class TestGetCountry:
    def test_known_airports(self):
        assert get_country("SYD") == "AU"
        assert get_country("LHR") == "GB"
        assert get_country("JFK") == "US"
        assert get_country("NRT") == "JP"
        assert get_country("DOH") == "QA"

    def test_unknown_airport(self):
        assert get_country("ZZZ") is None

    def test_case_insensitive(self):
        assert get_country("syd") == "AU"
        assert get_country("Lhr") == "GB"


class TestGetCountryName:
    def test_known_countries(self):
        assert get_country_name("GB") == "United Kingdom"
        assert get_country_name("AU") == "Australia"
        assert get_country_name("US") == "United States"

    def test_unknown_falls_back(self):
        assert get_country_name("XX") == "XX"

    def test_case_insensitive(self):
        assert get_country_name("gb") == "United Kingdom"


class TestMiddleEastCountries:
    def test_named_in_paragraph_0(self):
        """Rule 3015 0: "Middle East (including Egypt, Libya and Sudan)"."""
        for code in ["EG", "LY", "SD"]:
            assert code in MIDDLE_EAST_COUNTRIES

    def test_iata_within_middle_east_sub_area(self):
        """IATA First Schedule "Within Middle East": Bahrain, Egypt, Iran, Iraq,
        Israel, Jordan, Kuwait, Lebanon, Oman, Palestinian Territories, Qatar,
        Saudi Arabia, South Sudan, Sudan, Syria, UAE, Yemen."""
        iata = {
            "BH",
            "EG",
            "IR",
            "IQ",
            "IL",
            "JO",
            "KW",
            "LB",
            "OM",
            "PS",
            "QA",
            "SA",
            "SS",
            "SD",
            "SY",
            "AE",
            "YE",
        }
        assert MIDDLE_EAST_COUNTRIES == iata | {"LY"}

    def test_does_not_contain_turkey(self):
        assert "TR" not in MIDDLE_EAST_COUNTRIES

    def test_europe_zone_countries_named_in_paragraph_0(self):
        """Rule 3015 0: "Europe (including Algeria, Morocco, Russia west of the
        Urals and Tunisia)"."""
        for code in ["DZ", "MA", "TN"]:
            assert code in EUROPE_ZONE_COUNTRIES
            assert code not in MIDDLE_EAST_COUNTRIES
        assert not (EUROPE_ZONE_COUNTRIES & MIDDLE_EAST_COUNTRIES)


class TestEuMeZone:
    def test_europe_zone_airports(self):
        for apt in ["LHR", "MAD", "IST", "CMN", "RAK", "ALG", "TUN", "LED", "SVO"]:
            assert get_eu_me_zone(apt) == EUROPE_ZONE, apt

    def test_middle_east_zone_airports(self):
        for apt in ["DOH", "AMM", "DXB", "CAI", "TIP", "KRT", "IKA", "JUB"]:
            assert get_eu_me_zone(apt) == MIDDLE_EAST_ZONE, apt

    def test_outside_eu_me_has_no_zone(self):
        for apt in ["JNB", "NRT", "JFK", "SYD", "ZZZ"]:
            assert get_eu_me_zone(apt) is None, apt

    def test_names_for_zone_countries(self):
        assert get_country_name("LY") == "Libya"
        assert get_country_name("SD") == "Sudan"
        assert get_country_name("IR") == "Iran"


class TestUsState:
    def test_us_airports_return_state(self):
        assert get_us_state("ANC") == "Alaska"
        assert get_us_state("HNL") == "Hawaii"
        assert get_us_state("PSP") == "California"
        assert get_us_state("SAV") == "Georgia"
        assert get_us_state("DCA") == "District of Columbia"

    def test_non_us_and_unknown_return_none(self):
        assert get_us_state("YVR") is None
        assert get_us_state("LHR") is None
        assert get_us_state("ZZZ") is None

    def test_is_in_us_state(self):
        assert is_in_us_state("FAI", "Alaska")
        assert not is_in_us_state("SEA", "Alaska")
        assert not is_in_us_state("YVR", "British Columbia")


class TestAfricaCountries:
    def test_non_empty(self):
        assert len(AFRICA_COUNTRIES) > 0

    def test_contains_key_countries(self):
        assert "ZA" in AFRICA_COUNTRIES
        assert "KE" in AFRICA_COUNTRIES
        assert "ET" in AFRICA_COUNTRIES


class TestCheckOpenJawPermitted:
    def test_same_country_uk(self):
        result = check_open_jaw_permitted("LHR", "MAN")
        assert result.permitted is True
        assert "United Kingdom" in result.reason

    def test_us_canada(self):
        result = check_open_jaw_permitted("JFK", "YYZ")
        assert result.permitted is True

    def test_not_permitted(self):
        result = check_open_jaw_permitted("LHR", "CDG")
        assert result.permitted is False

    def test_middle_east(self):
        result = check_open_jaw_permitted("DOH", "AMM")
        assert result.permitted is True
        assert "Middle East" in result.reason

    def test_middle_east_includes_sudan_libya_iran(self):
        """4(c)b "within the Middle East" uses the paragraph 0 Middle East zone."""
        for origin, dest in [("AMM", "KRT"), ("DOH", "KRT"), ("CAI", "TIP"), ("DOH", "IKA")]:
            result = check_open_jaw_permitted(origin, dest)
            assert result.permitted is True, (origin, dest)
            assert "Middle East" in result.reason

    def test_europe_zone_is_not_middle_east(self):
        """Turkey and Morocco are the Europe zone, so no 4(c)b open jaw."""
        assert check_open_jaw_permitted("AMM", "IST").permitted is False
        assert check_open_jaw_permitted("CMN", "CAI").permitted is False

    def test_egypt_to_sub_saharan_africa_not_permitted(self):
        """Egypt is Middle East, not Africa, so 4(c)f does not cover CAI-NBO."""
        assert check_open_jaw_permitted("CAI", "NBO").permitted is False

    def test_africa(self):
        result = check_open_jaw_permitted("JNB", "NBO")
        assert result.permitted is True
        assert "Africa" in result.reason

    def test_hk_china(self):
        result = check_open_jaw_permitted("HKG", "PVG")
        assert result.permitted is True

    def test_my_sg(self):
        result = check_open_jaw_permitted("KUL", "SIN")
        assert result.permitted is True

    def test_maldives_sri_lanka(self):
        result = check_open_jaw_permitted("MLE", "CMB")
        assert result.permitted is True

    def test_maldives_india(self):
        assert check_open_jaw_permitted("MLE", "BLR").permitted is True

    def test_sri_lanka_india_not_permitted(self):
        """4(c)g is "between Maldives and Sri Lanka/India", not Sri Lanka-India."""
        assert check_open_jaw_permitted("CMB", "MAA").permitted is False

    def test_unknown_airport(self):
        result = check_open_jaw_permitted("ZZZ", "LHR")
        assert result.permitted is False
