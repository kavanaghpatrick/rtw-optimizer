# RTW Optimizer -- Data Model Layer Reference

Complete reference for every Pydantic model, enum, YAML data file, and their interconnections in the RTW Optimizer codebase.

---

## 1. Enums

All enums are defined in `rtw/models.py` unless otherwise noted. Every enum inherits from `str, Enum` so it serialises as its string value.

### TicketType

oneworld Explorer fare basis codes, as listed in the Rule 3015 0 fare basis table and 18(a). 13 values.

| Value | Cabin | Continents |
|-------|-------|------------|
| `AONE3` - `AONE6` | First (A) | 3-6 |
| `DONE3` - `DONE6` | Business (D) | 3-6 |
| `IONE3` | Business (I), "offered from select markets only" | 3 |
| `LONE3` - `LONE6` | Economy (L) | 3-6 |

The first letter is the class purchased (A first, D or I business, L economy); `FARE_LETTER_CABIN` maps it and the `cabin` property returns it. The trailing digit is the continent count (`continents` property). Other properties and methods:

- `booking_code_column` -- which column of the 5(b) booking-code table the fare books from: `first`, `business`, `ione3` or `economy` (the keys of `rtw_booking_classes` in carriers.yaml).
- `with_continents(n)` -- the same class for another continent count (AONE4 -> AONE5). IONE3 exists for 3 continents only, so business for any other count is DONE{n}. None outside 3-6.

### CabinClass

```
ECONOMY = "economy"
BUSINESS = "business"
FIRST = "first"
```

### SegmentType

```
STOPOVER = "stopover"    # >24h stay
TRANSIT  = "transit"     # <=24h connection
SURFACE  = "surface"     # Ground transport between airports (not flown)
FINAL    = "final"       # Arrival at the end of the journey (never a stopover)
```

Rule 3015 does not define a stopover; the tool uses the usual industry meaning, a stay of more than 24 hours. When the itinerary proves the length of a stay (segment times, or dates far enough apart), the timing decides; otherwise the label as written does.

### Continent

oneworld Explorer's six continents (Rule 3015 0), not the standard seven:

| Value | Name | Tariff Conference |
|-------|------|-------------------|
| `EU_ME` | Europe-Middle East, two zones: Europe (incl. Algeria, Morocco, Tunisia, Russia west of the Urals) and Middle East (incl. Egypt, Libya, Sudan) | TC2 |
| `Africa` | Africa, without the six countries paragraph 0 puts in Europe-Middle East | TC2 |
| `Asia` | Asia, incl. Kazakhstan, Kyrgyzstan, Tajikistan, Turkmenistan, Uzbekistan and Russia east of the Urals | TC3 |
| `SWP` | South West Pacific | TC3 |
| `N_America` | North America, incl. the Caribbean, Central America and Panama | TC1 |
| `S_America` | South America | TC1 |

### TariffConference

```
TC1 = "TC1"   # Americas (N_America, S_America)
TC2 = "TC2"   # Europe, Middle East, Africa (EU_ME, Africa)
TC3 = "TC3"   # Asia, South West Pacific (Asia, SWP)
```

Mapping is defined in `CONTINENT_TO_TC` dict in `models.py`.

### NTPMethod

How BA New Tier Points are earned on a carrier:

```
REVENUE  = "revenue"    # BA, AA, IB: 1 NTP per GBP 1 of eligible spend
DISTANCE = "distance"   # All others: percentage of great-circle miles
```

### Severity

Validation result severity levels:

```
VIOLATION = "violation"   # Rule broken, ticket invalid
WARNING   = "warning"     # Ambiguous or risky
INFO      = "info"        # Informational
```

### Direction (rtw/search/models.py)

```
EASTBOUND = "eastbound"
WESTBOUND = "westbound"
```

### AvailabilityStatus (rtw/search/models.py)

```
AVAILABLE     = "available"
LIKELY        = "likely"
UNKNOWN       = "unknown"
NOT_AVAILABLE = "not_available"
NOT_CHECKED   = "not_checked"
```

### DClassStatus (rtw/verify/models.py)

```
AVAILABLE     = "available"
NOT_AVAILABLE = "not_available"
UNKNOWN       = "unknown"
ERROR         = "error"
CACHED        = "cached"
```

---

## 2. Core Itinerary Models (rtw/models.py)

### Ticket

RTW ticket metadata. Top-level configuration for an itinerary.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `type` | `TicketType` | required, uppercased | Fare basis, e.g. DONE4 |
| `cabin` | `CabinClass` | filled from `type` if left out | Class purchased; must match the fare letter |
| `origin` | `str` | 3 chars, uppercase validator | IATA origin airport |
| `passengers` | `int` | 1-9, default 1 | Passenger count |
| `departure` | `Optional[date]` | | Trip start date |
| `plating_carrier` | `Optional[str]` | 2 chars, uppercase validator | Carrier issuing the ticket |

