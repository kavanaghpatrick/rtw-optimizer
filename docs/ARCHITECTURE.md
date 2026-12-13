# Architecture

RTW Optimizer is a Python 3.11+ command-line tool for oneworld Explorer round-the-world tickets. It validates an itinerary against the oneworld Explorer fare rule (Rule 3015, filing dated 27 FEB 2026), estimates the base fare and carrier surcharges, estimates BA tier points, rates the value of each segment, writes a phone booking script with GDS commands, searches for routes, and checks seat availability in the fare's booking class on ExpertFlyer.

The deeper references are the `docs/kb-codebase-*.md` files: rules engine (`kb-codebase-rules.md`), models and data (`kb-codebase-models.md`), cost/NTP/booking (`kb-codebase-cost.md`), CLI, search, scraper, output, knowledge base and tests.

## Tech stack

| Aspect | Value |
|--------|-------|
| Language | Python 3.11+ |
| CLI | Typer + Rich |
| Models | Pydantic v2 |
| Build backend | hatchling |
| Package manager | uv |
| Tests | pytest, pytest-asyncio, Hypothesis |
| Lint | ruff |
| External services | ExpertFlyer (Playwright), SerpAPI (requests), Google Flights (fast-flights) |

## Where the rule comes from

The only authority for fare rules is the Rule 3015 filing dated 27 FEB 2026:

- `docs/first-party/oneworld-explorer-rule3015-2026-02-27.pdf` (the filing) and `.txt` (its text).
- `rtw/data/rule3015_2026.yaml`, the spec. For each paragraph of the filing (`0`, `4(a)` to `4(l)`, `5(a)`, `5(b)`, `6`, `7`, `8`, `9`, `10`, `12`, `15`, `16(a)` to `16(c)`, `18(a)`, `18(b)`, `19` to `22`, `26`) it holds the verbatim text, a status (enforced, not-enforced with a reason, or informational) and the rule ids that enforce it. It also lists the two practice checks with their first-party evidence, the interpretations chosen where the text allows two readings, and superseded wording that must not come back.
- `01-fare-rules.md` is a readable summary. Where it differs from the filing, the filing wins.

A check that is not in the filing may stay only with a first-party source. It is then a WARNING or INFO, never a VIOLATION, and its `rule_reference` is `Practice: <source>`. Two such checks exist today: `qr_not_first` (oneworld.com Round the World FAQ) and `date_sequence` (AA Conditions of Carriage).

## Pipeline

```
itinerary.yaml
   |
   v
Itinerary (Pydantic: Ticket + [Segment])      rtw/models.py
   |
   +--> Validator ----------> ValidationReport  rtw/validator.py + rtw/rules/
   +--> CostEstimator ------> CostEstimate      rtw/cost.py
   +--> NTPCalculator ------> [NTPEstimate]     rtw/ntp.py
   +--> SegmentValueAnalyzer> [SegmentValue]    rtw/value.py
   +--> BookingGenerator ---> BookingScript     rtw/booking.py
```

`analyze` runs validate, cost, NTP and value in one go. `search` generates candidate routes, keeps only those the Validator passes, scores them and saves them to `~/.rtw/last_search.json`; `verify` then checks booking-class availability for the saved options on ExpertFlyer.

## Validation

`Validator.validate()` (in `rtw/validator.py`) does two things:

