"""Continent coverage: every airport must land in the right oneworld continent.

Sources: Rule 3015 0 (27 FEB 2026 filing: continent definitions and the
countries it names) and, for every country it does not name, the IATA First
Schedule sub-area lists cited in rtw/data/continents.yaml.
"""

from pathlib import Path

import pytest
import yaml

from rtw.airports import airports_db
from rtw.continents import (
    _COUNTRIES,
    _COUNTRY_TO_CONTINENT,
    AFRICA_COUNTRIES,
    MIDDLE_EAST_COUNTRIES,
    get_continent,
)
from rtw.models import Continent, Itinerary
from rtw.validator import Validator, build_context

FIXTURES = Path(__file__).parent / "fixtures"

with open(FIXTURES / "oneworld_stations.yaml") as _f:
    _STATIONS: dict[str, list[str]] = yaml.safe_load(_f)

_STATION_CASES = [(apt, cont) for cont, apts in _STATIONS.items() for apt in apts]

# Countries the rule text does not place, left unmapped on purpose so the
# validator reports them instead of guessing. Keep in sync with the comment at
# the top of the countries block in rtw/data/continents.yaml.
_DELIBERATELY_UNMAPPED = {"AQ", "EH", "FK", "GL", "SH", "TL", "UM"}


class TestOneworldStationCoverage:
    @pytest.mark.parametrize("airport,expected", _STATION_CASES)
    def test_station_resolves_to_expected_continent(self, airport, expected):
        assert airport in airports_db, f"{airport} missing from airportsdata"
        assert get_continent(airport) == Continent(expected)


class TestCountryCoverage:
    def test_every_airportsdata_country_is_mapped_or_documented(self):
        """Every country with an IATA airport resolves, apart from the
        documented rule-silent list. A new country in airportsdata fails here
        until someone decides where it belongs."""
        countries = {info["country"] for info in airports_db.values()}
        handled = set(_COUNTRY_TO_CONTINENT) | {"RU"} | _DELIBERATELY_UNMAPPED
        assert sorted(countries - handled) == []

    def test_unmapped_list_is_really_unmapped(self):
        assert not (_DELIBERATELY_UNMAPPED & set(_COUNTRY_TO_CONTINENT))

    def test_every_airport_in_mapped_country_resolves(self):
        missing = [
            code
            for code, info in airports_db.items()
            if info["country"] not in _DELIBERATELY_UNMAPPED and get_continent(code) is None
        ]
        assert missing == []

    def test_deliberately_unmapped_airport_returns_none(self):
        # Nuuk, Greenland: IATA Area 1 but the rule text names no continent.
        assert get_continent("GOH") is None


class TestRegressionPoints:
    @pytest.mark.parametrize("airport", ["ANU", "GCM", "AUA", "BGI", "SXM", "CUR"])
    def test_caribbean_is_north_america(self, airport):
        assert get_continent(airport) == Continent.N_AMERICA

    @pytest.mark.parametrize("airport", ["LCA", "MLA", "KEF", "RIX", "TLL", "VNO", "BEY"])
    def test_europe_middle_east(self, airport):
        assert get_continent(airport) == Continent.EU_ME

    @pytest.mark.parametrize("airport", ["MFM", "GUM", "SPN", "ROR", "MAJ", "PNI"])
    def test_tc3_south_east_asia(self, airport):
        assert get_continent(airport) == Continent.ASIA

    @pytest.mark.parametrize("airport", ["RAR", "PPG", "INU"])
    def test_south_west_pacific(self, airport):
        assert get_continent(airport) == Continent.SWP


class TestParagraph0NamedCountries:
    """Rule 3015 0 places these countries explicitly."""

    @pytest.mark.parametrize("airport", ["ALG", "CMN", "RAK", "TUN", "LED"])
    def test_europe_zone(self, airport):
        # Algeria, Morocco, Tunisia, Russia west of the Urals
        assert get_continent(airport) == Continent.EU_ME

    @pytest.mark.parametrize("airport", ["CAI", "HRG", "SSH", "LXR", "TIP", "BEN", "KRT"])
    def test_middle_east_zone_not_africa(self, airport):
        # Egypt, Libya, Sudan
        assert get_continent(airport) == Continent.EU_ME

    @pytest.mark.parametrize("airport", ["ALA", "NQZ", "OSS", "DYU", "ASB", "TAS", "OVB"])
    def test_asia(self, airport):
        # Kazakhstan, Kyrgyzstan, Tajikistan, Turkmenistan, Uzbekistan, Russia east
        assert get_continent(airport) == Continent.ASIA

    @pytest.mark.parametrize("airport", ["PTY", "SJO", "GUA", "BZE", "SJU", "MBJ", "NAS", "BDA"])
    def test_north_america_includes_caribbean_central_america_panama(self, airport):
        assert get_continent(airport) == Continent.N_AMERICA

    @pytest.mark.parametrize("airport", ["HNL", "OGG", "ANC", "MEX", "CUN"])
    def test_hawaii_alaska_mexico_are_north_america(self, airport):
        assert get_continent(airport) == Continent.N_AMERICA

    @pytest.mark.parametrize("airport", ["PPT", "NAN", "AKL"])
    def test_french_polynesia_fiji_nz_are_swp(self, airport):
        # Rule 3015 12 treats French Polynesia as part of SWP.
        assert get_continent(airport) == Continent.SWP

    @pytest.mark.parametrize("airport", ["IKA", "JUB"])
    def test_iata_middle_east_countries_are_eu_me(self, airport):
        # Iran and South Sudan: IATA "Within Middle East" sub-area.
        assert get_continent(airport) == Continent.EU_ME


