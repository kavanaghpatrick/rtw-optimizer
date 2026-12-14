"""Tests for booking script generator."""

import re

import pytest

from rtw.booking import (
    BookingGenerator,
    BookingScript,
    SegmentScript,
    downgrade_classes,
    fare_booking_class,
)
from rtw.models import Itinerary, TicketType

DONE = TicketType.DONE4
AONE = TicketType.AONE4
LONE = TicketType.LONE4
IONE = TicketType.IONE3


@pytest.fixture
def generator():
    """Create a BookingGenerator instance."""
    return BookingGenerator()


@pytest.fixture
def v3(v3_itinerary):
    """Parse V3 fixture into an Itinerary model."""
    return Itinerary(**v3_itinerary)


@pytest.fixture
def v3_same_city(v3_same_city_itinerary):
    """Original V3 with NRT->HND and TSA->TPE airport changes."""
    return Itinerary(**v3_same_city_itinerary)


# --- Booking class logic ---


class TestBookingClass:
    """Test _get_booking_class() for various carrier/cabin combos."""

    def test_aa_business_is_d(self, generator):
        """AA's primary business RBD is D like every carrier (H is fallback)."""
        assert generator._get_booking_class("AA", DONE) == "D"

    def test_aa_fallback_is_h(self, generator):
        """AA falls back to H when D is sold out; others fall back to B."""
        assert generator._get_fallback_class("AA", DONE) == "H"

    def test_ba_fallback_is_b(self, generator):
        assert generator._get_fallback_class("BA", DONE) == "B"

    def test_surface_fallback_is_none(self, generator):
        assert generator._get_fallback_class(None, DONE) is None

    def test_qr_business_is_d(self, generator):
        """Most carriers use D class for business."""
        assert generator._get_booking_class("QR", DONE) == "D"

    def test_ba_business_is_d(self, generator):
        assert generator._get_booking_class("BA", DONE) == "D"

    def test_jl_business_is_d(self, generator):
        assert generator._get_booking_class("JL", DONE) == "D"

    def test_cx_business_is_d(self, generator):
        assert generator._get_booking_class("CX", DONE) == "D"

    def test_fj_business_is_d(self, generator):
        assert generator._get_booking_class("FJ", DONE) == "D"

    def test_ib_business_is_d(self, generator):
        assert generator._get_booking_class("IB", DONE) == "D"

    def test_economy_is_l(self, generator):
        """Economy class is L for all carriers."""
        assert generator._get_booking_class("AA", LONE) == "L"
        assert generator._get_booking_class("QR", LONE) == "L"
        assert generator._get_booking_class("BA", LONE) == "L"

    def test_first_is_a_on_a_carriers(self, generator):
        """First class is A on AA/BA/CX/MH/QF/QR/JL/WY (Rule 3015 5(b))."""
        assert generator._get_booking_class("AA", AONE) == "A"
        assert generator._get_booking_class("QR", AONE) == "A"

    def test_first_is_d_on_ib_and_as(self, generator):
        assert generator._get_booking_class("IB", AONE) == "D"
        assert generator._get_booking_class("AS", AONE) == "D"

    def test_first_script_uses_per_carrier_classes(self, generator):
        """Each segment of a mixed-carrier AONE3 gets its own 5(b) First code."""
        from pathlib import Path

        import yaml

        path = Path(__file__).parent / "fixtures" / "aone3_hel_first_booking_classes.yaml"
        itin = Itinerary(**yaml.safe_load(path.read_text()))
        scripts = generator._segment_scripts(itin)
        assert [s.booking_class for s in scripts] == ["Y", "D", "D", "D", "A", "D"]
        # 5(b) NOTE: the last step down is Y for First; on AY domestic the fare
        # already books Y, so the only lower code is economy L.
        assert [s.fallback_class for s in scripts] == ["L", "Y", "Y", "Y", "Y", "Y"]

    def test_surface_is_none(self, generator):
        """Surface segments (carrier=None) return None."""
        assert generator._get_booking_class(None, DONE) is None
        assert generator._get_booking_class(None, LONE) is None

    def test_unknown_carrier_defaults_d(self, generator):
        """Unknown carrier defaults to D for business."""
        assert generator._get_booking_class("XX", DONE) == "D"

    def test_case_insensitive(self, generator):
        """Carrier code is case-insensitive."""
        assert generator._get_booking_class("aa", DONE) == "D"
        assert generator._get_booking_class("qr", DONE) == "D"

    def test_ione3_books_i(self):
        """Rule 3015 5(b): IONE3 has its own column, I (E on NU international)."""
        assert fare_booking_class("BA", IONE, "LHR", "JFK") == "I"
        assert fare_booking_class("NU", IONE, "OKA", "TPE") == "E"
        assert fare_booking_class("AY", IONE, "HEL", "OUL") == "Y"

    def test_class_follows_fare_not_a_cabin_field(self):
        """Rule 3015 0 and 18(a): the fare basis fixes the class purchased.

        An economy fare can no longer carry a business cabin, so the booking
        script can never print D for a LONE ticket.
        """
        with pytest.raises(ValueError):
            Itinerary(
                ticket={"type": "LONE4", "cabin": "business", "origin": "LHR"},
                segments=[{"from": "LHR", "to": "JFK", "carrier": "BA"}],
            )
        itin = Itinerary(
            ticket={"type": "LONE4", "origin": "LHR"},
            segments=[
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "LHR", "carrier": "AA", "type": "final"},
            ],
        )
        scripts = BookingGenerator()._segment_scripts(itin)
        assert [s.booking_class for s in scripts] == ["L", "L"]
        assert all(s.fallback_class is None for s in scripts)
        assert all("unavailable" not in s.phone_instruction for s in scripts)


