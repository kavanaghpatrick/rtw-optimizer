"""Booking-class availability checks for oneworld Explorer RTW tickets.

Uses ExpertFlyer to check, on each flown segment, the booking class that the
ticket's fare basis books in (Rule 3015 5(b): e.g. D for DONE* business, A for
First on most carriers, L for economy). The models keep their D-class names
for history; the class checked is in ``DClassResult.booking_class``.
"""

from rtw.verify.models import (
    AlternateDateResult,
    DClassResult,
    DClassStatus,
    SegmentVerification,
    VerifyOption,
    VerifyResult,
)

__all__ = [
    "AlternateDateResult",
    "DClassResult",
    "DClassStatus",
    "SegmentVerification",
    "VerifyOption",
    "VerifyResult",
]
