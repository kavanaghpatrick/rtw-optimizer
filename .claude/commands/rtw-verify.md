---
description: Run tests + lint check
allowed-tools: Bash
model: haiku
---

Run the fast test suite and lint check. Report pass/fail concisely.

## Steps

### 1. Run tests (skip slow/integration tests, stop on first failure)

```bash
uv run pytest -m "not slow" -x 2>&1 | tail -40
```

Capture the summary line (e.g. `===== 1180 passed, 12 deselected in 8.43s =====`).

### 2. Run ruff lint check

```bash
ruff check rtw/ tests/ 2>&1 | tail -20
```

Capture: either `All checks passed!` or the count of issues found.

## Output Format

Report concisely:

```
Tests:  PASS  (1180 passed, 12 deselected, 8.4s)
Ruff:   PASS  (all checks passed)
```

Or on failure:

```
Tests:  FAIL  (3 failed, 1177 passed)
        First failure: tests/test_cost.py::test_yq_lookup
        AssertionError: expected 850, got 0

Ruff:   FAIL  (4 issues)
        rtw/cli.py:142 E501 line too long (132 > 100)
        ...
```

Do NOT try to fix failures -- just report. The user will decide next steps.
