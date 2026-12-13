---
description: Run full analysis pipeline
allowed-tools: Bash, Read
argument-hint: [itinerary.yaml path, or omit to use active trip]
model: sonnet
---

Run the full RTW analysis pipeline (validate + cost + NTP + value) on an itinerary. The user invoked `/rtw-analyze` with: `$ARGUMENTS`.

## Resolve target

1. If `$ARGUMENTS` is a path to an existing YAML file, use it.
2. If `$ARGUMENTS` is empty:
   - Check whether a live trip exists by running `python3 -m rtw area show` (silently). If it succeeds, ask: "Analyze the active live trip, or point me at a YAML file?"
   - If the user picks the active trip, export it to a temp YAML first (the `analyze` command needs a file). If no `area` export-to-yaml exists, fall back to listing recent YAMLs in `itineraries/` and asking which one.
3. If `$ARGUMENTS` looks like an itinerary slug (no `.yaml`, no `/`), try `itineraries/<arg>.yaml`.

If the file doesn't exist, list `itineraries/*.yaml` and ask the user to pick.

## Run analysis

```bash
python3 -m rtw analyze <FILE>
```

The CLI runs the full pipeline and prints Rich-formatted output covering:
- **Validate** — Rule 3015 violations and warnings, each citing its paragraph (e.g. `Rule 3015 4(h)`)
- **Cost** — base fare + YQ surcharges per segment, total
- **NTP** — BA New Tier Points earnings estimate
- **Value** — per-segment cost-per-mile rating

Let the CLI's output stand on its own. After it finishes, add a brief plain-English summary:

1. Headline number — total ticket cost incl. surcharges.
2. Validation status — pass / warnings / errors.
3. NTP earned.
4. Any segment flagged as poor value (worth dropping or re-routing).
5. Recommended next step:
   - Errors → fix the itinerary and re-run.
   - Pass with warnings → consider `python3 -m rtw verify` to check booking-class availability.
   - Ready to book → `/rtw-booking <FILE>` for the phone agent script.

## Conventions

- Always invoke as `python3 -m rtw`, never bare `rtw`.
- Don't re-implement what the CLI already shows — quote its numbers, don't recompute them.
- If `analyze` raises a `FareLookupError`, no fare is filed for that origin/type in `rtw/data/fares.db`; tell the user, and note a verified quote can be added as a sourced override in `rtw/data/fares.yaml`.
