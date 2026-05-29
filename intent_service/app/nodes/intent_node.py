"""Intent recognition logic for the gRPC Intent Service.

This node tries two sources in priority order:

1. **Remote Colab gRPC server** – when ``INTENT_API_URL`` is set to a
   ``host:port`` address (e.g. the Pinggy TCP tunnel that exposes the
   Colab ``intent_inference_server.ipynb``).  The call goes out via
   ``grpc.insecure_channel``.

2. **Local keyword-rule fallback** – when the remote server is not
   configured or unreachable.  Covers the most common 25 banking
   intents using hand-crafted keyword heuristics.
"""
from __future__ import annotations

import re
import sys
from concurrent import futures
from dataclasses import dataclass
from pathlib import Path

import grpc

from app.core.settings import settings


# ---------------------------------------------------------------------------
# Known intent labels (Banking77 subset used for keyword rules)
# ---------------------------------------------------------------------------

KNOWN_INTENTS: list[str] = [
    "activate_my_card", "age_limit", "apple_pay_or_google_pay", "atm_support",
    "automatic_top_up", "balance_not_updated_after_bank_transfer",
    "balance_not_updated_after_cheque_or_cash_deposit", "beneficiary_not_allowed",
    "cancel_transfer", "card_about_to_expire", "card_acceptance",
    "card_arrival", "card_delivery_estimate", "card_linking",
    "card_not_working", "card_payment_fee_charged",
    "card_payment_not_recognised", "card_payment_wrong_amount_of_money_charged",
    "card_swallowed", "cash_withdrawal_charge", "cash_withdrawal_not_recognised",
    "change_pin", "complaint", "contactless_not_working", "country_support",
    "declined_card_payment", "declined_cash_withdrawal", "declined_transfer",
    "direct_debit_payment_not_recognised", "disposable_card_limits",
    "edit_personal_details", "exchange_charge", "exchange_rate",
    "exchange_via_app", "extra_charge_on_statement", "failed_transfer",
    "fiat_currency_support", "get_disposable_virtual_card", "get_physical_card",
    "getting_spare_card", "getting_virtual_card", "lost_or_stolen_card",
    "lost_or_stolen_phone", "order_physical_card", "passcode_forgotten",
    "pending_card_payment", "pending_cash_withdrawal", "pending_top_up",
    "pending_transfer", "pin_blocked", "receiving_money", "refund_not_showing_up",
    "request_refund", "reverted_card_payment", "supported_cards_and_currencies",
    "terminate_account", "top_up_by_bank_transfer_charge", "top_up_by_card_charge",
    "top_up_by_cash_or_cheque", "top_up_failed", "top_up_limits",
    "top_up_reverted", "topping_up_by_card", "transaction_charged_twice",
    "transfer_fee_charged", "transfer_into_account",
    "transfer_not_received_by_recipient", "transfer_timing",
    "unable_to_verify_identity", "verify_my_identity",
    "verify_source_of_funds", "verify_top_up", "virtual_card_not_working",
    "visa_or_mastercard", "why_verify_identity", "wrong_amount_of_cash_received",
    "wrong_exchange_rate_for_cash_withdrawal",
]


INTENT_KEYWORDS: dict[str, list[str]] = {
    "activate_my_card": ["activate", "activation", "new card", "enable card"],
    "card_arrival": ["card not received", "not arrived", "card not arrived", "delivery", "deliver", "mailed"],
    "lost_or_stolen_card": [
        "lost", "lost card", "lost my card", "missing card",
        "stolen card", "card stolen", "stolen",
        "suspicious transaction", "unauthorized", "unauthorised", "fraud", "misplaced",
    ],
    "card_payment_wrong_amount_of_money_charged": [
        "wrong amount", "overcharged", "charged twice", "incorrect charge",
    ],
    "transfer_not_received_by_recipient": [
        "transfer not received", "recipient did not receive", "money not arrived",
        "wire missing", "transfer has not arrived",
    ],
    "wrong_amount_of_cash_received": ["atm", "dispensed", "withdrawn wrong"],
    "reverted_card_payment": ["reversed", "reverted", "payment returned"],
    "pending_cash_withdrawal": ["pending withdrawal", "withdrawal pending"],
    "cancel_transfer": ["cancel transfer", "stop transfer", "cancel scheduled"],
    "change_pin": ["change pin", "reset pin", "pin"],
    "request_refund": ["refund", "money back", "return payment"],
    "verify_my_identity": ["verify identity", "verification", "kyc", "passport", "national id"],
    "beneficiary_not_allowed": ["beneficiary not allowed", "blocked beneficiary", "recipient restricted"],
    "complaint": ["complaint", "complain", "unhappy", "bad service"],
    "card_swallowed": ["card swallowed", "atm ate", "machine kept my card"],
    "failed_transfer": ["failed transfer", "transfer failed"],
    "top_up_failed": ["top up failed", "top-up failed", "failed to top up"],
    "declined_card_payment": ["declined", "card declined", "payment declined"],
    "passcode_forgotten": ["forgot passcode", "forgotten password", "reset password"],
    "cash_withdrawal_not_recognised": ["cash withdrawal not recognised", "atm withdrawal not mine"],
    "card_payment_not_recognised": ["card payment not recognised", "payment not mine"],
    "terminate_account": ["close account", "terminate account", "delete account"],
    "exchange_rate": ["exchange rate", "conversion rate", "currency rate"],
    "getting_virtual_card": ["virtual card", "digital card"],
    "getting_spare_card": ["spare card", "replacement card"],
}


