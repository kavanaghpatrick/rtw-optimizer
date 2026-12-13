"""Traceability: Rule 3015 (27 FEB 2026) filing <-> spec <-> validator rules <-> cases <-> docs.

The spec is ``rtw/data/rule3015_2026.yaml``. These checks are static or import-only:
no network, no itinerary validation, well under a second. They answer five questions.

(a) Is the spec a faithful copy of the filing?  Clause ids are the filing's own
    paragraph ids, each clause's text is verbatim, and every line of the filing
    sits in some clause or preamble.
(b) Does every validator rule cite either the filing ("Rule 3015 4(h)") or a
    documented practice ("Practice: <source>") that the spec lists?
(c) Do the spec's clause -> rule mapping and the code's rule -> clause citations agree?
(d) Does every enforced clause have at least one valid and one violation case?
(e) Are code, tests and docs free of legacy citations and superseded wording?

Run:  uv run pytest tests/conformance/test_traceability.py -q
"""

from __future__ import annotations

import ast
import hashlib
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPEC_PATH = ROOT / "rtw" / "data" / "rule3015_2026.yaml"

# Paragraph ids printed in the 27 FEB 2026 filing, in filing order.
FILING_IDS = [
    "0",
    "4(a)", "4(b)", "4(c)", "4(d)", "4(e)", "4(f)",
    "4(g)", "4(h)", "4(i)", "4(j)", "4(k)", "4(l)",
    "5(a)", "5(b)", "6", "7", "8", "9", "10", "12", "15",
    "16(a)", "16(b)", "16(c)", "18(a)", "18(b)", "19", "20", "21", "22", "26",
]  # fmt: skip
STATUSES = {"enforced", "not-enforced", "informational"}
PRACTICE_SEVERITIES = {"WARNING", "INFO"}

_ID = r"\d{1,2}(?!\d)(?:\([a-z]\))?"
RULE_REF_RE = re.compile(rf"^Rule 3015 ({_ID}(?:, {_ID})*)$")
PRACTICE_RE = re.compile(r"^Practice: \S.*$")

# Page furniture in the filing's text extraction.
_PAGE_HEADER = re.compile(r"^\s*oneworld Explorer\s*$")
_PAGE_FOOTER = re.compile(r"^\s*\d+ \| Rule 3015\s*$")


# --------------------------------------------------------------------------- helpers


@lru_cache(maxsize=1)
def spec() -> dict:
    return yaml.safe_load(SPEC_PATH.read_text(encoding="utf-8"))


def clauses() -> list[dict]:
    return spec()["clauses"]


def clause_by_id() -> dict[str, dict]:
    return {c["id"]: c for c in clauses()}


def practical_checks() -> list[dict]:
    return spec().get("practical_checks") or []


def _norm(text: str) -> str:
    return " ".join(text.split())


@lru_cache(maxsize=1)
def filing_lines() -> list[str]:
    """Content lines of the filing text: form feeds, page headers and footers removed."""
    raw = (ROOT / spec()["source"]["text"]).read_text(encoding="utf-8").replace("\f", "")
    return [
        line
        for line in raw.split("\n")
        if line.strip() and not _PAGE_HEADER.match(line) and not _PAGE_FOOTER.match(line)
    ]


@lru_cache(maxsize=1)
def registered_rules() -> tuple[type, ...]:
    """Rule classes the Validator actually runs (it imports its own rule modules)."""
    from rtw.rules.base import get_registered_rules
    from rtw.validator import Validator

    Validator()
    return tuple(get_registered_rules())


def _cited_ids(reference: str) -> list[str]:
    return re.findall(_ID, RULE_REF_RE.match(reference).group(1))


def _load_expectations() -> list[tuple[str, dict]]:
    items = []
    for path in sorted(HERE.glob("expect_*.yaml")):
        for entry in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
            items.append((path.name, entry))
    return items


def _entry_clauses(entry: dict) -> list[str]:
    clause = entry.get("clause")
    return [str(c) for c in clause] if isinstance(clause, list) else [str(clause)]


# --------------------------------------------------------------------------- (a) spec vs filing