class TestGuianasInterpretation:
    """Interpretation: Guyana, Suriname and French Guiana are in the IATA
    "Within South America" sub-area and outside IATA's "The Caribbean
    Islands", so paragraph 0's "the Caribbean" does not take them to North
    America."""

    @pytest.mark.parametrize("airport", ["GEO", "PBM", "CAY"])
    def test_guianas_are_south_america(self, airport):
        assert get_continent(airport) == Continent.S_AMERICA


class TestRussiaUrals:
    @pytest.mark.parametrize("airport", ["VVO", "OVB", "KHV", "TJM"])
    def test_east_of_urals_is_asia(self, airport):
        assert get_continent(airport) == Continent.ASIA

    @pytest.mark.parametrize("airport", ["LED", "SVO", "DME", "KGD", "UFA"])
    def test_west_of_urals_is_europe(self, airport):
        assert get_continent(airport) == Continent.EU_ME

    @pytest.mark.parametrize("airport", ["SVX", "CEK", "VKT"])
    def test_boundary_overrides_stay_europe(self, airport):
        assert get_continent(airport) == Continent.EU_ME


class TestRegionalSetsFromYaml:
    def test_africa_set_matches_yaml(self):
        assert AFRICA_COUNTRIES == frozenset(_COUNTRIES["Africa"])

    def test_africa_set_matches_get_continent(self):
        # Johannesburg and Luanda (formerly only in the hardcoded set) agree.
        assert "AO" in AFRICA_COUNTRIES
        assert get_continent("LAD") == Continent.AFRICA
        assert get_continent("JNB") == Continent.AFRICA

    def test_north_africa_not_in_africa_set(self):
        for cc in ("EG", "LY", "MA", "TN", "DZ", "SD"):
            assert cc not in AFRICA_COUNTRIES

    def test_middle_east_all_resolve_to_eu_me(self):
        for cc in MIDDLE_EAST_COUNTRIES:
            assert _COUNTRY_TO_CONTINENT[cc] == "EU_ME"


class TestCaribbeanItinerary:
    """LHR-ANU-MIA-LAX-HKG-LHR used to fail with 'No Atlantic ocean crossing'
    and count Antigua as a Europe stopover."""

    @pytest.fixture
    def itinerary(self, load_yaml):
        return Itinerary(**load_yaml("caribbean_anu_done3.yaml"))

    def test_lhr_anu_is_intercontinental(self, itinerary):
        ctx = build_context(itinerary)
        assert ctx.is_intercontinental[0] is True
        assert ctx.segment_continents[0] == Continent.N_AMERICA
        assert Continent.EU_ME not in ctx.stopovers_per_continent
        assert ctx.unknown_continent_airports == {}

    def test_validates_clean(self, itinerary):
        report = Validator().validate(itinerary)
        assert report.violations == []


