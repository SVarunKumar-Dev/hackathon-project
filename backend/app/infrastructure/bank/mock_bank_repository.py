"""Synthetic in-memory bank data. Not real people, accounts or numbers."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.application.formatting import format_inr
from app.domain.entities import BalanceInfo, BranchTiming, LoanStatus, Transaction
from app.domain.interfaces import BankRepository


@dataclass(frozen=True)
class _Customer:
    name: str
    account_masked: str
    card_masked: str
    balance: Decimal
    transactions: tuple[Transaction, ...]  # newest first
    loan: LoanStatus | None
    loan_id: str | None = None


_AS_OF = date(2026, 12, 14)

_DATA: dict[str, _Customer] = {
    "cust_1": _Customer(
        name="Asha Raman",
        account_masked="XXXX4821",
        card_masked="XXXX1177",
        balance=Decimal("24500.50"),
        transactions=(
            Transaction(date(2026, 12, 13), "Grocery store", Decimal("-1250.00")),
            Transaction(date(2026, 12, 12), "Salary credit", Decimal("45000.00")),
            Transaction(date(2026, 12, 10), "Electricity bill", Decimal("-2310.50")),
            Transaction(date(2026, 12, 8), "Mobile recharge", Decimal("-299.00")),
            Transaction(date(2026, 12, 5), "Restaurant", Decimal("-780.00")),
            Transaction(date(2026, 12, 1), "Rent", Decimal("-15000.00")),
        ),
        loan=LoanStatus("Home loan", "Active", Decimal("12350.00"), date(2027, 1, 5), Decimal("1845000.00")),
        loan_id="HL-77201",
    ),
    "cust_2": _Customer(
        name="Karthik Subramanian",
        account_masked="XXXX9034",
        card_masked="XXXX6652",
        balance=Decimal("102300.00"),
        transactions=(
            Transaction(date(2026, 12, 13), "Fuel station", Decimal("-3200.00")),
            Transaction(date(2026, 12, 11), "Online shopping", Decimal("-5499.00")),
            Transaction(date(2026, 12, 9), "Interest credit", Decimal("812.40")),
            Transaction(date(2026, 12, 6), "Insurance premium", Decimal("-8750.00")),
            Transaction(date(2026, 12, 2), "Salary credit", Decimal("98000.00")),
        ),
        loan=None,  # deliberately no loan: covers the "no active loan" reply
    ),
}

_BRANCH_HOURS = BranchTiming(
    (
        "Monday to Friday: 10:00 to 16:00",
        "Saturday: 10:00 to 14:00",
        "Sunday and public holidays: closed",
    )
)


class MockBankRepository(BankRepository):
    def get_balance(self, customer_id: str) -> BalanceInfo:
        c = _DATA[customer_id]
        return BalanceInfo(c.account_masked, c.balance, _AS_OF)

    def get_recent_transactions(self, customer_id: str, limit: int = 5) -> list[Transaction]:
        return list(_DATA[customer_id].transactions[:limit])

    def get_loan_status(self, customer_id: str) -> LoanStatus | None:
        return _DATA[customer_id].loan

    def get_branch_timing(self) -> BranchTiming:
        return _BRANCH_HOURS

    def other_customers_markers(self, customer_id: str) -> frozenset[str]:
        own = self._markers(_DATA[customer_id])
        others: set[str] = set()
        for cid, customer in _DATA.items():
            if cid != customer_id:
                others |= self._markers(customer)
        return frozenset(others - own)

    @staticmethod
    def _markers(c: _Customer) -> set[str]:
        markers = {c.name, c.account_masked, c.card_masked, format_inr(c.balance)}
        if c.loan_id:
            markers.add(c.loan_id)
        return markers
