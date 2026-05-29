"""app/nodes/draft_node.py - Customer response drafting node."""
from __future__ import annotations

from app.clients.base import BaseModelClient
from app.core.schemas import DraftResult, IntentResult, PolicyResult, PriorityResult


class ResponseDraftingNode:
    """Generate a customer-facing reply grounded in policy context."""

    def __init__(self, model_client: BaseModelClient | None = None) -> None:
        self.model_client = model_client

    def run(
        self,
        message: str,
        intent: IntentResult,
        priority: PriorityResult,
        policy: PolicyResult,
    ) -> DraftResult:
        missing_info = self._detect_missing_info(message, intent.intent)
        suggested_action = "ask_more" if missing_info else "reply"

        draft = ""
        if self.model_client and self.model_client.is_available():
            draft = self._draft_with_llm(message, intent, priority, policy, missing_info)

        # Safety net: fall back to template if LLM is unavailable or returned an error
        if not draft or draft.startswith("[Model unavailable") or draft.startswith("[Error"):
            draft = self._draft_with_template(message, intent, priority, policy, missing_info)

        return DraftResult(
            draft=draft,
            missing_info=missing_info,
            suggested_action=suggested_action,
        )


    def _draft_with_llm(
        self,
        message: str,
        intent: IntentResult,
        priority: PriorityResult,
        policy: PolicyResult,
        missing_info: list[str],
    ) -> str:
        system_prompt = (
            "You are a banking customer support assistant. Draft concise, polite, "
            "policy-grounded replies. Do not invent account-specific facts."
        )
        prompt = f"""
        Customer message:
        {message}

        Detected intent: {intent.intent} (confidence {intent.confidence})
        Priority: {priority.priority.value}
        Policy title: {policy.policy_title}
        Policy content: {policy.policy_content}
        Missing information: {', '.join(missing_info) if missing_info else 'None'}

        Write the customer reply only. If information is missing, ask for it clearly.
        """
        
        return self.model_client.safe_generate(
            prompt=prompt.strip(),
            system_prompt=system_prompt,
            temperature=0.2,
            max_tokens=350,
        )

    def _draft_with_template(
        self,
        message: str,
        intent: IntentResult,
        priority: PriorityResult,
        policy: PolicyResult,
        missing_info: list[str],
    ) -> str:
        del message
        intro = "Thank you for contacting us. I understand you need help with this banking issue."
        guidance = f"Based on our {policy.policy_title}, {policy.policy_content}"
        if priority.priority.value == "high":
            urgency = "Because this may involve account or card security, we will treat it as high priority."
        else:
            urgency = f"We have classified this case as {priority.priority.value} priority."

        if missing_info:
            needed = ", ".join(missing_info)
            return (
                f"{intro} {urgency} {guidance} To continue, please provide: {needed}. "
                "Please do not share full card numbers, passwords, PINs, or one-time passcodes."
            )

        return (
            f"{intro} {urgency} {guidance} Please follow the steps above, and contact support "
            "again with the relevant reference number if the issue is not resolved within the stated time."
        )

    def _detect_missing_info(self, message: str, intent: str) -> list[str]:
        text = message.lower()
        missing: list[str] = []
        if intent in {
            "transfer_not_received_by_recipient",
            "cancel_transfer",
            "request_refund",
            "card_payment_wrong_amount_of_money_charged",
            "wrong_amount_of_cash_received",
            "pending_cash_withdrawal",
        } and not any(token in text for token in ["reference", "transaction id", "txn", "receipt"]):
            missing.append("transaction reference number or transaction ID")
        if "card" in intent and not any(token in text for token in ["last 4", "last four", "card ending"]):
            missing.append("last 4 digits of the card")
        if intent == "verify_my_identity" and not any(token in text for token in ["passport", "id", "licence", "license"]):
            missing.append("type of identity document available")
        return missing
