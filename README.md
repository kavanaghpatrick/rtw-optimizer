# RTW Optimizer

A CLI tool for optimizing [oneworld Explorer](https://www.oneworld.com/flights/round-the-world-fares) round-the-world tickets. Validates itineraries against the oneworld Explorer fare rule (Rule 3015, filing dated 27 FEB 2026), estimates costs + surcharges, calculates BA NTP earnings, searches for optimal routes with live pricing, verifies booking-class seat availability, and generates phone booking scripts.

## Why This Exists

oneworld Explorer fares let you fly around the world on oneworld airlines for a flat fare based on continents visited. In the filed fare data the tool ships with (built 10 Feb 2026), a business class ticket covering 4 continents (DONE4) costs from about $5,300 (from Kathmandu) to about $12,500 (from Zurich); from New York it is about $12,200.

The catch: these tickets are governed by the oneworld Explorer fare rule, [Rule 3015](docs/first-party/oneworld-explorer-rule3015-2026-02-27.pdf), with limits on direction of travel, ocean crossings, backtracking, carriers, ticket stock, segments per continent, stopovers and more. Building a valid itinerary by hand means juggling all of these while checking seat availability across a dozen airlines. This tool automates all of that.

## Quick Start

```bash
git clone https://github.com/kavanaghpatrick/rtw-optimizer.git
cd rtw-optimizer
uv sync                        # Requires Python 3.11+ and uv
python3 -m rtw --help          # Show all commands
uv run pytest -x -q            # Run test suite (about 2,200 tests)
```

**Optional API keys** for advanced features:

| Service | What For | Setup |
|---------|----------|-------|
| [SerpAPI](https://serpapi.com) | Live Google Flights pricing | `export SERPAPI_API_KEY=your_key` |
| [ExpertFlyer](https://www.expertflyer.com) | D-class seat availability | `python3 -m rtw login expertflyer` + `uv run playwright install chromium` |

Without these, validate/cost/NTP/value/booking work fully. Search works without live pricing. Verify and scan-dates require ExpertFlyer.

## Usage

The typical workflow: **search** for routes, **verify** booking-class availability, **analyze** costs, then **book**.

```bash
# Search for routes visiting specific cities
python3 -m rtw search --cities LHR,NRT,JFK --origin SYD --type DONE4

# Validate an itinerary against Rule 3015 (30 checks)
python3 -m rtw validate itinerary.yaml

# Full analysis: validate + cost + NTP + value
python3 -m rtw analyze itinerary.yaml

# Build a YAML itinerary from a route string
python3 -m rtw build --route "LAX-HND:JL,HND-SYD:JL,SYD-DOH:QR,DOH-LAX:QR" \
  --origin LAX --type DONE4 --departure 2026-04-01 --validate --ntp

# Verify booking-class seat availability for the last search (needs ExpertFlyer)
python3 -m rtw verify

# Generate phone booking script with GDS commands
python3 -m rtw booking itinerary.yaml
```

### All Commands

| Command | Purpose |
|---------|---------|
| `search` | Find valid RTW routes, score and rank them, optionally with live pricing |
| `validate` | Check itinerary against Rule 3015 (30 checks: direction, oceans, segments, stopovers, carriers, ticket stock, geography, stay limits, etc.) |
| `analyze` | Full pipeline: validate + cost + NTP + value |
| `cost` | Estimate base fare + YQ surcharges per segment |
| `ntp` | Calculate BA New Tier Points earnings |
| `value` | Per-segment value rating (cost vs distance) |
| `booking` | Generate phone script + GDS commands for the AA RTW desk |
| `build` | Generate YAML itinerary from a route string |
| `verify` | Booking-class availability check via ExpertFlyer (D for DONE fares, with the lower classes Rule 3015 5(b) allows) |
| `scan-dates` | Scan date range for D-class availability |
| `check-nonstop` | Verify nonstop service exists on a city-pair |
| `continent` | Airport to continent/tariff conference lookup |
| `show` | Pretty-print itinerary segments |
| `new` | Output blank YAML itinerary template |
| `codeshare` | Find higher-earning codeshare flight numbers for a leg (BA tier points) |
| `kb` | Search the bundled travel knowledge base |
| `area` | Keep and validate the live state of a booked trip |

Run `python3 -m rtw <command> --help` for full options on any command.

## Itinerary Format

Itineraries are YAML files:

```yaml
ticket:
  type: DONE4          # Fare basis: AONE/DONE/LONE + 3-6 continents, or IONE3
  cabin: business      # Optional; must match the fare (A first, D/I business, L economy)
  origin: SYD

segments:
  - from: SYD
    to: HKG
    carrier: CX        # IATA airline code (oneworld member)
    type: stopover      # stopover (>24h), transit (<=24h), surface (not flown), or final

  - from: HKG
    to: LHR
    carrier: CX
    type: stopover

  - from: LHR
    to: JFK
    carrier: BA
    type: stopover

  - from: JFK
    to: LAX
    carrier: AA
    type: transit

  - from: LAX
    to: SYD
    carrier: QF
    type: final
```

Segments also support `operating_carrier` for codeshares (e.g., QF-marketed, JQ-operated), `flight`, `via` for through flights, and `date` for the minimum and maximum stay checks. The ticket takes an optional `plating_carrier`, checked against the Rule 3015 15 ticket-stock list.

## Fares and Carriers

Ticket types follow the pattern `{class}{continents}`: **AONE** (First), **DONE** (Business), **LONE** (Economy), each with 3-6 continents, plus **IONE3** (Business, 3 continents, select markets only). Fares vary a lot by origin: in the bundled fare data a DONE4 is about $5,300 from Kathmandu and about $12,200 from New York. Run `python3 -m rtw cost itinerary.yaml --verbose` to see the five cheapest origins for that ticket type.

**Carriers**: the 16 named in Rule 3015: AA, AS, AT, AY, BA, CX, FJ, IB, JL, MH, NU, QF, QR, RJ, UL, WY, plus their listed affiliates (e.g. American Eagle, Iberia Express, QantasLink). Jetstar (JQ) and Alliance Airlines (QQ) are allowed only on QF flight numbers. Hawaiian (HA) is not named in the 2026 filing, so Hawaiian-operated flights fail the carrier check under either code: HA flight numbers, and the AS flight numbers Hawaiian flights are now sold under (an AS flight operated by Hawaiian is a codeshare 4(j) does not permit). Tickets must be issued on the stock of one of the 15 listed carriers (NU is not on that list).

**YQ surcharges** vary a lot by carrier. In the tool's data (`rtw/data/carriers.yaml`, `rtw/data/surcharges.yaml`) BA and QF are about $320-335 a segment, while AY and JL are about $10-12. Choosing low-YQ carriers can save thousands on a multi-segment ticket.

## Using with Claude Code

This project is a [Claude Code](https://claude.ai/claude-code) plugin with 12 slash commands:

```bash
claude plugin add github:kavanaghpatrick/rtw-optimizer
```

Key commands: `/rtw-plan` (interactive trip planner), `/rtw-search` (find routes), `/rtw-build` (build + verify + analyze), `/rtw-analyze` (full pipeline), `/rtw-booking` (phone script). Run `/rtw-help` for the full list.

A `SessionStart` hook auto-checks your environment on each session. Run `/rtw-init` for first-time credential setup.

## Development

```bash
uv run pytest                          # All tests (about 2,200)
uv run pytest tests/conformance -q     # Rule 3015 conformance + traceability (under 1 s)
uv run pytest tests/test_cost.py -x    # Single file, stop on failure
ruff check rtw/ tests/                 # Lint
```

The validator runs 30 rules from 11 modules in `rtw/rules/`. Each rule returns a `RuleResult` that passes or fails with a severity (VIOLATION, WARNING or INFO); only a failed VIOLATION makes the itinerary invalid. Each rule cites the paragraph of the Rule 3015 filing it enforces (e.g. `Rule 3015 4(h)`); the two practice checks cite a first-party booking source instead and can only warn. The filing dated 27 FEB 2026 in `docs/first-party/` is the only authority; `rtw/data/rule3015_2026.yaml` maps every clause to the rules that enforce it, and `tests/conformance/` checks both directions (a valid and a violation itinerary for every enforced clause, and that spec, code and docs agree). [01-fare-rules.md](01-fare-rules.md) is a readable summary. See `CLAUDE.md` for the module map and project conventions.

## License

PolyForm Strict 1.0.0. See [LICENSE.md](LICENSE.md).

You may run this software for personal, non-commercial purposes only. You may not redistribute it, modify it, or build other works on it, including websites, apps or hosted services, whether free or paid. For any other use, ask for permission first.