class TestDowngradeOrder:
    """Rule 3015 5(b) NOTE: the lower classes each fare may use, in order."""

    def test_done_economy_then_b_or_h(self):
        assert downgrade_classes("BA", DONE, "LHR", "JFK") == [
            ("L", "economy cabin"),
            ("B", "economy cabin"),
        ]
        assert downgrade_classes("AA", DONE, "JFK", "LAX") == [
            ("L", "economy cabin"),
            ("H", "economy cabin"),
        ]

    def test_ione3_has_no_b_or_h_step(self):
        """The B/H step is for DONE* fares only; IONE3 drops to economy L."""
        assert downgrade_classes("BA", IONE, "LHR", "JFK") == [("L", "economy cabin")]
        assert downgrade_classes("AA", IONE, "JFK", "LAX") == [("L", "economy cabin")]

    def test_first_business_then_economy_then_y(self):
        assert downgrade_classes("BA", AONE, "LHR", "JFK") == [
            ("D", "business cabin"),
            ("L", "economy cabin"),
            ("Y", "economy cabin"),
        ]

    def test_first_skips_business_step_when_first_already_books_it(self):
        """FJ/IB/AS First already book D, NU international First books E."""
        for carrier, a, b in (("FJ", "NAN", "SUV"), ("IB", "MAD", "JFK"), ("NU", "OKA", "TPE")):
            assert downgrade_classes(carrier, AONE, a, b) == [
                ("L", "economy cabin"),
                ("Y", "economy cabin"),
            ], carrier

    def test_economy_has_nothing_lower(self):
        assert downgrade_classes("BA", LONE, "LHR", "JFK") == []
        assert downgrade_classes(None, DONE) == []


# --- Phone script generation ---


