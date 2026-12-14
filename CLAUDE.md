# RTW Optimizer

oneworld Explorer round-the-world ticket optimizer. Validates itineraries against the oneworld Explorer fare rule (Rule 3015, filing dated 27 FEB 2026), estimates costs + surcharges, calculates BA NTP, analyzes segment value, generates phone booking scripts, searches for optimal routes, and verifies booking-class availability via ExpertFlyer.

## Tech Stack

| Component | Version/Tool |
|-----------|-------------|
| Language | Python 3.11+ |
| CLI | Typer + Rich |
| Models | Pydantic v2 |
| Package mgr | uv (use `uv run`, `uv sync`) |
| Tests | pytest (about 2,200 tests, including the Rule 3015 conformance suite) |
| Lint | ruff |
| Scraping | Playwright (ExpertFlyer), requests (SerpAPI), fast-flights (Google Flights) |

## Quick Commands

```bash
uv sync                                # Install the tool plus pytest and ruff (uv dev dependency group)
uv run pytest                          # Run all tests
uv run pytest tests/test_cost.py -x    # Run one test file, stop on first failure
uv run pytest -m "not slow" -x         # Skip slow tests
uv run pytest tests/conformance -q     # Rule 3015 quality gate: conformance + traceability (under 1 s, no network)
uv run ruff check rtw/ tests/          # Lint check
uv run ruff format rtw/ tests/ scripts/ # Format (CI fails on unformatted code)
python3 -m rtw --help                  # Show all CLI commands
python3 -m rtw validate FILE.yaml      # Validate itinerary
python3 -m rtw search --cities LHR,NRT,JFK --origin SYD --type DONE4
python3 -m rtw verify                  # Verify booking-class availability for saved search results (needs ExpertFlyer)
```

## CLI Commands

