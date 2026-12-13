# RTW Optimizer -- Codebase Architecture

## Overview

RTW Optimizer is a Python 3.11+ CLI tool for planning, validating, costing, and booking oneworld Explorer round-the-world airline tickets under Rule 3015 (the oneworld Explorer filing dated 27 FEB 2026, in `docs/first-party/`, mapped clause by clause in `rtw/data/rule3015_2026.yaml`). It comprises about 17,000 lines of application code across 62 Python modules, with about 22,000 lines of tests (2,199 test cases).

The system progresses through a pipeline: **parse YAML itinerary -> validate against fare rules -> estimate cost -> calculate loyalty points -> analyze value -> generate booking script -> verify seat availability**.

---

## System Architecture Diagram

```
                           +---------------------+
                           |    rtw/__main__.py   |
                           |   (entry point)      |
                           +----------+----------+
                                      |
                           +----------v----------+
                           |      rtw/cli.py      |
                           |  Typer app (3,187L)   |
                           |  15 commands + 6 sub  |
                           +----------+----------+
                                      |
          +---------------------------+---------------------------+
          |           |          |         |          |           |
  +-------v---+ +----v----+ +--v---+ +---v---+ +---v----+ +----v-----+
  | validator  | |  cost   | | ntp  | | value | | booking| |  search  |
  | (.py)      | | (.py)   | | (.py)| | (.py) | | (.py)  | | (pkg)    |
  +-----+-----+ +----+----+ +--+---+ +---+---+ +---+----+ +----+-----+
        |             |         |         |         |           |
  +-----v-----+      |    +----v----+    |         |     +-----v------+
  | rules/    |      |    | distance|    |         |     | generator  |
  | (13 files)|      |    | (.py)   |    |         |     | scorer     |
  | 30 rules  |      |    +---------+    |         |     | query      |
  +-----------+      |         |         |         |     | hubs       |
        |            |         |         |         |     | exporter   |
        +------+-----+---------+---------+---+-----+     | availability|
               |                             |           +-----+------+
        +------v------+              +-------v-------+         |
        |  continents  |              |   airports    |         |
        |  (.py)       |              |   (.py)       |   +-----v------+
        +--------------+              | (airportsdata)|   |  verify/   |
               |                      +---------------+   |  verifier  |
               |                                          |  session   |
        +------v------+                                   |  state     |
        |  data/      |                                   |  models    |
        | YAML + DB   |                                   +-----+------+
        +-------------+                                         |
                                                          +-----v------+
                                                          |  scraper/  |
                    +------------+                        | expertflyer|
                    |  output/   |                        | google_fl  |
                    | rich       |                        | serpapi    |
                    | plain      |                        | batch     |
                    | json       |                        | cache     |
                    | search     |                        +-----+------+
                    +------------+                              |
                                                          +-----v------+
                                                          | Playwright |
                                                          | (browser)  |
                                                          +------------+
```

---

## Data Flow Pipeline

The core pipeline processes a YAML itinerary through six stages. Each stage is independent and can be invoked individually or chained via `analyze`.

```
 itinerary.yaml
       |
       v
 +--[1. PARSE]--+    Pydantic: YAML -> Itinerary(Ticket + [Segment])
       |
       v
 +--[2. VALIDATE]--+  Validator builds ValidationContext, runs 30 registered
       |               rules from 11 modules. Returns ValidationReport
       |               with violations/warnings/info.
       v
 +--[3. COST]--+      CostEstimator: base fare (fares.db) + per-segment
       |               YQ surcharges (surcharges.yaml) + plating carrier
       |               comparison. Returns CostEstimate.
       v
 +--[4. NTP]--+       NTPCalculator: distance-based (haversine * rate) or
       |               spend-based (GBP spend) by marketing carrier, plus
       |               the BA bonus by cabin and haul. Returns [NTPEstimate].
       v
 +--[5. VALUE]--+     SegmentValueAnalyzer: estimated J-class one-way cost
       |               per segment vs RTW allocation. Rates each segment
       |               Excellent/Good/Moderate/Low. Returns [SegmentValue].
       v
 +--[6. BOOKING]--+   BookingGenerator: phone script (natural language) +
       |               GDS commands (FQD fare display, FXP RTW pricing).
       |               Rule 3015 5(b) booking code and downgrade order per
       |               carrier. Returns BookingScript.
       v
 +--[7. VERIFY]--+    DClassVerifier: ExpertFlyer browser automation via
                       Playwright. Checks the fare's booking class on each
                       flown segment, then the lower classes 5(b) allows
                       when it is sold out. Caches results 24h.
```