class TestPhoneScript:
    """Test phone script generation."""

    def test_opening_script_contains_key_info(self, generator, v3):
        """Opening mentions ticket type, passengers, origin."""
        opening = generator._opening_script(v3)
        assert "DONE4" in opening
        assert "CAI" in opening
        assert "2" in opening  # passengers
        assert "Business" in opening
        assert "one at a time" in opening

    def test_segment_scripts_count(self, generator, v3):
        """V3 has 16 segments total (flown + surface)."""
        scripts = generator._segment_scripts(v3)
        assert len(scripts) == 16

    def test_segment_scripts_all_have_route(self, generator, v3):
        """Every segment script has a route like 'CAI-AMM'."""
        scripts = generator._segment_scripts(v3)
        for ss in scripts:
            assert "-" in ss.route
            parts = ss.route.split("-")
            assert len(parts) == 2
            assert all(len(p) == 3 for p in parts)

    def test_surface_segment_no_booking_class(self, generator, v3):
        """Surface segment (JFK-MCO) has no carrier or booking class."""
        scripts = generator._segment_scripts(v3)
        # Segment index 11 is the JFK-MCO surface
        surface = scripts[11]
        assert surface.carrier is None
        assert surface.booking_class is None
        assert "SURFACE" in surface.phone_instruction
        assert "ground transport" in surface.phone_instruction

    def test_aa_segments_use_d_class_with_h_fallback(self, generator, v3):
        """AA segments book D (primary) with H as the fallback class."""
        scripts = generator._segment_scripts(v3)
        aa_scripts = [s for s in scripts if s.carrier == "AA"]
        assert len(aa_scripts) > 0
        for s in aa_scripts:
            assert s.booking_class == "D"
            assert s.fallback_class == "H"
            assert "then H" in s.phone_instruction

    def test_business_downgrade_order_is_l_then_b(self, generator, v3):
        """5(b): D unavailable -> L (economy cabin code) first, then B / H on AA."""
        scripts = generator._segment_scripts(v3)
        qr = next(s for s in scripts if s.carrier == "QR")
        line = qr.phone_instruction
        assert "if D unavailable: L, economy cabin; then B" in line
        assert "the fare for the highest class used applies, no refund" in line
        assert "Rule 3015 5(b)" in line
        assert "§" not in line
        assert line.index("L, economy cabin") < line.index("then B")
        aa = next(s for s in scripts if s.carrier == "AA")
        assert "L, economy cabin; then H" in aa.phone_instruction

    def test_first_downgrade_order_lists_lower_cabin_before_y(self, generator):
        """5(b): First code unavailable -> business code, economy code, then Y."""
        from pathlib import Path

        import yaml

        path = Path(__file__).parent / "fixtures" / "aone3_hel_first_booking_classes.yaml"
        itin = Itinerary(**yaml.safe_load(path.read_text()))
        scripts = generator._segment_scripts(itin)
        a_seg = next(s for s in scripts if s.booking_class == "A")
        assert (
            "if A unavailable: D, business cabin; then L, economy cabin; "
            "then Y, economy cabin" in a_seg.phone_instruction
        )

    def test_first_on_d_carrier_is_not_circular(self, generator):
        """First fares on IB/AS (First books D) drop to L then Y, never 'D or I'."""
        from pathlib import Path

        import yaml

        path = Path(__file__).parent / "fixtures" / "aone3_hel_first_booking_classes.yaml"
        itin = Itinerary(**yaml.safe_load(path.read_text()))
        ib = next(s for s in generator._segment_scripts(itin) if s.carrier == "IB")
        assert "if D unavailable: L, economy cabin; then Y, economy cabin" in (ib.phone_instruction)
        assert "D or I" not in ib.phone_instruction

    def test_no_single_class_aircraft_claim(self, generator, v3):
        """F15: the FJ ATR-72 'single class' note is gone. Fiji Airways' own
        fleet page and seat map show a 2-class ATR 72-600, so the claim had no
        first-party support; the 5(b) class line covers a missing cabin."""
        atr_seg = generator._segment_scripts(v3)[7]
        assert atr_seg.carrier == "FJ"
        assert "single-class" not in atr_seg.phone_instruction
        assert "if D unavailable: L, economy cabin; then B" in atr_seg.phone_instruction

    def test_fj_first_fare_order_has_no_b(self, generator):
        """A First fare on FJ drops to L, then Y; B is only the DONE* step."""
        itin = Itinerary(
            ticket={"type": "AONE4", "origin": "LHR"},
            segments=[
                {"from": "LHR", "to": "NRT", "carrier": "JL"},
                {"from": "NRT", "to": "NAN", "carrier": "FJ"},
                {"from": "NAN", "to": "SUV", "carrier": "FJ", "notes": "ATR-72"},
                {"from": "SUV", "to": "LAX", "carrier": "FJ"},
                {"from": "LAX", "to": "LHR", "carrier": "BA", "type": "final"},
            ],
        )
        line = generator._segment_scripts(itin)[2].phone_instruction
        assert "if D unavailable: L, economy cabin; then Y, economy cabin" in line
        assert "B, economy cabin" not in line
        assert "book B" not in line

    def test_ione3_order_stops_at_l(self, generator):
        itin = Itinerary(
            ticket={"type": "IONE3", "origin": "LHR"},
            segments=[
                {"from": "LHR", "to": "NRT", "carrier": "JL"},
                {"from": "NRT", "to": "NAN", "carrier": "FJ"},
                {"from": "NAN", "to": "LAX", "carrier": "FJ"},
                {"from": "LAX", "to": "LHR", "carrier": "BA", "type": "final"},
            ],
        )
        line = generator._segment_scripts(itin)[1].phone_instruction
        assert line.startswith("Segment 2: FJ")
        assert "Booking class: I (if I unavailable: L, economy cabin; the fare" in line

    def test_qr_middle_east_business_a_class_hint(self, generator):
        """5(b) EXCEPTION: QR within the Middle East, no business cabin -> A."""
        itin = Itinerary(
            ticket={"type": "DONE4", "origin": "LHR"},
            segments=[
                {"from": "LHR", "to": "DOH", "carrier": "QR"},
                {"from": "DOH", "to": "BAH", "carrier": "QR"},
                {"from": "BAH", "to": "DOH", "carrier": "QR"},
                {"from": "DOH", "to": "LHR", "carrier": "QR", "type": "final"},
            ],
        )
        scripts = generator._segment_scripts(itin)
        assert "Rule 3015 5(b) EXCEPTION" in scripts[1].phone_instruction
        assert "may book A" in scripts[1].phone_instruction
        assert "EXCEPTION" not in scripts[0].phone_instruction  # LHR is Europe

    def test_qr_middle_east_hint_not_for_economy(self, generator):
        itin = Itinerary(
            ticket={"type": "LONE4", "origin": "LHR"},
            segments=[
                {"from": "LHR", "to": "DOH", "carrier": "QR"},
                {"from": "DOH", "to": "BAH", "carrier": "QR"},
                {"from": "BAH", "to": "LHR", "carrier": "QR", "type": "final"},
            ],
        )
        assert "EXCEPTION" not in generator._segment_scripts(itin)[1].phone_instruction

    def test_closing_checklist(self, generator, v3):
        """Closing checklist covers key items."""
        closing = generator._closing_checklist(v3)
        assert "CLOSING CHECKLIST" in closing
        assert "AA" in closing  # plating carrier
        assert "DONE4" in closing  # ticket type
        assert "PNR" in closing

    def test_closing_checklist_requires_osi_yy_ow_rtw(self, generator, v3):
        """Rule 3015 5(a): OSI YY OW RTW must be in the PNR or it may cancel."""
        closing = generator._closing_checklist(v3)
        assert "OSI YY OW RTW" in closing
        assert "Rule 3015 5(a)" in closing
        assert "auto-cancelled" in closing
        assert "§" not in closing

    def test_closing_checklist_ticketing_deadline(self, generator, v3):
        """Rule 3015 5(a) EXCEPTION table: when the ticket must be issued."""
        closing = generator._closing_checklist(v3)
        assert "ticket by 25 days before" in closing
        assert "within 24 hours of booking" in closing

    def test_first_flight_date_is_not_locked(self, generator, v3):
        """Rule 3015 16(a)1a: the first flight may change before departure;
        only a fare increase since ticketing is charged."""
        closing = generator._closing_checklist(v3)
        assert "locked" not in closing.lower()
        assert "fixed" not in closing.lower()
        assert "Rule 3015 16(a)" in closing
        assert "USD 125" in closing
        result = generator.generate(v3)
        assert not [w for w in result.warnings if "locked" in w.lower()]

    def test_unset_plating_is_not_invented(self, generator):
        """With no plating carrier given, the script does not pick AA (Rule 3015 15)."""
        itin = Itinerary(
            ticket={"type": "DONE4", "origin": "LHR"},
            segments=[
                {"from": "LHR", "to": "JFK", "carrier": "BA"},
                {"from": "JFK", "to": "LHR", "carrier": "BA", "type": "final"},
            ],
        )
        assert "Plating:      not set" in generator._opening_script(itin)
        assert "Rule 3015 15" in generator._closing_checklist(itin)


