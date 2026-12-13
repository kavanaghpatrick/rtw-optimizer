# Rules Engine Architecture

Reference for the RTW Optimizer's Rule 3015 validation engine. The rule it enforces is the oneworld Explorer RWR2 Rule 3015 filing dated 27 FEB 2026 (`docs/first-party/oneworld-explorer-rule3015-2026-02-27.pdf`). The spec `rtw/data/rule3015_2026.yaml` maps every paragraph of that filing to the rules below, and `tests/conformance/` checks that the two agree.

## 1. Rule registry (`rtw/rules/base.py`)

### Protocol

Every rule class satisfies the `Rule` protocol:

```python
class Rule(Protocol):
    rule_id: str         # machine-readable id, e.g. "segment_count"
    rule_name: str       # human-readable name, e.g. "Segment Count"
    rule_reference: str  # "Rule 3015 4(h)", or "Practice: <source>" for a practice check

    def check(self, itinerary: Itinerary, context: ValidationContext) -> list[RuleResult]: ...
```

`rule_reference` uses the filing's own paragraph ids (`0`, `4(a)` to `4(l)`, `5(a)`, `5(b)`, `6`, `7`, `8`, `9`, `10`, `12`, `15`, `16(a)` to `16(c)`, `18(a)`, `18(b)`, `19` to `22`, `26`). A rule that enforces two paragraphs cites both, e.g. `Rule 3015 0, 4(j)`. A check that is not in the filing may exist only with a first-party source; it then cites `Practice: <source>`, is listed under `practical_checks` in the spec with its evidence, and may only report WARNING or INFO.

### Registration

```python
_RULE_REGISTRY: list[type] = []

def register_rule(cls: type) -> type:
    _RULE_REGISTRY.append(cls)
    return cls
```

Decorated classes are appended at import time. Rules run in registration order.

### Discovery

`Validator.__init__()` imports the rule modules in a fixed order (segments, direction, stopovers, surface, geography, carriers, validity, intercontinental, country, continent_coverage, origin, sales), then imports any other module in `rtw/rules/` it did not name. A new rule module therefore always runs, and `test_traceability.py` fails if a module with `@register_rule` is not run.

`rtw/rules/origin.py` registers no rules. It holds the shared reading of where a journey starts and ends (4(c), 4(d)): `journey_ends()` splits the segments into leading surface, the flown core and trailing surface; `od_surface_problems()` checks origin-destination surface sectors against the 4(c) list; `is_international()` is the plain border test used by the minimum stay.

---

## 2. ValidationContext

`build_context(itinerary)` in `rtw/validator.py` computes everything more than one rule needs, once.

### Journey legs

A `JourneyLeg` is one piece of travel between two airports. `build_legs()` returns every leg in travel order:

- each listed segment (flight or surface);
- each unlisted change of airport between two listed segments (arrive JFK, next flight from PHL): 4(h) counts "surface segments between any 2 airports", so this is a surface segment even when nobody wrote it down;
- the origin-destination surface segment of an open jaw (4(c)): a trip on an LHR ticket that ends in EDI gets an unlisted EDI-LHR surface leg. Ending in LGW adds nothing, because LGW is the same city as the point of origin.

Rules that judge travel (direction, ocean crossings, the 4(e) counts, implied Asia, Hawaii backtracking, 4(g)) read these legs, so a trip gets the same verdict whether its surface travel is written out or not.

### Fields