The cabin is the class purchased and follows from the fare basis (Rule 3015 0 and 18(a)). Leave it out and it is filled in from `type`; give one that disagrees (e.g. `LONE4` with `cabin: business`) and the ticket is rejected with an error naming the right cabin.

Computed properties:
- `num_continents` -- `type.continents` (e.g. DONE4 -> 4)
- `fare_prefix` -- the fare basis letter (A, D, I or L)
- `fare_basis` -- the filed fare basis, equal to `type.value`; used to force pricing (`FXP/S{N}RW/A-{fare_basis}`)

### Segment

A single flight or surface segment within an itinerary.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `from_airport` | `str` | 3 chars, alias `"from"`, uppercase validator | Departure airport |
| `to_airport` | `str` | 3 chars, alias `"to"`, uppercase validator | Arrival airport |
| `carrier` | `Optional[str]` | 2 chars, uppercase validator | Marketing carrier |
| `operating_carrier` | `Optional[str]` | 2 chars, uppercase validator | Operating carrier (if different) |
| `flight` | `Optional[str]` | | Flight number |
| `date` | `Optional[date]` | | Departure date |
| `type` | `SegmentType` | default STOPOVER | Segment classification |
| `via` | `Optional[str \| list[str]]` | normalized to list[str] uppercase | Intermediate stop airports (through-flights) |
| `notes` | `Optional[str]` | | Freeform notes |
| `booking_class` | `Optional[str]` | 1-2 chars, uppercase validator | Booking class actually used (e.g. B as a 5(b) fallback); drives earning when set |
| `departs` | `Optional[str]` | local HH:MM (H:MM normalised) | Departure time, local |
| `arrives` | `Optional[str]` | local HH:MM | Arrival time, local |
| `arrival_day_offset` | `Optional[int]` | -1 to 2; None = unknown | Arrival date minus departure date (1 overnight, -1 across the date line eastbound) |

Config: `populate_by_name = True` (allows both `from` and `from_airport` in input).

The `via` field validator normalises a single string to a one-element list and uppercases all values. This supports through-flights where a single flight number stops at intermediate airports.

Computed properties:
- `has_via` -- True if via list is non-empty
- `via_airports` -- returns `self.via` or empty list
- `is_surface` -- True if type is SURFACE
- `is_stopover` -- True if type is STOPOVER
- `is_flown` -- True if type is NOT SURFACE

### Itinerary

Complete RTW itinerary, composed of a Ticket and a list of Segments.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `ticket` | `Ticket` | required | Ticket metadata |
| `segments` | `list[Segment]` | min_length=1 | Ordered list of segments |

Computed properties:
- `journey_end_index` -- index of the segment whose arrival ends the journey: the last segment, skipping trailing surface sectors (a written-out 4(c) origin-destination surface sector), so the journey ends where the last flight lands. The validator, the stopover rules and the maximum stay all use this one definition.
- `flown_segments` -- excludes surface sectors
- `surface_segments` -- surface sectors only
- `stopovers` -- segments arriving at a stopover (`effective_stopover_indices`); the end of the journey is never a stopover
- `stay_hours(i)` -- exact hours between segment i's arrival and segment i+1's departure, when `date`, `arrives`, `arrival_day_offset` and the next `departs` are all known
- `stay_over_24h(i)` -- True/False from the exact hours; without times, True when the next departure is 2+ days after the arrival date (offset known) or 3+ days after the segment date (offset unknown); otherwise None
- `is_effective_stopover(i)` / `is_effective_transit(i)` -- proven timing first, then the `type` label; used by the stopover counts (8), the maximum stay (7) and the 4(f) USA transfer exception
- `effective_stopover_indices` -- the indices that count as stopovers

---

## 3. Reference Data Models (rtw/models.py)

### Airport

Airport reference data model (not used for bulk storage; the primary airport database is `airportsdata` loaded via `rtw/airports.py`).

| Field | Type | Description |
|-------|------|-------------|
| `iata` | `str` (3 chars) | IATA code |
| `name` | `str` | Airport name |
| `city` | `str` | City name |
| `country` | `str` | ISO country code |
| `continent` | `Optional[Continent]` | oneworld continent |
| `tariff_conference` | `Optional[TariffConference]` | TC zone |
| `latitude` / `longitude` | `Optional[float]` | Coordinates |
| `same_city_group` | `Optional[str]` | City group key (e.g. "TYO" for NRT/HND) |

### CarrierInfo