# --- Warnings ---


class TestWarnings:
    """Test same-city, married segment, and mainline IB warnings."""

    def test_same_city_nrt_hnd_warning(self, generator, v3_same_city):
        """NRT arrival -> HND departure triggers same-city warning."""
        scripts = generator._segment_scripts(v3_same_city)
        # Segment 3 departs HND, previous arrived NRT
        seg3 = scripts[3]
        same_city_warnings = [w for w in seg3.warnings if "Same-city" in w]
        assert len(same_city_warnings) == 1
        assert "NRT" in same_city_warnings[0]
        assert "HND" in same_city_warnings[0]
        # 4(h): the airport change uses one of the 16 segments
        assert "surface sector" in same_city_warnings[0]
        assert "16 segments" in same_city_warnings[0]

    def test_same_city_tsa_tpe_warning(self, generator, v3_same_city):
        """TSA arrival -> TPE departure triggers same-city warning."""
        scripts = generator._segment_scripts(v3_same_city)
        # Segment 4 departs TPE, previous arrived TSA
        seg4 = scripts[4]
        same_city_warnings = [w for w in seg4.warnings if "Same-city" in w]
        assert len(same_city_warnings) == 1
        assert "TSA" in same_city_warnings[0]
        assert "TPE" in same_city_warnings[0]

    def test_married_segment_mco_mia_warning(self, generator, v3):
        """MCO-MIA same-day transit gets the married-segment practice note."""
        scripts = generator._segment_scripts(v3)
        # Segment 12 is MCO-MIA (transit, same day as MIA-MEX)
        seg12 = scripts[12]
        married_warnings = [w for w in seg12.warnings if "married segments" in w]
        assert len(married_warnings) == 1
        assert "MCO" in married_warnings[0]
        assert "MIA" in married_warnings[0]
        # A GDS practice with a first-party source, not a Rule 3015 term, and
        # no advice to split one RTW ticket into separate PNRs.
        assert "Practice: Amadeus Service Hub" in married_warnings[0]
        assert "separate PNR" not in married_warnings[0]

    def test_no_iberia_express_warning(self, generator, v3):
        """Rule 3015 4(j) lists Iberia Express as a permitted Iberia affiliate."""
        result = generator.generate(v3)
        assert not [w for w in result.warnings if "Iberia Express" in w]
        assert not [w for w in result.warnings if "mainline" in w.lower()]


