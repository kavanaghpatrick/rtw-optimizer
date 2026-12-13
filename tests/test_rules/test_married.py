"""There is no married-segment validator rule: married segments are not in
Rule 3015 (27 FEB 2026). They are a GDS practice (Amadeus Service Hub), noted
only in the booking script (rtw/booking.py) and the verifier
(rtw/verify/verifier.py _check_married_pattern)."""

from rtw.rules.base import get_registered_rules
from rtw.validator import Validator


def test_no_married_segment_rule_registered():
    Validator()
    assert "married_segment" not in {r.rule_id for r in get_registered_rules()}
