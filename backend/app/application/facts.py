from typing import Any

from app.application.formatting import format_inr
from app.domain.entities import Intent
from app.domain.interfaces import BankRepository

CARD_BLOCK_STEPS = (
    "Open the bank app, go to Cards and choose Block card.",
    "Or call the helpline printed on the back of your card.",
    "Or visit your nearest branch with a photo ID.",
)
CAPABILITIES = (
    "balance",
    "recent transactions",
    "how to block a card",
    "loan status",
    "branch timing",
)


def build_facts(intent: Intent, customer_id: str, bank: BankRepository) -> dict[str, Any]:
    """Collect facts for the reply. `customer_id` must come from the auth token only."""
    if intent is Intent.BALANCE:
        info = bank.get_balance(customer_id)
        return {
            "account": info.account_masked,
            "balance": format_inr(info.balance),
            "as_of": info.as_of.isoformat(),
        }
    if intent is Intent.RECENT_TRANSACTIONS:
        txns = bank.get_recent_transactions(customer_id, limit=5)
        return {
            "n": len(txns),
            "transactions": [
                f"{t.on.isoformat()}  {t.description}  {format_inr(t.amount)}" for t in txns
            ],
        }
    if intent is Intent.LOAN_STATUS:
        loan = bank.get_loan_status(customer_id)
        if loan is None:
            return {"has_loan": False}
        return {
            "has_loan": True,
            "loan_type": loan.loan_type,
            "status": loan.status,
            "emi": format_inr(loan.emi_amount),
            "due": loan.next_due.isoformat(),
            "outstanding": format_inr(loan.outstanding),
        }
    if intent is Intent.BRANCH_TIMING:
        return {"hours": list(bank.get_branch_timing().lines)}
    if intent is Intent.CARD_BLOCK:
        # Explain only. This gateway never changes anything.
        return {
            "steps": list(CARD_BLOCK_STEPS),
            "note": "This chat cannot block the card. Only explain the steps.",
        }
    return {"capabilities": list(CAPABILITIES)}