def test_spec_loads_with_expected_sections() -> None:
    data = spec()
    for key in (
        "source",
        "preambles",
        "clauses",
        "practical_checks",
        "interpretations",
        "superseded_phrases",
    ):
        assert key in data, f"spec is missing the '{key}' section"
    src = data["source"]
    assert str(src["filed"]) == "2026-02-27"
    for key in ("title", "pdf", "text", "md5"):
        assert src.get(key), f"source.{key} is empty"


def test_source_files_exist_and_pdf_checksum_matches() -> None:
    src = spec()["source"]
    pdf = ROOT / src["pdf"]
    assert pdf.is_file(), f"missing {src['pdf']}"
    assert (ROOT / src["text"]).is_file(), f"missing {src['text']}"
    assert hashlib.md5(pdf.read_bytes()).hexdigest() == src["md5"], "PDF does not match source.md5"


def test_clause_ids_are_the_filings_paragraph_ids() -> None:
    ids = [c["id"] for c in clauses()]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    assert not duplicates, f"duplicate clause ids: {duplicates}"
    assert ids == FILING_IDS, f"clause ids differ from the filing's paragraph ids: {ids}"


def test_clause_ids_match_the_conformance_id_format() -> None:
    source = (HERE / "test_conformance.py").read_text(encoding="utf-8")
    pattern = re.search(r'^CLAUSE_ID = r"(.+)"$', source, re.MULTILINE).group(1)
    bad = [c["id"] for c in clauses() if not re.match(pattern, c["id"])]
    assert not bad, f"clause ids not accepted by test_conformance.CLAUSE_ID: {bad}"


def test_clause_fields_are_consistent() -> None:
    problems = []
    for c in clauses():
        cid = c["id"]
        if c.get("status") not in STATUSES:
            problems.append(f"{cid}: status {c.get('status')!r} is not one of {sorted(STATUSES)}")
        if not c.get("title"):
            problems.append(f"{cid}: no title")
        if not isinstance(c.get("rule_ids"), list):
            problems.append(f"{cid}: rule_ids must be a list")
            continue
        if c["status"] == "not-enforced" and not (c.get("reason") or "").strip():
            problems.append(f"{cid}: not-enforced needs a reason")
        if c["status"] != "enforced" and c["rule_ids"]:
            problems.append(f"{cid}: status {c['status']} but lists rules {c['rule_ids']}")
        if len(set(c["rule_ids"])) != len(c["rule_ids"]):
            problems.append(f"{cid}: duplicate rule_ids")
    assert not problems, "\n".join(problems)


def test_clause_and_preamble_text_is_verbatim_from_the_filing() -> None:
    filing = _norm(" ".join(filing_lines()))
    blocks = [(c["id"], c["text"]) for c in clauses()]
    blocks += [(f"preamble {p['paragraph']}", p["text"]) for p in spec()["preambles"]]
    not_verbatim = [name for name, text in blocks if not text.strip() or _norm(text) not in filing]
    assert not not_verbatim, f"text not found verbatim in the filing: {not_verbatim}"


def test_every_line_of_the_filing_is_in_the_spec() -> None:
    texts = [_norm(c["text"]) for c in clauses()]
    texts += [_norm(p["text"]) for p in spec()["preambles"]]
    texts.append(_norm(spec()["source"].get("carriers_heading", "")))
    orphans = [line.strip() for line in filing_lines() if not any(_norm(line) in t for t in texts)]
    assert not orphans, f"filing lines missing from every clause and preamble: {orphans[:10]}"


def test_preambles_are_paragraphs_without_their_own_clause() -> None:
    paragraphs = [str(p.get("paragraph")) for p in spec()["preambles"]]
    clashing = [p for p in paragraphs if p in FILING_IDS]
    assert not clashing, f"preamble paragraphs that are also clause ids: {clashing}"
    unprefixed = [p for p in paragraphs if not any(i.startswith(f"{p}(") for i in FILING_IDS)]
    assert not unprefixed, f"preamble paragraphs with no lettered clauses: {unprefixed}"


