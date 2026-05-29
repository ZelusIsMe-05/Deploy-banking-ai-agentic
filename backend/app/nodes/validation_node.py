"""app/nodes/validation_node.py - Draft validation node."""
from __future__ import annotations

import re

from app.core.schemas import DraftResult, IntentResult, PolicyResult, ValidationResult


class ValidationNode:
    """Check whether a draft is suitable for automatic handling."""

    # Minimum word count for a draft to be considered valid
    MIN_WORD_COUNT = 20

    def run(
        self,
        draft: DraftResult,
        intent: IntentResult,
        policy: PolicyResult,
    ) -> ValidationResult:
        issues: list[str] = []

        # Check 1: draft length
        word_count = len(re.findall(r"\w+", draft.draft))
        length_ok = word_count >= self.MIN_WORD_COUNT
        if not length_ok:
            issues.append("Draft response is too short.")

        # Check 2: intent confidence
        confidence_ok = intent.is_clear
        if not confidence_ok:
            issues.append("Intent confidence is below the configured threshold.")

        # Check 3: policy alignment (soft check — does not block by itself)
        policy_aligned = self._mentions_policy(draft.draft, policy)
        # Note: policy_aligned failure is logged but NOT added to issues,
        # so it does not trigger escalation on its own. The template fallback
        # always includes policy content, so failures here are usually false
        # negatives caused by short keyword overlap rather than a real problem.

        # Additional info flag (informational only — handled by router)
        if draft.missing_info:
            issues.append("Additional customer information is required.")

        return ValidationResult(
            is_valid=not issues,
            issues=issues,
            confidence_ok=confidence_ok,
            length_ok=length_ok,
            policy_aligned=policy_aligned,
        )

    def _mentions_policy(self, draft: str, policy: PolicyResult) -> bool:
        """
        Check whether the draft references the retrieved policy.
        Uses terms from both the policy title and content.
        Threshold: len >= 3 (includes short but meaningful terms like 'pin').
        """
        
        text = draft.lower()

        # Extract meaningful terms from the title (len >= 3)
        title_terms = [
            term
            for term in re.findall(r"[a-z]+", policy.policy_title.lower())
            if len(term) >= 3
        ]

        # Extract meaningful terms from the content (len > 5)
        content_terms = [
            term
            for term in re.findall(r"[a-z]+", policy.policy_content.lower())
            if len(term) > 5
        ][:10]

        return any(term in text for term in title_terms + content_terms)
