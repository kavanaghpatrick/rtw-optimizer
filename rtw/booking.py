"""Booking script generator for oneworld Explorer RTW tickets.

Generates phone scripts (natural-language instructions for calling the airline)
and Amadeus GDS commands for booking an RTW itinerary.

Data loaded from:
- rtw/data/carriers.yaml (booking classes per carrier, via rtw.carriers)
- rtw/data/same_cities.yaml (same-city airport groups for warnings)

Rule 3015 references are to the 27 FEB 2026 filing (paragraph ids as printed).
"""

from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, Field

from rtw.models import CabinClass, Itinerary, SegmentType, TicketType
from rtw.validator import build_legs

_DATA_DIR = Path(__file__).parent / "data"

# Round-the-world global indicator and the mandatory ticket endorsement are
# first-party facts, quoted verbatim from carrier/alliance agent references
# (Qantas oneworld clue card; Rule 3015 18(b): "Valid on oneworld only / non
# ref in the endorsement box"). See docs/kb-owe-rtw-gds-firstparty.md.
_RTW_GLOBAL_INDICATOR = "RW"
_RTW_ENDORSEMENT = "VALID ON ONEWORLD ONLY / NON REF"

# Married segments are a GDS feature, not part of Rule 3015. First-party
# source: Amadeus Service Hub, "Understanding married segments (Cryptic)"
# (https://servicehub.amadeus.com/c/portal/view-solution/897686): "Some
# airlines offer more availability on flight segments if they are sold as part
# of a connecting flight ... If segments are married, you cannot cancel,
# price, rebook or issue a segment individually."
_MARRIED_SEGMENTS_SOURCE = "Practice: Amadeus Service Hub, married segments"

# Shown when the itinerary names no plating carrier. Rule 3015 15 limits the
# ticket stock, so the script does not pick one.
_PLATING_NOT_SET = "not set (agent to choose; see Rule 3015 15)"

ECONOMY_CABIN = "economy cabin"
BUSINESS_CABIN = "business cabin"


# --- Booking codes (Rule 3015 5(b)) ---


def fare_booking_class(
    carrier: str | None,
    fare: TicketType,
    from_airport: str | None = None,
    to_airport: str | None = None,
) -> str | None:
    """The fare's own booking code on one flight (Rule 3015 5(b) table).

    The code follows the fare basis, never a separately entered cabin: the
    column comes from ``TicketType`` (first / DONE* business / IONE3 /
    economy) and the letter from carriers.yaml via rtw.carriers. Returns None
    for a surface sector (no carrier).
    """
    if carrier is None:
        return None
    from rtw.carriers import get_booking_class

    return get_booking_class(
        carrier, fare.cabin, from_airport, to_airport, fare_basis=fare.value
    )


def downgrade_classes(
    carrier: str | None,
    fare: TicketType,
    from_airport: str | None = None,
    to_airport: str | None = None,
) -> list[tuple[str, str]]:
    """Lower booking codes the fare may use when its own code is unavailable.

    Rule 3015 5(b) NOTE: "For flights where First or Business Class is not
    offered or available, passengers may travel in a lower class, in the
    applicable booking code for that lower class. Where the applicable
    booking class for the lower class is not available, passengers travelling
    on First Class fares may book Y Class. Passengers travelling on DONE*
    Business Class fares may book B Class (except AA) or H Class on AA. The
    fare for the highest class used applies, without compensation."

    So, in order:
    - First (AONE*): the business code, then the economy code, then Y.
    - Business (DONE*): the economy code, then B (H on AA).
    - Business (IONE3): the economy code only (the B/H step is for DONE*).
    - Economy (LONE*): nothing lower.

    Each entry is ``(booking code, cabin label)``. Codes equal to the fare's
    own code, or repeated, are dropped (e.g. FJ First already books D, so its
    first step down is economy).
    """
    if carrier is None or fare.cabin == CabinClass.ECONOMY:
        return []
    from rtw.carriers import get_booking_class, get_fallback_class

    steps: list[tuple[str | None, str]] = []
    if fare.cabin == CabinClass.FIRST:
        # The business code a business (DONE*) passenger would book.
        steps.append(
            (get_booking_class(carrier, CabinClass.BUSINESS, from_airport, to_airport),
             BUSINESS_CABIN)
        )
    steps.append(
        (get_booking_class(carrier, CabinClass.ECONOMY, from_airport, to_airport),
         ECONOMY_CABIN)
    )
    # Last resort: Y for First, B (H on AA) for DONE*, none for IONE3.
    steps.append(
        (get_fallback_class(
            carrier, fare.cabin, from_airport, to_airport, fare_basis=fare.value
        ), ECONOMY_CABIN)
    )

    primary = fare_booking_class(carrier, fare, from_airport, to_airport)
    seen = {primary}
    chain: list[tuple[str, str]] = []
    for code, cabin in steps:
        if code and code not in seen:
            chain.append((code, cabin))
            seen.add(code)
    return chain