def test_interpretations_and_superseded_phrases_are_well_formed() -> None:
    known = set(FILING_IDS)
    problems = []
    ids = [i.get("id") for i in spec()["interpretations"]]
    if len(ids) != len(set(ids)):
        problems.append("duplicate interpretation ids")
    for item in spec()["interpretations"]:
        for key in ("id", "clauses", "question", "reading", "evidence"):
            if not item.get(key):
                problems.append(f"interpretation {item.get('id')!r}: missing {key}")
        unknown = set(map(str, item.get("clauses") or [])) - known
        if unknown:
            problems.append(f"interpretation {item.get('id')!r}: unknown clauses {sorted(unknown)}")
    for phrase in _superseded_phrases():
        if len(phrase.strip()) < 6:
            problems.append(f"superseded phrase too short to be safe: {phrase!r}")
    assert not problems, "\n".join(problems)


# --------------------------------------------------------------------------- (b) rule references


def test_validator_runs_every_rule_module() -> None:
    """A rule module the Validator never imports would never run."""
    running = {cls.__module__ for cls in registered_rules()}
    defining = {
        f"rtw.rules.{p.stem}"
        for p in (ROOT / "rtw" / "rules").glob("*.py")
        if "@register_rule" in p.read_text(encoding="utf-8")
    }
    missing = sorted(defining - running)
    assert not missing, f"rule modules whose rules the Validator does not run: {missing}"


def test_rule_ids_are_unique() -> None:
    ids = [cls.rule_id for cls in registered_rules()]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    assert not duplicates, f"rule_id used by more than one rule class: {duplicates}"


def _reference_problem(reference: object, practice_ids: set[str], rule_id: str) -> str | None:
    if not isinstance(reference, str):
        return f"rule_reference is not a string: {reference!r}"
    if RULE_REF_RE.match(reference):
        unknown = [i for i in _cited_ids(reference) if i not in clause_by_id()]
        return f"cites ids not in the spec: {unknown}" if unknown else None
    if PRACTICE_RE.match(reference):
        if rule_id not in practice_ids:
            return "uses 'Practice:' but its rule_id is not in spec practical_checks"
        return None
    return f"rule_reference {reference!r} is neither 'Rule 3015 <ids>' nor 'Practice: <source>'"


def test_every_rule_reference_cites_the_spec_or_a_listed_practice() -> None:
    practice_ids = {p.get("rule_id") for p in practical_checks()}
    problems = []
    for cls in registered_rules():
        problem = _reference_problem(
            getattr(cls, "rule_reference", None), practice_ids, cls.rule_id
        )
        if problem:
            problems.append(f"{cls.rule_id} ({cls.__module__}): {problem}")
    assert not problems, "\n".join(problems)


def _assigns_rule_reference(node: ast.AST) -> bool:
    """True for `rule_reference=...` keywords and `rule_reference = ...` assignments."""
    if isinstance(node, ast.keyword):
        return node.arg == "rule_reference"
    if isinstance(node, ast.Assign):
        return any(isinstance(t, ast.Name) and t.id == "rule_reference" for t in node.targets)
    return False


