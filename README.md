# RTW Optimizer

RTW Optimizer is a command-line tool for planning a oneworld Explorer ticket. That is a round-the-world ticket: one ticket at one price that takes you around the globe on the airlines of the oneworld alliance, such as British Airways, American, Cathay Pacific, Qantas, Qatar and Japan Airlines. The tool checks a planned trip against the ticket's fare rule (the conditions the airlines publish for the fare), estimates the price, estimates the British Airways tier points it earns, searches for routes that fit the rule, checks whether seats are open in the right booking class, and writes a script for booking the ticket by phone.

## What the fare rule asks for

The price depends on the cabin, the number of continents you visit and the city where you start. In the fare data that ships with the tool, a four-continent business ticket costs about $5,300 starting in Kathmandu and about $12,500 starting in Zurich. In return you have to follow the fare rule, [Rule 3015](docs/first-party/oneworld-explorer-rule3015-2026-02-27.pdf). Its main conditions are:

- Fly only on the 16 airlines the rule names, plus the regional partners it lists for them.
- Cross the Atlantic once and the Pacific once.
- Keep going in one direction around the world between the three regions airlines use for pricing: the Americas; Europe, the Middle East and Africa; and Asia with the South West Pacific. Doubling back inside a continent is allowed, except between Hawaii and the rest of North America.
- Finish where you started. In a few listed cases, such as two cities in the same country or one in the US and one in Canada, you may start and finish in different places. The gap between them counts as an overland segment.
- Use 3 to 16 segments in total (a segment is one flight, or one overland stretch between airports), with at most 4 flights inside any one continent, or 6 in North America.
- Make at least 2 stopovers (stays of more than 24 hours), and no more than 2 in the continent where you start.
- Begin the journey home from your last stopover within 12 months. Trips that start in the Americas also have a minimum: the last international flight must leave at least 10 days after the first.
- Book every flight in the booking class the fare requires. Airlines split each cabin into booking classes, letter codes with their own seat allowances. A business ticket needs class D on almost every flight, so an empty business cabin is not enough: class D has to be open.

There are more conditions. For example, you may not pass back through your starting city, you enter and leave most continents only once, you may fly the same route only once in each direction, and the US and Australia limit coast-to-coast flights. Others cover countries, ticket issuing and overland stretches. The `validate` command checks every condition that can be judged from the itinerary itself. The booking class is a matter of live seat data, which `verify` checks.

The ticket's name tells you what you bought: AONE is first class, DONE business and LONE economy, followed by the number of continents from 3 to 6. IONE3 is a three-continent business fare sold only in some markets. The rule counts six continents: Europe/Middle East (one continent), Africa, Asia, South West Pacific, North America and South America.

## Install

