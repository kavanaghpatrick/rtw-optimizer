"""Where the journey starts and ends: Rule 3015 4(c) and 4(d).

Shared by the origin, destination, minimum-stay and maximum-stay rules (and
available to the segment counters), so that every rule agrees on one
reading of the ends of a journey.

The filing's words:

    4(c) Travel may originate at any point for which fares are published and
         must terminate at the same point, except that origin-destination
         surface segments are permitted as follows: a. within the country of
         origin  b. within the Middle East  c. between the United States and
         Canada  d. between HKG and China  e. between Malaysia and SIN
         f. within Africa  g. between Maldives and Sri Lanka/India
    4(d) Travel may not be via the point of origin.

Reading used here (applied the same way by every rule):

* The fare runs from the first flight's departure point (the *fare origin*)
  to the last flight's arrival point (the *fare destination*). A ticket's
  first and last coupons are flights, so surface travel written before the
  first flight or after the last flight is the origin-destination surface
  sector of 4(c), not an intermediate surface sector of 4(g).
* The same trip therefore gets the same verdict whether the
  origin-destination surface sector is written out as surface segments
  (leading or trailing) or left as an open jaw. It is not an intermediate
  surface sector (4(g)) and not part of the journey for 4(d), 6 and 7. It does
  count toward the 16 segments of 4(h) either way; that count is made in
  ``rtw.validator``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from rtw.continents import are_same_city, check_open_jaw_permitted, get_country


@dataclass(frozen=True)
class JourneyEnds:
    """The flown part of an itinerary and the surface sectors around it."""

    first_flown: int | None = None
    last_flown: int | None = None
    leading_surface: list[int] = field(default_factory=list)
    trailing_surface: list[int] = field(default_factory=list)

    @property
    def has_flights(self) -> bool:
        return self.first_flown is not None

    @property
    def od_surface(self) -> list[int]:
        """Indices of the written origin-destination surface sectors (4(c))."""
        return self.leading_surface + self.trailing_surface

    def core(self) -> range:
        """Indices from the first flight to the last flight, inclusive.

        Surface sectors inside this range are intermediate surface sectors
        (4(g)); everything outside it is origin-destination surface (4(c)).
        """
        if self.first_flown is None or self.last_flown is None:
            return range(0)
        return range(self.first_flown, self.last_flown + 1)


def journey_ends(segments) -> JourneyEnds:
    """Split an itinerary into leading surface, flown core, trailing surface."""
    flown = [i for i, s in enumerate(segments) if not s.is_surface]
    if not flown:
        return JourneyEnds()
    first, last = flown[0], flown[-1]
    return JourneyEnds(
        first_flown=first,
        last_flown=last,
        leading_surface=list(range(first)),
        trailing_surface=list(range(last + 1, len(segments))),
    )


def od_surface_indices(segments) -> set[int]:
    """Segments that are the written origin-destination surface sector (4(c)).

    These are not intermediate surface sectors (4(g)) and are not part of
    the journey between the point of origin and the destination, exactly as
    when the same trip is written as an open jaw.
    """
    return set(journey_ends(segments).od_surface)


@dataclass(frozen=True)
class ODProblem:
    """A point on the origin-destination surface that 4(c) does not permit."""

    point: str
    reason: str


def od_surface_problems(itinerary) -> list[ODProblem]:
    """Points of the origin-destination surface that 4(c) does not permit.

    Every place the origin-destination surface touches (the last flight's
    arrival, the ends of written leading/trailing surface sectors, and the
    ticket's origin) must be the fare origin itself (same city) or form one
    of the permitted pairs a-g with it.
    """
    segs = itinerary.segments
    ends = journey_ends(segs)
    if not ends.has_flights:
        return []
    fare_origin = segs[ends.first_flown].from_airport

    points: list[str] = [segs[ends.last_flown].to_airport]
    for i in ends.trailing_surface:
        points.append(segs[i].to_airport)
    for i in ends.leading_surface:
        points.append(segs[i].from_airport)
    points.append(itinerary.ticket.origin)

    problems: list[ODProblem] = []
    seen: set[str] = set()
    for point in points:
        if point in seen or are_same_city(fare_origin, point):
            continue
        seen.add(point)
        result = check_open_jaw_permitted(fare_origin, point)
        if not result.permitted:
            problems.append(ODProblem(point, result.reason))
    return problems


def is_international(from_airport: str, to_airport: str) -> bool | None:
    """True when a sector crosses a national border; None if a country is unknown.

    Plain meaning, used by paragraph 6. The USA-Canada note belongs to 4(f)
    only; see ``rtw.rules.country`` for the 4(f) version.
    """
    a = get_country(from_airport)
    b = get_country(to_airport)
    if not a or not b:
        return None
    return a != b