Carrier reference data, matching the structure in `carriers.yaml`.

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `code` | `str` (2 chars) | required | IATA carrier code |
| `name` | `str` | required | Carrier name |
| `alliance` | `str` | "oneworld" | Alliance membership |
| `eligible` | `bool` | True | Eligible for oneworld Explorer |
| `ntp_method` | `Optional[NTPMethod]` | | Revenue or distance |
| `ntp_rates` | `Optional[dict[str, float]]` | | NTP percentage by booking class |
| `yq_tier` | `Optional[str]` | | Surcharge tier (very_low to very_high) |
| `yq_estimate_per_segment` | `Optional[float]` | | Approximate USD YQ per segment |
| `rtw_booking_classes` | `Optional[dict[str, str]]` | | Rule 3015 5(b) code per column (`first`, `business`, `ione3`, `economy`) |
| `rtw_booking_classes_domestic` | `Optional[dict[str, str]]` | | Separate domestic row (AY, NU) |
| `rtw_fallback_class` | `Optional[str]` | | 5(b) last-resort class for DONE fares (H on AA, B elsewhere) |
| `notes` | `str` | "" | Freeform notes |

### FareReference

Fare reference for a specific origin. Not used at runtime: base fares come from `rtw.cost.FareSource` as `FareQuote` objects (cheapest filed fare per origin and fare basis in `fares.db`, plus source-annotated overrides in `fares.yaml`).

| Field | Type | Description |
|-------|------|-------------|
| `origin` | `str` (3 chars) | Origin airport |
| `ticket_type` | `TicketType` | Fare type |
| `base_fare_usd` | `float` | Base fare in USD |
| `currency` | `str` | Original filing currency |
| `last_updated` | `Optional[date]` | Data freshness |

---

## 4. Result Models (rtw/models.py)

### RuleResult

Output from a single rule check in the validator.

| Field | Type | Description |
|-------|------|-------------|
| `rule_id` | `str` | Unique rule identifier |
| `rule_name` | `str` | Human-readable rule name |
| `rule_reference` | `str` | The filing paragraph, e.g. "Rule 3015 4(h)" or "Rule 3015 4(c), 4(d)"; "Practice: <source>" for a practice check |
| `passed` | `bool` | Whether the rule passed |
| `severity` | `Severity` | VIOLATION, WARNING, or INFO |
| `message` | `str` | Explanation text |
| `fix_suggestion` | `str` | How to fix violations |
| `segments_involved` | `list[int]` | Segment indices that triggered the rule |

### ValidationReport

Complete validation report aggregating all rule results.

| Field | Type | Description |
|-------|------|-------------|
| `itinerary` | `Itinerary` | The validated itinerary |
| `results` | `list[RuleResult]` | All rule check results |

Computed properties:
- `passed` -- True if no violations (warnings are OK)
- `violations` / `warnings` -- filtered sublists
- `violation_count` / `warning_count` -- counts

### NTPEstimate

BA New Tier Points estimate for a single segment.

| Field | Type | Description |
|-------|------|-------------|
| `segment_index` | `int` | Segment position in itinerary |
| `route` | `str` | e.g. "DOH-NRT" |
| `carrier` | `str` | Marketing carrier |
| `distance_miles` | `float` | Great-circle distance |
| `method` | `NTPMethod` | Revenue or distance |
| `rate` | `Optional[float]` | Percentage for distance-based |
| `estimated_ntp` | `float` | Calculated NTP |
| `confidence` | `str` | "calculated" or "estimated" |
| `notes` | `str` | Additional info |

### CostEstimate

Cost estimate for an entire itinerary.

| Field | Type | Description |
|-------|------|-------------|
| `origin` | `str` | Origin airport |
| `ticket_type` | `TicketType` | Fare type |
| `base_fare_usd` | `float` | Base fare |
| `total_yq_usd` | `float` | Total surcharges |
| `total_per_person_usd` | `float` | Per-person total |
| `total_all_pax_usd` | `float` | Total for all passengers |
| `passengers` | `int` | Passenger count |
| `plating_carrier` | `str` | Issuing carrier |
| `fare_carrier` | `str` | Carrier(s) filing the base fare used |
| `fare_source` | `str` | Where the base fare came from, incl. the data date |
| `notes` | `str` | Additional info |

### SegmentValue

Per-segment value analysis comparing RTW allocation vs market price.

| Field | Type | Description |
|-------|------|-------------|
| `segment_index` | `int` | Segment position |
| `route` | `str` | e.g. "DOH-NRT" |
| `carrier` | `str` | Marketing carrier |
| `estimated_j_cost_usd` | `float` | Market price for business class |
| `verdict` | `str` | "Excellent", "Good", "Moderate", "Low" |
| `suggestion` | `str` | Optimisation advice |
| `source` | `str` | "reference" or "scraped" |

