# Cost, NTP, Value, and Booking Modules

Technical documentation for the four financial analysis modules in the RTW Optimizer: cost estimation, NTP calculation, segment value analysis, and booking script generation.

## Module Overview

| Module | File | Primary Class | Output Model |
|--------|------|---------------|--------------|
| Cost | `rtw/cost.py` | `CostEstimator` | `CostEstimate` |
| NTP | `rtw/ntp.py` | `NTPCalculator` | `NTPEstimate` (list) |
| Value | `rtw/value.py` | `SegmentValueAnalyzer` | `SegmentValue` (list) |
| Booking | `rtw/booking.py` | `BookingGenerator` | `BookingScript` |

All four modules accept a parsed `Itinerary` (Pydantic v2 model) and produce structured output models that are passed to formatters in `rtw/output/` for display.

---

## 1. Cost Estimation (`rtw/cost.py`)

### Architecture

`CostEstimator` uses three sources:

- **`FareSource`** -- base fares from `rtw/data/fares.db` (the filed-fare dump built from `rtw_fares_all.xlsx` by `scripts/build_fares_db.py`; data built 10 Feb 2026), plus explicit overrides in `fares.yaml`
- **`surcharges.yaml`** -- Per-carrier YQ estimates and plating carrier comparison data
- **`carriers.yaml`** -- Carrier reference with `yq_estimate_per_segment` field

### Base Fare Lookup

`FareSource.get(origin, fare_basis)` returns a `FareQuote` (fare_usd, carrier, country, continent, source, note) or None:

1. The origin is turned into the city key fares are filed under (`fare_origin_key`: LHR/LGW -> LON, NRT/HND -> TYO).
2. An override in `fares.yaml` wins if present. Each override must give `fare_usd` and name its `source`, or loading fails. There are none today.
3. Otherwise the cheapest filed fare (MIN `fare_usd`) for that origin and fare basis in `fares.db`, with the carrier(s) that file it.
4. No filed row: None. There are no estimates or multipliers.

`fares.db` covers 324 origins. It files the Explorer bases AONE3-6, DONE3-6, IONE3 (135 origins) and LONE3-6, plus other round-the-world bases. `CostEstimator.get_base_fare()` returns 0.0 when nothing is filed. Some DONE4 examples (cheapest filed fare):

| Origin | DONE4 | Filed by |
|--------|------:|----------|
| KTM (cheapest) | $5,344 | AA/AS |
| JNB | $5,585 | BA/QR |
| OSL | $5,958 | AA/AS/FJ/RJ/UL/WY |
| TYO | $5,967 | BA/CX/JL/QR |
| CMB | $6,608 | AA/AS/AY/BA/CX/FJ/RJ |
| CAI | $7,924 | BA/QR |
| LON | $8,422 | BA/JL/QR |
| SYD | $10,442 | BA/QR |
| NYC | $12,179 | AA/AS/AY/CX/QR |

### FareLookupError

`estimate_total()` raises `FareLookupError` when no fare is filed for the origin and ticket type ("No filed fare for origin=... in rtw/data/fares.db (and no override in rtw/data/fares.yaml)"). The CLI shows it in an error panel and exits with code 2.

### YQ Surcharge Calculation

`estimate_surcharges(itinerary)` iterates over every segment and applies these rules (the plating carrier plays no part):

1. **Surface segments**: $0 YQ (skipped entirely)
2. **AA domestic (US-to-US)**: $0 YQ. US airports are determined dynamically from `airportsdata` at module load via `_US_AIRPORTS = {code for code, info in airports_db.items() if info.get("country") == "US"}`
3. **All other segments**: Look up the carrier's per-segment YQ estimate from `carriers.yaml` first (`yq_estimate_per_segment`), falling back to `surcharges.yaml` (`carrier_yq`). This dual-source approach allows carrier-level overrides.

Per-carrier YQ estimates (approximate USD per segment):

| Carrier | YQ/Segment | Tier |
|---------|-----------|------|
| AY | $10 | Very low |
| JL | $12 | Very low |
| FJ | $20 | Very low |
| AS | $40 | Low |
| AA | $50 | Low |
| UL | $50 | Low |
| MH | $60 | Low |
| WY | $90 | Low |
| AT | $100 | Medium |
| QR | $150 | Medium (non-linear) |
| RJ | $170 | Medium |
| CX | $200 | Medium |
| IB | $220 | High |
| BA | $321 | Very high |
| QF | $334 | Very high |

### Total Cost Estimation

`estimate_total(itinerary, plating_carrier=None)` computes:

```
per_person = base_fare + total_yq
total = per_person * passengers
```

