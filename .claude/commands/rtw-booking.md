---
description: Generate phone booking script
allowed-tools: Bash, Read
argument-hint: [itinerary.yaml path]
model: sonnet
---

Generate the phone-agent booking script + GDS commands for an itinerary. The user invoked `/rtw-booking` with: `$ARGUMENTS`.

## Resolve target

1. If `$ARGUMENTS` is a path to an existing YAML file, use it.
2. If `$ARGUMENTS` is a slug (e.g. `lhr-eastbound`), try `itineraries/<arg>.yaml`.
3. If `$ARGUMENTS` is empty, list `itineraries/*.yaml` and ask the user to pick.

If the path doesn't exist, surface a clear error and list candidates from `itineraries/`.

## Before generating the script

Run a quick validation pass first — there's no point handing the agent a script for an invalid itinerary:

```bash
python3 -m rtw validate <FILE> 2>&1 | head -30
```

If validation has **errors** (not warnings), stop and tell the user to fix before booking. If only warnings, mention them and proceed.

## Generate the script

```bash
python3 -m rtw booking <FILE>
```

This prints:
- A natural-language script the user can read to a BA / oneworld phone agent
- Two Amadeus entries: the RTW fare display (`FQD.../VRW/...`) and the forced RTW pricing entry (`FXP/S{N}RW/A-{fare basis}`)
- For each flight, the fare's booking class (Rule 3015 5(b): D for DONE fares on almost every carrier) and the lower classes the fare may drop to
- A closing checklist: plating carrier on the Rule 3015 15 stock list, the OSI YY OW RTW element and ticketing deadlines (5(a)), change terms (16(a)), and the endorsement (18(b))

## After running

1. Remind the user to verify booking-class availability first (`python3 -m rtw verify` against the same saved search) — booking a script for unavailable inventory wastes the agent's time.
2. Mention the BA Executive Club Gold Line / oneworld booking desk as the recommended channel.
3. If the itinerary has surface sectors, flag them — agents sometimes miss them and quote a flown-only fare.

## Conventions

- Always invoke as `python3 -m rtw`, never bare `rtw`.
- Do not edit the itinerary file — booking is read-only.
- Output the CLI's script verbatim; don't paraphrase the GDS commands (any change breaks the agent's paste).