---

## 5. Search Models (rtw/search/models.py)

### SearchQuery

User's search request for finding RTW route options.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `cities` | `list[str]` | 3-8 items, uppercase validator | Must-visit cities |
| `origin` | `str` | 3 chars, uppercase validator | Trip origin |
| `date_from` / `date_to` | `date` | date_from < date_to | Travel window |
| `cabin` | `Optional[CabinClass]` | filled from `ticket_type`; must match it | Class purchased |
| `ticket_type` | `TicketType` | | Fare basis |
| `top_n` | `int` | >= 1, default 10 | Max results |
| `rank_by` | `str` | default "availability" | Ranking strategy |

### SegmentAvailability

Availability result for a single segment from search.

| Field | Type | Description |
|-------|------|-------------|
| `status` | `AvailabilityStatus` | Availability status |
| `price_usd` | `Optional[float]` | Market price |
| `carrier` | `Optional[str]` | Carrier |
| `date` | `Optional[date]` | Date checked |
| `stops` | `Optional[int]` | Stop count |
| `error_reason` | `Optional[str]` | Error details |
| `source` | `Optional[str]` | Data source |
| `flight_number` | `Optional[str]` | Flight number |
| `duration_minutes` | `Optional[int]` | Flight duration |

### RouteSegment

A segment in a generated route candidate.

| Field | Type | Description |
|-------|------|-------------|
| `from_airport` | `str` (3 chars) | Departure airport |
| `to_airport` | `str` (3 chars) | Arrival airport |
| `carrier` | `str` (2 chars) | Carrier |
| `segment_type` | `SegmentType` | Segment classification |
| `availability` | `Optional[SegmentAvailability]` | Availability data |

### CandidateItinerary

A generated RTW itinerary candidate before scoring.

| Field | Type | Description |
|-------|------|-------------|
| `itinerary` | `Itinerary` | Full itinerary |
| `direction` | `Direction` | Eastbound or westbound |
| `route_segments` | `list[RouteSegment]` | Segments with availability |
| `hub_count` | `int` | Number of hub connections used |
| `must_visit_cities` | `list[str]` | Cities the user requested |

Computed property: `segment_count` -- segments counted toward the 16 (Rule 3015 4(h)), using the validator's `segment_total()`, so it includes every unlisted change of airport and an open jaw's origin-destination surface segment.

### ScoredCandidate

A candidate with computed scores.

| Field | Type | Description |
|-------|------|-------------|
| `candidate` | `CandidateItinerary` | The itinerary |
| `availability_score` | `float` (default 50) | Seat availability score |
| `quality_score` | `float` (default 50) | Route quality score |
| `cost_score` | `float` (default 50) | Cost efficiency score |
| `composite_score` | `float` (default 50) | Weighted overall score |
| `rank` | `int` | Position in results |
| `estimated_cost_usd` | `float` | Estimated total cost |
| `availability_pct` | `float` | % segments with availability |
| `fare_comparison` | `Optional[FareComparison]` | Value analysis vs market |

### FareComparison (rtw/search/fare_comparison.py)

Compares RTW base fare against sum of individual segment market prices.

| Field | Type | Description |
|-------|------|-------------|
| `base_fare_usd` | `float` | RTW ticket base fare |
| `segment_total_usd` | `float` | Sum of segment market prices |
| `segments_priced` | `int` | How many segments had prices |
| `segments_total` | `int` | Total segment count |
| `savings_usd` | `float` | Savings vs buying individually |
| `value_multiplier` | `float` | segment_total / base_fare ratio |

Computed properties:
- `verdict` -- "excellent" (>=3x), "great" (>=2x), "good" (>=1.5x), "fair" (>=1x), "poor"
- `is_complete` -- True if all segments priced

### SearchResult

Complete search result returned to the user.

| Field | Type | Description |
|-------|------|-------------|
| `query` | `SearchQuery` | Original search query |
| `candidates_generated` | `int` | Total candidates evaluated |
| `options` | `list[ScoredCandidate]` | Ranked results |
| `base_fare_usd` | `float` | Base fare for the ticket type |

---

## 6. Verify Models (rtw/verify/models.py)

### FlightAvailability

D-class availability for a single flight option.

| Field | Type | Description |
|-------|------|-------------|
| `carrier` | `Optional[str]` | Carrier code |
| `flight_number` | `Optional[str]` | Flight number |
| `origin` / `destination` | `Optional[str]` | Airport codes |
| `depart_time` / `arrive_time` | `Optional[str]` | Times as strings |
| `aircraft` | `Optional[str]` | Aircraft type |
| `seats` | `int` (0-9) | Seats in booking class |
| `booking_class` | `str` (default "D") | Booking class checked |
| `stops` | `int` (>=0) | Number of stops |

