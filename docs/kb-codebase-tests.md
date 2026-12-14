# Test Suite Analysis

Last updated: 2026-12-14

## Summary

| Metric | Value |
|--------|-------|
| Total tests | 2,203 collected |
| Test files | 72 (`test_*.py`) |
| Lines of test code | about 22,000 |
| Fixture YAML files | 35 in `tests/fixtures/`, plus 95 conformance cases in `tests/conformance/cases/` |
| Test subdirectories | 7 (`conformance/`, `test_rules/`, `test_scraper/`, `test_search/`, `test_verify/`, `test_nonstop/`, `fixtures/`) |
| Framework | pytest 8+ with Hypothesis (property-based), pytest-asyncio |
| Runner command | `uv run pytest` |
| Rule 3015 quality gate | `uv run pytest tests/conformance -q` (120 tests, under a second) |

## Rule 3015 conformance suite (`tests/conformance/`)

This is the quality gate for the fare rule. It needs no network and runs in under a second.

| Test File | Tests | Purpose |
|-----------|------:|---------|
| `test_conformance.py` | 96 | One test per expectation in `expect_<lane>.yaml` (95 cases), plus a format check. Each case is a small itinerary in `cases/<lane>/` named for one clause of the 27 FEB 2026 filing. A `valid` case must have no VIOLATION at all; a `violation` case must fire exactly the listed `rule_ids`. Optional `warnings` and `continent_count` are checked too. |
| `test_traceability.py` | 24 | Ties the filing, the spec (`rtw/data/rule3015_2026.yaml`), the rules, the cases and the docs together (see below). |

What `test_traceability.py` checks:

1. The spec is a faithful copy of the filing: clause ids are the filing's own paragraph ids in order, each clause's text is verbatim, every line of the filing sits in a clause or preamble, and the PDF's checksum matches.
2. Every registered rule's `rule_reference` is `Rule 3015 <ids>` with ids the spec has, or `Practice: <source>` for a rule listed under `practical_checks` (which must be WARNING or INFO, with evidence).
3. The spec's clause-to-rule map and the rules' citations agree in both directions, every registered rule is mapped, and every rule module in `rtw/rules/` is run by the Validator.
4. Every enforced clause has at least one valid and one violation case, and every violation case is caught by a rule of its clause.
5. No code, test, data file or doc uses legacy citations (section signs, "SS" numbering), cites a paragraph the filing does not have, or repeats any of the spec's superseded phrases. A line may mention old wording only if it also says "superseded", "pre-2026", "2023" or "not in the filing".

Cases per enforced clause (valid / violation): 0 (7/4), 4(a) (2/1), 4(b) (1/1), 4(c) (5/4), 4(d) (1/2), 4(e) (2/2), 4(f) (2/1), 4(g) (3/3), 4(h) (4/4), 4(i) (1/1), 4(j) (4/4), 4(k) (3/2), 4(l) (1/1), 6 (3/1), 7 (2/1), 8 (8/6), 15 (3/4). There is also one informational case for 18(a).

To add or change a rule: change the code, update the clause's `rule_ids` in the spec, and add a valid and a violation case with an expectation entry.

## File organization

Tests mirror the source module structure. Top-level test files cover top-level `rtw/*.py` modules; subdirectories cover subpackages. Test counts below are from `pytest --collect-only`.

### Top-level tests (`tests/*.py`)

| Test File | Source Module | Tests | Purpose |
|-----------|--------------|------:|---------|
| `test_validator.py` | `rtw/validator.py` | 22 | Rule discovery, context building, full validation pipeline |
| `test_models.py` | `rtw/models.py` | 56 | Model creation and validation, cabin must match the fare basis, IONE3 |
| `test_cost.py` | `rtw/cost.py` | 66 | FareSource (fares.db + overrides), YQ surcharges, origin and plating comparison |
| `test_ntp.py` | `rtw/ntp.py` | 52 | BA tier points by marketing carrier and booking class |
| `test_value.py` | `rtw/value.py` | 7 | Per-segment value rating |
| `test_booking.py` | `rtw/booking.py` | 75 | Phone script, GDS commands, 5(b) booking codes and downgrade order |
| `test_output.py` | `rtw/output/` | 69 | Rich, plain and JSON formatters |
| `test_continents_country.py` | `rtw/continents.py` | 33 | Airport-to-continent mapping, country helpers, zones |
| `test_continents_coverage.py` | `rtw/continents.py`, `rtw/data/continents.yaml` | 278 | Every country and boundary airport lands in the right Rule 3015 0 continent |
| `test_distance.py` | `rtw/distance.py` | 9 | Great-circle distance |
| `test_airports.py` | `rtw/airports.py` | 6 | Airport data loader |
| `test_carriers.py` | `rtw/carriers.py`, `rtw/data/carriers.yaml` | 95 | Carrier data, 5(b) booking codes and fallbacks, 4(j) affiliates |
| `test_codeshare.py` | `rtw/codeshare.py` | 19 | Codeshare tier-point earning checker |