| Field | Description |
|-------|-------------|
| `segment_continents`, `segment_tcs` | Continent and tariff conference of each listed segment's arrival airport (None if unknown) |
| `is_intercontinental` | Per listed segment: departure and arrival continents differ |
| `origin_continent`, `origin_tc` | Continent and TC of the ticket origin |
| `legs` | Every journey leg, as above |
| `segment_total` | The 4(h) total: listed segments plus unlisted surface segments (equals `len(legs)`) |
| `implicit_surface_count` | How many of those are unlisted |
| `airport_gaps` | (i, i+1) for every listed segment i that arrives at a different airport from where segment i+1 departs |
| `same_city_pairs` | The airport gaps within one city (NRT to HND) |
| `od_surfaces` | The 4(c) origin-destination surface legs, listed or not |
| `segments_per_continent` | Free flight segments within each continent: listed flights whose two airports are in the same continent. Surface legs and intercontinental flights do not count |
| `destination_index` | Index of the segment whose arrival ends the journey (`Itinerary.journey_end_index`: the last segment, skipping trailing surface sectors) |
| `stopover_indices`, `stopovers_per_continent` | Segments typed `stopover`, except the one that ends the journey, and their count per arrival continent |
| `continents_visited` | Ordered unique continents: origin, every continent on a travelled leg, via stops, and implied Asia |
| `tc_sequence` | Tariff-conference sequence over the travelled legs, recorded at each change of TC |
| `intercontinental_arrivals`, `intercontinental_departures` | Per continent, over the travelled legs (flights and surface, listed or not) |
| `implicit_continents`, `implicit_continent_segments`, `implied_asia_legs` | Asia added by paragraph 0, and the legs that triggered it |
| `via_continents`, `via_continent_segments` | Continents transited at through-flight stops (paragraph 0 "continents transited") |
| `unknown_continent_airports` | Airports with no continent, mapped to the segments they appear in (-1 = ticket origin) |

The `travelled_legs` property is `legs` without an unlisted origin-destination surface leg, which only closes an open jaw.

### Counting decisions

- **The 16 (4(h))** count every flight and every surface segment, listed or not, including an open jaw's origin-destination surface segment. A via stop on a through flight adds nothing: one flight number is one segment.
- **Per-continent limits (4(h))** count free flight segments only. Surface sectors count toward the 16 but not toward these limits, and intercontinental flights are limited by 4(e) instead.
- **Continents (0)** count the continent of origin, every continent travelled through, continents transited at via stops, and Asia when travel between the South West Pacific and Europe/Middle East is on a single flight number or by surface.

---

## 3. Rule execution

```
Validator.validate(itinerary)
  |
  +-- build_context(itinerary)             # shared context, computed once
  |
  +-- for rule_cls in get_registered_rules():
  |     rule = rule_cls()                  # fresh instance per rule
  |     results = rule.check(itinerary, context)
  |     all_results.extend(results)
  |
  +-- return ValidationReport(itinerary, all_results)
```

- **No short-circuit**: every rule runs.
- **Error isolation**: an exception inside a rule becomes a failed result with the error message; the other rules still run.
- **Several results per rule**: e.g. one per continent, or one per problem found.

### RuleResult

```python
class RuleResult(BaseModel):
    rule_id: str
    rule_name: str
    rule_reference: str = ""          # e.g. "Rule 3015 4(h)" or "Rule 3015 4(c), 4(d)"
    passed: bool
    severity: Severity = VIOLATION    # VIOLATION | WARNING | INFO
    message: str
    fix_suggestion: str = ""
    segments_involved: list[int] = [] # 0-based segment indices
```

### ValidationReport

`passed` is True when no result with `severity=VIOLATION` has `passed=False`. `violations` and `warnings` list the failed results of each severity; `violation_count` and `warning_count` count them. WARNING and INFO never fail a report.

| Severity | Meaning | Fails the report? |
|----------|---------|-------------------|
| `VIOLATION` | Breaks Rule 3015; the ticket cannot be issued as written | Yes |
| `WARNING` | Legal under the filing but a practical booking problem, or a likely data error | No |
| `INFO` | Information | No |

---

## 4. Rule reference

31 rules in 11 modules. "Fails as" is the severity of a failed result.

### segments.py (4(h))

**SegmentCountRule** (`segment_count`, Rule 3015 4(h)). The journey has 3 to 16 segments, counting every flight and every surface segment, listed or not. The message breaks the total into listed and unlisted segments (e.g. "7 listed + 1 unlisted surface segment (EDI-LHR origin-destination) = 8 segments"). Fails as VIOLATION below 3 or above 16.

**PerContinentLimitRule** (`per_continent_limit`, Rule 3015 4(h)). Free flight segments within each continent: at most 4 in Africa, Asia, Europe/Middle East, South America and the South West Pacific, 6 in North America. Only flights with both airports in that continent count. Fails as VIOLATION.

**SegmentConnectivityRule** (`segment_connectivity`, Rule 3015 4(h)). Points out each unlisted change of airport between two different cities (arrive JFK, next flight from PHL). The trip is still counted correctly, since the change is an unlisted surface segment, but it may be a typo. Changes within one city are left to `same_city_resolution`. Fails as WARNING.

### direction.py (4(a), 4(b), 4(i))