### AlternateDateResult

D-class availability on a nearby date.

| Field | Type | Description |
|-------|------|-------------|
| `date` | `date` | The alternate date |
| `seats` | `int` (0-9) | Seats available |
| `offset_days` | `int` (-3 to +3) | Offset from target date |

### DClassResult

Complete result for one segment's availability check.

| Field | Type | Description |
|-------|------|-------------|
| `status` | `DClassStatus` | Overall status |
| `seats` | `int` (0-9) | Best seat count |
| `flight_number` | `Optional[str]` | Specific flight |
| `carrier` | `str` | Carrier checked |
| `origin` / `destination` | `str` (3 chars) | Airport pair |
| `target_date` | `date` | Date searched |
| `booking_class` | `str` (default "D") | Class searched |
| `checked_at` | `datetime` (UTC) | Timestamp |
| `from_cache` | `bool` | Whether result was cached |
| `error_message` | `Optional[str]` | Error details |
| `alternate_dates` | `list[AlternateDateResult]` | Nearby date results |
| `flights` | `list[FlightAvailability]` | Individual flight options |

Despite the name, the result is for whichever booking class was searched (`booking_class`): the fare's 5(b) code, or a lower class when the verifier scans fallbacks.

Computed properties:
- `available` -- True if status AVAILABLE and seats > 0
- `available_flights` -- flights with seats > 0, sorted by seats desc
- `nonstop_flights` -- nonstop flights matching the O&D with seats > 0
- `has_nonstop` -- at least one nonstop has seats
- `nonstop_seats` -- best nonstop seat count
- `display_code` -- compact display (e.g. "D9 (3 ns)", "D9* (2 conn)", "D0", "D?", "D!")
- `best_alternate` -- best nearby date (highest seats, closest offset)

### SegmentVerification

Verification result for one itinerary segment.

| Field | Type | Description |
|-------|------|-------------|
| `index` | `int` | Segment index |
| `segment_type` | `str` | "FLOWN", "SURFACE", "TRANSIT" |
| `origin` / `destination` | `str` (3 chars) | Airport pair |
| `carrier` | `Optional[str]` | Carrier |
| `flight_number` | `Optional[str]` | Flight number |
| `target_date` | `Optional[date]` | Date to check |
| `dclass` | `Optional[DClassResult]` | Availability in the fare's booking class |
| `fallback` | `Optional[DClassResult]` | Lower-class result (Rule 3015 5(b) downgrade), set only when the fare's class had no nonstop seats |
| `fallback_cabin` | `Optional[str]` | Cabin of the fallback class, e.g. "economy cabin" |
| `married_segment_note` | `Optional[str]` | Practice note when availability looks tied to a connection (source: Amadeus Service Hub) |

### VerifyResult

Complete D-class verification for one itinerary.

| Field | Type | Description |
|-------|------|-------------|
| `option_id` | `int` | Itinerary option number |
| `segments` | `list[SegmentVerification]` | Per-segment results |

Computed properties:
- `flown_segments` -- segments with type "FLOWN"
- `confirmed` -- count with nonstop D-class available
- `confirmed_any` -- count with any D-class (including connections)
- `total_flown` -- count of flown segments
- `percentage` -- confirmed / total_flown * 100
- `fully_bookable` -- True if all flown segments have nonstop D-class
- `connection_only_segments` -- segments available only via connections
- `fallback_segments` -- segments where the fare's class is sold out but a lower class has seats
- `fallback_bookable` -- count of flown segments bookable only as a downgrade (5(b))

---

## 7. YAML Data Files (rtw/data/)

### carriers.yaml

20 carrier entries, keyed by 2-letter IATA code: the 16 carriers named in Rule 3015 (eligible) and 4 that are not.

**Structure:**

```yaml
AA:
  name: American Airlines
  alliance: oneworld
  eligible: true
  ntp_method: revenue          # or "distance" or null
  yq_tier: low                 # very_low | low | medium | high | very_high
  yq_estimate_per_segment: 50  # USD
  rtw_booking_classes: {first: A, business: D, ione3: I, economy: L}   # Rule 3015 5(b)
  rtw_fallback_class: H        # 5(b) NOTE: "B Class (except AA) or H Class on AA"
  rtw_premium_economy_class: P # 5(b) / 12
  rtw_affiliates:              # 4(j) affiliated airlines, with operator codes where certain
    - {name: "American Eagle operated by Envoy Air", code: MQ}
  notes: "..."
```