class TestThroughFlightWarnings:
    """Test through-flight via-stop annotations in booking script."""

    def test_via_produces_through_flight_warning(self, generator):
        """Segment with via produces through-flight warning."""
        itin = Itinerary(
            ticket={"type": "DONE4", "cabin": "business", "origin": "SYD"},
            segments=[
                {"from": "SYD", "to": "LHR", "carrier": "QF", "via": "SIN"},
                {"from": "LHR", "to": "NRT", "carrier": "JL"},
                {"from": "NRT", "to": "LAX", "carrier": "JL"},
                {"from": "LAX", "to": "SYD", "carrier": "QF", "type": "final"},
            ],
        )
        scripts = generator._segment_scripts(itin)
        via_warnings = [w for w in scripts[0].warnings if "Through-flight" in w]
        assert len(via_warnings) == 1
        assert "SIN" in via_warnings[0]
        # Facts from the filing only: one flight number is one of the 16
        # segments (4(h)); a later change of ticketed points is USD 125 (16(a)).
        assert "one segment of the 16 (Rule 3015 4(h))" in via_warnings[0]
        assert "USD 125" in via_warnings[0] and "16(a)" in via_warnings[0]
        assert "requires reissue" not in via_warnings[0]

    def test_via_shows_in_phone_instruction(self, generator):
        """Via info appears in phone instruction text."""
        itin = Itinerary(
            ticket={"type": "DONE4", "cabin": "business", "origin": "SYD"},
            segments=[
                {"from": "SYD", "to": "LHR", "carrier": "QF", "via": "SIN"},
                {"from": "LHR", "to": "NRT", "carrier": "JL"},
                {"from": "NRT", "to": "LAX", "carrier": "JL"},
                {"from": "LAX", "to": "SYD", "carrier": "QF", "type": "final"},
            ],
        )
        scripts = generator._segment_scripts(itin)
        assert "Through-flight via: SIN" in scripts[0].phone_instruction

    def test_no_via_no_through_flight_warning(self, generator):
        """Segment without via has no through-flight warning."""
        itin = Itinerary(
            ticket={"type": "DONE4", "cabin": "business", "origin": "SYD"},
            segments=[
                {"from": "SYD", "to": "LHR", "carrier": "QF"},
                {"from": "LHR", "to": "NRT", "carrier": "JL"},
                {"from": "NRT", "to": "LAX", "carrier": "JL"},
                {"from": "LAX", "to": "SYD", "carrier": "QF", "type": "final"},
            ],
        )
        scripts = generator._segment_scripts(itin)
        via_warnings = [w for w in scripts[0].warnings if "Through-flight" in w]
        assert len(via_warnings) == 0

    def test_via_segment_is_single_segment_script(self, generator):
        """A through-flight (via) is one segment script, not split at the via."""
        itin = Itinerary(
            ticket={"type": "DONE4", "cabin": "business", "origin": "SYD"},
            segments=[
                {
                    "from": "SYD",
                    "to": "LHR",
                    "carrier": "QF",
                    "via": "SIN",
                    "flight": "QF1",
                    "date": "2026-04-01",
                },
                {"from": "LHR", "to": "NRT", "carrier": "JL", "date": "2026-04-05"},
                {"from": "NRT", "to": "LAX", "carrier": "JL", "date": "2026-04-10"},
                {
                    "from": "LAX",
                    "to": "SYD",
                    "carrier": "QF",
                    "type": "final",
                    "date": "2026-04-15",
                },
            ],
        )
        # The through-flight is a single SYD-LHR segment; the SIN via-stop is
        # never a standalone segment (booked as one, per Rule 3015).
        routes = [s.route for s in generator._segment_scripts(itin)]
        assert "SYD-LHR" in routes
        assert "SYD-SIN" not in routes
        assert not any("SIN" in r for r in routes)

    def test_cx_booking_warning(self, generator):
        """CX segment not through HKG triggers D-class married warning."""
        itin = Itinerary(
            ticket={"type": "DONE4", "cabin": "business", "origin": "LHR"},
            segments=[
                {"from": "LHR", "to": "NRT", "carrier": "CX"},
                {"from": "NRT", "to": "SYD", "carrier": "QF"},
                {"from": "SYD", "to": "LAX", "carrier": "QF"},
                {"from": "LAX", "to": "LHR", "carrier": "BA", "type": "final"},
            ],
        )
        scripts = generator._segment_scripts(itin)
        cx_warnings = [w for w in scripts[0].warnings if "CX" in w and "HKG" in w]
        assert len(cx_warnings) == 1


