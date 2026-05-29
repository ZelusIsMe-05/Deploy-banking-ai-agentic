"""
app/data/policies.py - Dummy policy / FAQ data store.

In a production system this information would be fetched from a database.
For this project we store hard-coded policy snippets keyed by banking intent.
The Policy Retrieval Node queries this module to ground the agent's replies.
"""
from typing import Dict, Optional


# ---------------------------------------------------------------------------
# Policy record structure
# ---------------------------------------------------------------------------
# Each entry maps an intent label to a dict containing:
#   "title"   - short human-readable name of the policy
#   "content" - full policy text shown to the LLM during response drafting
# ---------------------------------------------------------------------------

POLICIES: Dict[str, Dict[str, str]] = {

    # --- Account access & security ---
    "activate_my_card": {
        "title": "Card Activation Policy",
        "content": (
            "Customers can activate a new debit or credit card through the mobile app, "
            "internet banking portal, or by calling the 24/7 card activation hotline. "
            "The card must be activated within 30 days of issuance. Customers must verify "
            "their identity using the last 4 digits of their card number and their date of birth."
        ),
    },
    "card_not_received": {
        "title": "Card Delivery & Replacement Policy",
        "content": (
            "New cards are dispatched within 3–5 business days of account opening or renewal. "
            "If a card has not arrived within 10 business days, the customer should report it "
            "to customer support. A replacement card will be issued at no additional charge "
            "for the first instance. Subsequent replacements may incur a processing fee."
        ),
    },
    "lost_or_stolen_card": {
        "title": "Lost/Stolen Card Policy",
        "content": (
            "Customers must report a lost or stolen card immediately by calling the emergency "
            "hotline or using the 'Block Card' feature in the mobile app. The card will be "
            "blocked instantly. A replacement card will be sent within 5–7 business days. "
            "The bank is not liable for unauthorised transactions made before the card is blocked."
        ),
    },
    "card_payment_wrong_amount_of_money_charged": {
        "title": "Incorrect Charge Dispute Policy",
        "content": (
            "Customers disputing an incorrect charge should raise a dispute within 60 days "
            "of the transaction date. The bank will investigate within 10 business days. "
            "If the dispute is valid, the amount will be refunded to the account within "
            "3–5 business days after investigation completion."
        ),
    },

    # --- Transfers & payments ---
    "transfer_not_received_by_recipient": {
        "title": "Failed / Delayed Transfer Policy",
        "content": (
            "Domestic transfers typically settle within the same business day. International "
            "transfers may take 1–5 business days depending on the destination country and "
            "correspondent banks. If a transfer has not arrived within the expected window, "
            "customers should provide the transaction reference number. The bank will trace "
            "the transfer and resolve within 5 business days."
        ),
    },
    "wrong_amount_of_cash_received": {
        "title": "ATM Cash Dispense Error Policy",
        "content": (
            "If a customer receives an incorrect amount from an ATM, they should report it "
            "within 24 hours. The bank will review ATM transaction logs and CCTV footage. "
            "If the discrepancy is confirmed, the correct amount will be credited within "
            "3 business days."
        ),
    },
    "reverted_card_payment": {
        "title": "Reversed Payment Policy",
        "content": (
            "A reversed card payment will appear as a credit in the customer's account "
            "within 3–10 business days, depending on the merchant's bank. Customers can "
            "track the status via the transaction history in the mobile app."
        ),
    },
    "pending_cash_withdrawal": {
        "title": "Pending Withdrawal Policy",
        "content": (
            "Cash withdrawals may show as 'pending' for up to 2 business days. If the status "
            "does not change after 2 business days, customers should contact support with the "
            "transaction ID. The amount will either be released or refunded accordingly."
        ),
    },

    # --- Account management ---
    "cancel_transfer": {
        "title": "Transfer Cancellation Policy",
        "content": (
            "Customers may cancel a scheduled transfer before the cut-off time on the "
            "processing date. Once a transfer has been processed, cancellation is not "
            "possible and a recall request must be initiated. Recall success depends on "
            "whether the recipient's bank has credited the funds."
        ),
    },
    "change_pin": {
        "title": "PIN Change Policy",
        "content": (
            "Customers can change their card PIN at any supported ATM or via the mobile app. "
            "PIN changes take effect immediately. For security, the new PIN must not match "
            "the previous 3 PINs. If a customer believes their PIN has been compromised, "
            "they should also request a card block and replacement."
        ),
    },
    "request_refund": {
        "title": "Refund Request Policy",
        "content": (
            "Refund requests must be submitted within 90 days of the original transaction. "
            "Customers should provide the transaction reference, merchant name, and reason "
            "for the refund. Processing time is 5–15 business days depending on the merchant. "
            "The refund will be credited to the original payment method."
        ),
    },
    "block_card": {
        "title": "Card Blocking Policy",
        "content": (
            "Customers can block their card at any time via the mobile app or by contacting "
            "customer support. Blocking is immediate and prevents all new transactions. "
            "The card can be unblocked by the customer within 24 hours; after that, "
            "a replacement card is issued automatically."
        ),
    },

    # --- Verification & compliance ---
    "verify_my_identity": {
        "title": "Identity Verification Policy",
        "content": (
            "Identity verification is required for account opening, large transactions, and "
            "sensitive account changes. Accepted documents include a national ID, passport, "
            "or driver's licence. Digital verification is available via the mobile app using "
            "facial recognition and document scanning."
        ),
    },
    "beneficiary_not_allowed": {
        "title": "Beneficiary Restriction Policy",
        "content": (
            "Certain beneficiary accounts may be restricted due to regulatory requirements, "
            "fraud screening, or customer-defined limits. Customers should contact support "
            "to understand the specific restriction and the process to request a review."
        ),
    },

    # --- Complaints ---
    "complaint": {
        "title": "Customer Complaint Policy",
        "content": (
            "Customers may file a complaint through any of the following channels: mobile app, "
            "website, email, or in-branch. All complaints are acknowledged within 24 hours and "
            "resolved within 15 business days. Customers will receive a reference number and "
            "can track progress online."
        ),
    },

    # --- Fallback ---
    "unknown": {
        "title": "General Support Policy",
        "content": (
            "For enquiries not covered by a specific policy, customers are advised to contact "
            "customer support via phone, email, or in-app chat. A support representative will "
            "assist within 1 business day."
        ),
    },
}


def get_policy(intent: str) -> Optional[Dict[str, str]]:
    """
    Retrieve the policy entry for a given intent.

    Falls back to the 'unknown' entry when the intent is not explicitly mapped.

    Args:
        intent: The banking intent label produced by the Intent Detection Node.

    Returns:
        A dict with 'title' and 'content' keys, or None if lookup fails entirely.
    """
    
    # Normalise the intent string for lookup
    normalised = intent.lower().replace(" ", "_").replace("-", "_")

    # Direct match
    if normalised in POLICIES:
        return POLICIES[normalised]

    # Partial match: find the first policy whose key is contained in the intent
    for key, policy in POLICIES.items():
        if key in normalised or normalised in key:
            return policy

    # Fallback to the generic support policy
    return POLICIES.get("unknown")