Other fields used by some carriers: `rtw_booking_classes_domestic` (AY and NU book differently on domestic flights), `rtw_middle_east_no_business_class` (QR: A class within the Middle East where no business cabin is offered, 5(b) EXCEPTION), `codeshare_parent` (JQ -> QF), `retired_code` and `successor` (HA -> AS).

**Eligible (16):** AA, AS, AT, AY, BA, CX, FJ, IB, JL, MH, NU, QF, QR, RJ, UL, WY.

**Not eligible (4):** HA (not named in the 27 FEB 2026 filing; the HA code is retired and Hawaiian flights are sold as AS), JQ (only QF-marketed Jetstar flights are allowed, 4(j)), LA (left oneworld), S7 (not named in the filing; membership suspended in 2022).

Business (DONE) books D on every eligible carrier except AY domestic (Y) and NU international (E). AA business is D like everyone else; H is only AA's last-resort class when D and the lower class are both unavailable.

### fares.yaml and fares.db

Base fares come from `fares.db`, a SQLite dump of filed fares built from `rtw_fares_all.xlsx` by `scripts/build_fares_db.py` (data built 10 Feb 2026). `rtw.cost.FareSource` returns the cheapest filed fare (MIN `fare_usd`) per origin and fare basis, with the carrier(s) that file it. Origins are keyed by city where fares are filed per city (LHR/LGW -> LON, NRT/HND -> TYO). Origins or fare bases with no filed row return nothing: no estimates, no multipliers.

`fares.yaml` holds only explicit overrides (`overrides:`, empty today). Each entry must give `fare_usd` and name its `source`; the loader rejects entries without them.

### continents.yaml

Airport-to-continent data for Rule 3015 0.

**Sections:**

1. **overrides** -- 3 airports that differ from the country rule: the Urals cities SVX, CEK and VKT stay EU_ME although they lie just east of the 60E cut-off.
2. **countries** -- ISO 2-letter country codes per continent (EU_ME 75, Africa 49, Asia 38, SWP 18, N_America 40, S_America 13). Countries the filing does not name follow their IATA sub-area. "NO" (Norway) must be quoted in YAML to avoid boolean parsing.
3. **russia_urals_longitude** -- 60.0: Russian airports east of it are Asia, west of it EU_ME.
4. **middle_east** -- the 18 countries of the Middle East zone (IATA "Within Middle East" plus Libya). Used by the 4(c) "within the Middle East" pair and the Europe/Middle East zone split of 4(e)3.
5. **tariff_conferences** -- TC1/TC2/TC3 to continent mapping (mirrors `CONTINENT_TO_TC`).
6. **segment_limits** -- free flight segments per continent (4(h)): N_America 6, all others 4.

Guam is Asia and Hawaii is North America through the country lists, not overrides.

### surcharges.yaml

Carrier-imposed surcharge (YQ/YR) reference data.

**Three sections:**

1. **carrier_yq** -- Per-carrier USD per segment estimate. Range: AY $10 (lowest) to QF $334 (highest).

2. **plating_comparison** -- Total YQ impact for a typical 16-segment DONE4, by plating carrier. QR cheapest ($800), BA most expensive ($2500).

3. **special_rules** -- Notable exceptions: AA domestic zero YQ, surface sectors zero YQ, QR non-linear pricing, UK departure tax.

### ntp_rates.yaml

BA New Tier Points earning rates.

**Sections:**

1. **revenue_based.carriers** -- List of carriers using revenue method: BA, AA, IB

2. **distance_based** -- Per-carrier NTP percentage by booking class. Example:
   - QR/JL/AY: D class = 50% (most generous)
   - CX/QF/MH/AS/AT/UL/FJ/RJ: D class = 25%
   - WY: D class = 12.5% (lowest in alliance for business)
   - All carriers have full class-by-class breakdowns

3. **ba_bonus** -- BA-marketed flight bonus tier points (permanent from 25 Nov 2025; lowest fare tier from 1 Apr 2026): Euro Traveller 75, Club Europe 175, World Traveller 150, World Traveller Plus 275, Club World 500, First 650.

4. **ba_bonus_haul** -- the short-haul definition for the bonus (up to 3,000 miles, 2,000 on BA-operated flights, plus listed routes).

### hubs.yaml

Hub connection table for route generation.

**Six inter-TC connection tables:** TC1_to_TC2, TC2_to_TC3, TC3_to_TC1, TC2_to_TC1, TC1_to_TC3, TC3_to_TC2. Each entry:

```yaml
- from_hub: JFK
  to_hub: LHR
  carrier: AA
  priority: 1    # 1=best, 3=worst
```

**Intra-continent section:** lists carriers and hubs per continent for within-continent routing.

### same_cities.yaml

