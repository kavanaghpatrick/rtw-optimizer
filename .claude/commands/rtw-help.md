---
description: Command inventory + domain primer
allowed-tools: Bash
model: haiku
---

Show a concise inventory of all `rtw` CLI commands plus a domain vocabulary primer. Aimed at someone new to the codebase or returning after a break.

## Steps

### 1. Dump the CLI command list

```bash
python3 -m rtw --help 2>&1
```

Capture the command table for inclusion in output.

### 2. Dump the area subcommand list (live trip state)

```bash
python3 -m rtw area --help 2>&1 | tail -20
```

## Output Format

```
RTW Optimizer -- Quick Reference
================================

CLI COMMANDS
------------
<output from `python3 -m rtw --help` Commands table>

LIVE TRIP STATE (rtw area ...)
------------------------------
<output from `python3 -m rtw area --help` Commands table>

DOMAIN VOCABULARY
-----------------
RTW         Round-the-world ticket (oneworld Explorer)
Rule 3015   IATA fare rule governing RTW ticket construction
DONE4       Business class, 4 continents (most common premium RTW)
DONE3       Business class, 3 continents
AONE4/3     First class, 4 or 3 continents
LONE4/3     Economy class, 4 or 3 continents
NTP         New Tier Points (BA frequent flyer earning)
YQ          Carrier-imposed fuel/insurance surcharge
D-class     Booking class for oneworld Explorer fares (must verify availability)
TC1/2/3     IATA Tariff Conferences: Americas / Europe+Africa+ME / Asia+Pacific
SWP         South West Pacific sub-area within TC3
Surface     Overland segment (not flown, counts toward routing not fare)
Stopover    City visited >24 hours
Transfer    Connection <24 hours
Backtrack   Returning to a previously visited TC (restricted by Rule 3015)
GDS         Global Distribution System (Amadeus/Sabre) -- what booking agents use
ExpertFlyer Third-party tool for checking D-class seat availability

TYPICAL WORKFLOW
----------------
  /rtw-plan      ->  interactive trip planning
  /rtw-search    ->  find route options across origins
  /rtw-verify    ->  run tests + lint (dev)
  /rtw-analyze   ->  validate + cost + NTP + value
  /rtw-booking   ->  generate phone script + GDS commands

KEY FILES
---------
  01-fare-rules.md              authoritative Rule 3015 source
  12-rtw-optimization-guide.md  trip optimization strategies
  docs/ARCHITECTURE.md          full architecture docs
  rtw/data/carriers.yaml        oneworld carrier list
  rtw/data/fares.yaml           base fare table
  ~/.rtw/area.db                SQLite store for active live trips
```

Keep it terse. The user is scanning, not reading.
