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
Rule 3015   oneworld Explorer fare rule (filing dated 27 FEB 2026)
DONE3-6     Business class, 3 to 6 continents (DONE4 is the most common)
IONE3       Business class, 3 continents, select markets only
AONE3-6     First class, 3 to 6 continents
LONE3-6     Economy class, 3 to 6 continents
NTP         New Tier Points (BA frequent flyer earning)
YQ          Carrier-imposed fuel/insurance surcharge
D-class     Booking code for DONE business fares (Rule 3015 5(b)); verify availability
TC1/2/3     IATA Tariff Conferences: Americas / Europe+Africa+ME / Asia+Pacific
SWP         South West Pacific, one of the six continents (with Asia = TC3)
Surface     Not flown on the ticket (train, ferry, airport change); counts toward the 16 segments
Stopover    City visited >24 hours
Transit     Connection <24 hours
Transfer    Any change of flight (transit or stopover); 4(f) caps international
            transfers from one country at 4, counting every international departure
Backtrack   Going back the way you came; Rule 3015 4(b) requires forward travel TC1-TC2-TC3
GDS         Global Distribution System (Amadeus/Sabre) -- what booking agents use
ExpertFlyer Third-party tool for checking booking-class seat availability

DEV CHECKS
----------
  /rtw-verify    ->  tests + lint
  uv run pytest tests/conformance -q  ->  Rule 3015 gate (under 1 s)

TYPICAL WORKFLOW
----------------
  /rtw-plan      ->  interactive trip planning
  /rtw-search    ->  find route options across origins
  rtw verify     ->  booking-class availability via ExpertFlyer
  /rtw-analyze   ->  validate + cost + NTP + value
  /rtw-booking   ->  generate phone script + GDS commands

KEY FILES
---------
  docs/first-party/oneworld-explorer-rule3015-2026-02-27.pdf
                                the Rule 3015 filing (the authority)
  rtw/data/rule3015_2026.yaml   the filing clause by clause, mapped to rules
  01-fare-rules.md              readable Rule 3015 summary
  docs/kb-definitive-playbook-2026.md
                                trip optimization strategies
  docs/ARCHITECTURE.md          architecture overview
  rtw/data/carriers.yaml        carriers, booking codes, affiliates
  rtw/data/fares.db             filed base fares
  ~/.rtw/area.db                SQLite store for active live trips
```

Keep it terse. The user is scanning, not reading.