1. `build_context()` computes everything several rules need, once, into a `ValidationContext`: the journey legs (listed segments plus unlisted surface segments, that is changes of airport and an open jaw's origin-destination surface segment), the 4(h) segment total, free flight segments per continent, stopovers (by timing when the itinerary proves it, otherwise by label; the arrival that ends the journey is never one), continents visited (including via stops and the implied Asia of paragraph 0), the tariff-conference sequence and the intercontinental arrivals and departures per continent.
2. It runs every registered rule. Rules register with `@register_rule` (`rtw/rules/base.py`). The Validator imports the rule modules in a fixed order and then sweeps `rtw/rules/` for any module it did not name, so a new rule module can never be skipped. A rule that raises an exception becomes a failed result; the other rules still run.

There are 31 rules in 11 modules:

| Module | Rules | Paragraphs |
|--------|-------|------------|
| `segments.py` | segment_count, per_continent_limit, segment_connectivity | 4(h) |
| `direction.py` | direction_of_travel, ocean_crossings, city_pair_direction | 4(b), 4(a), 4(i) |
| `stopovers.py` | minimum_stopovers, origin_continent_stopovers, stopover_timing | 8 |
| `surface.py` | same_city_resolution, transoceanic_surface | 4(h), 4(g) |
| `geography.py` | hawaii_alaska, transcontinental_us, transcontinental_au, implicit_asia | 4(b), 4(k), 4(l), 0 |
| `carriers.py` | qr_not_first (practice), eligible_carriers | practice, 0 and 4(j) |
| `validity.py` | return_to_origin, continent_count, minimum_stay, ticket_validity, origin_matches_first_segment, date_sequence (practice) | 4(c), 0, 6, 7, 4(c), practice |
| `intercontinental.py` | intercontinental_limit, eu_me_africa_zone | 4(e) |
| `country.py` | origin_country_intl_limit, via_origin | 4(f), 4(d) |
| `continent_coverage.py` | unknown_continent | 0 |
| `sales.py` | ticket_stock, qf_jq_codeshare, cuba_restriction | 15 |

`rtw/rules/origin.py` registers no rules. It holds the one reading of where a journey starts and ends (4(c), 4(d)) that the origin, destination, minimum-stay and maximum-stay rules share, so a trip gets the same verdict whether its origin-destination surface sector is written out or left as an open jaw.

A report passes when no VIOLATION-severity result has failed. WARNING and INFO results never fail a report.

## Quality gate

`uv run pytest tests/conformance -q` runs 116 tests in under a second with no network:

- `test_conformance.py`: 91 small itineraries in `tests/conformance/cases/<lane>/`, each with an expectation in `expect_<lane>.yaml` (the clause, `valid` or `violation`, and exactly which rule ids must fire). Every enforced clause has at least one valid and one violation case.
- `test_traceability.py`: the spec's clause ids are the filing's paragraph ids and its text is verbatim from the filing; every line of the filing is in some clause; every registered rule cites a spec clause or a listed practice check; the spec's clause-to-rule map and the code's citations agree; practice checks are never VIOLATIONs; and no code, test, data file or doc (including this one) uses legacy citations, cites a paragraph the filing does not have, or repeats superseded wording.

## Packages and modules

| Path | Purpose |
|------|---------|
| `rtw/cli.py` | Typer app: 15 commands (validate, cost, ntp, value, booking, analyze, codeshare, continent, show, new, verify, search, check-nonstop, build, scan-dates) and 6 sub-apps (scrape, config, cache, login, kb, area) |
| `rtw/models.py` | Ticket, Segment, Itinerary, enums (TicketType incl. IONE3, CabinClass, SegmentType, Continent, TariffConference, NTPMethod, Severity), RuleResult, ValidationReport, NTPEstimate, CostEstimate, SegmentValue. The ticket's cabin must match the fare basis letter (A first, D or I business, L economy) |
| `rtw/validator.py` | ValidationContext, `build_context()`, journey legs and segment totals, Validator |
| `rtw/rules/` | The 31 rules above, plus `base.py` (registry) and `origin.py` (journey ends) |
| `rtw/continents.py` | Airport to continent and tariff conference, Russia split at the Urals, Europe and Middle East zones, US states, same-city groups, the 4(c) open-jaw pairs |
| `rtw/airports.py` | Loads the airportsdata database once; exits if it is missing |
| `rtw/carriers.py` | Rule 3015 5(b) booking codes per carrier and fare, the lower-class fallbacks (Y for First, B or H on AA for DONE), premium economy codes, the QR Middle East A-class exception, 4(j) codeshare and affiliate eligibility |
| `rtw/codeshare.py` | Tier-point earning bands per marketing carrier and the `codeshare` command's comparison |
| `rtw/through_flights.py` | Reference list of through flights whose via stop is on another continent (`lookup_via_airports()`); nothing imports it, since the validator reads each segment's `via` |
| `rtw/cost.py` | FareSource (cheapest filed fare per origin and fare basis from `fares.db`, plus source-annotated overrides in `fares.yaml`), YQ surcharges, origin and plating comparisons, FareLookupError |
| `rtw/ntp.py` | BA tier points: distance-based or revenue-based by marketing carrier, BA bonus |
| `rtw/value.py` | Per-segment value from great-circle distance (Excellent, Good, Moderate, Low) |
| `rtw/distance.py` | Great-circle miles (haversine) |
| `rtw/booking.py` | Phone script, GDS commands (forced pricing with the fare basis, since these fares are not auto-priced), booking codes and downgrade order, practice notes on married segments with their source |
| `rtw/search/` | Query parsing, route generation (TC-ordered permutations with hub connections, both directions), validation of every candidate, scoring, availability, YAML export, fare comparison |
| `rtw/verify/` | Availability verification of saved search options: models, verifier (fare's class first, then the lower classes 5(b) allows), Playwright session reuse, state |
| `rtw/scraper/` | ExpertFlyer scraper, Google Flights (fast-flights, Playwright or SerpAPI), SerpAPI client, batch runner, JSON cache |
| `rtw/nonstop/` | `check-nonstop`: SerpAPI-backed nonstop checks with oneworld alternatives |
| `rtw/output/` | Rich, plain, JSON and search formatters behind `get_formatter()` |
| `rtw/kb.py` | Search over `rtw/data/knowledge.db` (SQLite FTS5) |
| `rtw/area/` | Live trip state in `~/.rtw/area.db` |

## Data (`rtw/data/`)

| File | Content |
|------|---------|
| `rule3015_2026.yaml` | The rule spec described above |
| `carriers.yaml` | 20 entries: the 16 Rule 3015 carriers (eligible) and HA, JQ, LA, S7 (not eligible); booking codes, fallbacks, affiliates, YQ estimates, NTP method |
| `continents.yaml` | Country lists per continent, the Middle East zone list, the Urals longitude and three Urals airport overrides, segment limits |
| `same_cities.yaml` | 15 multi-airport city groups (TYO, LON, NYC, ...) |
| `through_flights.yaml` | Through flights that cross continents at a via stop, and some that do not |
| `hubs.yaml` | Hub connections used by the route generator |
| `surcharges.yaml`, `ntp_rates.yaml` | YQ and tier-point reference data |
| `fares.db` | Filed fares built from `rtw_fares_all.xlsx` by `scripts/build_fares_db.py` |
| `fares.yaml` | Base-fare overrides, each with a source (none today) |
| `knowledge.db`, `kb_schema.sql` | Knowledge base built from `docs/kb-*.md` by `scripts/ingest_kb.py` |
| `templates/` | `done4-eastbound`, `done5-eastbound` for `rtw new` |

## State and credentials

| What | Where |
|------|-------|
| ExpertFlyer login | System keyring (`python3 -m rtw login expertflyer`) |
| SerpAPI key | `SERPAPI_API_KEY` environment variable |
| Scrape cache | `~/.rtw/cache/` |
| Last search | `~/.rtw/last_search.json` |
| Live trip | `~/.rtw/area.db` |

## Commands

```bash
uv sync                               # install
python3 -m rtw --help                 # all commands
uv run pytest                         # all tests
uv run pytest tests/conformance -q    # Rule 3015 quality gate
ruff check rtw/ tests/                # lint
```