| Command | Purpose |
|---------|---------|
| `validate` | Check itinerary against Rule 3015 constraints |
| `cost` | Estimate base fare + YQ surcharges per segment |
| `ntp` | Calculate BA New Tier Points earnings |
| `value` | Per-segment value analysis (cost vs distance) |
| `booking` | Generate phone booking script + GDS commands |
| `analyze` | Full pipeline: validate + cost + NTP + value |
| `search` | Find valid RTW route options across carriers |
| `verify` | Booking-class availability check via ExpertFlyer (the fare's Rule 3015 5(b) code, D for DONE fares) |
| `continent` | Airport → continent/tariff conference lookup |
| `show` | Pretty-print itinerary segments |
| `new` | Print a starting itinerary from a template (`done4-eastbound`, `done5-eastbound`) |
| `scrape` | Per-segment Google Flights prices (`scrape prices`) and ExpertFlyer availability (`scrape availability`) for an itinerary |
| `config` | `config set-expertflyer`: store ExpertFlyer credentials without testing the login |
| `cache` | Manage scrape result cache |
| `login` | Store and test, check, or clear ExpertFlyer credentials (keyring) |
| `build` | Generate YAML itinerary from route string |
| `scan-dates` | Scan date range for D-class availability |
| `check-nonstop` | Verify nonstop service exists on a city-pair |
| `codeshare` | Find higher-earning codeshare flight numbers for a leg (BA tier points) |
| `kb` | Query the travel knowledge base (`rtw/data/knowledge.db`) |
| `area` | Live trip state in `~/.rtw/area.db`: create, modify, validate the current itinerary |

## Module Map

| Module | Path | Purpose |
|--------|------|---------|
| CLI | `rtw/cli.py` | All Typer commands and display logic |
| Models | `rtw/models.py` | Itinerary, Segment, Ticket, CabinClass, TicketType |
| Validator | `rtw/validator.py` | Rule 3015 orchestrator — builds ValidationContext (segment totals, journey legs, continent counts), runs rules |
| Rules | `rtw/rules/` | 31 rules in 11 modules (segments, direction, stopovers, surface, geography, carriers, validity, intercontinental, country, continent_coverage, sales), plus `origin.py`, the shared reading of where a journey starts and ends (4(c), 4(d)) |
| Rule spec | `rtw/data/rule3015_2026.yaml` | The 2026 filing clause by clause: verbatim text, status, the rules that enforce it, practice checks, interpretations, superseded wording |
| Airports | `rtw/airports.py` | Shared airportsdata loader (fail-fast, single import) |
| Cost | `rtw/cost.py` | Fare lookup + YQ surcharge calculation + FareLookupError |
| NTP | `rtw/ntp.py` | BA New Tier Points estimator |
| Value | `rtw/value.py` | Per-segment value rating (cost vs distance) |
| Booking | `rtw/booking.py` | Phone script + GDS command generator |
| Search | `rtw/search/` | Route search engine (query parsing, route generation, scoring, availability, YAML export, fare comparison) |
| Nonstop | `rtw/nonstop/` | Nonstop route pre-verification via SerpAPI |
| Verify | `rtw/verify/` | Booking-class verification, including Rule 3015 5(b) lower-class fallbacks (models, state, verifier) |
| Scraper | `rtw/scraper/` | Google Flights (fast-flights, Playwright or SerpAPI) + ExpertFlyer scrapers |
| Continents | `rtw/continents.py` | Airport → continent mapping, country helpers, Europe/Middle East zones, 4(c) open-jaw pairs |
| Carriers | `rtw/carriers.py` | Rule 3015 5(b) booking codes and lower-class fallbacks, 4(j) codeshare and affiliate eligibility |
| Codeshare | `rtw/codeshare.py` | Codeshare earning comparison behind the `codeshare` command |
| Knowledge base | `rtw/kb.py` | SQLite FTS5 search over `rtw/data/knowledge.db` (built by `scripts/ingest_kb.py`) |
| Area | `rtw/area/` | Live trip state (`~/.rtw/area.db`) behind the `area` command |
| Distance | `rtw/distance.py` | Great-circle distance calculator |
| Data | `rtw/data/` | YAML reference (carriers, continents, hubs, same cities, through flights, surcharges, NTP rates, rule spec) plus `fares.db` (filed fares). `through_flights.yaml` is reference only: no module loads it; the validator reads each segment's `via` (continents transited, Rule 3015 0) |
| Output | `rtw/output/` | Rich + plain text formatters |

## Domain Vocabulary

| Term | Meaning |
|------|---------|
| RTW | Round-the-world ticket (oneworld Explorer) |
| Rule 3015 | The oneworld Explorer fare rule (RWR2 Rule 3015) governing ticket construction |
| AONE3-6 | First class, 3 to 6 continents |
| DONE3-6 | Business class, 3 to 6 continents |
| IONE3 | Business class, 3 continents, offered from select markets only |
| LONE3-6 | Economy class, 3 to 6 continents |
| NTP | New Tier Points — BA frequent flyer earning metric |
| YQ | Carrier-imposed fuel/insurance surcharge |
| D-class | Booking code for DONE business fares on almost every carrier (Rule 3015 5(b)) |
| TC1 / TC2 / TC3 | IATA Tariff Conferences: Americas / Europe+Africa+Middle East / Asia+Pacific |
| SWP | South West Pacific, one of the six continents (with Asia it makes up TC3) |
| Surface sector | Travel between two airports that is not flown on the ticket (train, ferry, car or a change of airport). At the passenger's expense (4(g)); counts toward the 16 segments but not the per-continent flight limits (4(h)) |
| Stopover | City where traveler stays >24 hours |
| Transfer | Any change of flight at a point. Under 24 hours it is a transit, otherwise a stopover. The 4(f) limit of four international transfers from one country counts every international departure, stopover or not |
| Backtrack | Travelling back the way you came. Rule 3015 4(b) requires a continuous forward direction between TC1, TC2 and TC3; backtracking within a continent is allowed, except between Hawaii and the rest of North America |
| ExpertFlyer | Third-party tool for checking airline seat availability |
| GDS | Global Distribution System (Amadeus/Sabre) used by booking agents |

## Conventions

- **Invocation**: Always use `python3 -m rtw`, never `rtw` directly
- **Testing**: NEVER use mocks for API responses — tests use real data from `tests/fixtures/`. Mocks only for credentials and external service calls.
- **Test structure**: Test files mirror source: `rtw/cost.py` → `tests/test_cost.py`
- **Models**: All data models are Pydantic v2 BaseModel. Use `model_dump(mode="json")` for serialization.
- **YAML**: Itinerary files use YAML format. See `python3 -m rtw new` for template.
- **Credentials**: ExpertFlyer in system keyring (`python3 -m rtw login expertflyer`), SerpAPI via env var (`export SERPAPI_API_KEY=...`). Run `/rtw-init` to set up both.
- **Personal data**: the repo is public. Real trips stay in `private/` folders. `.githooks/` holds the PII guard: `pre-commit` and `commit-msg` run `.githooks/pii-scan`, which blocks emails, phone numbers, ticket numbers, labelled booking codes, GDS-style names, home paths, IP addresses and secrets, plus files that must stay local (anything under `private/`, `.local.md` state files, `.env`). Turn it on once per clone with `git config core.hooksPath .githooks`. Exact strings to block (names, booking codes, ticket numbers) go in `.git/info/pii-denylist`, shared by every worktree of the clone, or in a gitignored `.pii-denylist` (template: `.pii-denylist.example`). Never copy those strings into tracked files.
- **State files**: Search results saved to `~/.rtw/last_search.json` (read by `verify`). Live trips in `~/.rtw/area.db` (`area` command). Scrape cache in `~/.rtw/cache/`.
- **Rules engine**: Rules live in `rtw/rules/`, grouped by topic, and register with `@register_rule`. Rules return `RuleResult` with severity. Every `rule_reference` cites the filing's own paragraph id (`Rule 3015 4(h)`, `Rule 3015 4(c), 4(d)`); the two practice checks use `Practice: <source>` and may only WARN. Section-sign numbering must not appear anywhere; the traceability test rejects it.
- **Never invent fare rules**: the only authority is the oneworld Explorer Rule 3015 filing dated 27 FEB 2026 (`docs/first-party/oneworld-explorer-rule3015-2026-02-27.pdf`, text in the `.txt` beside it). `rtw/data/rule3015_2026.yaml` maps it clause by clause. A check that is not in the filing needs a first-party source and stays a WARNING or INFO, listed under `practical_checks` in the spec. `01-fare-rules.md` is a readable summary; where it differs, the filing wins.
- **Quality gate**: `uv run pytest tests/conformance -q` (120 tests, under a second, no network). `test_conformance.py` runs one small itinerary per case in `tests/conformance/cases/` against `expect_*.yaml`; every enforced clause has at least one valid and one violation case. `test_traceability.py` checks that the spec's clause text is verbatim from the filing, every rule cites a spec clause or a listed practice, the spec's clause-to-rule map matches the code, and no code, test or doc carries legacy citations or superseded wording. To add or change a rule: change the code, update the spec mapping, and add a valid and a violation case.
- **Continent assignments**: follow Rule 3015 0 and, for countries it does not name, the IATA sub-areas. Some are not obvious (Egypt = EU_ME, Guam = Asia, Russia split at the Urals). Data in `rtw/data/continents.yaml`, logic in `rtw/continents.py`.

## Reference Files

| File | Content |
|------|---------|
| `docs/first-party/oneworld-explorer-rule3015-2026-02-27.pdf` | The Rule 3015 filing (27 FEB 2026): the authority (`.txt` beside it is the text) |
| `rtw/data/rule3015_2026.yaml` | Machine-readable spec of the filing, used by the traceability tests |
| `docs/ARCHITECTURE.md` | Architecture overview |
| `01-fare-rules.md` | Readable summary of Rule 3015 (project root); the filing wins where they differ |
| `docs/kb-definitive-playbook-2026.md` | RTW trip optimization and booking strategies (also searchable with `kb`) |
| `docs/kb-ba-tier-points.md` | BA tier-point earning guidance (also searchable with `kb`) |
| `rtw/data/carriers.yaml` | 20 carrier entries: the 16 carriers named in Rule 3015 (eligible) plus HA, JQ, LA and S7 (not eligible); booking codes, affiliates, YQ, NTP method |
| `rtw/data/fares.db` | Filed base fares (cheapest per origin and fare basis); `fares.yaml` holds source-annotated overrides only |
| `rtw/data/continents.yaml` | Airport → continent/TC mappings |

## Slash Commands

**Domain workflow** (interactive, multi-step):

| Command | Description | Model |
|---------|-------------|-------|
| `/rtw-plan` | Plan an RTW trip interactively | opus |
| `/rtw-search` | Search for itinerary options | sonnet |
| `/rtw-analyze` | Run full analysis pipeline | sonnet |
| `/rtw-booking` | Generate phone booking script | sonnet |
| `/rtw-compare` | Compare fares across origin cities | sonnet |
| `/rtw-lookup` | Airport continent/TC lookup | haiku |

**Developer tools** (fast, non-interactive):

| Command | Description | Model |
|---------|-------------|-------|
| `/rtw-init` | First-time credential & environment setup | sonnet |
| `/rtw-verify` | Run tests + lint check | haiku |
| `/rtw-status` | Project status dashboard | haiku |
| `/rtw-setup` | Install dependencies & run smoke test | sonnet |
| `/rtw-help` | Command inventory + domain primer | haiku |
| `/rtw-build` | Full route-building workflow (check nonstop → build → validate → scan D-class → analyze) | opus |

**First time?** The session-start hook (`.claude/hooks/session-start.sh`, wired in `.claude/settings.json`) checks the environment (uv, .venv, SERPAPI_API_KEY, ExpertFlyer keyring entry, Playwright and its Chromium download). If anything is missing, run `/rtw-init` to set it up.

**Typical workflow**: `/rtw-plan` → `/rtw-search` → `python3 -m rtw verify` (booking-class availability) → `/rtw-analyze` → `/rtw-booking`

**Route building**: `/rtw-build` (interactive) or manually with `python3 -m rtw`: `check-nonstop` → `build` → `validate` → `scan-dates` → `analyze`
