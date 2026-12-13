---
name: active-trip-context
description: This skill should be used when the user asks about "current trip", "active trip", "my itinerary", "what trip am I on", or any question that might refer to their live RTW booking. Runs `python3 -m rtw area show` to display the active trip from the live SQLite DB at ~/.rtw/area.db (PNR, segments, dates).
---

# Active Trip Context

Surface the user's live RTW trip state from `~/.rtw/area.db` so the session has accurate context about the current booking.

## When to invoke

Run this skill the first time in a session that the user references their trip, itinerary, or booking — for example:
- "what trip am I on?"
- "show me my current itinerary"
- "is X already in my trip?"
- "what's my next flight?"
- Any question whose answer depends on the live trip state (segments, PNR, dates).

## What to do

1. Run the active-trip view:
   ```bash
   python3 -m rtw area show
   ```
   This prints trip metadata (slug, PNR, ticket type, origin, departure) and the ordered list of segments with dates, carriers, and stopover/transfer status.

2. If `area show` reports "no active trip" or an empty database, also run:
   ```bash
   python3 -m rtw area list
   ```
   to confirm whether any trips exist (the user may need to `area switch` or `area new`).

3. If multiple trips exist (more than one row in `area list`, with `*` marking the active one), surface that fact so the user knows others are available.

4. Present the result back to the user concisely:
   - **Active trip**: slug + PNR (if booked) + ticket type
   - **Segment count**: e.g. "7 segments, OSL → LHR → ... → OSL"
   - **First and last date**: e.g. "departs 2026-09-15, returns 2026-11-20"
   - **Other trips on file**: list slugs if `area list` showed more than one
   - **Next step pointer**: if there are open validation warnings or missing dates, mention them; otherwise just acknowledge the trip is loaded.

5. Use this context to inform subsequent answers in the session. Do not re-run the skill repeatedly — once per session is enough unless the user explicitly edits the trip (via `area add`, `area rm`, `area move`).

## Notes

- The DB lives at `~/.rtw/area.db` (SQLite). It is the source of truth for the live trip; YAML files in `itineraries/` are scratch/comparison files.
- If `python3 -m rtw area show` errors out (e.g. DB missing, schema mismatch), report the error verbatim and suggest `python3 -m rtw area new <slug>` to create a fresh trip.