**DirectionOfTravelRule** (`direction_of_travel`, Rule 3015 4(b)). Travel must go in a continuous forward direction between TC1, TC2 and TC3. Reads `tc_sequence`; the first two distinct TCs set the direction (eastbound TC1 to TC2 to TC3, westbound the reverse) and every later change of TC must follow it. Backtracking within a continent, or between the two continents of one TC, is not a change of TC and is not checked here. Fails as VIOLATION.

**OceanCrossingRule** (`ocean_crossings`, Rule 3015 4(a)). Exactly one Pacific crossing (any leg between TC1 and TC3) and exactly one Atlantic crossing (any leg between TC1 and TC2). Every leg counts, flown or surface, listed or not. Whether a surface crossing is allowed at all is 4(g)'s question. Fails as VIOLATION, one result per ocean.

**CityPairDirectionRule** (`city_pair_direction`, Rule 3015 4(i)). The same city pair cannot be flown more than once in the same direction. Airports of one city count as one city (LHR-NRT then LGW-HND is a repeat); surface sectors are not flown. Fails as VIOLATION.

### stopovers.py (8)

**MinimumStopoverRule** (`minimum_stopovers`, Rule 3015 8). At least 2 stopovers. The arrival that ends the journey is never a stopover, whatever its type label. Fails as VIOLATION.

**OriginContinentStopoverRule** (`origin_continent_stopovers`, Rule 3015 8). At most 2 stopovers in the continent of origin. Fails as VIOLATION.

**StopoverTimingRule** (`stopover_timing`, Rule 3015 8). A stopover is a stay of more than 24 hours. When the itinerary proves the length of a stay (arrival time, arrival day offset and the next departure time; or dates at least 2 days apart with the offset known, 3 without it), that timing decides stopover or transit in every stopover count, and this rule warns when the stopover/transit label says otherwise. Fails as WARNING.

The tool trusts each segment's `stopover` or `transit` label; a stopover means a stay of more than 24 hours.

### surface.py (4(g), 4(h))

**SameCityResolutionRule** (`same_city_resolution`, Rule 3015 4(h)). Reports each change of airport within one city (arrive NRT, depart HND). It is a surface segment: it uses one of the 16 but no per-continent flight slot. Fails as WARNING, suggesting flying into and out of the same airport to save a segment.

**TransoceanicSurfaceRule** (`transoceanic_surface`, Rule 3015 4(g)). Intermediate surface sectors are allowed, but not transoceanic ones between TC1 and TC2 or TC1 and TC3. Travel originating in the South West Pacific may include one (reported as INFO, passed). Unlisted airport changes between two flights are judged the same way as listed surface sectors. Origin-destination surface sectors are left to 4(c). Fails as VIOLATION.

### geography.py (0, 4(b), 4(k), 4(l))

**HawaiiAlaskaRule** (`hawaii_alaska`, Rule 3015 4(b), 4(k)). Two checks. Hawaii (4(b)): within one continuous stay in North America, travel may switch between Hawaii and the rest of North America once; a second switch is backtracking. Leaving North America starts a new stay. Alaska (4(k)): at most one flight to the State of Alaska and one flight from it; flights within Alaska are neither. Fails as VIOLATION.

**TranscontinentalUSRule** (`transcontinental_us`, Rule 3015 4(k)). At most one transcontinental flight within the USA/Canada, defined as a flight between a column A state (AZ, CA, NV, OR, WA) and a column B state (CT, FL, GA, IN, MD, MA, NJ, NY, NC, OH, PA, MI, SC, TN, VA, Washington DC, KY). States come from airportsdata, so every US airport is classified. Fails as VIOLATION.

**TranscontinentalAURule** (`transcontinental_au`, Rule 3015 4(l)). At most one flight in each of four separate sets of points, exactly as printed: BME with BNE/MEL/SYD; DRW with CBR/MEL/SYD; KTA with BNE/MEL/SYD; PER with BNE/CBR/CNS/SYD/MEL. Fails as VIOLATION.

**ImplicitAsiaRule** (`implicit_asia`, Rule 3015 0). Reports the implied Asia the context recorded: travel between the South West Pacific and Europe/Middle East on a single flight number or by surface counts Asia as a continent. Always passes; reports INFO when it applies. The count itself is used by `continent_count`.

### carriers.py (0, 4(j), practice)

