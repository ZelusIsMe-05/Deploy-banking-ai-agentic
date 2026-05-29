"""app/agent/orchestrator.py - Main Banking AI Agent workflow controller.

Pipeline order:
  0. Language detection + translate input to English
  1. Intent detection          (Qwen3-LoRA API or keyword rules)
  2. Priority detection        (rule-based keyword scoring)
  3. Policy retrieval          (intent → FAQ lookup)
  4. Response drafting         (Ollama LLM or template fallback)
  5. Validation                (length, policy alignment, confidence)
  6. Routing                   (REPLY / ASK_MORE / ESCALATE)
  7. Back-translation          (translate reply to original language)
"""
from __future__ import annotations

from app.clients.ollama_client import OllamaClient
from app.core.schemas import AgentResponse, CustomerRequest, RouterResult, RoutingAction, WorkflowTrace
from app.nodes.draft_node import ResponseDraftingNode
from app.nodes.intent_node import IntentDetectionNode
from app.nodes.language_node import LanguageNode
from app.nodes.policy_node import PolicyRetrievalNode
from app.nodes.priority_node import PriorityDetectionNode
from app.nodes.router_node import RouterNode
from app.nodes.validation_node import ValidationNode


class BankingAgentOrchestrator:
    """Execute all nodes in the required banking support workflow."""

    def __init__(self) -> None:
        llm_client = OllamaClient()
        # Shared Ollama client used by both language and drafting nodes
        self.language_node = LanguageNode(ollama_client=llm_client)
        self.intent_node = IntentDetectionNode()
        self.priority_node = PriorityDetectionNode()
        self.policy_node = PolicyRetrievalNode()
        self.draft_node = ResponseDraftingNode(model_client=llm_client)
        self.validation_node = ValidationNode()
        self.router_node = RouterNode()

    def process(self, request: CustomerRequest) -> AgentResponse:
        trace = WorkflowTrace()
        try:
            # ── Step 1: Language detection + translate input to English ──────
            # All downstream nodes expect English text for reliable results.
            trace.language = self.language_node.detect_and_translate(request.message)
            english_message = trace.language.english_message

            # ── Step 2: Intent detection ──────────────────────────────────────
            trace.intent = self.intent_node.run(english_message)

            # ── Step 3: Priority detection ────────────────────────────────────
            trace.priority = self.priority_node.run(english_message, trace.intent.intent)

            # ── Step 4: Policy retrieval ──────────────────────────────────────
            trace.policy = self.policy_node.run(trace.intent.intent)

            # ── Step 5: Response drafting (English) ───────────────────────────
            trace.draft = self.draft_node.run(
                message=english_message,
                intent=trace.intent,
                priority=trace.priority,
                policy=trace.policy,
            )

            # ── Step 6: Validation ────────────────────────────────────────────
            trace.validation = self.validation_node.run(
                draft=trace.draft,
                intent=trace.intent,
                policy=trace.policy,
            )

            # ── Step 7: Routing ───────────────────────────────────────────────
            trace.routing = self.router_node.run(
                intent=trace.intent,
                priority=trace.priority,
                draft=trace.draft,
                validation=trace.validation,
            )

            # ── Step 8: Back-translate outputs to the customer's language ─────
            # Translates reply / clarification_question to the original language.
            trace.routing = self._localise_routing(trace.routing, trace)

        except Exception as exc:  # noqa: BLE001
            trace.errors.append(str(exc))
            trace.routing = RouterResult(
                action=RoutingAction.ESCALATE,
                reason="Unexpected workflow error.",
                escalation_reason=str(exc),
                reply=f"An unexpected error occurred. This case has been escalated to support.\n\nError: {str(exc)}",
            )

        routing = trace.routing
        return AgentResponse(
            customer_id=request.customer_id,
            action=routing.action,
            reply=routing.reply,
            escalation_reason=routing.escalation_reason,
            clarification_question=routing.clarification_question,
            trace=trace,
        )

    # ------------------------------------------------------------------
    # Back-translation helper
    # ------------------------------------------------------------------

    def _localise_routing(
        self,
        routing: RouterResult,
        trace: WorkflowTrace,
    ) -> RouterResult:
        """
        Translate RouterResult text fields back to the customer's original language.

        Only translates fields that carry customer-facing text:
          - reply                   (action = REPLY)
          - clarification_question  (action = ASK_MORE)
        Escalation reasons are kept in English (for internal staff).
        """
        if trace.language is None or trace.language.is_english:
            return routing  # nothing to translate

        translate = self.language_node.translate_to_original

        localised_reply: str | None = routing.reply
        localised_question: str | None = routing.clarification_question

        if routing.reply:
            localised_reply = translate(routing.reply, trace.language)

        if routing.clarification_question:
            localised_question = translate(routing.clarification_question, trace.language)

        return RouterResult(
            action=routing.action,
            reason=routing.reason,
            reply=localised_reply,
            escalation_reason=routing.escalation_reason,  # kept in English
            clarification_question=localised_question,
        )
