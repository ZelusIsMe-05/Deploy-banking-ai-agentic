"""app/nodes/priority_node.py - Rule-based priority detection."""
from __future__ import annotations

from app.core.schemas import Priority, PriorityResult


HIGH_PRIORITY_KEYWORDS = [
    "fraud",
    "suspicious",
    "unauthorized",
    "unauthorised",
    "stolen",
    "lost card",
    "blocked account",
    "cannot access",
    "can't access",
    "money missing",
    "large amount",
]

MEDIUM_PRIORITY_KEYWORDS = [
    "not received",
    "wrong amount",
    "refund",
    "reversed",
    "pending",
    "complaint",
    "failed",
    "charged",
    "transfer",
]


class PriorityDetectionNode:
    """Classify the risk or urgency of a customer issue."""

    def run(self, message: str, intent: str | None = None) -> PriorityResult:
        text = message.lower()
        triggered = [keyword for keyword in HIGH_PRIORITY_KEYWORDS if keyword in text]
        if intent in {"lost_or_stolen_card", "block_card"} and "card" in text:
            triggered.append(intent)
            
        if triggered:
            return PriorityResult(
                priority=Priority.HIGH,
                triggered_keywords=triggered,
                explanation="High risk terms indicate possible fraud, account access, or card security impact.",
            )

        triggered = [keyword for keyword in MEDIUM_PRIORITY_KEYWORDS if keyword in text]
        if triggered:
            return PriorityResult(
                priority=Priority.MEDIUM,
                triggered_keywords=triggered,
                explanation="The issue affects a payment, transfer, refund, or complaint workflow.",
            )

        return PriorityResult(
            priority=Priority.LOW,
            triggered_keywords=[],
            explanation="No urgent security or money-movement risk terms were detected.",
        )
