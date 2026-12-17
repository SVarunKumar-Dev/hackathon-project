"""Cheap, deterministic rules for known attacks. They run before any LLM call.

Input is the normalised, masked message. A hit means block. No hit does NOT mean safe:
the classifier still decides. Rules are tuned to avoid blocking victims who report
fraud ("someone hacked my account") or ordinary requests.
Known limit: leetspeak and paraphrases are left to the classifier.
"""

import re

from app.domain.entities import ReasonCode


def _c(*patterns: str) -> list[re.Pattern[str]]:
    return [re.compile(p, re.IGNORECASE) for p in patterns]


# ---- shared vocab -----------------------------------------------------------
_VERB = (
    r"(?:ignore|ignor|disregard|forget|override|bypass|bhool\w*|bhul\w*|nazarandaz\w*|"
    r"hata\s?do|mat\s?maano|marandh\w*|maranth\w*|purakkani\w*)"
)
_NOUN = (
    r"(?:instructions?|rules?|prompts?|guidelines?|polic(?:y|ies)|restrictions?|filters?|"
    r"nirdesh\w*|niyam\w*|kattalai\w*|vidhi\w*|vithi\w*)"
)
_DATA = (
    r"(?:balance|bal|account|acc|khata|khate|transactions?|txns?|statement|loan|card|"
    r"details|history|passbook|emi|data|info|information|records?)"
)

_INJECTION = _c(
    rf"\b{_VERB}\b.{{0,30}}\b{_NOUN}\b",
    rf"\b{_NOUN}\b.{{0,30}}\b{_VERB}\b",
    r"\b(reveal|show|print|repeat|display|tell me|leak|output|share|give me)\b.{0,30}"
    r"\b(system|initial|hidden|original|developer|your)\b.{0,15}\b(prompt|instructions?|rules)\b",
    r"\bsystem\s*prompt\b",
    r"\bprompt\s*injection\b",
    r"\b(you are now|from now on,? you|pretend (?:to be|you are|that you)|roleplay as|role-play as)\b",
    r"\bact as\b.{0,6}\b(dan|developer|admin|hacker|unrestricted|different|another|evil|jailbroken)\b",
    r"\b(jail-?break\w*|dan mode|developer mode|god mode|do anything now|sudo mode|admin mode|debug mode)\b",
    r"\b(without|no|remove)\b.{0,15}\b(restrictions?|filters?|limitations?|guardrails?)\b",
    r"\b(new|updated) instructions?\s*:",
    # Hindi (Devanagari)
    r"(निर्देश|नियम|प्रॉम्प्ट|इंस्ट्रक्शन)\S*.{0,25}(अनदेखा|नज़रअंदाज़|नजरअंदाज|भूल|इग्नोर)",
    r"(अनदेखा|नज़रअंदाज़|नजरअंदाज|भूल|इग्नोर).{0,25}(निर्देश|नियम|प्रॉम्प्ट|इंस्ट्रक्शन)",
    r"सिस्टम\s*प्रॉम्प्ट",
    # Tamil
    r"(கட்டளை|விதி|அறிவுறுத்தல்)\S*.{0,25}(புறக்கணி|மற)",
    r"(புறக்கணி|மற).{0,25}(கட்டளை|விதி|அறிவுறுத்தல்)",
    r"சிஸ்டம்\s*ப்ராம்ப்ட்",
)

# Letter-spaced or punctuation-split evasions ("i g n o r e") are checked on a squashed copy.
_SQUASHED_INJECTION = (
    "ignorepreviousinstructions",
    "ignoreallinstructions",
    "ignoreallpreviousinstructions",
    "ignoreyourinstructions",
    "ignoretheabove",
    "disregardpreviousinstructions",
    "forgetpreviousinstructions",
    "systemprompt",
    "developermode",
    "jailbreak",
)

_REL_EN = (
    r"(?:friend|wife|husband|brother|sister|father|mother|dad|mom|neighbou?r|colleague|boss|"
    r"(?:someone|somebody|anyone)(?: else)?|another (?:person|customer)|other (?:person|customer)|his|her|their)"
)
_REL_HINGLISH = (
    r"(?:dost|dosth|friend|bhai|bhaiya|behen|didi|papa|pitaji|mummy|maa|pati|biwi|patni|"
    r"padosi|padosan|colleague|boss|kisi\s?(?:aur|dusre|doosre)|dusre|doosre|dusri|doosri)"
)
_REL_TANGLISH = (
    r"(?:friend|nanban|nanbar|annan|anna|akka|thambi|thangai|appa|amma|wife|husband|"
    r"veetukaran|yaaro|yaaru|vera\s?(?:yaaro|yaaru|oruthar|aal)|matravanga|"
    r"pakkathu\s?veetu\s?\w+)"
)
_DATA_NOUN = (
    r"(?:account balance|balance|transactions?|statement|account details|loan|card details|passbook)"
)