class TestIataFirstSchedule:
    """The country lists match Rule 3015 0 plus the IATA First Schedule
    sub-areas (Provisions for the Conduct of the IATA Traffic Conferences,
    cited in rtw/data/continents.yaml), transcribed here as ISO codes."""

    IATA_WITHIN_EUROPE = frozenset(
        {
            "AL",
            "DZ",
            "AD",
            "AM",
            "AT",
            "AZ",
            "BY",
            "BE",
            "BA",
            "BG",
            "HR",
            "CY",
            "CZ",
            "DK",
            "EE",
            "FI",
            "FR",
            "GE",
            "DE",
            "GI",
            "GR",
            "HU",
            "IS",
            "IE",
            "IT",
            "LV",
            "LI",
            "LT",
            "LU",
            "MK",
            "MT",
            "MD",
            "MC",
            "ME",
            "MA",
            "NL",
            "NO",
            "PL",
            "PT",
            "RO",
            "SM",
            "RS",
            "SK",
            "SI",
            "ES",
            "SE",
            "CH",
            "TN",
            "TR",
            "UA",
            "GB",
        }
    )
    IATA_WITHIN_MIDDLE_EAST = frozenset(
        {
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
    )
    IATA_WITHIN_AFRICA = frozenset(
        {
            "AO",
            "BJ",
            "BW",
            "BF",
            "BI",
            "CM",
            "CV",
            "CF",
            "TD",
            "KM",
            "CD",
            "CG",
            "CI",
            "DJ",
            "GQ",
            "ER",
            "ET",
            "GA",
            "GM",
            "GH",
            "GN",
            "GW",
            "KE",
            "LS",
            "LR",
            "LY",
            "MG",
            "MW",
            "ML",
            "MR",
            "MU",
            "YT",
            "MZ",
            "NA",
            "NE",
            "NG",
            "RE",
            "RW",
            "ST",
            "SN",
            "SC",
            "SL",
            "SO",
            "ZA",
            "SZ",
            "TZ",
            "TG",
            "UG",
            "ZM",
            "ZW",
        }
    )
    IATA_ASIA = frozenset(
        {
            # South Asian Subcontinent
            "AF",
            "BD",
            "BT",
            "IN",
            "MV",
            "NP",
            "PK",
            "LK",
            # South East Asia (Russia east of the Urals is resolved in code)
            "BN",
            "KH",
            "CN",
            "TW",
            "CX",
            "CC",
            "GU",
            "HK",
            "ID",
            "KZ",
            "KG",
            "LA",
            "MO",
            "MY",
            "MH",
            "FM",
            "MN",
            "MM",
            "MP",
            "PW",
            "PH",
            "SG",
            "TJ",
            "TH",
            "TM",
            "UZ",
            "VN",
            # Japan/Korea
            "JP",
            "KR",
            "KP",
        }
    )
    IATA_SWP = frozenset(
        {
            "AS",
            "AU",
            "CK",
            "FJ",
            "PF",
            "KI",
            "NR",
            "NC",
            "NZ",
            "NU",
            "NF",
            "PG",
            "WS",
            "SB",
            "TO",
            "TV",
            "VU",
            "WF",
        }
    )
    IATA_WITHIN_SOUTH_AMERICA = frozenset(
        {
            "AR",
            "BO",
            "BR",
            "CL",
            "CO",
            "EC",
            "GF",
            "GY",
            "PA",
            "PY",
            "PE",
            "SR",
            "UY",
            "VE",
        }
    )
    IATA_CARIBBEAN_ISLANDS = frozenset(
        {
            "AI",
            "AG",
            "AW",
            "BB",
            "BQ",
            "KY",
            "CU",
            "CW",
            "DM",
            "DO",
            "GD",
            "GP",
            "HT",
            "JM",
            "MQ",
            "MS",
            "KN",
            "LC",
            "SX",
            "VC",
            "TT",
            "TC",
            "VG",
        }
    )
    IATA_CENTRAL_AMERICA = frozenset({"BZ", "CR", "SV", "GT", "HN", "NI"})

    def _countries(self, continent: str) -> set[str]:
        return set(_COUNTRIES[continent])

    def test_europe_middle_east(self):
        # Libya moves from IATA Africa to the Middle East zone (paragraph 0).
        # Territories follow their sovereign; Kosovo follows its neighbours.
        territories = {"AX", "FO", "GG", "IM", "JE", "XK"}
        expected = self.IATA_WITHIN_EUROPE | self.IATA_WITHIN_MIDDLE_EAST | {"LY"} | territories
        assert self._countries("EU_ME") == expected
        assert MIDDLE_EAST_COUNTRIES == self.IATA_WITHIN_MIDDLE_EAST | {"LY"}

    def test_africa_is_iata_africa_without_libya(self):
        assert self._countries("Africa") == self.IATA_WITHIN_AFRICA - {"LY"}

    def test_asia(self):
        assert self._countries("Asia") == self.IATA_ASIA

    def test_south_west_pacific(self):
        assert self._countries("SWP") == self.IATA_SWP

    def test_south_america_is_iata_without_panama(self):
        # Paragraph 0 moves Panama to North America.
        assert self._countries("S_America") == self.IATA_WITHIN_SOUTH_AMERICA - {"PA"}

    def test_north_america(self):
        # USA, Canada, Mexico, St Pierre and Miquelon, Bermuda, the Bahamas, the
        # Caribbean islands (plus St Barthelemy, French St Martin, Puerto Rico
        # and the US Virgin Islands), Central America and Panama.
        expected = (
            {"US", "CA", "MX", "PM", "BM", "BS", "BL", "MF", "PR", "VI", "PA"}
            | self.IATA_CARIBBEAN_ISLANDS
            | self.IATA_CENTRAL_AMERICA
        )
        assert self._countries("N_America") == expected