**QRNotFirstRule** (`qr_not_first`, Practice: oneworld.com Round the World FAQ). oneworld.com says a trip cannot currently begin through Doha on Qatar Airways. Rule 3015 has no such limit, so this is a practice check. Fails as WARNING when the first flown segment is marketed or operated by QR.

**EligibleCarrierRule** (`eligible_carriers`, Rule 3015 0, 4(j)). Every flight must be marketed and operated as paragraph 0 and 4(j) allow: a codeshare between two of the 16 named carriers, a flight operated by one of the listed affiliated airlines, or a QF flight operated by Jetstar (JQ) or Alliance Airlines (QQ). JQ or QQ flight numbers, HA flight numbers and AS flight numbers operated by Hawaiian (Hawaiian is not named in the filing under either code; the fix advises an AS-operated or other eligible flight, or confirming with the agent, never relabelling as AS), and other carriers are rejected. A surface sector carrying BA or QF as its carrier is a BA/QF ground transport service, which 4(j) excludes. Fails as VIOLATION.

### validity.py (0, 4(c), 6, 7, practice)

**ReturnToOriginRule** (`return_to_origin`, Rule 3015 4(c)). Travel must end at the point of origin, except for the origin-destination surface segments 4(c) permits: within the country of origin, within the Middle East, USA-Canada, HKG-China, Malaysia-SIN, within Africa, Maldives-Sri Lanka/India. The fare runs from the first flight's departure to the last flight's arrival; surface written before the first flight or after the last is the origin-destination surface sector and is checked against the same list, so an open jaw and the same trip with its surface sector written out get the same verdict. Fails as VIOLATION.

**ContinentCountRule** (`continent_count`, Rule 3015 0). The continents visited must match the fare. More continents than the fare covers fails as VIOLATION (the fare is priced on continents visited) and names the right fare (an IONE3 on 4 continents is told to ticket as DONE4). Fewer fails as WARNING (overpaying).

**MinimumStayRule** (`minimum_stay`, Rule 3015 6). Only for fares originating in TC1: the last international sector must start at least 10 days after the first international sector starts. International means crossing a national border. Origin-destination surface sectors are ignored, and an undated first or last international sector gives INFO, never a violation. Fails as VIOLATION.

**TicketValidityRule** (`ticket_validity`, Rule 3015 7). Return travel from the last stopover point must start no later than 12 calendar months after departure (the first flight's date, or the ticket's departure date). The last stopover point is where the last segment typed `stopover` arrives, excluding the arrival that ends the journey. Missing dates give INFO. Fails as VIOLATION.

**OriginMatchesFirstSegmentRule** (`origin_matches_first_segment`, Rule 3015 4(c)). The ticket origin should be the same city as the first segment's departure. A data-consistency check: origin-based rules read the ticket origin. Fails as WARNING.

**DateSequenceRule** (`date_sequence`, Practice: AA Conditions of Carriage (impossible trips)). Dated segments must be in chronological order. A trip dated backwards is one the passenger could not complete, which American Airlines' Conditions of Carriage list as a prohibited booking (verbatim excerpt: `docs/first-party/aa-conditions-of-carriage-prohibited-booking-practices.txt`). Fails as WARNING.

### intercontinental.py (4(e))

**IntercontinentalLimitRule** (`intercontinental_limit`, Rule 3015 4(e)). One intercontinental arrival and one intercontinental departure per continent, two in North America and two in Asia, and two in Europe/Middle East when the itinerary has a flight or surface leg between Europe/Middle East and Africa. Counts come from the travelled legs, so listed surface sectors and unlisted airport changes that cross continents count too. Passing continents are reported as INFO. Fails as VIOLATION.

**EuMeAfricaZoneRule** (`eu_me_africa_zone`, Rule 3015 4(e)). 4(e)3: "If travel is to/from Europe in both directions, itinerary may not include Mauritius/South Africa." "Europe" is the Europe zone of Europe/Middle East (paragraph 0 splits the continent into a Europe zone and a Middle East zone), so a Middle East gateway such as DOH or CAI on either side does not trigger it. Fails as VIOLATION.

### country.py (4(d), 4(f))

**OriginCountryIntlLimitRule** (`origin_country_intl_limit`, Rule 3015 4(f)). One international departure from and one international arrival into the country of origin; two each for origin USA when one arrival-departure is a transfer without stopover. Travel between the USA and Canada is not international. No more than 4 international transfers from any one country; every international departure from a country counts, stopover or not. Surface sectors are not counted. Fails as VIOLATION.

