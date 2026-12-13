---
description: Project status dashboard
allowed-tools: Bash
model: haiku
---

Show a status dashboard for the RTW project. The MOST IMPORTANT thing is the **active trip from `~/.rtw/area.db`** -- previous sessions have missed this and given the user out-of-date advice. Always lead with the active trip.

## Steps

### 1. CRITICAL: Show the active live trip FIRST

```bash
python3 -m rtw area show 2>&1
```

This reads from `~/.rtw/area.db` (SQLite) and prints the active trip's metadata (slug, PNR, origin, ticket type, cabin) and ordered segments. If no trip is active, it will say so -- report that explicitly.

Also list all trips so the user sees alternatives:

```bash
python3 -m rtw area list 2>&1
```

### 2. Git state

```bash
git branch --show-current && git status --short | wc -l | xargs -I{} echo "{} uncommitted file(s)" && git log --oneline -3
```

### 3. Test suite size

```bash
uv run pytest --collect-only -q 2>&1 | tail -3
```

(Just want the "N tests collected" line, no execution.)

## Output Format

```
RTW Project Status
==================

ACTIVE TRIP
-----------
<output from `rtw area show` -- include PNR if set>

If no active trip: "(no active trip -- run `rtw area new` to create one)"

OTHER TRIPS
-----------
<output from `rtw area list`>

GIT
---
Branch: <branch>
Uncommitted: <N> file(s)
Recent:
  <sha> <msg>
  <sha> <msg>
  <sha> <msg>

TESTS
-----
<N> tests collected
```

Keep it scannable -- no narrative prose. The active trip section is what the user cares about most; surface its PNR and segment count prominently.
