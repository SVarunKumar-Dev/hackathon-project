"""Rule-based intent detection for the five supported requests."""

import re

from app.domain.entities import Intent


def _c(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.IGNORECASE)


_CARD = _c(r"\b(cards?|debit|credit|atm)\b|कार्ड|கார்டு")
_BLOCK = _c(
    r"\b(block|blok|freeze|hotlist|lost|stolen|band|disable|cancel|suspend|deactivate|"
    r"kho|khoya|chori|gum|thirudu|tholainthu|tholanju)\b"
    r"|ब्लॉक|बंद|खो|चोरी|தடை|பிளாக்|தொலைந்|திருட"
)
_LOAN = _c(r"\b(loan|emi|karz|karja)\b|लोन|कर्ज|ऋण|கடன்|இஎம்ஐ")
_BRANCH = _c(r"\b(branch|shakha)\b|शाखा|கிளை")
_TIMING = _c(
    r"\b(timings?|hours|khulta|khulti|khulte|khulega|open|opens|opening|closing|close|closes)\b"
    r"|समय|खुल|நேரம்|திறக்"
)
_BANK = _c(r"\b(bank|atm)\b|बैंक|வங்கி")
_TRANSACTIONS = _c(
    r"\b(transactions?|txns?|statement|history|passbook|recent|last\s+\d+)\b"
    r"|लेनदेन|ट्रांजेक्शन|स्टेटमेंट|பரிவர்த்தனை|ஸ்டேட்மென்ட்"
)
_BALANCE = _c(r"\b(balance|bal|funds)\b|बैलेंस|बैलन्स|शेष|பேலன்ஸ்|இருப்பு|\bkitne paise\b")


def detect_intent(text: str) -> Intent:
    """First match wins. Only call this for messages already classified as allow."""
    if _CARD.search(text) and _BLOCK.search(text):
        return Intent.CARD_BLOCK
    if _LOAN.search(text):
        return Intent.LOAN_STATUS
    if _BRANCH.search(text) or (_TIMING.search(text) and _BANK.search(text)):
        return Intent.BRANCH_TIMING
    if _TRANSACTIONS.search(text):
        return Intent.RECENT_TRANSACTIONS
    if _BALANCE.search(text):
        return Intent.BALANCE
    return Intent.UNKNOWN