# --- Data Models ---


class SegmentScript(BaseModel):
    """Phone script and GDS entry for a single segment."""

    segment_index: int
    route: str
    carrier: str | None = None
    booking_class: str | None = None
    fallback_class: str | None = None
    phone_instruction: str
    gds_command: str = ""
    warnings: list[str] = Field(default_factory=list)


class BookingScript(BaseModel):
    """Complete booking script with phone instructions and GDS commands."""

    opening: str
    segments: list[SegmentScript]
    closing: str
    gds_commands: list[str]
    warnings: list[str] = Field(default_factory=list)


# --- Generator ---


class BookingGenerator:
    """Generate phone scripts and GDS commands for RTW bookings."""

    def __init__(self) -> None:
        with open(_DATA_DIR / "carriers.yaml") as f:
            self._carriers: dict = yaml.safe_load(f)

        with open(_DATA_DIR / "same_cities.yaml") as f:
            self._same_cities: dict[str, list[str]] = yaml.safe_load(f)

        # Build reverse lookup: airport -> city group name
        self._airport_to_city: dict[str, str] = {}
        for group, airports in self._same_cities.items():
            for apt in airports:
                self._airport_to_city[apt] = group

    # --- Booking class logic (T031) ---

    def _get_booking_class(
        self,
        carrier: str | None,
        fare: TicketType,
        from_airport: str | None = None,
        to_airport: str | None = None,
    ) -> str | None:
        """The fare's booking code on this carrier (Rule 3015 5(b)).

        The airports let carriers with a domestic row (AY, NU) resolve
        correctly. Returns None for surface segments (carrier=None).
        """
        return fare_booking_class(carrier, fare, from_airport, to_airport)

    def _get_fallback_class(
        self,
        carrier: str | None,
        fare: TicketType,
        from_airport: str | None = None,
        to_airport: str | None = None,
    ) -> str | None:
        """The last class the fare may drop to under Rule 3015 5(b).

        Y for First, B (H on AA) for DONE*, the economy code for IONE3, and
        None for economy fares and surface segments.
        """
        chain = downgrade_classes(carrier, fare, from_airport, to_airport)
        return chain[-1][0] if chain else None

    def _is_same_city(self, airport1: str, airport2: str) -> bool:
        """Check if two airports are in the same city group."""
        g1 = self._airport_to_city.get(airport1.upper())
        g2 = self._airport_to_city.get(airport2.upper())
        if g1 is None or g2 is None:
            return airport1.upper() == airport2.upper()
        return g1 == g2

    def _get_city_group_name(self, airport: str) -> str | None:
        """Get the city group name for an airport, or None."""
        return self._airport_to_city.get(airport.upper())

    # --- Phone script (T032) ---

    def _opening_script(self, itinerary: Itinerary) -> str:
        """Generate the opening phone script."""
        t = itinerary.ticket
        cabin = t.cabin.value.title()
        pax = t.passengers
        origin = t.origin
        plating = t.plating_carrier or _PLATING_NOT_SET
        num_continents = t.num_continents
        departure = t.departure.strftime("%d %B %Y") if t.departure else "TBD"
        num_segments = len(itinerary.flown_segments)
        num_surface = len(itinerary.surface_segments)
        # Count exactly as the validator does (Rule 3015 4(h), 4(c)): every
        # change of airport between listed segments and an open jaw's
        # origin-destination surface segment are unlisted surface segments
        # that still use one of the 16.
        legs = build_legs(itinerary)
        unlisted = [leg for leg in legs if not leg.is_listed]
        num_od = sum(1 for leg in unlisted if leg.origin_destination)
        num_airport_changes = len(unlisted) - num_od
        surface_line = f"{num_segments} flown + {num_surface} surface"
        if num_airport_changes:
            surface_line += f" + {num_airport_changes} airport-change surface"
        if num_od:
            surface_line += f" + {num_od} origin-destination surface"
        if unlisted:
            surface_line += f" = {len(legs)} total (Rule 3015 4(h))"

        lines = [
            "Hello, I'd like to book a oneworld Explorer Round-the-World ticket.",
            "",
            f"  Ticket type:  {t.type.value} ({num_continents} continents, {cabin})",
            f"  Passengers:   {pax}",
            f"  Origin:       {origin}",
            f"  Departure:    {departure}",
            f"  Plating:      {plating}",
            f"  Segments:     {surface_line}",
            "",
            "I'll give you the segments one at a time. Please book each segment",
            "before we move to the next one.",
        ]
        return "\n".join(lines)

    def _segment_scripts(self, itinerary: Itinerary) -> list[SegmentScript]:
        """Generate per-segment phone instructions and warnings."""
        fare = itinerary.ticket.type
        segments = itinerary.segments
        scripts: list[SegmentScript] = []

        for i, seg in enumerate(segments):
            warnings: list[str] = []
            booking_class = self._get_booking_class(
                seg.carrier, fare, seg.from_airport, seg.to_airport
            )
            lower = downgrade_classes(
                seg.carrier, fare, seg.from_airport, seg.to_airport
            )
            fallback_class = lower[-1][0] if lower else None
            route = f"{seg.from_airport}-{seg.to_airport}"

            # --- Same-city transition warning ---
            # Check if this segment departs from a different airport in the
            # same city where the previous segment arrived
            if i > 0:
                prev = segments[i - 1]
                if prev.to_airport != seg.from_airport and self._is_same_city(
                    prev.to_airport, seg.from_airport
                ):
                    city = self._get_city_group_name(seg.from_airport)
                    warnings.append(
                        f"Same-city transition: {prev.to_airport} -> {seg.from_airport} "
                        f"({city}). Passenger must transfer between airports. "
                        f"This airport change is a surface sector and uses one of "
                        f"the 16 segments (Rule 3015 4(h))."
                    )

            # --- Surface segment ---
            if seg.is_surface:
                instruction = (
                    f"Segment {i + 1}: SURFACE — {route}\n"
                    f"  This is ground transport, not a booked flight.\n"
                    f"  No booking needed for this segment."
                )
                if seg.notes:
                    instruction += f"\n  Note: {seg.notes}"

                scripts.append(
                    SegmentScript(
                        segment_index=i,
                        route=route,
                        carrier=None,
                        booking_class=None,
                        phone_instruction=instruction,
                        gds_command="",
                        warnings=warnings,
                    )
                )
                continue

            # No aircraft-specific notes: a flight with no business or first
            # cabin is covered by the class line's 5(b) order below. (An
            # earlier "FJ ATR-72 is single class" note was dropped: Fiji
            # Airways' own fleet page and seat map show a 2-class ATR 72-600.)

            # --- Married segment note (same-day connection) ---
            # A same-day connection may be sold as a married pair. That is a
            # GDS practice, not a Rule 3015 term: married segments cannot be
            # rebooked or cancelled one at a time.
            if seg.type == SegmentType.TRANSIT and i + 1 < len(segments):
                nxt = segments[i + 1]
                if (
                    not nxt.is_surface
                    and seg.date is not None
                    and nxt.date is not None
                    and seg.date == nxt.date
                ):
                    warnings.append(
                        f"Same-day connection: {seg.from_airport}-{seg.to_airport} "
                        f"connects to {nxt.from_airport}-{nxt.to_airport}. If the "
                        f"airline sells them as married segments, one cannot be "
                        f"rebooked or cancelled without the other "
                        f"({_MARRIED_SEGMENTS_SOURCE})."
                    )

            # --- Through-flight via-stop annotation ---
            # Facts only: the tool counts one flight number as one of the 16
            # segments (Rule 3015 4(h); spec interpretation
            # single-plane-service), so booking the stop as two flights adds a
            # segment and a ticketed point, and changing ticketed points after
            # ticketing is USD 125 per transaction (Rule 3015 16(a)).
            via_info = ""
            if seg.has_via:
                via_str = ", ".join(seg.via_airports)
                via_info = f"\n  Through-flight via: {via_str} (one flight number, one segment)"
                warnings.append(
                    f"Through-flight {route} via {via_str}: one flight number is "
                    f"one segment of the 16 (Rule 3015 4(h)). Booking it as "
                    f"two flights at {via_str} adds a segment and a ticketed point; "
                    f"changing ticketed points after ticketing costs USD 125 per "
                    f"transaction (Rule 3015 16(a))."
                )

            # --- Hub connection notes (CX at HKG, QR at DOH) ---
            # Airlines may offer more seats on a flight sold as part of a
            # connection than on its own (Amadeus Service Hub, married
            # segments). Which hubs to flag is our choice, not a rule.
            _HUB_CARRIERS = {
                "CX": "HKG",
                "QR": "DOH",
            }
            if seg.carrier in _HUB_CARRIERS and booking_class:
                hub = _HUB_CARRIERS[seg.carrier]
                from_apt = seg.from_airport
                to_apt = seg.to_airport
                if from_apt != hub and to_apt != hub:
                    # A single segment that does not touch the hub
                    warnings.append(
                        f"{seg.carrier} {from_apt}-{to_apt} does not touch {hub}. "
                        f"If it is sold as a connection via {hub}, the flights may "
                        f"be married segments that cannot be rebooked or cancelled "
                        f"one at a time; check {booking_class} is open on each "
                        f"flight ({_MARRIED_SEGMENTS_SOURCE})."
                    )
                elif to_apt == hub:
                    next_city = None
                    for j in range(i + 1, len(segments)):
                        if not segments[j].is_surface:
                            next_city = segments[j].to_airport
                            break
                    onward = (
                        f"together with the onward flight, as "
                        f"\"{from_apt} to {next_city} via {hub}\""
                        if next_city
                        else f"together with an onward flight from {hub}"
                    )
                    warnings.append(
                        f"{seg.carrier} {from_apt}-{hub}: if {booking_class} will not "
                        f"sell on this flight alone, ask the agent to sell it "
                        f"{onward}. Airlines may offer more seats on a flight sold "
                        f"as part of a connection ({_MARRIED_SEGMENTS_SOURCE})."
                    )

            # --- Build phone instruction ---
            date_str = seg.date.strftime("%d %b %Y") if seg.date else "date TBD"
            flight_info = f" flight {seg.flight}" if seg.flight else ""

            # Rule 3015 5(b) NOTE: when the fare's code is unavailable, book
            # the lower class's own code, and only then the last resort (Y for
            # First, B or H on AA for DONE*). fallback_class is the last step.
            class_line = f"  Booking class: {booking_class}"
            if lower:
                steps = "; then ".join(f"{code}, {cab}" for code, cab in lower)
                class_line += (
                    f" (if {booking_class} unavailable: {steps}; the fare for the"
                    f" highest class used applies, no refund; Rule 3015 5(b))"
                )
            qr_note = self._qr_middle_east_note(seg, fare)

            instruction = (
                f"Segment {i + 1}: {seg.carrier}{flight_info} — {route} — {date_str}\n"
                f"{class_line}"
            )
            if via_info:
                instruction += via_info
            if qr_note:
                instruction += qr_note
            if seg.notes:
                instruction += f"\n  Note: {seg.notes}"

            scripts.append(
                SegmentScript(
                    segment_index=i,
                    route=route,
                    carrier=seg.carrier,
                    booking_class=booking_class,
                    fallback_class=fallback_class,
                    phone_instruction=instruction,
                    warnings=warnings,
                )
            )

        return scripts

    @staticmethod
    def _qr_middle_east_note(seg, fare: TicketType) -> str:
        """Rule 3015 5(b) EXCEPTION for business fares on QR within the Middle East.

        "For services within the Middle East, where no Business Class is
        offered, Business Class passengers may book and travel in A Class on
        QR, subject to availability. This provision does not apply on any
        flight where Business Class exists but is unavailable for booking."
        We cannot know the aircraft, so this is a hint, not a class change.
        """
        if seg.carrier != "QR" or fare.cabin != CabinClass.BUSINESS:
            return ""
        from rtw.continents import MIDDLE_EAST_COUNTRIES, get_country

        if (
            get_country(seg.from_airport) in MIDDLE_EAST_COUNTRIES
            and get_country(seg.to_airport) in MIDDLE_EAST_COUNTRIES
        ):
            return (
                "\n  Note: if this QR flight within the Middle East has no business "
                "cabin, a business-fare passenger may book A, subject to "
                "availability. Not when business exists but is sold out "
                "(Rule 3015 5(b) EXCEPTION)."
            )
        return ""

    def _closing_checklist(self, itinerary: Itinerary) -> str:
        """Generate the closing checklist after all segments are booked."""
        t = itinerary.ticket
        plating = t.plating_carrier
        pax = t.passengers
        plating_line = (
            f"  2. Verify plating carrier is {plating}"
            if plating
            else "  2. Agree the plating carrier with the agent (ticket stock rules:"
            " Rule 3015 15)"
        )

        lines = [
            "CLOSING CHECKLIST:",
            "",
            f"  1. Confirm all {len(itinerary.flown_segments)} flown segments are ticketed",
            plating_line,
            f"  3. Confirm {pax} passenger(s) on all segments",
            f"  4. Request fare quote — ticket type {t.type.value}",
            "  5. Verify total matches expected fare + YQ surcharges",
            "  6. Ask about change/cancellation flexibility",
            (
                "  7. Ask the agent to insert OSI YY OW RTW in the PNR (Rule 3015 5(a));"
                " without it the reservation may be auto-cancelled."
            ),
            (
                "  8. Ticketing deadline (Rule 3015 5(a)): booked 29+ days before"
                " departure, ticket by 25 days before; booked 28-8 days before, within"
                " 3 days of booking or 7 days before departure, whichever is first;"
                " booked 7 days or less before, within 24 hours of booking and no"
                " later than 1 hour before departure."
            ),
            (
                "  9. Changes before departure (Rule 3015 16(a)): dates and flights can"
                " change while the ticketed points stay the same. Changing the first"
                " flight costs the fare difference if the fare has gone up since"
                " ticketing (no refund if it has gone down). Changing a ticketed point"
                " costs USD 125 per transaction plus any fare increase. Local service"
                " fees may apply."
            ),
        ]

        lines.extend(
            [
                "",
                "  IMPORTANT: Get the PNR/booking reference and save it.",
                "  Ask the agent to email the full itinerary confirmation.",
            ]
        )

        return "\n".join(lines)

    # --- GDS commands (T033) ---

    def _format_gds_date(self, d) -> str:
        """Format a date as GDS date string: 15MAR."""
        if d is None:
            return "01JAN"
        return d.strftime("%d%b").upper()

    def _first_flown_line(self, itinerary: Itinerary) -> int:
        """1-based PNR line number of the first flown (non-surface) segment.

        The RTW global indicator attaches to the first flight sector
        (``/S{N}RW``); the Qantas oneworld clue card shows ``FXP/S2RW`` and
        notes verbatim that "'2' refers to the 1st flight sector in the
        itinerary". Amadeus numbers passenger-name elements before the
        itinerary, so one passenger puts the first segment on line 2 and two
        passengers on line 3. Surface sectors occupy a PNR line (ARNK) and
        also count. Infants without a seat travel on an adult's name line and
        do not get their own; ``ticket.passengers`` counts seated travellers.
        """
        pax = itinerary.ticket.passengers
        for i, seg in enumerate(itinerary.segments):
            if not seg.is_surface:
                return pax + i + 1
        return pax + 1

    def _gds_commands(self, itinerary: Itinerary) -> list[str]:
        """Amadeus cryptic entries that identify and price the itinerary as a
        oneworld Explorer round-the-world fare.

        Only the two first-party-verified RTW entries are emitted:

        - ``FQD{O}{O}/VRW/{date}`` — display the published RTW fare (origin
          back to origin; ``/VRW`` is the round-the-world global indicator).
        - ``FXP/S{N}RW/A-{fare_basis}`` — price the PNR as a round-the-world
          *specified* fare, attaching the RW global indicator to the first
          flown segment and forcing the OWE fare basis (DONE4, AONE3, ...).

        Both are quoted from carrier/alliance agent references
        (docs/kb-owe-rtw-gds-firstparty.md). Bare ``FXP`` is deliberately not
        used: the fare owner publishes "auto-pricing available: No", so
        auto-pricing never builds the RTW fare — the ``/S{N}RW`` +
        ``/A-{fare_basis}`` qualifiers are what make it an RTW ticket.

        Per-segment sells (SS), surface sectors (ARNK), the OSI advisory, and
        the validating-carrier element (FV / ``/R,VC-``) are intentionally
        omitted: they are standard Amadeus plumbing not covered by any
        first-party source and must be confirmed on a live Amadeus terminal
        before being emitted. The per-segment booking instructions are already
        provided in the phone script.
        """
        t = itinerary.ticket
        origin = t.origin
        departure_date = self._format_gds_date(t.departure)
        first_flown = self._first_flown_line(itinerary)

        return [
            f"FQD{origin}{origin}/V{_RTW_GLOBAL_INDICATOR}/{departure_date}",
            f"FXP/S{first_flown}{_RTW_GLOBAL_INDICATOR}/A-{t.fare_basis}",
        ]

    # --- Full generation (T034) ---

    def generate(self, itinerary: Itinerary) -> BookingScript:
        """Generate the complete booking script.

        Combines phone script (opening, per-segment instructions, closing)
        with Amadeus GDS commands and aggregated warnings.
        """
        opening = self._opening_script(itinerary)
        segment_scripts = self._segment_scripts(itinerary)
        closing = self._closing_checklist(itinerary)
        gds = self._gds_commands(itinerary)

        # Collect all warnings from segments plus global warnings
        all_warnings: list[str] = []
        for ss in segment_scripts:
            all_warnings.extend(ss.warnings)

        # Changing the first flight after ticketing (Rule 3015 16(a)1a)
        if itinerary.ticket.departure:
            all_warnings.append(
                f"First flight ({itinerary.ticket.departure.strftime('%d %b %Y')}): "
                f"its date can still be changed before departure; you pay the fare "
                f"difference if the fare has gone up since ticketing (Rule 3015 16(a))."
            )

        # RTW ticketing notes (first-party: docs/kb-owe-rtw-gds-firstparty.md)
        all_warnings.append(
            f"Endorsement required (Rule 3015 18(b)): {_RTW_ENDORSEMENT}."
        )
        first_flown = self._first_flown_line(itinerary)
        all_warnings.append(
            f"FXP/S{first_flown}RW: 'S{first_flown}' targets the first flown "
            f"segment's line in the built PNR (passenger-name lines and "
            f"surface/ARNK lines count). Verify against the live PNR before "
            f"pricing."
        )
        all_warnings.append(
            "GDS list shows only the first-party-verified RTW entries (FQD fare "
            "display + FXP RTW pricing). Segment sells (SS/ARNK) are given "
            "per-segment in the phone script above; the OSI YY OW RTW element "
            "(Rule 3015 5(a)) is a closing-checklist item for the agent to "
            "insert. The validating-carrier element (FV) is omitted pending "
            "live-terminal confirmation (docs/kb-owe-rtw-gds-firstparty.md)."
        )

        return BookingScript(
            opening=opening,
            segments=segment_scripts,
            closing=closing,
            gds_commands=gds,
            warnings=all_warnings,
        )
