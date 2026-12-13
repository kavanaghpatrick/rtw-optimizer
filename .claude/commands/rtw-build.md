---
description: Full route-building workflow — check nonstop service, build YAML, validate, scan D-class, analyze
allowed-tools: Bash, Read, Write, Edit
argument-hint: [route-string]
model: opus
---

Build, verify, and analyze an RTW route end-to-end from a route string: **$ARGUMENTS**

Expected route format: `OSL>LHR>SEA>LAX>HKG>LHR>OSL` (origin first, comma- or `>`-separated city codes, repeats allowed).

## Workflow

Walk the user through these steps interactively. Pause after each step to confirm before continuing. Do NOT silently proceed if a step surfaces problems — surface them and ask how to handle.

### Step 0 — Parse and confirm

1. Parse `$ARGUMENTS` into ordered city codes. If the user passed something like `OSL>LHR>SEA>LAX>HKG>LHR>OSL`, split on `>` (and tolerate `,` or whitespace). Validate each token is a 3-letter IATA code.
2. Show the user the parsed legs as a numbered list:
   ```
   1. OSL → LHR
   2. LHR → SEA
   3. SEA → LAX
   ...
   ```
3. Ask the user to confirm:
   - **Origin** (defaults to first city in the route)
   - **Ticket type** (default DONE4 — business, 4 continents)
   - **Departure date** (ISO format, e.g. 2026-09-15)
   - **Carrier per leg** (optional — if omitted, `rtw build` will try to infer; ask if they want to specify, e.g. `JL` for LHR-HND)
   - **Date range for D-class scan** (optional — `--from YYYY-MM-DD --to YYYY-MM-DD`; if omitted, skip Step 3)

If the user supplies carriers, build a `LHR-SEA:BA,SEA-LAX:AA,...` style string for use in steps 1 and 2.

### Step 1 — Verify nonstop service on each leg

For each leg, run `python3 -m rtw check-nonstop ORIGIN DEST CARRIER` (single-leg form). If carriers are known, prefer the batch form:

```bash
python3 -m rtw check-nonstop --route "OSL-LHR:BA,LHR-SEA:BA,SEA-LAX:AA,..."
```

- If `check-nonstop` reports **no nonstop service** on any leg, STOP and tell the user. Suggest alternatives: pick a different carrier, add a connection, or accept a stopover-with-transfer. Do not proceed to Step 2 until the user confirms.
- If any leg requires SerpAPI and `SERPAPI_API_KEY` is missing, surface the error and suggest `export SERPAPI_API_KEY=...`.

### Step 2 — Build the YAML itinerary

Pick a filename: default to `itineraries/<origin-lower>-<direction>-<n>city.yaml` (e.g. `itineraries/osl-eastbound-7city.yaml`). Confirm the path with the user, then run:

```bash
python3 -m rtw build \
  --route "OSL-LHR:BA,LHR-SEA:BA,..." \
  --origin OSL \
  --type DONE4 \
  --departure 2026-09-15 \
  --out itineraries/osl-eastbound-7city.yaml \
  --validate
```

`--validate` runs Rule 3015 inline. If the build reports validation errors (e.g. wrong continent count, backtracking, surface sector limits), STOP and show the user. Discuss whether to adjust the route, the ticket type, or accept a warning.

If `--validate` is silent or returns OK, run a standalone validation to be safe:

```bash
python3 -m rtw validate itineraries/osl-eastbound-7city.yaml
```

### Step 3 — D-class availability scan (optional)

Only if the user supplied date ranges. For each leg with a known carrier, run:

```bash
python3 -m rtw scan-dates ORIGIN DEST CARRIER --from 2026-09-01 --to 2026-09-30 --nonstop-only
```

Run legs sequentially (ExpertFlyer is rate-limited). If `expertflyer` credentials are missing, surface the error and suggest `python3 -m rtw login expertflyer`.

Summarize: for each leg, list the dates with confirmed D-class availability. If a leg has zero availability in the window, flag it loudly — the user may need to shift dates or rethink that leg.

### Step 4 — Full analysis

Run the full pipeline against the built YAML:

```bash
python3 -m rtw analyze itineraries/osl-eastbound-7city.yaml
```

This produces: Rule 3015 validation, base fare + YQ surcharge estimate, BA NTP earnings, and per-segment value rating.

Present the analysis output to the user with a brief summary:
- Total estimated cost (base + YQ)
- Total NTP earned
- Any segments with poor value rating (suggest reconsidering)
- Any validation warnings (not errors — those would have stopped Step 2)

### Final output

Tell the user:
- The YAML file path (absolute)
- The total cost and NTP
- Next suggested step (typically `/rtw-booking` to generate the phone script for an agent)

## Notes

- Always use `python3 -m rtw` (never plain `rtw`).
- If any step fails with a missing-credential error, point the user at `/rtw-init` for first-time setup.
- If the user already has an active trip in `~/.rtw/area.db` and the new route looks like an edit of it, ask whether they want to overwrite via `python3 -m rtw area new` or keep the existing trip and just generate a comparison YAML.