### CLI tests (`tests/*.py`)

| Test File | Tests | Purpose |
|-----------|------:|---------|
| `test_cli_e2e.py` | 33 | End-to-end CLI via `typer.testing.CliRunner` |
| `test_cli_build.py` | 21 | `rtw build` |
| `test_cli_verify.py` | 25 | `rtw login`, `rtw verify` |
| `test_cli_scan_dates.py` | 13 | `rtw scan-dates` |

### Area tests (`tests/test_area*.py`)

| Test File | Tests | Purpose |
|-----------|------:|---------|
| `test_area.py` | 23 | Single-trip repo operations |
| `test_area_cli.py` | 12 | `rtw area` commands |
| `test_area_fields.py` | 48 | Every Ticket and Segment field survives a database round trip |
| `test_area_hypothesis.py` | 5 | Property-based segment ordering invariants |
| `test_area_isolation.py` | 13 | Several trips do not leak into each other |
| `test_area_persistence.py` | 15 | State survives reopening the database |

### Rules tests (`tests/test_rules/`)

| Test File | Source | Tests | What it covers |
|-----------|--------|------:|----------------|
| `test_segments.py` | `rules/segments.py` | 27 | segment_count, per_continent_limit, segment_connectivity (4(h)) |
| `test_via_counting.py` | `validator.py` | 10 | Via stops add continents but not segments |
| `test_direction.py` | `rules/direction.py` | 20 | direction_of_travel (4(b)), ocean_crossings (4(a)) |
| `test_direction_citypair.py` | `rules/direction.py` | 9 | city_pair_direction (4(i)) |
| `test_stopovers.py` | `rules/stopovers.py` | 38 | minimum_stopovers, origin_continent_stopovers (8) |
| `test_surface.py` | `rules/surface.py`, `rules/origin.py` | 7 | same_city_resolution (4(h)), the 4(c) split into origin-destination surface and flown journey |
| `test_surface_first_segment.py` | `rules/origin.py` and others | 4 | A leading surface sector is the 4(c) origin-destination sector, not a violation in itself |
| `test_surface_transoceanic.py` | `rules/surface.py` | 14 | transoceanic_surface (4(g)), including unlisted airport changes |
| `test_geography.py` | `rules/geography.py` | 34 | hawaii_alaska (4(b), 4(k)), transcontinental_us (4(k)), implicit_asia (0) |
| `test_geography_au.py` | `rules/geography.py` | 13 | transcontinental_au (4(l)) |
| `test_implicit_asia.py` | `validator.py`, `rules/geography.py` | 16 | Implied Asia (0), by flight or by surface |
| `test_carriers.py` | `rules/carriers.py`, `rules/validity.py` | 20 | eligible_carriers, qr_not_first (practice), continent_count |
| `test_codeshare.py` | `rules/carriers.py` | 23 | eligible_carriers 4(j) codeshare and affiliate handling |
| `test_sales.py` | `rules/sales.py` | 38 | ticket_stock, qf_jq_codeshare, cuba_restriction (15) |
| `test_open_jaw.py` | `rules/validity.py` | 30 | return_to_origin (4(c)): open jaws and leading/trailing surface |
| `test_validity.py` | `rules/validity.py` | 12 | origin_matches_first_segment, date_sequence (practice) |
| `test_ticket_validity.py` | `rules/validity.py` | 27 | minimum_stay (6), ticket_validity (7) |
| `test_intercontinental.py` | `rules/intercontinental.py` | 44 | intercontinental_limit, eu_me_africa_zone (4(e)) |
| `test_country.py` | `rules/country.py` | 26 | origin_country_intl_limit (4(f)), via_origin (4(d)) |
| `test_continent_coverage.py` | `rules/continent_coverage.py` | 7 | unknown_continent (0) |
| `test_framework.py` | `rules/base.py` | 21 | Rule registry and continent classifier |
| `test_fixture_validation.py` | (cross-cutting) | 18 | Challenge and rule fixtures through the full validator |