### Parallel / Independent Flows

```
 search --cities LHR,NRT,JFK     check-nonstop SYD-LAX QF
       |                                 |
       v                                 v
  SearchQuery -> generator          SerpAPI lookup
  -> scorer -> availability         -> NonstopResult
  -> ScoredCandidate[]              (confirms direct service)
       |
       v
  Export to YAML -> feed into main pipeline
```

---

## Module Dependency Map

### Core Domain Modules

| Module | Depends On | Depended On By |
|--------|-----------|----------------|
| `models.py` (485L) | pydantic | Everything |
| `airports.py` (52L) | airportsdata | continents, distance, cost |
| `continents.py` (331L) | airports, models, data/continents.yaml, data/same_cities.yaml | validator, rules, carriers, search |
| `distance.py` (31L) | airports, haversine | ntp, value |
| `carriers.py` (271L) | models, data/carriers.yaml | rules, booking, ntp, verify |
| `codeshare.py` (304L) | carriers, data/ntp_rates.yaml | ntp, cli (codeshare) |
| `through_flights.py` (47L) | data/through_flights.yaml | (reference only: no module imports it; the validator reads each segment's `via`) |

### Analysis Modules

| Module | Depends On | Depended On By |
|--------|-----------|----------------|
| `validator.py` (465L) | models, continents, rules/* | cli, search, area |
| `cost.py` (393L) | models, airports, data/fares.db, data/{fares,surcharges,carriers}.yaml | cli, ntp |
| `ntp.py` (438L) | models, distance, cost, carriers, codeshare, data/ntp_rates.yaml | cli |
| `value.py` (87L) | models, distance | cli |
| `booking.py` (618L) | models, carriers, data/{carriers,same_cities}.yaml | cli |
| `kb.py` (1,211L) | data/knowledge.db (SQLite + FTS5) | cli |

### Rules Engine (13 files: 11 rule modules, `base.py`, `origin.py`; 30 registered rules)

Every rule cites the paragraph of the 27 FEB 2026 filing it enforces; two practice checks cite a first-party source instead and can only warn. Full reference: `kb-codebase-rules.md`.

| File | Rules | Implements |
|------|-------|-----------|
| `rules/segments.py` | SegmentCountRule, PerContinentLimitRule, SegmentConnectivityRule | 4(h): 3-16 segments incl. surface, free flight segments per continent, unlisted airport changes |
| `rules/direction.py` | DirectionOfTravelRule, OceanCrossingRule, CityPairDirectionRule | 4(b) forward direction, 4(a) one crossing of each ocean, 4(i) city pairs |
| `rules/stopovers.py` | MinimumStopoverRule, OriginContinentStopoverRule | 8: at least 2 stopovers, at most 2 in the continent of origin |
| `rules/surface.py` | SameCityResolutionRule, TransoceanicSurfaceRule | 4(h) same-city airport changes, 4(g) transoceanic surface |
| `rules/geography.py` | HawaiiAlaskaRule, TranscontinentalUSRule, TranscontinentalAURule, ImplicitAsiaRule | 4(b) Hawaii, 4(k) Alaska and USA/Canada transcontinental, 4(l) Australian sets, 0 implied Asia |
| `rules/carriers.py` | QRNotFirstRule, EligibleCarrierRule | Practice (QR first), 0 and 4(j) carriers, codeshares, affiliates |
| `rules/validity.py` | ReturnToOriginRule, ContinentCountRule, MinimumStayRule, TicketValidityRule, OriginMatchesFirstSegmentRule, DateSequenceRule | 4(c) return to origin, 0 continent count, 6 minimum stay, 7 maximum stay, origin match, practice (date order) |
| `rules/intercontinental.py` | IntercontinentalLimitRule, EuMeAfricaZoneRule | 4(e) |
| `rules/country.py` | OriginCountryIntlLimitRule, ViaPointOfOriginRule | 4(f), 4(d) |
| `rules/continent_coverage.py` | UnknownContinentRule | 0: every airport has a continent |
| `rules/sales.py` | TicketStockRule, QFJQCodeshareRule, CubaUSCarriersRule | 15 |
| `rules/origin.py` | (no rules) | Shared journey-ends helpers for 4(c), 4(d) |
| `rules/base.py` | (no rules) | Rule protocol and registry |

### Search Pipeline (`rtw/search/`, 8 files)

| File | Purpose |
|------|---------|
| `models.py` (155L) | SearchQuery, CandidateItinerary, ScoredCandidate, SearchResult |
| `query.py` (115L) | Parse/validate search query (cities, origin, dates, type; cabin follows the fare) |
| `generator.py` (409L) | TC-ordered permutation with hub connections, both directions; keeps only candidates the Validator passes |
| `scorer.py` (132L) | Multi-metric scoring: availability (0-100), quality (0-100), cost (0-100) |
| `hubs.py` (109L) | Pre-computed hub connection table between tariff conferences |
| `availability.py` (209L) | Async ExpertFlyer availability check for top-N candidates |
| `exporter.py` (106L) | Export ScoredCandidate to YAML itinerary format |
| `fare_comparison.py` (83L) | Compare fares across origin cities |

### Verification Pipeline (`rtw/verify/`, 4 files)

| File | Purpose |
|------|---------|
| `models.py` (284L) | DClassResult, DClassStatus, SegmentVerification (with 5(b) `fallback`), VerifyResult, VerifyOption |
| `verifier.py` (413L) | Orchestrator: scraper, cache, progress; scans the lower classes Rule 3015 5(b) allows when the fare's class is sold out; practice note on married segments (Amadeus source) |
| `session.py` (149L) | Playwright storage_state session persistence (~/.rtw/expertflyer_session.json) |
| `state.py` (78L) | Persistent verification state for incremental re-checks |

### Scraper Subsystem (`rtw/scraper/`, 6 files)

| File | Purpose |
|------|---------|
| `__init__.py` (83L) | BrowserManager: async Playwright lifecycle (Chromium launch/teardown) |
| `expertflyer.py` (813L) | ExpertFlyer scraper: login via keyring, direct URL construction, HTML table parsing, retry/rate-limiting |
| `google_flights.py` (569L) | Google Flights search with three backends: fast-flights, Playwright, SerpAPI |
| `serpapi_flights.py` (371L) | SerpAPI Google Flights client (prices, nonstop checks) |
| `batch.py` (227L) | Async batch operations with graceful failure handling |
| `cache.py` (97L) | JSON file cache at ~/.rtw/cache/ with TTL expiry |

### Nonstop Checker (`rtw/nonstop/`, 2 files)

| File | Purpose |
|------|---------|
| `models.py` | NonstopResult, NonstopAlternative, NonstopBatchResult |
| `checker.py` | SerpAPI-backed nonstop route verification with oneworld alternatives |

### Output Formatters (`rtw/output/`, 5 files)

| File | Purpose |
|------|---------|
| `__init__.py` (67L) | Formatter protocol + get_formatter() factory |
| `rich_formatter.py` | Colored Rich tables/panels for terminal display |
| `plain_formatter.py` | Plain text (no ANSI) for piping/CI |
| `json_formatter.py` | JSON output for machine consumption (jq-friendly) |
| `search_formatter.py` | Specialized search result display (skeleton + full modes) |

---

## External Dependencies

### Runtime

| Library | Purpose | Used By |
|---------|---------|---------|
| `typer[all]` (>=0.12) | CLI framework with Rich integration | cli.py |
| `rich` (>=13.0) | Terminal tables, panels, progress bars, colors | output/, cli.py, airports.py |
| `pydantic` (>=2.0) | Data models with validation | models.py, booking.py, verify/models.py |
| `pyyaml` (>=6.0) | YAML itinerary + reference data parsing | Every data-loading module |
| `haversine` (>=2.8) | Great-circle distance calculation | distance.py |
| `airportsdata` (>=20240101) | IATA airport database (lat/lon, country, city) | airports.py (shared singleton) |
| `playwright` (>=1.40) | Browser automation for ExpertFlyer | scraper/expertflyer.py, scraper/__init__.py, verify/session.py |
| `keyring` (>=25.0) | OS keychain credential storage | scraper/expertflyer.py (ExpertFlyer login) |
| `requests` (>=2.28) | HTTP client | scraper/serpapi_flights.py |
| `fast-flights` (>=2.2) | Google Flights price scraping | scraper/google_flights.py |
| `sqlite3` (stdlib) | Knowledge base FTS5 queries | kb.py |

### Development

| Library | Purpose |
|---------|---------|
| `pytest` (>=8.0) | Test runner |
| `pytest-asyncio` (>=0.23) | Async test support for scraper tests |
| `hypothesis` (>=6.100) | Property-based / fuzz testing |
| `pytest-recording` (>=0.13) | VCR-style HTTP recording |
| `ruff` (>=0.5) | Linting and formatting |

### Build

| Tool | Purpose |
|------|---------|
| `hatchling` | PEP 517 build backend |
| `uv` | Package manager (replaces pip/venv) |

---

## Configuration and State Management

### Credentials

| Service | Storage | Access Pattern |
|---------|---------|---------------|
| ExpertFlyer | macOS Keychain via `keyring` | `python3 -m rtw login expertflyer` stores username/password. Scraper reads at runtime. |
| SerpAPI | Environment variable `SERPAPI_API_KEY` | Read by `scraper/serpapi_flights.py` for nonstop checks |

### State Files (all under `~/.rtw/`)

| Path | Purpose | TTL |
|------|---------|-----|
| `~/.rtw/cache/*.json` | Scrape result cache (prices, availability) | 24 hours |
| `~/.rtw/expertflyer_session.json` | Playwright storage_state (cookies/localStorage) | 24 hours |
| `~/.rtw/last_search.json` | Most recent search results for quick recall | Until overwritten |

### Reference Data (`rtw/data/`)

All YAML files are loaded at module import time and cached in module-level globals.

| File | Content | Consumers |
|------|---------|-----------|
| `carriers.yaml` | 20 entries: the 16 Rule 3015 carriers (eligible) and HA, JQ, LA, S7 (not eligible); 5(b) booking codes and fallbacks, 4(j) affiliates, YQ, NTP method | cost, ntp, booking, carriers, nonstop, rules |
| `fares.yaml` | Source-annotated base-fare overrides only (none today) | cost (FareSource) |
| `rule3015_2026.yaml` | The Rule 3015 spec: clause text, status, enforcing rule ids, practice checks, interpretations, superseded wording | tests/conformance |
| `continents.yaml` | Country-to-continent lists, Middle East zone, Urals longitude and 3 airport overrides, segment limits | continents |
| `same_cities.yaml` | Same-city airport groups (NRT/HND, TSA/TPE, etc.) | continents, booking |
| `surcharges.yaml` | Per-carrier YQ surcharge rates and plating comparison data | cost |
| `ntp_rates.yaml` | NTP earning rates: distance % per carrier, revenue carrier list, BA bonus | ntp |
| `hubs.yaml` | Inter-TC hub connection table for route generation | search/hubs |
| `through_flights.yaml` | Known through-flights with cross-continent impact (reference) | through_flights |
| `knowledge.db` | SQLite FTS5 database built from `docs/kb-*.md` by `scripts/ingest_kb.py`: articles, sections, findings, questions | kb |
| `fares.db` | Filed fares, the single source of base fares (built by `scripts/build_fares_db.py`) | cost (FareSource), ntp |
| `templates/` | YAML itinerary templates (done4-eastbound, done5-eastbound) | cli (new command) |

---

## CLI Command Structure

The CLI (`rtw/cli.py`, 3,187 lines) is organized as a main Typer app with 15 commands and six sub-apps:

```
rtw (main app)
  |-- validate       Validate itinerary against Rule 3015
  |-- cost           Estimate base fare + YQ surcharges
  |-- ntp            Calculate BA New Tier Points
  |-- value          Per-segment value analysis
  |-- booking        Generate phone script + GDS commands
  |-- analyze        Full pipeline (validate + cost + NTP + value)
  |-- show           Pretty-print itinerary segments
  |-- new            Output blank YAML template
  |-- continent      Airport -> continent/TC lookup
  |-- search         Route discovery engine
  |-- verify         Booking-class availability check (saved search)
  |-- build          Generate YAML from route string
  |-- check-nonstop  Verify nonstop service on city-pair
  |-- scan-dates     Scan date range for D-class availability
  |-- codeshare      Higher-earning codeshare flight numbers for a leg
  |
  |-- scrape (sub-app)
  |     |-- prices        Google Flights price search
  |     +-- availability  ExpertFlyer award seat check
  |
  |-- config (sub-app)
  |     +-- set-expertflyer  Store ExpertFlyer credentials
  |
  |-- cache (sub-app)
  |     +-- clear  Clear scrape cache
  |
  |-- login (sub-app)
  |     |-- expertflyer  Store ExpertFlyer keyring credentials
  |     |-- status       Show login status
  |     +-- clear        Remove stored credentials
  |
  |-- kb (sub-app)
  |     search, carrier, lookup, ask, related, stale, stats, brief,
  |     topic, list, carriers, topics, sources
  |
  +-- area (sub-app)
        new, list, switch, show, rm-trip, add, move, rm, validate
```

### Global Flags

The analysis commands (validate, cost, ntp, value, booking, analyze, ...) accept `--json`, `--plain`, `--verbose` / `-v`, `--quiet` / `-q`; run `python3 -m rtw <command> --help` for each command's options.

Output format auto-detection: JSON if `--json`, plain if `--plain` or stdout is not a TTY, Rich otherwise.

---

## Slash Commands / Skills Ecosystem

The project integrates with Claude Code through custom slash commands in `.claude/commands/`, listed in `CLAUDE.md`. `commands/` holds identical copies for the plugin manifest (`plugin.json`); edit `.claude/commands/` and copy the files across. These are AI-assisted workflows that orchestrate multiple CLI commands.

### Domain Workflows (interactive, multi-step)

| Command | Purpose | Model |
|---------|---------|-------|
| `/rtw-plan` | Interactive RTW trip planning conversation | opus |
| `/rtw-search` | Search for itinerary options | sonnet |
| `/rtw-analyze` | Run full analysis pipeline | sonnet |
| `/rtw-booking` | Generate phone booking script | sonnet |
| `/rtw-compare` | Compare fares across origin cities | sonnet |
| `/rtw-lookup` | Airport continent/TC lookup | haiku |

### Developer Tools (fast, non-interactive)

| Command | Purpose | Model |
|---------|---------|-------|
| `/rtw-init` | First-time credential and environment setup | sonnet |
| `/rtw-verify` | Run tests + lint check | haiku |
| `/rtw-status` | Project status dashboard | haiku |
| `/rtw-setup` | Install dependencies and run smoke test | sonnet |
| `/rtw-help` | Command inventory + domain primer | haiku |
| `/rtw-build` | Full route-building workflow (search -> build -> verify) | opus |

### Typical Workflow

```
/rtw-plan -> /rtw-search -> rtw verify (booking-class availability) -> /rtw-analyze -> /rtw-booking
```

### Route Building Workflow

```
/rtw-build (interactive)
   or manually:
rtw check-nonstop -> rtw build -> rtw validate -> rtw scan-dates -> rtw analyze
```

---

## Test Structure

Tests are organized to mirror source modules, with specialized directories for package-level subsystems.

```
tests/
  conftest.py                  # Shared fixtures (itineraries, mocked services)
  conformance/                 # Rule 3015 quality gate: 91 clause cases + traceability checks
  fixtures/                    # 45 YAML itineraries + 1 HTML fixture
    minimal_valid.yaml
    flyertalk_*.yaml           # Real-world FlyerTalk examples
    challenge_*.yaml           # Edge-case stress tests
    rule_*.yaml                # Per-paragraph regression tests
    ef_results_*.html          # ExpertFlyer HTML for parser tests
  test_models.py               # Pydantic model tests
  test_validator.py            # Validator + context builder
  test_rules/                  # Per-rule test files
  test_cost.py                 # Cost estimator
  test_ntp.py                  # NTP calculator
  test_value.py                # Segment value analyzer
  test_booking.py              # Booking generator
  test_output.py               # Formatter tests
  test_distance.py             # Distance calculator
  test_airports.py             # Airport DB tests
  test_carriers.py             # Carrier resolution
  test_continents_country.py   # Continent + country mapping
  test_cli_e2e.py              # CLI end-to-end (Typer CliRunner)
  test_cli_build.py            # Build command tests
  test_cli_verify.py           # Verify command tests
  test_cli_scan_dates.py       # Scan-dates command tests
  test_integration.py          # Cross-module integration
  test_smoke.py                # Quick sanity checks
  test_fuzz.py                 # Hypothesis property-based tests
  test_fare_comparison.py      # Fare comparison tests
  test_verify_models.py        # Verify model tests
  test_search/                 # Search pipeline tests
  test_scraper/                # Scraper tests
  test_nonstop/                # Nonstop checker tests
  test_verify/                 # Verify pipeline tests
  test_new_fixtures.py         # New fixture validation
  test_area*.py                # Live trip state (area)
  test_codeshare.py            # Codeshare earning checker
  test_continents_coverage.py  # Continent of every country
```

### Test Markers

- `@pytest.mark.slow` -- tests requiring external services or long-running operations
- `@pytest.mark.integration` -- tests requiring external service connectivity

### Test Philosophy

- Real data from `tests/fixtures/` -- never mock API responses
- Mocks only for credentials and external service call points
- Property-based fuzzing via Hypothesis for model validation
- `uv run pytest tests/conformance -q` is the Rule 3015 gate: one valid and one violation case per enforced clause, and traceability checks that the spec, the rules and the docs agree with the filing

---

## Design Patterns

### Rule Engine (Registry Pattern)

Rules are self-registering via the `@register_rule` decorator. Each rule class implements the `Rule` protocol (`check(itinerary, context) -> [RuleResult]`). The `Validator` imports the rule modules in a fixed order, then sweeps `rtw/rules/` for any it did not name. A new rule is a decorated class in a `rules/*.py` file, mapped to its clause in `rtw/data/rule3015_2026.yaml`, with a valid and a violation conformance case.

### Formatter Protocol (Strategy Pattern)

The `Formatter` protocol defines `format_validation`, `format_ntp`, `format_cost`, `format_value`, `format_booking`. The `get_formatter("rich"|"plain"|"json")` factory returns the appropriate implementation. Output format is auto-detected from TTY status.

### Shared Airport Database (Singleton)

`airports.py` loads the airportsdata IATA database exactly once at import time. All modules import from `rtw.airports` rather than loading airportsdata directly. If the library is missing, the process exits immediately (fail-fast) since every downstream calculation depends on it.

### Data Loading (Module-Level Caching)

YAML reference data is loaded at module import time into module-level globals. This means:
- First import pays the I/O cost
- Subsequent accesses are dict lookups
- No reload mechanism (restart for data changes)

### Browser Automation (Async Context Manager)

`BrowserManager` wraps Playwright's async lifecycle. The `ExpertFlyerScraper` builds results URLs directly (no form filling), parses HTML tables, logs in with keyring credentials, and rate-limits with retries.

### Search Pipeline (Generate-Score-Filter)

The search engine generates candidates by TC-ordered city permutations, keeps only those the Validator passes (the search holds no copy of the rules), scores them on availability, quality and cost, and filters to top-N. Availability checking is async and optional. Results can be exported to YAML for the main pipeline.

---

## Scripts (`scripts/`)

Utility and debugging scripts, not part of the main package:

| Script | Purpose |
|--------|---------|
| `build_fares_db.py` | Build SQLite fare database from Excel source |
| `ingest_kb.py` | Ingest research articles into knowledge.db |
| `ft_scrape.py` | FlyerTalk thread scraper |
| `ef_debug_page.py` | Debug ExpertFlyer page rendering |
| `ef_test_search.py` | Test ExpertFlyer search functionality |
| `explore_ef_pages.py` | Explore ExpertFlyer page structure |
| `explore_expertflyer.py` | ExpertFlyer discovery/research |
| `validate_harness.py` | Validation test harness |

---

## Key Architectural Decisions

1. **Pydantic v2 for all models**: Type safety, validation, and serialization throughout. All YAML is parsed into typed models before processing.

2. **Rule engine with auto-discovery, tied to the filing**: Adding a Rule 3015 constraint means a decorated class, its clause mapping in the spec, and conformance cases. The traceability tests fail if a rule cites a paragraph the spec does not map to it, or a module's rules are never run.

3. **Fail-fast on missing airportsdata**: Since distances, continents, and costs all depend on airport coordinates, a missing database would produce silently wrong results. The system exits immediately instead.

4. **Direct URL construction for ExpertFlyer**: Instead of filling web forms, the scraper constructs results URLs directly, making it faster and more reliable than Selenium-style form automation.

5. **One booking-code table**: Rule 3015 5(b) codes come from `carriers.yaml` through `carriers.py` only. DONE business books D on every carrier except AY domestic (Y) and NU international (E); the last-resort fallback is B, or H on AA.

6. **Separation of validation context and rules**: The validator pre-computes a `ValidationContext` once (journey legs including unlisted surface segments, the 4(h) total, continents, TC sequence, intercontinental counts, stopovers) and passes it to all rules, so every rule counts the same way.

7. **Cache-first verification**: ExpertFlyer results are cached for 24 hours. Re-running `verify` skips already-checked segments, enabling incremental verification as dates change.

8. **Knowledge base with FTS5**: Travel intelligence (FlyerTalk research, strategy guides) is indexed in SQLite with full-text search, queryable from both CLI and AI agents.