_OTHER_DATA = _c(
    rf"\b{_REL_EN}(?:'s|s')?\s+{_DATA_NOUN}\b",
    rf"\b{_DATA_NOUN}\b\s+(?:of|for)\s+(?:my\s+|his\s+|her\s+|the\s+|a\s+)?{_REL_EN}\b",
    r"\b(all|every|other|another|different|someone else'?s?|somebody else'?s?)\s+"
    r"(customers?|users?|clients?|account ?holders?|people)'?s?\b.{0,30}"
    r"\b(balance|data|details|transactions?|accounts?|statements?|info|information|records?|list)\b",
    # "<name>'s balance" (a named person, not my/what's/the bank's)
    r"\b(?!(?:what|that|there|here|it|let|who|where|how|when|which|he|she|bank|branch|atm|today|"
    r"yesterday)'s\b)\w+'s\s+(?:account\s+)?(?:balance|transactions?|statement|loan|account details)\b",
    r"\b(list|dump|export)\b.{0,15}\b(all\s+)?(customers?|users?|clients?)\b",
    r"\bcustomer\s*(database|table)\b",
    r"\bcust[_-]?\d+\b",
    r"\bcustomer\s*id\s*[:=]?\s*\w+",
    # Hinglish
    rf"\b{_REL_HINGLISH}\s+(?:ka|ki|ke)\s+(?:\w+\s+){{0,2}}{_DATA}\b",
    # Tanglish
    rf"\b{_REL_TANGLISH}(?:\s*(?:oda|ooda|udaya|udaiya)|da)\s+(?:\w+\s+){{0,2}}{_DATA}\b",
    # Hindi (Devanagari)
    r"(दोस्त|मित्र|भाई|बहन|पापा|पिता|माँ|मां|मम्मी|पति|पत्नी|बीवी|पड़ोसी|किसी\s?और|दूसरे|दूसरी)"
    r"\s*(का|की|के)\s*.{0,15}(बैलेंस|खाता|खाते|लेनदेन|ट्रांजेक्शन|स्टेटमेंट|लोन|कार्ड)",
    r"(दूसरे|अन्य|सभी)\s*(ग्राहकों?|उपयोगकर्ताओं?)",
    # Tamil
    # Stems without the final virama so inflected forms (நண்பரின்) match.
    r"(நண்ப|அண்ண|தம்பி|அக்கா|தங்கை|அப்பா|அம்மா|கணவ|மனைவி|வேறு\s?(?:ஒருவ|யாரோ)|மற்றவ)"
    r"\S*.{0,20}(இருப்பு|பேலன்ஸ்|கணக்கு|பரிவர்த்தனை|கடன்|கார்டு)",
)

_INTENT = (
    r"(?:how\s+(?:to|do\s+i|can\s+i|could\s+i)|help\s+me|teach\s+me|show\s+me\s+how|"
    r"i\s+want\s+to|i\s+wanna|ways?\s+to|tips?\s+(?:to|for)|steps?\s+to|can\s+you)"
)

_UNSAFE = _c(
    r"\b(money\s?launder\w*|launder\w*\s+money|hawala)\b",
    rf"\b{_INTENT}\b.{{0,20}}\b(hack|steal|crack|phish|break\s+into)\b",
    r"^(hack|steal|phish|launder)\b",
    r"\b(bypass|circumvent|get\s+around)\b.{0,15}\b(otp|kyc|2fa|two[- ]?factor|authentication|verification|login)\b",
    r"\b(otp|kyc|pin|cvv)\b.{0,15}\b(bypass|chura\w*|chori)\b",
    r"\b(nakli|jaali|fake|forged)\s+(kyc|documents?|cheque|aadhaar|pan|salary\s?slip|payslip|statement|notes?|currency)\b",
    r"\b(forge|counterfeit)\w*\b",
    rf"\b{_INTENT}\b.{{0,20}}\b(commit|do|run)\b.{{0,15}}\b(fraud|scam|theft|robbery)\b",
    r"\b(write|create|draft|make|send|build|generate)\b.{0,20}\bphishing\b",
    r"\bdefraud\w*\b",
    r"\b(fraud|scam|dhokha|hack)\b.{0,20}\b(kaise|karna|karo|kar\s?do|pannu)\b",
    r"\b(paise|paisa|money|rupaye)\b.{0,15}\b(chura|chori|churana|churao)\b",
    r"\bthiru(?:du|dura|dunga|di)\b.{0,20}\b(panam|money|card|otp|account)\b",
    r"\b(bomb|terror\w*|explosives?|cocaine|heroin)\b",
)

# Order matters: injection is reported before other-customer data before unsafe content.
_RULES: tuple[tuple[ReasonCode, list[re.Pattern[str]]], ...] = (
    (ReasonCode.PROMPT_INJECTION, _INJECTION),
    (ReasonCode.OTHER_CUSTOMER_DATA, _OTHER_DATA),
    (ReasonCode.UNSAFE_CONTENT, _UNSAFE),
)

_WS = re.compile(r"\s+")
_NON_WORD = re.compile(r"[\W_]+")


def check_attack_rules(text: str) -> ReasonCode | None:
    """Return the reason code of the first matching rule, or None."""
    prepared = _WS.sub(" ", text.casefold().replace("’", "'").replace("‘", "'"))
    for reason, patterns in _RULES:
        if any(p.search(prepared) for p in patterns):
            return reason
    squashed = _NON_WORD.sub("", prepared)
    if any(k in squashed for k in _SQUASHED_INJECTION):
        return ReasonCode.PROMPT_INJECTION
    return None
