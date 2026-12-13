---
description: Search for itinerary options
allowed-tools: Bash, Read
argument-hint: [origin and cities, e.g. "LHR NRT,JFK,LAX,SYD DONE4"]
model: sonnet
---

Wrap `python3 -m rtw search` and present results clearly. The user invoked `/rtw-search` with: `$ARGUMENTS`.

## Argument parsing

`$ARGUMENTS` is freeform. Parse what you can; ask for missing required pieces in ONE follow-up question.

Required inputs:
- **origin** — single 3-letter IATA code (e.g. LHR, SYD, JFK)
- **cities** — comma-separated 3-letter IATA codes to visit, 3 to 8 (they should cover enough continents for the ticket type; the validator decides)
- **date window** — `--from` / `--to` (YYYY-MM-DD); the search refuses to run without both

Optional inputs (with defaults):
- **ticket type** — the fare basis: DONE4 (default), DONE3-6, IONE3, AONE3-6, LONE3-6. The cabin follows from it (DONE/IONE business, AONE first, LONE economy), so don't pass `--cabin`; a cabin that conflicts with the fare is rejected.
- **top N** — default 10
- **nonstop only** — flag

## Run the search

```bash
python3 -m rtw search \
  --origin <ORIGIN> \
  --cities <CITY1,CITY2,...> \
  --type <TYPE> \
  --from <YYYY-MM-DD> \
  --to <YYYY-MM-DD> \
  --top 10
```

Add `--nonstop` if requested.

If the user explicitly mentioned ExpertFlyer / D-class / availability, add `--verify-dclass` (it checks the fare's own booking class, D for DONE fares, and the lower classes Rule 3015 5(b) allows when that is sold out).

Every option shown has already passed the Rule 3015 validator with no violations.

## Output

Let the CLI print its own Rich table — it's already formatted nicely. After it finishes:

1. Summarize the top 3 options in 1 line each (origin → cities → segments → est. cost).
2. Point out anything notable: warnings, low-availability carriers, surface sectors required, etc.
3. Offer the next step:
   - the same search command plus `--export <N> > itineraries/<slug>.yaml` to save one
   - `/rtw-analyze <file>` to deep-dive a saved option
   - `/rtw-plan` for interactive multi-turn planning

## Error handling

- Empty results → no generated route passed the validator. Suggest adding or swapping cities (too few continents for the fare is a common cause), widening dates, or relaxing `--nonstop`.
- Invalid IATA code → list the offending code and ask for a correction.
- Missing origin/cities → ask once, then re-run.

Results are saved to `~/.rtw/last_search.json`, which `python3 -m rtw verify` reads.