Same-city airport groups. Airports in one group are the same city for the point of origin (4(c), 4(d)) and for city pairs (4(i)). A change of airport within a group (arrive NRT, depart HND) is still a surface segment that counts toward the 16 (4(h)), but not toward the per-continent flight limits.

**15 city groups:** TYO, TPE, LON, NYC, PAR, BUE, SEL, SHA, OSA, BJS, WAS, CHI, MIL, ROM, STO.

### through_flights.yaml

Reference list of known oneworld through-flights with intermediate stops, loaded by `rtw/through_flights.py` (which nothing else imports). The validator does not look flights up here: it reads each segment's `via` field, and a via stop on another continent adds that continent to the count (Rule 3015 0, "continents transited") but adds no segment.

**Two sections:**

1. **cross_continent** -- the via stop adds a different continent: QF1/QF2 SYD-LHR via SIN and BA15/BA16 LHR-SYD via SIN (both add Asia).

2. **same_continent_via** -- the via stop is on the same continent as one end, so the stop adds no continent: QF5/QF6 SYD-FCO via PER, QF3/QF4 SYD-JFK via AKL. The flight can still add one: QF5/QF6 runs between South West Pacific and Europe/Middle East on one flight number, so Rule 3015 0 counts Asia (the validator does this whether or not `via` is listed).

### templates/ directory

YAML itinerary templates:
- `done4-eastbound.yaml` -- Sample 4-continent business class eastbound itinerary
- `done5-eastbound.yaml` -- Sample 5-continent variant

### Other data files

- **rule3015_2026.yaml** -- The Rule 3015 spec: the 27 FEB 2026 filing clause by clause (verbatim text, status, enforcing rule ids), practice checks with evidence, practice notes, interpretations and superseded wording. Read by `tests/conformance/test_traceability.py`.
- **fares.db** -- SQLite database of filed fares (see above)
- **rtw_fares_all.xlsx** -- Source spreadsheet for fare data
- **knowledge.db** -- SQLite knowledge base (FlyerTalk research, booking intelligence)
- **kb_schema.sql** -- Schema for knowledge.db (articles, sections, findings, questions, tags, sources, cross-references, FTS5 indexes)

---

## 8. Airport Resolution System

### airports.py -- Shared Airport Database

The `airportsdata` library is loaded exactly once at import time via `rtw/airports.py`:

```python
airports_db: dict = airportsdata.load("IATA")
```

This is a fail-fast import: if `airportsdata` is not installed, the process exits with code 2 immediately. All modules that need airport data import `airports_db` from this single source.

The database is a dict keyed by 3-letter IATA code, with values containing: `name`, `city`, `country` (ISO 2-letter), `lat`, `lon`, and other fields.

### continents.py -- Airport-to-Continent Classification

Resolution order for `get_continent(airport_code)`:

1. **Explicit overrides** -- the 3 Urals airports in `continents.yaml` overrides
2. **Russia** -- Asia east of `russia_urals_longitude` (60E), EU_ME west of it, by the airport's longitude
3. **Country lookup** -- ISO country code from `airportsdata`, mapped through the `countries` lists
4. **None** -- the airport is unknown (`unknown_continent` then fails)

Additional functions:
- `get_tariff_conference(continent)` -- Uses `CONTINENT_TO_TC` from models.py
- `get_segment_limit(continent)` -- From continents.yaml segment_limits (N_America=6, others=4)
- `get_same_city_group(airport_code)` -- From same_cities.yaml
- `are_same_city(airport1, airport2)` -- Checks if both airports are in the same city group
- `get_country(airport_code)` -- ISO country code from airportsdata
- `get_us_state(airport_code)`, `is_in_us_state(airport_code, state)` -- US state from airportsdata (used by 4(k) and Hawaii/Alaska)
- `get_country_name(country_code)` -- Full English name from an internal dict (79 countries), else the code
- `get_eu_me_zone(airport_code)` -- "Europe" or "Middle East" for EU_ME airports (paragraph 0 zones)
- `MIDDLE_EAST_COUNTRIES`, `EUROPE_ZONE_COUNTRIES`, `AFRICA_COUNTRIES` -- zone and continent country sets
- `check_open_jaw_permitted(origin, dest)` -- whether a gap is one of the origin-destination surface segments Rule 3015 4(c) permits

### Origin-destination surface pairs (Rule 3015 4(c), in continents.py)

Returns `OpenJawResult(permitted: bool, reason: str)`. Permitted exactly as the filing lists them:
1. a. Within the country of origin (same country)
2. b. Within the Middle East (both in the 18-country Middle East zone)
3. c, d, e, g. Bilateral pairs: USA-Canada, HKG-China, Malaysia-Singapore, Maldives-Sri Lanka/India
4. f. Within Africa (both in the 49-country Africa list)