# --- GDS commands ---


class TestGDSCommands:
    """Test the first-party Amadeus RTW GDS entries.

    Only two entries are emitted (FQD fare display + FXP RTW pricing), quoted
    from carrier/alliance references. See docs/kb-owe-rtw-gds-firstparty.md.
    """

    def test_fqd_command(self, generator, v3):
        """FQD displays the published RTW fare (/VRW), origin back to origin."""
        commands = generator._gds_commands(v3)
        fqd = commands[0]
        assert fqd.startswith("FQDCAICAI/VRW/")
        assert "10MAR" in fqd
        # first-party form has no /D prefix on the date qualifier
        assert "/VRW/D" not in fqd

    def test_fxp_rtw_pricing_command(self, generator, v3):
        """FXP prices as a round-the-world specified fare, forcing the OWE basis.

        This is the fix: the /S{N}RW global indicator + /A-{fare basis} build
        the RTW fare. Bare 'FXP' (auto-pricing) must not be present because the
        fare owner publishes 'auto-pricing available: No'.
        """
        commands = generator._gds_commands(v3)
        fxp = [c for c in commands if c.startswith("FXP")]
        assert len(fxp) == 1
        assert re.fullmatch(r"FXP/S\d+RW/A-DONE4", fxp[0]), fxp[0]
        assert "FXP" not in commands  # bare auto-pricing entry absent

    def test_omits_unverified_entries(self, generator, v3):
        """SS sells, ARNK, OSI, and validating-carrier lines are omitted.

        These are standard Amadeus plumbing with no first-party source; they
        stay out of the cryptic list pending live-terminal confirmation.
        """
        commands = generator._gds_commands(v3)
        assert not any(c.startswith("SS") for c in commands)
        assert "ARNK" not in commands
        assert not any("OSI" in c for c in commands)
        assert not any("/R,VC-" in c for c in commands)

    def test_fxp_first_flown_line_counts_leading_surface(self, generator):
        """/S{N} accounts for a surface sector preceding the first flight."""
        itin = Itinerary(
            ticket={"type": "DONE4", "cabin": "business", "origin": "LHR"},
            segments=[
                {"from": "LHR", "to": "CDG", "type": "surface"},
                {"from": "CDG", "to": "JFK", "carrier": "AA", "date": "2026-04-01"},
                {
                    "from": "JFK",
                    "to": "LHR",
                    "carrier": "BA",
                    "type": "final",
                    "date": "2026-04-10",
                },
            ],
        )
        fxp = next(c for c in generator._gds_commands(itin) if c.startswith("FXP"))
        # name = line 1, surface (ARNK) = line 2, first flight = line 3
        assert fxp.startswith("FXP/S3RW/")

    def test_fxp_one_passenger_matches_clue_card_s2(self, generator):
        """1 pax, first segment flown -> S2, as on the Qantas card (FXP/S2RW)."""
        itin = Itinerary(
            ticket={"type": "LONE4", "cabin": "economy", "origin": "SYD", "passengers": 1},
            segments=[
                {"from": "SYD", "to": "LHR", "carrier": "QF", "date": "2026-04-01"},
                {"from": "LHR", "to": "JFK", "carrier": "BA", "date": "2026-04-10"},
                {
                    "from": "JFK",
                    "to": "SYD",
                    "carrier": "QF",
                    "type": "final",
                    "date": "2026-04-20",
                },
            ],
        )
        fxp = next(c for c in generator._gds_commands(itin) if c.startswith("FXP"))
        assert fxp == "FXP/S2RW/A-LONE4"

    def test_fxp_two_passengers_is_s3(self, generator, v3):
        """2 pax (V3): two name lines precede the first flown segment -> S3."""
        assert v3.ticket.passengers == 2
        fxp = next(c for c in generator._gds_commands(v3) if c.startswith("FXP"))
        assert fxp == "FXP/S3RW/A-DONE4"

    def test_fxp_uses_ticket_fare_basis(self, generator):
        """The forced fare basis is the ticket type verbatim (AONE3, LONE5...)."""
        itin = Itinerary(
            ticket={"type": "LONE3", "cabin": "economy", "origin": "OSL"},
            segments=[
                {"from": "OSL", "to": "JFK", "carrier": "AA", "date": "2026-05-01"},
                {
                    "from": "JFK",
                    "to": "OSL",
                    "carrier": "AA",
                    "type": "final",
                    "date": "2026-05-10",
                },
            ],
        )
        fxp = next(c for c in generator._gds_commands(itin) if c.startswith("FXP"))
        assert fxp.endswith("/A-LONE3")

    def test_gds_date_format(self, generator):
        """GDS dates format as DDMMM uppercase."""
        from datetime import date

        assert generator._format_gds_date(date(2026, 3, 15)) == "15MAR"
        assert generator._format_gds_date(date(2026, 12, 1)) == "01DEC"
        assert generator._format_gds_date(None) == "01JAN"