It returns a `CostEstimate` with the components broken out, plus `fare_carrier` (who files the base fare) and `fare_source` (where it came from, with the data date). The plating carrier is the ticket's own `plating_carrier` unless the caller passes one, and it only picks the plating note from `surcharges.yaml`. When the itinerary names none, the estimate shows "not set" and adds no plating note: Rule 3015 15 limits the ticket stock, so the tool does not invent a plating carrier. `rtw build` and the search YAML export leave `plating_carrier` out unless the user gives one (`rtw build --plating`). With more than one passenger the notes say every passenger is priced at the adult fare, while Rule 3015 19 charges a child aged 2-11 75% and an infant under 2 without a seat 10% (the model has a passenger count, not passenger types).

### Origin and Plating Comparison

- **`compare_origins(ticket_type, continent=None)`**: every origin that files the ticket type, cheapest first, optionally limited to one continent. `cost --verbose` prints the five cheapest.
- **`compare_plating(itinerary)`**: plating options from `surcharges.yaml` sorted by typical total YQ: QR ($800), MH ($900), CX ($1,500), AA ($1,800), BA ($2,500).

---

## 2. NTP Calculation (`rtw/ntp.py`)

### Architecture

`NTPCalculator` uses:

- **`ntp_rates.yaml`** -- Earning rates by carrier and booking class, the BA bonus table and the short-haul definition
- **`FareSource`** and **`CostEstimator`** -- the base fare and YQ for spend-based earning when `total_fare_usd` is not given
- **`rtw.codeshare.earning_band()`** -- the single source of the earning method per marketing carrier, including codeshare exceptions
- **`rtw.carriers.get_booking_class()`** -- the fare's primary Rule 3015 5(b) class on each carrier
- **`DistanceCalculator`** -- haversine great-circle miles

### Which carrier and class

Earning follows the **marketing** carrier, taken from the flight number's prefix when `flight` is set (a mismatch with `carrier` is noted). Each segment's class is `Segment.booking_class` if set, else the `booking_class` argument, else the fare's primary 5(b) class for that carrier (D on DONE, I on IONE3, L on LONE, A on AONE, with the table's carrier exceptions). A segment booked in a 5(b) fallback such as B earns at that class's rate.

### Two Earning Methods

#### Spend-based (BA, AA, IB marketed)

Formula: **1 tier point per GBP 1 of eligible spend**. Eligible spend is the base fare plus estimated YQ, allocated across segments by distance:

```
segment_share_usd = (segment_distance / total_itinerary_distance) * (fare + YQ)
segment_share_gbp = segment_share_usd * 0.79   (hardcoded USD-to-GBP rate)
ntp = segment_share_gbp
```

BA-marketed segments add the BA bonus for the cabin and haul (`ba_bonus` in `ntp_rates.yaml`, lowest fare tier from 1 Apr 2026): Euro Traveller 75, Club Europe 175, World Traveller 150, World Traveller Plus 275, Club World 500, First 650. Short haul is up to 3,000 miles (2,000 on BA-operated flights) plus listed routes; First on a short-haul flight counts as Club Europe. No AA or IB bonus is modelled.

When no fare is filed for the origin, spend-based segments get 0 with confidence `"fare unknown"` rather than a guess. Otherwise confidence is `"estimated"`.

#### Distance-based (all other marketing carriers)

Formula: **NTP = distance_miles * (rate_percentage / 100)**. D-class rates:

| Carrier | D-Class Rate |
|---------|-------------|
| QR, JL, AY | 50% |
| CX, FJ, RJ, QF, MH, AS, AT, UL | 25% |
| WY | 12.5% |

A First-cabin class on a carrier with no first cabin or no verified first rate is earned at the D rate, with a note. Confidence is `"calculated"`.

### Special Cases

- **Surface segments**: 0, "Surface sector -- no NTP earned".
- **Unknown carriers**: distance-based with 0 rate, with a note.
- **Jetstar-operated QF flights**: the QF estimate is kept with a note that earning on Jetstar-operated flights is not confirmed.
- **Codeshare caveats**: any caveat from `earning_band()` is added to the notes.

---

## 3. Value Analysis (`rtw/value.py`)

### Architecture

`SegmentValueAnalyzer` uses only `DistanceCalculator`. It has no data file dependencies -- all thresholds and rates are hardcoded constants.

### Cost Estimation Heuristic

The module estimates what a one-way business class ticket would cost on the open market for each segment, using great-circle distance as a proxy:

```
base_cost = distance_miles * $0.30/mile
```

Distance multipliers adjust for route economics:

| Distance | Multiplier | Rationale |
|----------|-----------|-----------|
| > 5,000 miles | 1.2x | Ultra-long-haul premium |
| < 500 miles | 0.8x | Short-haul discount |
| 500-5,000 miles | 1.0x | Standard rate |