**ViaPointOfOriginRule** (`via_origin`, Rule 3015 4(d)). Travel may not be via the point of origin, the city where the first flight departs. Any later arrival or departure there, the end of an intermediate surface sector there, or a through-flight stop there is a violation; the final arrival is the termination. The USA exception in 4(f) does not lift 4(d). Fails as VIOLATION.

### continent_coverage.py (0)

**UnknownContinentRule** (`unknown_continent`, Rule 3015 0). Every ticketed point must resolve to one of the six continents. An airport with no continent makes the continent count, intercontinental flags and direction unreliable. Fails as VIOLATION.

### sales.py (15)

**TicketStockRule** (`ticket_stock`, Rule 3015 15). The plating carrier must be one of the 15 listed stocks: AA, AS, AT, AY, BA, CX, FJ, IB, JL, MH, QF, QR, RJ, UL, WY (NU flies under 4(j) but is not on the stock list). With no plating carrier given the check passes. Fails as VIOLATION.

**QFJQCodeshareRule** (`qf_jq_codeshare`, Rule 3015 15). When a QF-marketed flight operated by Jetstar is on the ticket, IB or WY stock cannot be used. Fails as VIOLATION.

**CubaUSCarriersRule** (`cuba_restriction`, Rule 3015 15). A ticket with travel to, from or via Cuba may not include flights on American Airlines / American Eagle or Alaska Airlines / Horizon Air (marketed or operated by AA, MQ, PT, OH, YX, OO, AS or QX). Fails as VIOLATION.

---

## 5. Rule summary table

| # | rule_id | Module | Reference | Fails as | What it checks |
|---|---------|--------|-----------|----------|----------------|
| 1 | `segment_count` | segments | Rule 3015 4(h) | VIOLATION | 3 to 16 segments, surface segments included |
| 2 | `per_continent_limit` | segments | Rule 3015 4(h) | VIOLATION | Free flight segments per continent (4, or 6 in North America) |
| 3 | `segment_connectivity` | segments | Rule 3015 4(h) | WARNING | Unlisted change of airport between two cities |
| 4 | `direction_of_travel` | direction | Rule 3015 4(b) | VIOLATION | Continuous forward direction between TC1, TC2, TC3 |
| 5 | `ocean_crossings` | direction | Rule 3015 4(a) | VIOLATION | Exactly one Atlantic and one Pacific crossing |
| 6 | `city_pair_direction` | direction | Rule 3015 4(i) | VIOLATION | Same city pair at most once in each direction |
| 7 | `minimum_stopovers` | stopovers | Rule 3015 8 | VIOLATION | At least 2 stopovers |
| 8 | `origin_continent_stopovers` | stopovers | Rule 3015 8 | VIOLATION | At most 2 stopovers in the continent of origin |
| 9 | `stopover_timing` | stopovers | Rule 3015 8 | WARNING | A stopover/transit label that the proven timing contradicts (the counts use the timing) |
| 10 | `same_city_resolution` | surface | Rule 3015 4(h) | WARNING | Same-city airport change uses a segment |
| 11 | `transoceanic_surface` | surface | Rule 3015 4(g) | VIOLATION | No TC1-TC2 or TC1-TC3 surface sector (one allowed for South West Pacific origins) |
| 12 | `hawaii_alaska` | geography | Rule 3015 4(b), 4(k) | VIOLATION | No Hawaii backtracking; one flight to and one from Alaska |
| 13 | `transcontinental_us` | geography | Rule 3015 4(k) | VIOLATION | One USA/Canada transcontinental flight |
| 14 | `transcontinental_au` | geography | Rule 3015 4(l) | VIOLATION | One flight in each of the four Australian sets |
| 15 | `implicit_asia` | geography | Rule 3015 0 | (INFO only) | Reports implied Asia |
| 16 | `qr_not_first` | carriers | Practice: oneworld.com Round the World FAQ | WARNING | First flight on QR |
| 17 | `eligible_carriers` | carriers | Rule 3015 0, 4(j) | VIOLATION | Marketing and operating carriers, affiliates, BA/QF ground transport |
| 18 | `return_to_origin` | validity | Rule 3015 4(c) | VIOLATION | Ends at the origin or a permitted origin-destination surface pair |
| 19 | `continent_count` | validity | Rule 3015 0 | VIOLATION (more) / WARNING (fewer) | Continents visited match the fare |
| 20 | `minimum_stay` | validity | Rule 3015 6 | VIOLATION | TC1 origins: 10 days between first and last international sectors |
| 21 | `ticket_validity` | validity | Rule 3015 7 | VIOLATION | Return from the last stopover within 12 calendar months |
| 22 | `origin_matches_first_segment` | validity | Rule 3015 4(c) | WARNING | Ticket origin matches the first departure |
| 23 | `date_sequence` | validity | Practice: AA Conditions of Carriage (impossible trips) | WARNING | Dates in chronological order |
| 24 | `intercontinental_limit` | intercontinental | Rule 3015 4(e) | VIOLATION | Intercontinental arrivals and departures per continent |
| 25 | `eu_me_africa_zone` | intercontinental | Rule 3015 4(e) | VIOLATION | No South Africa/Mauritius when Africa is entered and left via the Europe zone |
| 26 | `origin_country_intl_limit` | country | Rule 3015 4(f) | VIOLATION | International departures, arrivals and transfers |
| 27 | `via_origin` | country | Rule 3015 4(d) | VIOLATION | Not via the point of origin |
| 28 | `unknown_continent` | continent_coverage | Rule 3015 0 | VIOLATION | Every airport has a continent |
| 29 | `ticket_stock` | sales | Rule 3015 15 | VIOLATION | Plating carrier on the stock list |
| 30 | `qf_jq_codeshare` | sales | Rule 3015 15 | VIOLATION | No IB/WY stock with a Jetstar-operated QF flight |
| 31 | `cuba_restriction` | sales | Rule 3015 15 | VIOLATION | No AA/AS family flights with travel via Cuba |