The same list applies whether the gap is left as an open jaw or written as a leading or trailing surface sector (`rtw/rules/origin.py`).

---

## 9. Carrier Booking Class Resolution (rtw/carriers.py)

All codes come from Rule 3015 5(b) via `carriers.yaml`.

`get_booking_class(carrier, cabin, from_airport=None, to_airport=None, fare_basis=None)` returns the primary class. Pass the airports so AY and NU use their domestic row; pass `fare_basis` (e.g. "IONE3") to read the column for the fare actually bought.

| Fare | Class |
|------|-------|
| First (AONE*) | A on AA/BA/CX/MH/QF/QR/JL/WY; D on AS/AT/FJ/IB/RJ/UL and AY international; Y on AY domestic; E on NU international |
| Business (DONE*) | D everywhere, except Y on AY domestic and E on NU international |
| Business (IONE3) | I everywhere, except Y on AY domestic and E on NU international |
| Economy (LONE*) | L everywhere |
| Surface (carrier=None) | D (safe default) |

`get_fallback_class(...)` returns the 5(b) NOTE last-resort class when the lower cabin's own code is also sold out: Y for First fares; B for DONE fares (H on AA); none for IONE3 and economy, or when it would equal the primary class.

`get_premium_economy_class(carrier)` returns the 5(b)/12 premium economy code (AA P, BA/IB T, CX/QF R, JL/NU E, RJ W). `get_middle_east_business_alternative(...)` returns "A" for QR within the Middle East zone (5(b) EXCEPTION, only where no business cabin is offered). `codeshare_permitted(marketing, operating)` and `affiliate_parents(operator)` implement 4(j).

## 10. Distance Calculation System (rtw/distance.py)

### DistanceCalculator

Uses the `haversine` library for great-circle distance. Single method:

```python
def miles(self, origin: str, dest: str) -> float
```

Resolution:
1. Uppercase both airport codes
2. If origin == dest, return 0.0
3. Look up both airports in `airports_db` (from `rtw/airports.py`)
4. If either unknown, return 0.0
5. Extract `(lat, lon)` from each airport record
6. Compute haversine distance in miles

The calculator is used by:
- **NTP estimator** -- distance * NTP rate percentage for distance-based carriers
- **Value analyzer** -- segment distance for value-per-mile calculations
- **Search scorer** -- route quality assessment

---

## 11. Model Interconnections

### Data Flow Diagram

```
YAML itinerary file
        |
        v
    Itinerary (Pydantic)
    +-- Ticket (type, cabin, origin, plating_carrier)
    +-- [Segment] (from, to, carrier, type, via)
        |
        +----> Validator --> ValidationReport --> [RuleResult]
        |       uses: continents.py, airports.py, carriers.py/carriers.yaml, same_cities.yaml
        |
        +----> CostEstimator --> CostEstimate
        |       uses: fares.db + fares.yaml overrides (base fares), surcharges.yaml (YQ),
        |             carriers.yaml (per-segment YQ)
        |
        +----> NTP Estimator --> [NTPEstimate]
        |       uses: ntp_rates.yaml, distance.py, carriers.yaml
        |
        +----> Value Analyzer --> [SegmentValue]
        |       uses: distance.py, scraped prices
        |
        +----> Booking Generator --> phone script + GDS commands
        |       uses: carriers.py (booking class resolution)
        |
        +----> Verify Orchestrator --> VerifyResult --> [SegmentVerification]
                uses: ExpertFlyer scraper, carriers.py (5(b) classes and fallbacks)
```

### Search Pipeline Flow

```
SearchQuery
    |
    v
Route Generator (uses hubs.yaml, continents.py)
    |
    v
[CandidateItinerary] (each wraps an Itinerary + RouteSegments)
    |
    v
Scorer (availability, quality, cost)
    |
    v
[ScoredCandidate] (with FareComparison)
    |
    v
SearchResult (ranked options)
```

### Key Foreign Key Relationships

- `Itinerary.ticket.type` is the fare basis looked up in `fares.db` (and `fares.yaml` overrides)
- `Itinerary.ticket.origin` (as a city key, e.g. LHR -> LON) is the origin looked up
- `Segment.carrier` keys into `carriers.yaml` for YQ, NTP method, booking class
- `Segment.from_airport` / `to_airport` key into `airportsdata` for coordinates and country
- Country codes key into `continents.yaml` countries dict for continent assignment
- Continent enum values key into `CONTINENT_TO_TC` for tariff conference
- `Segment.via` lists a through flight's intermediate stops; the validator adds each stop's continent (Rule 3015 0). `through_flights.yaml` is a reference list the user can copy `via` values from; no module looks it up automatically