### Scraper tests (`tests/test_scraper/`)

| Test File | Tests | Purpose |
|-----------|------:|---------|
| `test_serpapi_flights.py` | 65 | SerpAPI Google Flights integration |
| `test_google_flights.py` | 73 | Google Flights backends |
| `test_batch.py` | 8 | Async batch scraping |
| `test_cache.py` | 11 | Scrape result caching |
| `test_expertflyer.py` | 12 | ExpertFlyer scraper |
| `test_expertflyer_parser.py` | 11 | ExpertFlyer HTML parser against a captured results page |

### Search tests (`tests/test_search/`)

| Test File | Tests | Purpose |
|-----------|------:|---------|
| `test_scorer.py` | 23 | Route scoring |
| `test_generator.py` | 29 | Route candidate generation |
| `test_cli.py` | 19 | Search CLI |
| `test_availability.py` | 17 | Availability checking |
| `test_query.py` | 19 | Query parsing (cabin follows the fare) |
| `test_display.py` | 16 | Search result display |
| `test_hubs.py` | 14 | Hub data |
| `test_integration.py` | 11 | Search pipeline end to end |
| `test_exporter.py` | 9 | Result export |
| `test_fare_comparison.py` | 35 | RTW fare vs sum of segment prices |

### Verify tests (`tests/test_verify/`)

| Test File | Tests | Purpose |
|-----------|------:|---------|
| `test_models.py` | 57 | Verify data models |
| `test_verifier.py` | 38 | Orchestrator, including 5(b) lower-class scans |
| `test_state.py` | 8 | Verification state |
| `test_integration.py` | 5 | End-to-end verification |

### Nonstop tests (`tests/test_nonstop/`)

| Test File | Tests | Purpose |
|-----------|------:|---------|
| `test_checker.py` | 42 | Nonstop route verification |
| `test_cli.py` | 20 | Nonstop CLI |

### Special-purpose tests

| Test File | Tests | Purpose |
|-----------|------:|---------|
| `test_integration.py` | 53 | Full pipeline: validate + cost + NTP + value + booking against the V3 fixture |
| `test_new_fixtures.py` | 26 | Real-world FlyerTalk and oneworld itineraries |
| `test_fuzz.py` | 9 | Hypothesis fuzzing: no rule crashes on any input |

## Fixture patterns

### YAML fixtures (`tests/fixtures/`)

35 YAML files of real and synthetic itineraries, plus one captured ExpertFlyer HTML page. Their header comments cite the Rule 3015 clause they exercise.

Valid reference routings:
- `valid_v3.yaml`: CAI DONE4, 16 segments, two passengers
- `minimal_valid.yaml`: LHR DONE4, 6 segments, no violations and no warnings
- `done3_cai_eastbound.yaml`, `lone3_osl_westbound.yaml`: 3-continent variants

Negative or warning cases:
- `invalid_qr_first.yaml`: QR as the first carrier, which triggers the `qr_not_first` practice WARNING (Rule 3015 does not forbid it)
- `invalid_hawaii_backtrack.yaml`: Hawaii backtracking (4(b))
- `invalid_too_many_segments.yaml`: 17 segments (4(h))

Real-world itineraries (FlyerTalk, oneworld.com, Karryon): `flyertalk_*.yaml`, `oneworld_lhr_eastbound.yaml`, `karryon_syd_6cont.yaml`.

Challenge fixtures: `challenge_au_transcon_gauntlet.yaml`, `challenge_doh_double_count.yaml`, `challenge_jq_s7_open_jaw.yaml`, `challenge_maldives_edge.yaml`, `challenge_transoceanic_surface.yaml`, `challenge_uk_country_trap.yaml`, `challenge_us_exception_stress.yaml`.

