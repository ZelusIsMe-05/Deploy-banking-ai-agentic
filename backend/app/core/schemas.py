"""
app/core/schemas.py - Pydantic schemas for request/response and node outputs.

This module defines the data contracts used throughout the entire agentic
pipeline, from the raw customer request to the final structured response.
"""
from __future__ import annotations

from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


# ============================================================
# Enumerations
# ============================================================

class Priority(str, Enum):
    """Severity levels assigned by the Priority Detection Node."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RoutingAction(str, Enum):
    """Final routing decision produced by the Router Node."""
    
    REPLY = "reply"           # Send the drafted reply directly to the customer
    ASK_MORE = "ask_more"     # Request additional information from the customer
    ESCALATE = "escalate"     # Transfer the case to a human support agent


# ============================================================
# Node output schemas
# ============================================================

class LanguageResult(BaseModel):
    """Output of the Language Detection & Translation Node."""
    detected_language: str = Field(
        description="ISO 639-1 language code of the original message, e.g. 'vi', 'en'."
    )
    detected_language_name: str = Field(
        description="Human-readable language name, e.g. 'Vietnamese'."
    )
    is_english: bool = Field(
        description="True when the original message is already in English."
    )
    original_message: str = Field(
        description="The unmodified customer message as submitted."
    )
    english_message: str = Field(
        description="The message translated to English (same as original_message when is_english=True)."
    )


class IntentResult(BaseModel):
    """Output of the Intent Detection Node."""
    intent: str = Field(description="The predicted banking intent label.")
    confidence: float = Field(ge=0.0, le=1.0, description="Model confidence score.")
    all_scores: Dict[str, float] = Field(
        default_factory=dict,
        description="Scores for all evaluated intent candidates.",
    )
    is_clear: bool = Field(
        description="True when confidence exceeds the configured threshold."
    )


class PriorityResult(BaseModel):
    """Output of the Priority Detection Node."""
    priority: Priority = Field(description="Assigned priority level.")
    triggered_keywords: List[str] = Field(
        default_factory=list,
        description="Keywords that influenced the priority decision.",
    )
    explanation: str = Field(description="Short explanation of the priority assignment.")


class PolicyResult(BaseModel):
    """Output of the Policy Retrieval Node."""
    intent: str = Field(description="Intent used as retrieval key.")
    policy_title: str = Field(description="Title of the matched policy / FAQ entry.")
    policy_content: str = Field(description="Full text of the matched policy snippet.")
    found: bool = Field(description="True when a matching policy entry was found.")


class DraftResult(BaseModel):
    """Output of the Response Drafting Node."""
    draft: str = Field(description="LLM-generated draft reply to the customer.")
    missing_info: List[str] = Field(
        default_factory=list,
        description="List of information items that may be missing from the response.",
    )
    suggested_action: str = Field(
        default="reply",
        description="Initial action suggestion from the drafting model.",
    )


class ValidationResult(BaseModel):
    """Output of the Validation Node."""
    is_valid: bool = Field(description="True when the draft passes all checks.")
    issues: List[str] = Field(
        default_factory=list,
        description="List of validation issues found (empty when is_valid=True).",
    )
    confidence_ok: bool = Field(
        description="True when intent confidence is above the threshold."
    )
    length_ok: bool = Field(description="True when the draft is long enough.")
    policy_aligned: bool = Field(
        description="True when the draft references the retrieved policy context."
    )


class RouterResult(BaseModel):
    """Output of the Router Node."""
    action: RoutingAction = Field(description="Final routing decision.")
    reason: str = Field(description="Explanation of the routing decision.")
    reply: Optional[str] = Field(default=None)
    escalation_reason: Optional[str] = Field(default=None)
    clarification_question: Optional[str] = Field(default=None)


# ============================================================
# Workflow trace (aggregated intermediate outputs)
# ============================================================

class WorkflowTrace(BaseModel):
    """Collects the outputs of every node for observability and debugging."""
    language: Optional[LanguageResult] = None
    intent: Optional[IntentResult] = None
    priority: Optional[PriorityResult] = None
    policy: Optional[PolicyResult] = None
    draft: Optional[DraftResult] = None
    validation: Optional[ValidationResult] = None
    routing: Optional[RouterResult] = None
    errors: List[str] = Field(
        default_factory=list,
        description="Any errors that occurred during the pipeline run.",
    )


# ============================================================
# API request / response schemas
# ============================================================

class CustomerRequest(BaseModel):
    """Incoming request schema: a raw message from a banking customer."""
    message: str = Field(
        ...,
        min_length=1,
        description="The raw text message sent by the customer.",
        examples=["I cannot access my account after changing my password."],
    )
    customer_id: Optional[str] = Field(
        default=None,
        description="Optional customer identifier for contextual logging.",
    )


class AgentResponse(BaseModel):
    """Final response returned by the Banking AI Agent API."""

    customer_id: Optional[str] = Field(default=None)
    action: RoutingAction = Field(description="The routing decision taken by the agent.")
    reply: Optional[str] = Field(
        default=None,
        description="The response text sent back to the customer (when action=reply).",
    )
    escalation_reason: Optional[str] = Field(
        default=None,
        description="Reason for escalation (when action=escalate).",
    )
    clarification_question: Optional[str] = Field(
        default=None,
        description="Follow-up question for the customer (when action=ask_more).",
    )
    trace: WorkflowTrace = Field(description="Full intermediate outputs for debugging.")
