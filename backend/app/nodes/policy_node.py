"""app/nodes/policy_node.py - Policy retrieval node."""
from __future__ import annotations

from app.core.schemas import PolicyResult
from app.data.policies import POLICIES, get_policy


class PolicyRetrievalNode:
    """Retrieve support guidance for the detected intent."""

    def run(self, intent: str) -> PolicyResult:
        policy = get_policy(intent)
        found = intent in POLICIES and policy is not None
        
        if policy is None:
            return PolicyResult(
                intent=intent,
                policy_title="No policy found",
                policy_content="No matching banking policy was found for this request.",
                found=False,
            )

        return PolicyResult(
            intent=intent,
            policy_title=policy["title"],
            policy_content=policy["content"],
            found=found,
        )