You need Python 3.11 or newer and [uv](https://docs.astral.sh/uv/), a Python package manager.

```bash
git clone https://github.com/kavanaghpatrick/rtw-optimizer.git
cd rtw-optimizer
uv sync
source .venv/bin/activate
python3 -m rtw --help
```

`uv sync` installs the tool and its test tools. The examples below run `python3 -m rtw` inside that environment. Without activating it, use `uv run python -m rtw` instead.

## Quick start

Start from a bundled template, check it against the rule, then run the full analysis:

```bash
python3 -m rtw new --template done4-eastbound > trip.yaml
python3 -m rtw validate trip.yaml
python3 -m rtw analyze trip.yaml
```

Part of what `analyze` prints for the template, in the plain-text layout that `--plain` gives (in a terminal the same lines appear in tables):

```
  Status:     PASS
  Ticket:     DONE4 (Business) from CAI
  Passengers: 1
  Segments:   9 flown, 0 surface + 1 unlisted surface = 10 total (max 16)
  Checks:     36/37 passed (31 rules)
  Violations: 0
  Warnings:   1

--- Issues ---

  1. [WARNING] Same-City Resolution  (Rule 3015 4(h))
     Same-city airport change NRT->HND is a surface sector: it uses one of the 16 segments.
     Fix: Fly into and out of the same airport (NRT or HND) to save a segment.
  ...
  Base Fare:       $7,924.00
  Total YQ:        $1,352.00
  Per Person:      $9,276.00
```

The template passes, with one warning: it lands at Tokyo Narita and leaves from Tokyo Haneda, and the rule counts that change of airport as a segment. Each finding names its source, usually a paragraph of the rule, and most come with a suggested fix. A violation makes the ticket invalid. A warning points out a risk or a cost but does not.

The base fare is the cheapest filed fare for that ticket from that starting city, taken from a fare table bundled with the tool. Real prices change, so treat it as an estimate. On top of it come the airlines' own surcharges (shown as YQ, often called fuel surcharges), which differ a lot between airlines: in the tool's data British Airways and Qantas add about $320 to $335 a flight, while Finnair and Japan Airlines add about $10 to $12. `cost --verbose` also lists the five cheapest starting cities for the same ticket, and a reference table of typical surcharge totals for five common issuing airlines (the same figures for every trip).

A typical planning session searches for routes, checks seats, and then analyzes and books the one you pick:

```bash
python3 -m rtw search --cities LHR,NRT,JFK --origin SYD --type DONE4 \
  --from 2027-03-01 --to 2027-04-15
python3 -m rtw verify                          # needs ExpertFlyer
python3 -m rtw search --cities LHR,NRT,JFK --origin SYD --type DONE4 \
  --from 2027-03-01 --to 2027-04-15 --export 1 > trip.yaml
python3 -m rtw analyze trip.yaml
python3 -m rtw booking trip.yaml
```

## Commands

Commands that read an itinerary take the file as their argument, and most accept `--json` or `--plain` to change the output. Run `python3 -m rtw <command> --help` for every option.

| Command | What it does |
|---------|--------------|
| `validate FILE` | Checks an itinerary against the fare rule (31 rules). |
| `analyze FILE` | Runs `validate`, `cost`, `ntp` and `value` in one go. |
| `cost FILE` | Estimates the base fare plus surcharges. `--verbose` adds the cheapest starting cities and typical surcharges by issuing airline. |
| `ntp FILE` | Estimates the British Airways tier points (NTP, short for New Tier Points) each flight earns. Tier points decide your status level in BA's loyalty programme. Flights sold under BA, American or Iberia flight numbers earn by their share of what you paid; other airlines earn a percentage of the distance flown. |
| `value FILE` | Estimates what each flight would cost as a one-way business ticket, using distance as a rough guide, and rates it Excellent, Good, Moderate or Low. |
| `booking FILE` | Writes a phone script for booking the ticket, segment by segment with fallback classes, plus the commands a travel agent types into the Amadeus booking system to price it. |
| `show FILE` | Prints an itinerary's segments. |
| `new --template NAME` | Prints a starting itinerary: `done4-eastbound` or `done5-eastbound`. |
| `build --route ROUTE` | Turns a route such as `LAX-HND:JL,HND-SYD:JL,SYD-DOH:QR,DOH-LAX:QR` into an itinerary file (`--out`), and can validate it (`--validate`) and estimate tier points (`--ntp`). |
| `continent CODES...` | Shows the continent and pricing region (one of the three above) of airport codes. Some are not obvious: Cairo counts as Europe/Middle East and Guam as Asia. |
| `search` | Builds routes that pass the rule, starting at `--origin` and visiting the cities in `--cities` between the dates `--from` and `--to`. It ranks them by whether Google Flights shows flights in your cabin (checked for the top three), by cost or by route quality (`--rank-by availability`, `cost` or `quality`), and can write one out as an itinerary (`--export N`). `--skip-availability` skips the live flight check. |
| `verify` | Checks open seats in the fare's booking class on each flight of the top three options from your last search, or the option numbers you give (`verify 2 5`). When that class is sold out it shows the lower classes the rule allows instead. Needs ExpertFlyer. |
| `scan-dates ORIGIN DEST CARRIER` | Scans a date range for class D seats on one route. Needs ExpertFlyer. |
| `check-nonstop` | Checks that an airline flies nonstop between two airports, for one route or a list. Needs SerpAPI. |
| `codeshare ORIGIN DEST DATE` | Lists every flight number sold on a route, including other airlines' numbers on the same plane, and shows which earns the most BA tier points. Needs ExpertFlyer, or rows you paste in with `--rows`. |
| `scrape prices FILE` | Looks up Google Flights prices for every flight in an itinerary. |
| `scrape availability FILE` | Looks up ExpertFlyer seat availability for every flight in an itinerary. |
| `kb` | Searches the bundled knowledge base of booking notes: surcharges, rebooking, codeshares, seat availability and how the code works. Try `kb search "fuel surcharge"`; `kb --help` lists the other ways to query it. |
| `area` | Keeps your trips, planned or booked, in a local database (`~/.rtw/area.db`) with one active at a time. You can add, move or remove segments and re-check the trip against the rule. |
| `login` | Stores, checks or clears your ExpertFlyer login in your computer's password store. |
| `config set-expertflyer` | Stores ExpertFlyer credentials without testing them. |
| `cache clear` | Clears cached flight lookups. |

## Itinerary format

An itinerary is a YAML file (plain text made of indented `name: value` lines) with the ticket and then the segments in order:

```yaml
ticket:
  type: DONE4            # business class, 4 continents
  origin: SYD
  plating_carrier: QF    # the airline that issues the ticket (optional)

segments:
  - from: SYD
    to: HKG
    carrier: CX
    date: 2027-03-01
    type: stopover       # you stay more than 24 hours

  - from: HKG
    to: LHR
    carrier: CX
    date: 2027-03-06
    type: stopover

  - from: LHR
    to: JFK
    carrier: BA
    date: 2027-03-12
    type: stopover

  - from: JFK
    to: LAX
    carrier: AA
    date: 2027-03-18
    departs: "08:00"     # local times are optional
    arrives: "11:30"
    arrival_day_offset: 0
    type: transit        # 24 hours or less, just changing planes

  - from: LAX
    to: SYD
    carrier: QF
    date: 2027-03-18
    departs: "22:30"
    type: final          # back where you started
```

The ticket needs `type` (the fare, such as `DONE4`) and `origin` (the starting airport). `cabin` is optional because the fare already sets it; if you give it, it must match. `plating_carrier` is the airline that issues the ticket. Any of the 16 airlines can, except Japan Transocean Air (NU). `passengers` (default 1) and `departure` (the date the trip starts) are optional.

Each segment needs `from` and `to` airport codes. The other fields are optional:

- `carrier` is the airline whose flight number you book.
- `operating_carrier` is the airline that actually flies it, for codeshares (one airline selling seats on another's flight). The rule allows some, such as a Qantas flight number on a Jetstar plane, and refuses others.
- `flight` is the flight number and `date` the departure date. Dates let the tool check the minimum and maximum stay.
- `departs` and `arrives` are local times (HH:MM), and `arrival_day_offset` says how many days after departure the flight lands: 0 the same day, 1 the next day, 2 two days later, or -1 the day before when crossing the date line eastbound. When the dates and times pin down a stay, the tool decides from them whether it is a stopover instead of trusting the `type` label.
- `via` lists the stops of a through flight (one flight number with a stop on the way), because the continents it passes through can count.
- `type` is `stopover` (more than 24 hours), `transit` (24 hours or less), `surface` (a stretch you travel overland at your own cost, which still counts as a segment) or `final` (the last arrival). Left out, it counts as `stopover`.

Segments also take free-text `notes` and a `booking_class` for the class a flight is actually booked in, which changes the tier points it earns.

## Optional services

Most commands work offline: `validate`, `analyze`, `cost`, `ntp`, `value`, `booking`, `show`, `new`, `build`, `continent`, `kb`, `area` and `search --skip-availability`. Two outside services add live data.

| Service | What it adds | Setup |
|---------|--------------|-------|
| [SerpAPI](https://serpapi.com), a service that returns Google Flights results to programs | Flight prices and schedules for `search`, `scrape prices` and `check-nonstop` | `export SERPAPI_API_KEY=your_key` |
| [ExpertFlyer](https://www.expertflyer.com), a paid service that shows seats left in each booking class | Seat checks for `verify`, `scan-dates`, `codeshare`, `scrape availability` and `search --verify-dclass` | `playwright install chromium`, then `python3 -m rtw login expertflyer` |

Without a SerpAPI key, `search` and `scrape prices` fall back to free ways of reading Google Flights, which are less reliable, and `check-nonstop` does not work. The tool reads ExpertFlyer by driving a hidden copy of the Chrome browser through Playwright, a browser-automation library, so that browser has to be installed first. `login expertflyer` then asks for your email and password, keeps them in your computer's password store (Keychain on a Mac) and tests the login.

## Using with Claude Code

Open the cloned folder in [Claude Code](https://claude.com/claude-code). The twelve slash commands in `.claude/commands` and a session-start environment check load automatically. The main commands are:

| Command | What it does |
|---------|--------------|
| `/rtw-plan` | Plans a trip with you step by step and saves a valid itinerary. |
| `/rtw-search` | Finds route options. |
| `/rtw-build` | Checks nonstop service, builds the itinerary, validates it, scans for class D seats and analyzes it. |
| `/rtw-analyze` | Runs the full analysis. |
| `/rtw-booking` | Writes the phone booking script. |
| `/rtw-compare` | Compares fares across starting cities. |
| `/rtw-init` | Walks you through setting up the SerpAPI key and the ExpertFlyer login. |
| `/rtw-help` | Lists the tool's commands and explains the main terms. |

When a session starts, the check reports anything missing (uv, the environment, the SerpAPI key, the ExpertFlyer login and the Playwright browser) with the command that fixes it.

## Tests

```bash
uv run pytest                            # full test suite
uv run pytest tests/conformance -q       # fare-rule conformance tests: under a second, no network
uv run pytest -m "not slow" -x           # skip slow tests, stop at the first failure
```

The validator runs 31 rules, kept in `rtw/rules/` and grouped by topic. Each reports a pass or fail with a severity (violation, warning or info), and only a failed violation makes an itinerary invalid. Every rule cites the paragraph of Rule 3015 it enforces, except two checks that come from other published sources rather than the rule (American's conditions of carriage and oneworld's own FAQ). These can only warn.

The filed text of the rule in `docs/first-party/` is the only authority. `rtw/data/rule3015_2026.yaml` maps each clause of it to the rules that enforce it, and the conformance tests check that map: every enforced clause has a passing and a failing example itinerary, and that file, the code and the docs agree. [01-fare-rules.md](01-fare-rules.md) is a readable summary of the rule, and `CLAUDE.md` describes the modules and project conventions.

## License

PolyForm Strict 1.0.0. See [LICENSE.md](LICENSE.md).

You may use this software for any noncommercial purpose, such as personal trip planning, study or a hobby, and noncommercial organisations such as charities, schools and public research bodies may use it too. You may not share copies of it, change it, or build other works on it, such as a website or app that includes it. For any other use, ask for permission first. The software comes as is, with no warranty.
