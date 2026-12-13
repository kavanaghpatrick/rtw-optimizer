---
description: Install dependencies & run smoke test
allowed-tools: Bash
model: sonnet
---

Install all Python dependencies and run a smoke test to confirm the install works end-to-end.

## Steps

### 1. Sync dependencies via uv

```bash
uv sync 2>&1 | tail -20
```

Watch for errors. `uv sync` will create `.venv` if missing and install everything from `pyproject.toml` / `uv.lock`.

### 2. Smoke test: airport lookup (no external deps)

```bash
python3 -m rtw continent LAX 2>&1
```

Expect a Rich table showing LAX with continent `NA` (North America), tariff conference `TC1`. If this fails, the `airportsdata` package or the `rtw` module import is broken.

### 3. Smoke test: validate a real itinerary

```bash
ls itineraries/lax-westbound-v1-direct.yaml 2>&1 && python3 -m rtw validate itineraries/lax-westbound-v1-direct.yaml 2>&1 | tail -30
```

If the file doesn't exist, fall back to any other yaml under `itineraries/`:

```bash
ls itineraries/*.yaml | head -1 | xargs -I{} python3 -m rtw validate {} 2>&1 | tail -30
```

Expect a validation result -- either "PASSED" or a list of rule violations. Either is fine for the smoke test; we're just confirming the validator runs end-to-end without import errors or crashes.

## Output Format

```
RTW Setup
=========

[1/3] uv sync
  <result -- "Resolved N packages" / "Audited N packages" / errors>

[2/3] Smoke test: airport lookup
  <PASS / FAIL with error>

[3/3] Smoke test: validate itinerary
  <PASS / FAIL with error>  (validator ran on <filename>; result: <PASSED/FAILED>)
```

If everything passes, end with: "Setup complete. Run `/rtw-init` next to configure API keys + ExpertFlyer credentials."

If anything fails, surface the exact error -- do NOT attempt to fix it. Tell the user what the failure suggests (missing system dep, bad lockfile, etc).
