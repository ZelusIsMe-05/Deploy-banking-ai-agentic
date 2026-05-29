"""app/nodes/router_node.py - Final routing and escalation node."""
from __future__ import annotations

from app.core.schemas import (
    DraftResult,
    IntentResult,
    Priority,
    PriorityResult,
    RouterResult,
    RoutingAction,
    ValidationResult,
)


class RouterNode:
    """Decide whether to reply, ask for more information, or escalate."""

    def run(
        self,
        intent: IntentResult,
        priority: PriorityResult,
        draft: DraftResult,
        validation: ValidationResult,
    ) -> RouterResult:

        # Rule 1: HIGH priority → always escalate immediately
        if priority.priority == Priority.HIGH:
            return RouterResult(
                action=RoutingAction.ESCALATE,
                reason="High priority issue requires human review.",
                escalation_reason=priority.explanation,
                reply=f"This case needs to be escalated to a support agent.\n\nReason: {priority.explanation}",
            )

        # Rule 2: intent unclear → ask for more information
        if not intent.is_clear:
            return RouterResult(
                action=RoutingAction.ASK_MORE,
                reason="Intent is not clear enough for automatic handling.",
                clarification_question=(
                    "Could you provide more detail about what happened, "
                    "including the product involved and any relevant transaction or card reference?"
                ),
            )

        # Rule 3: missing information needed → ask for it
        if draft.missing_info:
            return RouterResult(
                action=RoutingAction.ASK_MORE,
                reason="The workflow needs additional information before final handling.",
                clarification_question=(
                    "Please provide "
                    + ", ".join(draft.missing_info)
                    + ". Do not share passwords, PINs, full card numbers, or one-time passcodes."
                ),
            )

        # Rule 4: validation hard-failed (too short or confidence too low) → escalate
        # Note: policy_aligned alone does NOT trigger escalation (soft check).
        hard_failures = [
            issue for issue in validation.issues
            if "too short" in issue or "confidence" in issue.lower()
        ]
        if hard_failures:
            return RouterResult(
                action=RoutingAction.ESCALATE,
                reason="The generated response did not pass quality checks.",
                escalation_reason="; ".join(hard_failures),
                reply=f"This case needs to be escalated to a support agent.\n\nReason: {'; '.join(hard_failures)}",
            )

        # Rule 5: all checks passed → send the reply
        return RouterResult(
            action=RoutingAction.REPLY,
            reason="Draft is valid and the issue is suitable for automatic response.",
            reply=draft.draft,
        )