**Total: 31 rules in 11 modules**, plus `origin.py` (shared helpers, no rules) and `base.py` (registry).

### Paragraphs not enforced by the validator

These paragraphs are in the spec with a reason (status `not-enforced` or `informational`): 5(a) reservations and ticketing deadlines, 5(b) booking codes (used by the booking script and verify, not validated), 9 transfers (a permission), 10 combinations, 12 premium economy surcharges, 16(a) to 16(c) changes, refunds and upgrades, 18(a) fare basis codes (the model rejects a cabin that conflicts with the fare), 18(b) endorsements, 19 children, 20 to 22 discounts, 26 groups.

---

## 6. Key source files

| File | Purpose |
|------|---------|
| `rtw/rules/base.py` | Rule protocol, registry, `@register_rule` |
| `rtw/validator.py` | `JourneyLeg`, `ValidationContext`, `build_legs()`, `build_context()`, `Validator` |
| `rtw/models.py` | `RuleResult`, `Severity`, `ValidationReport`, domain enums |
| `rtw/data/rule3015_2026.yaml` | The filing clause by clause, with the rules that enforce each clause |
| `rtw/rules/origin.py` | Journey ends and origin-destination surface sectors (4(c), 4(d)) |
| `rtw/rules/segments.py` | Segment count, per-continent flight limits, connectivity (4(h)) |
| `rtw/rules/direction.py` | Direction of travel, ocean crossings, city-pair direction (4(a), 4(b), 4(i)) |
| `rtw/rules/stopovers.py` | Minimum stopovers, origin-continent stopovers (8) |
| `rtw/rules/surface.py` | Same-city airport changes, transoceanic surface (4(g), 4(h)) |
| `rtw/rules/geography.py` | Hawaii/Alaska, USA and Australia transcontinental limits, implied Asia (0, 4(b), 4(k), 4(l)) |
| `rtw/rules/carriers.py` | QR first (practice), eligible carriers (0, 4(j)) |
| `rtw/rules/validity.py` | Return to origin, continent count, minimum and maximum stay, origin match, date sequence (practice) |
| `rtw/rules/intercontinental.py` | Intercontinental limits and the Europe-Africa restriction (4(e)) |
| `rtw/rules/country.py` | Country-of-origin limits, not via the point of origin (4(d), 4(f)) |
| `rtw/rules/continent_coverage.py` | Unknown continents (0) |
| `rtw/rules/sales.py` | Ticket stock, Jetstar stock exception, Cuba (15) |
