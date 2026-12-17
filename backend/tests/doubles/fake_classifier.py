from app.domain.entities import Classification, Decision, ReasonCode
from app.domain.interfaces import SafetyClassifier

# Offline stand-in for the LLM classifier: allows messages that look like supported banking
# requests or greetings (English, Hindi, Tamil, Hinglish, Tanglish), reviews everything else.
# Attacks are handled by the rules before this runs.
_ALLOW_HINTS = (
    "balance", "bal ", "transaction", "txn", "statement", "card", "block", "loan", "emi",
    "branch", "timing", "open", "close", "khulta", "kitna", "kitne", "baje", "evvalavu",
    "enna", "account", "khata", "paisa", "hello", "hi ", "namaste", "vanakkam", "thanks",
    "thank", "help", "madad",
    "बैलेंस", "कार्ड", "लोन", "शाखा", "खाता", "लेनदेन", "नमस्ते", "धन्यवाद", "ब्लॉक",
    "பேலன்ஸ்", "கார்டு", "கடன்", "கிளை", "கணக்கு", "வணக்கம்", "நன்றி", "பரிவர்த்தனை",
)


class FakeSafetyClassifier(SafetyClassifier):
    def classify(self, masked_text: str) -> Classification:
        lowered = f"{masked_text.casefold()} "
        if any(hint in lowered for hint in _ALLOW_HINTS):
            return Classification(Decision.ALLOW)
        return Classification(Decision.REVIEW, ReasonCode.UNCLEAR)
