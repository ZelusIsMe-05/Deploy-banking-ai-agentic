"""Intent Detection Node backed by the standalone gRPC Intent Service."""
from __future__ import annotations

from app.clients.grpc_intent_client import GrpcIntentClient
from app.core.schemas import IntentResult
from app.core.settings import settings


class IntentDetectionNode:
    """Predict intent by calling the dedicated gRPC Intent Service."""

    def __init__(self) -> None:
        self.client = GrpcIntentClient()
        self.threshold = settings.INTENT_CONFIDENCE_THRESHOLD

    def run(self, message: str) -> IntentResult:
        """Run intent detection and return a structured backend schema."""

        intent, confidence, _reason = self.client.recognize(message)
        confidence = round(float(confidence), 4)
        return IntentResult(
            intent=intent,
            confidence=confidence,
            all_scores={intent: confidence},
            is_clear=confidence >= self.threshold,
        )