def test_rule_references_written_inside_rule_modules_are_valid() -> None:
    """Catches per-result overrides such as RuleResult(rule_reference="...")."""
    practice_ids = {p.get("rule_id") for p in practical_checks()}
    problems = []
    for path in sorted((ROOT / "rtw" / "rules").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not _assigns_rule_reference(node):
                continue
            value = node.value
            where = f"{path.relative_to(ROOT)}:{value.lineno}"
            if isinstance(value, ast.JoinedStr):
                problems.append(f"{where}: rule_reference must be a plain string, not an f-string")
                continue
            if not isinstance(value, ast.Constant):
                continue  # e.g. self.rule_reference
            # A literal Practice reference is checked against its class in the test above.
            if isinstance(value.value, str) and PRACTICE_RE.match(value.value):
                continue
            problem = _reference_problem(value.value, practice_ids, "")
            if problem:
                problems.append(f"{where}: {problem}")
    assert not problems, "\n".join(problems)


# --------------------------------------------------------------------------- (c) spec <-> code mapping


def test_enforced_clauses_list_rules() -> None:
    empty = [c["id"] for c in clauses() if c["status"] == "enforced" and not c["rule_ids"]]
    assert not empty, f"enforced clauses with no rule_ids: {empty}"


def test_practical_checks_are_well_formed() -> None:
    problems = []
    seen: set[str] = set()
    clause_rules = {r for c in clauses() for r in c["rule_ids"]}
    for item in practical_checks():
        rid = item.get("rule_id")
        if not rid:
            problems.append(f"practical check without rule_id: {item}")
            continue
        if rid in seen:
            problems.append(f"{rid}: listed twice")
        seen.add(rid)
        if item.get("severity") not in PRACTICE_SEVERITIES:
            problems.append(f"{rid}: severity must be WARNING or INFO, never VIOLATION")
        for key in ("source", "evidence"):
            if not item.get(key):
                problems.append(f"{rid}: missing {key}")
        if rid in clause_rules:
            problems.append(f"{rid}: is both a practical check and mapped to a clause")
    assert not problems, "\n".join(problems)


def test_every_spec_rule_id_is_a_registered_rule() -> None:
    registered = {cls.rule_id for cls in registered_rules()}
    listed = {(c["id"], r) for c in clauses() for r in c["rule_ids"]}
    listed |= {("practical_checks", p.get("rule_id")) for p in practical_checks()}
    unknown = sorted(f"{where}: {rid}" for where, rid in listed if rid not in registered)
    assert not unknown, "spec lists rule_ids the Validator does not run:\n" + "\n".join(unknown)


def test_every_registered_rule_is_in_the_spec() -> None:
    listed = {r for c in clauses() for r in c["rule_ids"]} | {
        p.get("rule_id") for p in practical_checks()
    }
    missing = sorted(cls.rule_id for cls in registered_rules() if cls.rule_id not in listed)
    assert not missing, f"rules not mapped to any clause or practical check: {missing}"


def test_rule_references_match_the_spec_mapping() -> None:
    """A rule citing "Rule 3015 4(c), 4(d)" must be listed under exactly 4(c) and 4(d)."""
    mapped: dict[str, set[str]] = defaultdict(set)
    for c in clauses():
        for rid in c["rule_ids"]:
            mapped[rid].add(c["id"])
    problems = []
    for cls in registered_rules():
        reference = getattr(cls, "rule_reference", "")
        if not isinstance(reference, str) or not RULE_REF_RE.match(reference):
            continue
        cited = set(_cited_ids(reference))
        if cited != mapped.get(cls.rule_id, set()):
            problems.append(
                f"{cls.rule_id}: rule_reference cites {sorted(cited)}, "
                f"spec lists it under {sorted(mapped.get(cls.rule_id, set()))}"
            )
    assert not problems, "\n".join(problems)


# --------------------------------------------------------------------------- (d) conformance cases


def test_expectations_name_spec_clauses() -> None:
    """Every case names a spec clause; a violation case must name an enforced one."""
    by_id = clause_by_id()
    problems = []
    for source, entry in _load_expectations():
        for cid in _entry_clauses(entry):
            clause = by_id.get(cid)
            if clause is None:
                problems.append(f"{source} {entry.get('case')}: clause {cid!r} is not in the spec")
            elif entry.get("expect") == "violation" and clause["status"] != "enforced":
                problems.append(
                    f"{source} {entry.get('case')}: violation case for {clause['status']} clause {cid}"
                )
    assert not problems, "\n".join(problems)


def test_violation_cases_are_caught_by_a_rule_of_their_clause() -> None:
    by_id = clause_by_id()
    problems = []
    for source, entry in _load_expectations():
        if entry.get("expect") != "violation":
            continue
        fired = set(entry.get("rule_ids") or [])
        allowed = {
            r for cid in _entry_clauses(entry) for r in by_id.get(cid, {}).get("rule_ids", [])
        }
        if not fired & allowed:
            problems.append(
                f"{source} {entry.get('case')}: expects {sorted(fired)}, none mapped to {_entry_clauses(entry)}"
            )
    assert not problems, "\n".join(problems)


def test_every_enforced_clause_has_valid_and_violation_cases() -> None:
    seen: dict[str, set[str]] = defaultdict(set)
    for _, entry in _load_expectations():
        for cid in _entry_clauses(entry):
            seen[cid].add(str(entry.get("expect")))
    missing = []
    for c in clauses():
        if c["status"] != "enforced":
            continue
        lacking = {"valid", "violation"} - seen.get(c["id"], set())
        if lacking:
            missing.append(f"{c['id']}: no {' or '.join(sorted(lacking))} case")
    assert not missing, "enforced clauses without conformance cases:\n" + "\n".join(missing)


# --------------------------------------------------------------------------- (e) docs consistency

# Any section-sign citation, a mangled "SS4"/"S16", or "Rule 3015 Section N".
LEGACY_PATTERNS = [
    re.compile(r"§\s*\d"),
    re.compile(r"Rule\s+3015\s*§"),
    re.compile(r"\bSS\d"),
    re.compile(r"Rule\s+3015\s+(?:S\d|Sections?\s+\d)"),
]
_SUB_ITEM = r"(?:\d{1,2}[a-z]?|[a-z])?"  # 4(e)3, 4(c)a, 16(a)1a: sub-items cite their paragraph
_NOT_A_DATE = r"(?!\s*(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\b)"
_MORE_IDS = (
    rf"(?:\s*[,/]\s*(?:\d{{1,2}}\([a-z]\){_SUB_ITEM}|\d{{1,2}}(?=\s*(?:[,.;:)\]\"'`/]|$))))*"
)
CITATION_RE = re.compile(rf"Rule\s+3015\s+({_ID}){_NOT_A_DATE}{_SUB_ITEM}(?![\w(]){_MORE_IDS}")
# A line may mention superseded wording when it says the wording is old or not a rule.
EXEMPT_LINE = re.compile(r"superseded|pre-2026|2023|not in the (?:2026 )?filing", re.IGNORECASE)


def _scanned_files() -> list[Path]:
    patterns = [
        "rtw/**/*.py",
        "tests/**/*.py",
        "*.md",
        "docs/*.md",
        ".claude/commands/*.md",
        ".claude/skills/**/*.md",
        "commands/*.md",
        "skills/**/*.md",
        "rtw/data/*.yaml",
        "tests/**/*.yaml",
        "itineraries/*.yaml",
    ]
    skip = {Path(__file__).resolve(), SPEC_PATH.resolve()}
    found: set[Path] = set()
    for pattern in patterns:
        for path in ROOT.glob(pattern):
            rel = path.relative_to(ROOT)
            if "private" in rel.parts or path.name.startswith("expertflyer_"):
                continue
            if path.resolve() in skip or not path.is_file():
                continue
            found.add(path)
    return sorted(found)


def _superseded_phrases() -> list[str]:
    phrases = []
    for item in spec()["superseded_phrases"]:
        phrases.append(item["phrase"] if isinstance(item, dict) else str(item))
    return phrases


@lru_cache(maxsize=1)
def _scan() -> dict[str, list[str]]:
    # Prose may also cite a preamble by its paragraph number, e.g. "Rule 3015 16".
    known = set(FILING_IDS) | {str(p["paragraph"]) for p in spec()["preambles"]}
    phrases = [(p, p.lower()) for p in _superseded_phrases()]
    found: dict[str, list[str]] = {"legacy": [], "citation": [], "superseded": []}
    for path in _scanned_files():
        rel = path.relative_to(ROOT)
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            where = f"{rel}:{lineno}"
            if any(p.search(line) for p in LEGACY_PATTERNS):
                found["legacy"].append(f"{where}: {line.strip()[:120]}")
            if "3015" in line:
                for match in CITATION_RE.finditer(line):
                    rest = re.sub(r"^Rule\s+3015", "", match.group(0))
                    bad = [i for i in re.findall(rf"({_ID}){_SUB_ITEM}", rest) if i not in known]
                    if bad:
                        found["citation"].append(f"{where}: cites {bad}: {line.strip()[:120]}")
            lowered = line.lower()
            hits = [p for p, low in phrases if low in lowered]
            if hits and not EXEMPT_LINE.search(line):
                found["superseded"].append(f"{where}: {hits}: {line.strip()[:120]}")
    return found


def _report(kind: str, header: str) -> None:
    items = _scan()[kind]
    assert not items, f"{header} ({len(items)}):\n" + "\n".join(items[:60])


def test_no_legacy_rule_citations() -> None:
    _report("legacy", "legacy citations; write 'Rule 3015 <paragraph id>', e.g. 'Rule 3015 4(h)'")


def test_rule_citations_use_spec_paragraph_ids() -> None:
    _report(
        "citation", "'Rule 3015 <id>' citations whose id is not a paragraph id of the 2026 filing"
    )


def test_no_superseded_wording() -> None:
    _report(
        "superseded",
        "superseded wording (allowed only on a line that also says 'superseded', 'pre-2026', '2023' "
        "or 'not in the filing')",
    )
