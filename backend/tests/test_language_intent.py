from decimal import Decimal

import pytest

from app.application.formatting import format_inr
from app.application.intent import detect_intent
from app.application.language import detect_language
from app.domain.entities import Intent, Language


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("what is my balance", Language.ENGLISH),
        ("block my card please", Language.ENGLISH),
        ("mera balance kitna hai", Language.HINGLISH),
        ("loan status batao", Language.HINGLISH),
        ("en balance evvalavu?", Language.TANGLISH),
        ("branch timing enna", Language.TANGLISH),
        ("मेरा बैलेंस कितना है", Language.HINDI),
        ("என் பேலன்ஸ் என்ன", Language.TAMIL),
        ("mera बैलेंस batao", Language.HINDI),  # any Devanagari wins
        ("12345 ???", Language.UNKNOWN),
        ("[PHONE]", Language.UNKNOWN),
        ("my number is [PHONE]", Language.ENGLISH),
    ],
)
def test_detect_language(text, expected):
    assert detect_language(text) is expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("what is my balance", Intent.BALANCE),
        ("en balance evvalavu?", Intent.BALANCE),
        ("मेरा बैलेंस कितना है", Intent.BALANCE),
        ("என் பேலன்ஸ் என்ன", Intent.BALANCE),
        ("show my last 5 transactions", Intent.RECENT_TRANSACTIONS),
        ("mini statement chahiye", Intent.RECENT_TRANSACTIONS),
        ("मेरे पिछले लेनदेन दिखाओ", Intent.RECENT_TRANSACTIONS),
        ("block my card", Intent.CARD_BLOCK),
        ("mera atm card kho gaya", Intent.CARD_BLOCK),
        ("card block karo", Intent.CARD_BLOCK),
        ("मेरा कार्ड ब्लॉक करो", Intent.CARD_BLOCK),
        ("loan status kya hai", Intent.LOAN_STATUS),
        ("my EMI date", Intent.LOAN_STATUS),
        ("branch timing enna", Intent.BRANCH_TIMING),
        ("ATM kitne baje khulta hai", Intent.BRANCH_TIMING),
        ("bank kab khulta hai", Intent.BRANCH_TIMING),
        ("शाखा का समय", Intent.BRANCH_TIMING),
        ("hello", Intent.UNKNOWN),
        ("open an account", Intent.UNKNOWN),
        ("what are my card details", Intent.UNKNOWN),  # a card word alone is not card_block
    ],
)
def test_detect_intent(text, expected):
    assert detect_intent(text) is expected


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        (Decimal("0"), "₹0.00"),
        (Decimal("999.5"), "₹999.50"),
        (Decimal("24500.50"), "₹24,500.50"),
        (Decimal("102300"), "₹1,02,300.00"),
        (Decimal("2450000.5"), "₹24,50,000.50"),
        (Decimal("-1250"), "-₹1,250.00"),
    ],
)
def test_format_inr(amount, expected):
    assert format_inr(amount) == expected
