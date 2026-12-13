"""Conformance suite: one small itinerary per Rule 3015 (27 FEB 2026) clause case.

Each lane of work keeps its expectations in ``expect_<lane>.yaml`` next to this
file, and its itineraries under ``cases/<lane>/``. An expectation looks like:

    - case: cases/L4/asia-four-flights-plus-airport-change.yaml
      clause: "4(h)"            # paragraph id as printed in the 2026 filing
      expect: valid             # valid = no VIOLATION at all
      note: surface sectors do not count toward per-continent flight limits

    - case: cases/L4/asia-five-flights.yaml
      clause: "4(h)"
      expect: violation
      rule_ids: [per_continent_limit]   # exactly the rules that must report a VIOLATION
      warnings: []                      # optional: rule_ids that must report a WARNING
      continent_count: 4                # optional: continents counted for the fare

Run one lane:  uv run pytest tests/conformance -q -k L4
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from rtw.models import Itinerary, Severity
from rtw.validator import Validator, build_context

HERE = Path(__file__).parent
CLAUSE_ID = r"^(0|[4-9]|1[0-9]|2[0-6])(\([a-z]\))?$"


def _load_expectations() -> list[tuple[str, dict]]:
    items: list[tuple[str, dict]] = []
    for path in sorted(HERE.glob("expect_*.yaml")):
        lane = path.stem.removeprefix("expect_")
        for entry in yaml.safe_load(path.read_text()) or []:
            items.append((lane, entry))
    return items


EXPECTATIONS = _load_expectations()


def _case_id(item: tuple[str, dict]) -> str:
    lane, entry = item
    return f"{lane}:{Path(entry['case']).stem}"


@pytest.mark.parametrize("item", EXPECTATIONS, ids=[_case_id(i) for i in EXPECTATIONS])
def test_case(item: tuple[str, dict]) -> None:
    import re

    _lane, entry = item
    assert re.match(CLAUSE_ID, str(entry["clause"])), f"bad clause id {entry['clause']!r}"
    assert entry["expect"] in ("valid", "violation")

    itinerary = Itinerary(**yaml.safe_load((HERE / entry["case"]).read_text()))
    report = Validator().validate(itinerary)

    violated = sorted({r.rule_id for r in report.violations})
    if entry["expect"] == "valid":
        assert violated == [], f"expected a valid ticket, got violations {violated}: " + "; ".join(
            r.message for r in report.violations
        )
    else:
        expected = sorted(set(entry.get("rule_ids") or []))
        assert expected, "a violation case must name the rule_ids it expects"
        assert violated == expected, f"expected violations {expected}, got {violated}"

    for rule_id in entry.get("warnings") or []:
        warned = {
            r.rule_id for r in report.results if not r.passed and r.severity == Severity.WARNING
        }
        assert rule_id in warned, f"expected a WARNING from {rule_id}, got {sorted(warned)}"

    if "continent_count" in entry:
        counted = len(build_context(itinerary).continents_visited)
        assert counted == entry["continent_count"], f"continents counted: {counted}"


def test_every_case_file_has_an_expectation() -> None:
    referenced = {(HERE / e["case"]).resolve() for _, e in EXPECTATIONS}
    on_disk = {p.resolve() for p in (HERE / "cases").rglob("*.yaml")}
    orphans = sorted(str(p.relative_to(HERE)) for p in on_disk - referenced)
    assert not orphans, f"case files with no expectation: {orphans}"
