from fastapi import HTTPException
TRANSITIONS = {
    "detected": ["pending_assignment"],
    "pending_assignment": ["assigned"],
    "assigned": ["under_review", "pending_assignment"],
    "under_review": ["verification_requested", "verified_concern", "false_positive", "data_error", "escalated"],
    "verification_requested": ["under_review"],
    "verified_concern": ["escalated", "closed"],
    "false_positive": ["closed", "under_review"],
    "data_error": ["closed", "under_review"],
    "escalated": ["closed", "under_review"],
    "closed": [],
}
NOTE_REQUIRED = {"verified_concern", "false_positive", "data_error", "escalated", "closed", "verification_requested"}
FEEDBACK_LABEL = {"verified_concern": "genuine_anomaly", "false_positive": "false_positive", "data_error": "data_error"}
OPEN_STATUSES = [s for s in TRANSITIONS if s not in ("closed",)]

def check_transition(cur: str, new: str, note: str | None):
    if new not in TRANSITIONS.get(cur, []):
        raise HTTPException(409, f"Cannot move from '{cur}' to '{new}'. Allowed: {TRANSITIONS.get(cur, [])}")
    if new in NOTE_REQUIRED and not (note and note.strip()):
        raise HTTPException(422, f"A note/reason is required when moving to '{new}'")
