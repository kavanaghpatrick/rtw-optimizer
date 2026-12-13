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
- **cities** — comma-separated 3-letter IATA codes to visit (must hit enough continents for the ticket type)

Optional inputs (with defaults):
- **ticket type** — DONE4 (default), DONE3, AONE4, AONE3, LONE4, LONE3
- **cabin** — business (default), first, economy
- **date window** — `--from` / `--to` (YYYY-MM-DD)
- **top N** — default 10
- **nonstop only** — flag

## Run the search

```bash
python3 -m rtw search \
  --origin <ORIGIN> \
  --cities <CITY1,CITY2,...> \
  --type <TYPE> \
  --cabin <CABIN> \
  --top 10
```

Add `--from`/`--to` if dates were given. Add `--nonstop` if requested.

If the user explicitly mentioned ExpertFlyer / D-class / availability, add `--verify-dclass`.

## Output

Let the CLI print its own Rich table — it's already formatted nicely. After it finishes:

1. Summarize the top 3 options in 1 line each (origin → cities → segments → est. cost).
2. Point out anything notable: warnings, low-availability carriers, surface sectors required, etc.
3. Offer the next step:
   - `python3 -m rtw search ... --export <N> > itineraries/<slug>.yaml` to save one
   - `/rtw-analyze <file>` to deep-dive a saved option
   - `/rtw-plan` for interactive multi-turn planning

## Error handling

- Empty results → suggest widening dates, adding cities, or relaxing `--nonstop`.
- Invalid IATA code → list the offending code and ask for a correction.
- Missing origin/cities → ask once, then re-run.

Results are cached in `~/.rtw/last_search.json` so subsequent `verify` / `analyze` calls can reuse them.