# --- Full generate() ---


class TestGenerate:
    """Test the full generate() method."""

    def test_returns_booking_script(self, generator, v3):
        """generate() returns a BookingScript instance."""
        result = generator.generate(v3)
        assert isinstance(result, BookingScript)

    def test_has_opening(self, generator, v3):
        """BookingScript has non-empty opening."""
        result = generator.generate(v3)
        assert len(result.opening) > 0
        assert "oneworld Explorer" in result.opening

    def test_has_segments(self, generator, v3):
        """BookingScript has 16 segment scripts for V3."""
        result = generator.generate(v3)
        assert len(result.segments) == 16

    def test_has_closing(self, generator, v3):
        """BookingScript has non-empty closing."""
        result = generator.generate(v3)
        assert len(result.closing) > 0
        assert "CHECKLIST" in result.closing

    def test_has_gds_commands(self, generator, v3):
        """BookingScript has GDS commands."""
        result = generator.generate(v3)
        assert len(result.gds_commands) > 0
        assert any("FQD" in c for c in result.gds_commands)

    def test_has_warnings(self, generator, v3):
        """BookingScript collects warnings from segments."""
        result = generator.generate(v3)
        assert len(result.warnings) > 0

    def test_warnings_include_same_city(self, generator, v3_same_city):
        """Aggregated warnings include same-city transitions."""
        result = generator.generate(v3_same_city)
        same_city = [w for w in result.warnings if "Same-city" in w]
        assert len(same_city) == 2  # NRT/HND and TSA/TPE

    def test_opening_counts_airport_change_surface(self, generator, v3_same_city):
        """Opening script totals airport changes as surface sectors (4(h))."""
        opening = generator._opening_script(v3_same_city)
        assert "15 flown + 1 surface + 2 airport-change surface = 18 total" in opening

    @pytest.mark.parametrize(
        "case, expected",
        [
            # Open jaw: the 4(c) origin-destination surface segment counts.
            (
                "od-open-jaw-17.yaml",
                "15 flown + 1 surface + 1 origin-destination surface = 17 total",
            ),
            # Unlisted change between two different cities (PHL -> JFK).
            (
                "v3-extra-unlisted-gap.yaml",
                "15 flown + 1 surface + 1 airport-change surface = 17 total",
            ),
        ],
    )
    def test_opening_total_matches_validator(self, generator, case, expected):
        """The opening total is the validator's 4(h) total, unlisted legs included."""
        from pathlib import Path

        import yaml

        from rtw.validator import segment_total

        path = Path(__file__).parent / "conformance" / "cases" / "L4" / case
        itin = Itinerary(**yaml.safe_load(path.read_text()))
        opening = generator._opening_script(itin)
        assert expected in opening
        assert segment_total(itin) == 17

    def test_v3_has_no_same_city_warnings(self, generator, v3):
        result = generator.generate(v3)
        assert not [w for w in result.warnings if "Same-city" in w]
        assert "15 flown + 1 surface" in result.opening
        assert "airport-change" not in result.opening

    def test_osi_warning_points_to_checklist(self, generator, v3):
        """The GDS note must not claim OSI is in the phone script."""
        result = generator.generate(v3)
        gds_note = next(w for w in result.warnings if "first-party-verified" in w)
        assert "OSI YY OW RTW" in gds_note
        assert "closing-checklist" in gds_note
        assert "(SS/ARNK/OSI/FV) are given per-segment" not in gds_note
        assert "OSI YY OW RTW" in result.closing

    def test_warnings_include_married_segment(self, generator, v3):
        """Aggregated warnings include the married-segment practice note."""
        result = generator.generate(v3)
        married = [w for w in result.warnings if "married segments" in w]
        assert len(married) >= 1

    def test_warnings_first_flight_change_rule(self, generator, v3):
        """Rule 3015 16(a)1a: first flight changes are repriced, not forbidden."""
        result = generator.generate(v3)
        first = [w for w in result.warnings if w.startswith("First flight")]
        assert len(first) == 1
        assert "can still be changed" in first[0]
        assert "Rule 3015 16(a)" in first[0]

    def test_endorsement_cites_18b(self, generator, v3):
        result = generator.generate(v3)
        assert any("Rule 3015 18(b)" in w for w in result.warnings)
        assert not any("§" in w for w in result.warnings)

    def test_segment_scripts_are_segment_script_type(self, generator, v3):
        """Each segment in the result is a SegmentScript."""
        result = generator.generate(v3)
        for seg in result.segments:
            assert isinstance(seg, SegmentScript)