### Value Classification

The estimated business class cost determines the value verdict:

| Estimated Cost | Verdict | Suggestion |
|---------------|---------|-----------|
| >= $1,500 | Excellent | "Great value segment" |
| >= $500 | Good | "Solid value segment" |
| >= $250 | Moderate | "Acceptable value" |
| < $250 | Low | "Consider side trip to maximize value" |

### Surface Sector Handling

Surface segments receive: `$0.00` cost, `"N/A"` verdict, `"Surface sector"` suggestion.

### Interpretation

Higher estimated cost = more value extracted from the RTW ticket, because that segment would be expensive to purchase separately. The core principle: **use RTW ticket segments for long-haul business class flights that are expensive to buy individually, and use low-cost carriers or surface sectors for short hops.**

---

## 4. Booking Script Generation (`rtw/booking.py`)

### Architecture

`BookingGenerator` loads `carriers.yaml` (booking classes, through `rtw/carriers.py`) and `same_cities.yaml` (15 city groups, e.g. LON = LHR/LGW/STN/LCY/LTN). Rule references are to the 27 FEB 2026 filing.

### Output Structure

`BookingScript` (Pydantic model):

| Field | Type | Content |
|-------|------|---------|
| `opening` | `str` | Phone greeting with ticket summary |
| `segments` | `list[SegmentScript]` | Per-segment phone instructions + warnings (`booking_class`, `fallback_class`) |
| `closing` | `str` | Post-booking checklist (9 items) |
| `gds_commands` | `list[str]` | Amadeus entries (2) |
| `warnings` | `list[str]` | Segment warnings plus global notes |

### Phone Script Generation

#### Opening Script

Ticket type with continent count and cabin, passengers, origin, departure, plating carrier ("not set (agent to choose; see Rule 3015 15)" when none is given, never an invented one), and the segment count: flown + surface, plus same-city airport changes, which are surface sectors that use one of the 16 (4(h)).

#### Per-Segment Instructions

- Surface sectors: "ground transport, not a booked flight".
- Flights: carrier, flight number, route, date and the fare's booking class. When the fare has lower classes, the line lists them in order (Rule 3015 5(b): the fare for the highest class used applies, no refund).
- Through-flight via stops, a QR Middle East note for business fares (A class only where no business cabin is offered, 5(b) EXCEPTION), and the segment's own notes.

#### Booking codes and downgrade order (Rule 3015 5(b))

`fare_booking_class()` reads the column from the fare basis, never a separately entered cabin. `downgrade_classes()` gives the lower codes in order:

| Fare | Own code | Then |
|------|----------|------|
| First (AONE*) | A (D on some carriers) | the business code, the economy code, then Y |
| Business (DONE*) | D | the economy code (L), then B (H on AA) |
| Business (IONE3) | I | the economy code only |
| Economy (LONE*) | L | nothing lower |

Codes equal to the fare's own code, or repeated, are dropped.

#### Closing Checklist

Nine items: confirm the flown segments are ticketed; verify or agree the plating carrier (ticket stock, Rule 3015 15); passenger count; fare quote for the ticket type; total vs fare + YQ; change and cancellation flexibility; the OSI YY OW RTW element (5(a)); the 5(a) ticketing deadlines; and the 16(a) change terms (same ticketed points: free except the fare difference when the first flight changes and the fare has gone up; a ticketed-point change: USD 125 per transaction plus any fare increase).

### Warnings

1. **Same-city transition** (arrive LHR, depart LGW): the passenger must change airports, and the change is a surface sector that uses one of the 16 (4(h)).
2. **Same-day connection** after a transit segment: if the airline sells the two flights as married segments, one cannot be rebooked or cancelled without the other. Cited as a practice (Amadeus Service Hub, married segments), not a Rule 3015 term.
3. **Through flight** with via stops: one flight number is one segment of the 16 (4(h)); booking it as two flights adds a segment and a ticketed point, and a later change of ticketed points costs USD 125 per transaction (16(a)).
4. **CX (HKG) and QR (DOH) segments**: if the flight does not touch the hub, a connection sold through the hub may be married segments; if it ends at the hub and the class will not sell alone, ask the agent to sell it together with the onward flight. Same practice source.
5. **Global notes**: the first flight's date can still change before departure, at the fare difference if the fare has gone up (16(a)); the endorsement "VALID ON ONEWORLD ONLY / NON REF" (18(b)); which PNR line `FXP/S{N}RW` targets; and why only two GDS entries are shown.

### GDS Command Generation

Only the two first-party-verified Amadeus entries (docs/kb-owe-rtw-gds-firstparty.md):