# ---------------------------------------------------------------------------
# Lazy-load gRPC stubs (generated files sit next to server.py)
# ---------------------------------------------------------------------------

def _load_grpc_stubs():
    """Import the generated gRPC stubs, adding their directory to sys.path."""

    stub_dir = Path(__file__).resolve().parents[3]  # /src in container
    if str(stub_dir) not in sys.path:
        sys.path.insert(0, str(stub_dir))

    import intent_service_pb2
    import intent_service_pb2_grpc
    return intent_service_pb2, intent_service_pb2_grpc


# ---------------------------------------------------------------------------
# Data class
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class IntentPrediction:
    """Normalised output produced by the intent service."""

    intent: str
    confidence: float
    reason: str


# ---------------------------------------------------------------------------
# Detection node
# ---------------------------------------------------------------------------

class IntentDetectionNode:
    """Predict intent using the remote Colab gRPC server, with keyword fallback."""

    def run(self, message: str) -> IntentPrediction:
        """Return the best intent prediction for a customer message."""

        remote = self._predict_with_grpc(message)
        if remote is not None:
            return remote

        return self._predict_with_rules(message)

    # ------------------------------------------------------------------
    # Remote gRPC inference (Colab Pinggy TCP tunnel)
    # ------------------------------------------------------------------

    def _predict_with_grpc(self, message: str) -> IntentPrediction | None:
        """Call the gRPC server and return a prediction, or None on failure."""

        target = settings.INTENT_API_URL.strip()
        if not target:
            return None  # not configured → skip to keyword fallback

        try:
            pb2, pb2_grpc = _load_grpc_stubs()
            with grpc.insecure_channel(target) as channel:
                stub = pb2_grpc.IntentServiceStub(channel)
                response = stub.IntentRecognizer(
                    pb2.IntentRequest(message=message),
                    timeout=settings.INTENT_API_TIMEOUT,
                )

            intent = self._normalize_label(str(response.intent))
            confidence = max(0.0, min(1.0, float(response.confidence)))
            return IntentPrediction(
                intent=intent,
                confidence=confidence,
                reason="Predicted by remote Qwen3-LoRA gRPC intent server (Colab).",
            )

        except Exception as exc:  # noqa: BLE001
            print(
                f"[intent_node] Remote gRPC server unavailable, falling back to rules: {exc}",
                flush=True,
            )
            return None

    # ------------------------------------------------------------------
    # Local keyword-rule fallback
    # ------------------------------------------------------------------

    def _predict_with_rules(self, message: str) -> IntentPrediction:
        text = f" {message.lower()} "
        tokens = set(re.findall(r"[a-z0-9]+", text))
        scores: dict[str, float] = {label: 0.0 for label in KNOWN_INTENTS}

        for label, keywords in INTENT_KEYWORDS.items():
            score = 0.0
            for keyword in keywords:
                if keyword in text:
                    score += 2.0 if " " in keyword else 1.0
            score += 0.25 * len(tokens & set(label.split("_")))
            scores[label] = score

        intent, raw_score = max(scores.items(), key=lambda item: item[1])
        total = sum(scores.values())
        if raw_score <= 0 or total <= 0:
            return IntentPrediction(
                intent="unknown",
                confidence=0.0,
                reason="No remote gRPC server configured and no keyword rule matched.",
            )

        return IntentPrediction(
            intent=intent,
            confidence=round(raw_score / total, 4),
            reason="Predicted by local keyword fallback inside the gRPC Intent Service.",
        )

    # ------------------------------------------------------------------
    # Label normalisation
    # ------------------------------------------------------------------

    def _normalize_label(self, raw: str) -> str:
        raw_clean = raw.strip().lower().replace(" ", "_").replace("-", "_")
        if raw_clean in KNOWN_INTENTS:
            return raw_clean

        for label in KNOWN_INTENTS:
            if raw_clean in label or label in raw_clean:
                return label

        return "unknown"