Rule fixtures, named for the paragraph they test: `rule_4c_open_jaw.yaml`, `rule_4f_country_limit.yaml`, `rule_4f_us_transfer_pass.yaml`, `rule_4f_us_transfer_fail.yaml`, `rule_4i_surface_ban.yaml`, `rule_4j_codeshare.yaml`, `rule_4l_au_transcon.yaml`, `rule_implicit_asia.yaml`, `rule_s8_citypair.yaml` (a 4(i) case despite its file name).

HTML: `ef_results_lhr_hkg_d.html`, a real ExpertFlyer results page for the parser tests.

### conftest.py helpers

`tests/conftest.py` provides an autouse fixture that removes `SERPAPI_API_KEY` from the environment (so no test spends real SerpAPI credits), a `load_yaml` loader, and pre-loaded fixtures as raw dicts: `v3_itinerary`, `v3_same_city_itinerary`, `qr_first_itinerary`, `hawaii_backtrack_itinerary`, `too_many_segments_itinerary`, `minimal_valid_itinerary`, `done3_itinerary`, `lone3_itinerary`.

`tests/test_scraper/conftest.py` turns off rate limiting for the scraper tests.

## Itinerary construction patterns

1. Load from a YAML fixture (integration, fixture and conformance tests): `Itinerary(**yaml.safe_load(f))`.
2. Build in-line with a small helper per test file (most rule tests). Since the ticket cabin must match the fare basis, helpers either leave `cabin` out or pass the matching one.
3. Construct the full model with every field (`test_integration.py`).

## Testing philosophy

### The "no mocks" policy

From CLAUDE.md: "NEVER use mocks for API responses -- tests use real data from tests/fixtures/. Mocks only for credentials and external service calls."

Mocked: credentials (keyring), external calls (fast-flights, SerpAPI, ExpertFlyer, HTTP), environment variables, rate limiters. 18 test files use mocks or monkeypatch; the heaviest are `test_nonstop/test_checker.py`, `test_scraper/test_serpapi_flights.py`, `test_search/test_cli.py` and `test_search/test_availability.py`.

Never mocked: the validation rules (all 31 run on real data), cost estimation (real `fares.db`), NTP, models, continent and country classification, and ExpertFlyer HTML parsing (a real captured page).

Known gaps against the policy, left for a later fix:
- `test_scraper/test_serpapi_flights.py` parses hand-written SerpAPI JSON rather than a captured real response.
- `test_scraper/test_google_flights.py` builds mocked Playwright elements with invented card text rather than loading a captured Google Flights page.
- `test_search/test_cli.py` patches the project's own query parser and candidate generator, although those tests could run the real pipeline offline.

### Property-based testing (Hypothesis)

`test_fuzz.py` generates random itineraries (real or random airport codes, random carriers, segment types and fares, with the cabin derived from the fare) and checks that no rule crashes and that every report is well formed. The area tests use Hypothesis for ordering invariants.

### Test markers

- `@pytest.mark.slow`: 4 uses (fuzz depth, search generation)
- `@pytest.mark.integration`: 1 use (live ExpertFlyer, also needs `RTW_LIVE=1`)
- `@pytest.mark.asyncio`: 4 uses (batch scraping)
- `@pytest.mark.parametrize`: 48 uses

Skip slow tests: `uv run pytest -m "not slow" -x`.

## Integration tests

| File | Scope |
|------|-------|
| `test_integration.py` (53) | Full pipeline against the V3 fixture |
| `test_cli_e2e.py` (33) | CLI end to end against real fixtures |
| `test_new_fixtures.py` (26) | Real-world itineraries through full validation |
| `test_rules/test_fixture_validation.py` (18) | Challenge fixtures through the full validator |
| `conformance/test_conformance.py` (96) | One itinerary per Rule 3015 clause case |
| `test_search/test_integration.py` (11) | Search pipeline |
| `test_verify/test_integration.py` (5) | Verify pipeline |

## Test execution

`uv run pytest --collect-only -q` collects 2,203 tests in under a second (14 Dec 2026). The full suite ran in about 16 seconds on 13 Dec 2026. The conformance gate alone runs in under a second.
