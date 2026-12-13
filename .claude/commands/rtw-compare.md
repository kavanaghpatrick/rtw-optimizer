---
description: Compare fares across origin cities
allowed-tools: Bash, Read, Write
argument-hint: [origins and ticket type, e.g. "LHR,SYD,JFK DONE4"]
model: sonnet
---

Compare RTW base fares across multiple origin cities. The user invoked `/rtw-compare` with: `$ARGUMENTS`.

## Argument parsing

Parse `$ARGUMENTS` for:
- **origins** — 2+ comma-separated IATA codes (e.g. `LHR,SYD,JFK,OSL`)
- **ticket type** — a fare basis: AONE3-6, DONE3-6, IONE3 or LONE3-6 (default DONE4). Not every origin files every fare (IONE3 only in select markets).

If origins are missing or only one is given, ask the user for at least 2 origins to compare.

## Strategy

The `rtw cost` CLI takes a full itinerary YAML, not a bare origin. To produce a fair comparison, generate a **minimal canonical itinerary** for each origin and run `cost` on each.

For each origin:

1. Pick a reference route hitting enough continents for the ticket type. Sensible defaults:
   - DONE4 / AONE4 / LONE4 — origin → NRT → LAX → JFK → LHR → origin (skip the origin's own continent if it's already covered)
   - DONE3 / AONE3 / LONE3 — origin → NRT → LAX → origin (or equivalent 3-continent loop)
2. Generate the itinerary YAML. Easiest: use `python3 -m rtw new --template done4-eastbound` (or matching template) as a starting point, then swap the origin/route.
3. Run `python3 -m rtw cost <tempfile.yaml> --json` for machine-readable output. (`python3 -m rtw cost <file> --verbose` also prints the five cheapest origins in `fares.db` for that ticket type.)
4. Parse the JSON for: base fare, YQ surcharges, total.

Use `mktemp` for temp YAMLs and clean up after.

## Output

Present a single table comparing origins:

| Origin | Base fare | YQ surcharges | Total | Notes |
|--------|-----------|---------------|-------|-------|
| LHR    | ...       | ...           | ...   | UK APD applies post-Apr 2026 |
| SYD    | ...       | ...           | ...   | |
| ...    |           |               |       | |

After the table:

1. Highlight the cheapest and most expensive origins and the spread.
2. Call out any non-fare factors:
   - **UK origins (LHR, LCY, etc.)** — UK APD increased April 1 2026; flag the surcharge.
   - **Tax-friendly origins** — Asian / Middle Eastern origins typically have lower taxes than EU.
   - **Surcharge variability** — YQ swings by carrier; the same route from different origins may use different first carriers.
3. Remind the user that this compares **base fares only** — actual bookable inventory varies. Run `/rtw-search` per origin to see real options.

## Error handling

- If `FareLookupError` for an origin, skip it and note: "No filed fare for <origin>/<type> in `rtw/data/fares.db`".
- If `rtw new` doesn't have a template matching the ticket type, ask the user to provide a reference itinerary file.