1. **`FQD{origin}{origin}/VRW/{date}`** -- display the published RTW fare (`/VRW` is the round-the-world global indicator).
2. **`FXP/S{N}RW/A-{fare_basis}`** -- price as a round-the-world specified fare: the RW indicator on the first flown segment's PNR line (passenger-name lines and ARNK lines count) and the Explorer fare basis forced. Bare `FXP` is not used, because the fare is filed with auto-pricing off.

Segment sells (SS), ARNK, the OSI element and the validating-carrier element are left out of the GDS list until confirmed on a live terminal; the phone script carries the per-segment details. Dates use the GDS format `15MAR`.

---

## 5. Module Interactions

### Data Flow

```
YAML itinerary file
       |
       v
   _load_itinerary()  [cli.py - parses YAML into Itinerary model]
       |
       +---> CostEstimator.estimate_total()      --> CostEstimate
       |         reads: fares.db + fares.yaml overrides, surcharges.yaml, carriers.yaml
       |         uses: airports_db (for US domestic check)
       |
       +---> NTPCalculator.calculate()            --> list[NTPEstimate]
       |         reads: ntp_rates.yaml; fare via FareSource, YQ via CostEstimator
       |         uses: DistanceCalculator (haversine), codeshare.earning_band, carriers.get_booking_class
       |
       +---> SegmentValueAnalyzer.analyze()       --> list[SegmentValue]
       |         uses: DistanceCalculator (haversine)
       |
       +---> BookingGenerator.generate()          --> BookingScript
       |         reads: carriers.yaml, same_cities.yaml
       |         uses: rtw.carriers.get_booking_class()
       |
       v
   get_formatter(format)  -->  format_cost() / format_ntp() / format_value() / format_booking()
       |
       v
   typer.echo() to stdout
```

### Shared Dependencies

| Dependency | Used By | Purpose |
|-----------|---------|---------|
| `fares.db` (+ `fares.yaml` overrides) | Cost, NTP | Base fare lookup through FareSource |
| `carriers.yaml` | Cost, Booking | YQ estimates, booking classes |
| `surcharges.yaml` | Cost | Per-carrier YQ, plating comparison |
| `ntp_rates.yaml` | NTP | Earning rates by carrier/class |
| `same_cities.yaml` | Booking | Same-city airport groups |
| `DistanceCalculator` | NTP, Value | Great-circle distance |
| `airports_db` | Cost, Distance | Airport coordinates and country data |
| `rtw.carriers` | Booking, NTP, Verify | Rule 3015 5(b) booking classes and fallbacks |

### The `analyze` Pipeline

The `analyze` CLI command runs all four modules sequentially on the same itinerary:

1. **Validate** (Rule 3015 checks) -- exits with code 1 if violations found
2. **Cost** -- base fare + YQ surcharges
3. **NTP** -- per-segment NTP earnings
4. **Value** -- per-segment value classification

Each step's output is independently formatted and printed. The modules do not depend on each other's output -- they all operate directly on the `Itinerary` model.

### Output Formatting

All output models are passed through `rtw/output/get_formatter()` which returns either a Rich formatter (default, with tables and colors) or a plain text formatter. The formatter has dedicated methods: `format_cost()`, `format_ntp()`, `format_value()`, `format_booking()`. JSON output serializes the Pydantic models directly via `model_dump(mode="json")`.

---

## Key Design Decisions

1. **Few cross-module dependencies**: Cost, Value and Booking operate independently on the Itinerary model. NTP reuses Cost (fare and YQ for spend-based earning) and codeshare (earning method).

2. **Data-driven configuration**: Rates and surcharges live in YAML and fares in `fares.db`, not in code (except the Value thresholds and the 0.79 USD-to-GBP rate).

3. **Dual-source YQ lookup**: Surcharges check `carriers.yaml` first, then fall back to `surcharges.yaml`. This allows per-carrier overrides while maintaining a separate surcharge reference.

4. **Conservative NTP estimation**: Spend-based NTP uses distance-weighted allocation of fare + YQ (an approximation), marked `confidence: "estimated"`, or `"fare unknown"` with 0 when no fare is filed. Distance-based NTP is deterministic, marked `confidence: "calculated"`.

5. **Sourced booking notes**: Rule 3015 terms in the script cite their paragraph; GDS practice (married segments) cites its first-party source (Amadeus Service Hub); GDS entries are limited to the two that first-party agent references show.

6. **One booking-code table**: Rule 3015 5(b) codes live in `carriers.yaml` and are read only through `rtw/carriers.py`, shared by Booking, NTP and Verify. Business (DONE) is D on every carrier except AY domestic (Y) and NU international (E); H is only AA's last-resort fallback, and B every other carrier's.
