---
description: RTW validation rules engine and testing conventions
globs:
  - "rtw/rules/**"
  - "rtw/validator.py"
  - "tests/**"
---

# RTW Rules Engine & Testing

## Rules Engine Guidelines

- NEVER invent or guess fare rule constraints. All rules derive from oneworld Explorer Rule 3015 as filed 27 FEB 2026.
- Before modifying any rule, read the filing text `docs/first-party/oneworld-explorer-rule3015-2026-02-27.txt` and the spec `rtw/data/rule3015_2026.yaml` (clause text, clause-to-rule mapping, interpretations). `01-fare-rules.md` is a plain-language summary, not the authority.
- A rule's `rule_reference` is `Rule 3015 <paragraph id>` (e.g. `Rule 3015 4(h)`), or `Practice: <source>` for a WARNING/INFO check listed in the spec's `practical_checks`. `tests/conformance/test_traceability.py` checks the mapping, and each enforced clause needs a valid and a violation case under `tests/conformance/`.
- For optimization context, see `12-rtw-optimization-guide.md` (project root).
- Each rule is a class registered with `@register_rule` (`rtw/rules/base.py`), with a `rule_id`, `rule_name`, `rule_reference` and a `check(itinerary, context)` method. Rules are grouped by topic into modules under `rtw/rules/` (`segments.py`, `carriers.py`, `direction.py`, etc.), several rules per file.
- `check` returns a list of `RuleResult`, one or more per rule (some rules report one result per continent or per segment). Severity is `VIOLATION` (the ticket breaks Rule 3015 and fails validation), `WARNING` (a practical booking problem; the ticket is still valid) or `INFO` (informational), from `rtw.models.Severity`.
- The validator (`rtw/validator.py`) builds a `ValidationContext` then calls each rule. Rules do NOT call each other.
- Continent assignments use `rtw/continents.py` overrides (e.g., Egypt = EU_ME, Guam = Asia). Never hardcode continent for an airport.
- Test rule changes with: `uv run pytest tests/test_rules/ -x`

## Testing Conventions

- NEVER use mocks for API responses or domain logic. Tests use real data from `tests/fixtures/`.
- Mocks are ONLY acceptable for: system keyring access, ExpertFlyer HTTP sessions, and external service credentials.
- Test files mirror source structure: `rtw/cost.py` → `tests/test_cost.py`, `rtw/rules/segments.py` → `tests/test_rules/test_segments.py`
- Use `pytest.approx()` for floating-point comparisons (costs, distances, percentages).
- Fixtures live in `tests/fixtures/` as YAML files. Load them with `Path(__file__).parent / "fixtures" / "name.yaml"`.
- Mark slow tests with `@pytest.mark.slow`, integration tests with `@pytest.mark.integration`.
- Run focused: `uv run pytest tests/test_cost.py -x` (one file, stop on first failure).
- Run fast: `uv run pytest -m "not slow and not integration" -x`
- All models are Pydantic v2 — test serialization with `model_dump(mode="json")` and `model_validate(data)`.
