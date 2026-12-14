---
description: Run tests + lint check
allowed-tools: Bash
model: haiku
---

Run the Rule 3015 quality gate, the fast test suite and the lint check. Report pass/fail concisely.

## Steps

### 1. Rule 3015 quality gate (under a second, no network)

```bash
uv run pytest tests/conformance -q 2>&1 | tail -20
```

This runs one valid and one violation itinerary for every enforced clause of the 27 FEB 2026 filing, plus traceability checks: the spec (`rtw/data/rule3015_2026.yaml`) matches the filing word for word, every rule cites a spec clause, and no code or doc uses legacy citations or superseded wording. Capture the summary line.

### 2. Run tests (skip slow tests, stop on first failure)

```bash
uv run pytest -m "not slow" -x 2>&1 | tail -40
```

Capture the summary line (e.g. `===== 2190 passed, 6 deselected in 16.2s =====`).

### 3. Run ruff lint check

```bash
uv run ruff check rtw/ tests/ scripts/ 2>&1 | tail -20
uv run ruff format --check rtw/ tests/ scripts/ 2>&1 | tail -3
```

Capture: either `All checks passed!` or the count of issues found.

## Output Format

Report concisely:

```
Rule 3015: PASS  (120 passed)
Tests:     PASS  (2190 passed, 6 deselected, 16.2s)
Ruff:      PASS  (all checks passed)
```

Or on failure:

```
Rule 3015: FAIL  (1 failed, 119 passed)
           test_no_superseded_wording: docs/kb-example.md:12
Tests:     FAIL  (3 failed, 2187 passed)
           First failure: tests/test_cost.py::test_yq_lookup
           AssertionError: expected 850, got 0

Ruff:      FAIL  (4 issues)
           rtw/cli.py:142 E501 line too long (132 > 100)
        ...
```

Do NOT try to fix failures -- just report. The user will decide next steps.
