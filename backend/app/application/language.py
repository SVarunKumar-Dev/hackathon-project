"""Light script and word-list language detection for the five supported styles."""

import re

from app.domain.entities import Language

_PLACEHOLDER = re.compile(r"\[(?:AADHAAR|PAN|PHONE)\]")
_WORD = re.compile(r"[a-z]+")

# Romanised Hindi words that are not also common English words.
_HINGLISH = frozenset(
    """mera meri mere mujhe mujhko kitna kitne kitni hai hain hoga batao bataiye bata dikhao
    dikha karo kardo karna nahi nahin kya kab kaise kahan aap apna apni paisa paise khata
    chahiye chahta chahti ka ki ke ko hum tum wala wali abhi baje khulta khulti raha rahi
    gaya gayi liye kholo band kitna pichle pichhle saare sare bhool bhul jao jaao
    sab tum kaise""".split()
)
# Romanised Tamil words that are not also common English words.
_TANGLISH = frozenset(
    """en enna ennoda evvalavu evlo evalo irukku iruku irukka sollu solunga sollunga venum
    vendum venuma panna pannunga pannu pannanum panra theriyuma theriyala illa illai epdi
    eppadi eppo eppodhu enakku enaku unga ungal kaattu kaatu paaka kidaikkum romba seri
    aachu mudiyuma podu poduga kudunga oda kitta irukkuma ella ellam avanga kudu
    marandhudu""".split()
)


def detect_language(text: str) -> Language:
    cleaned = _PLACEHOLDER.sub(" ", text)
    devanagari = sum("ऀ" <= c <= "ॿ" for c in cleaned)
    tamil = sum("஀" <= c <= "௿" for c in cleaned)
    if devanagari or tamil:
        return Language.HINDI if devanagari >= tamil else Language.TAMIL

    words = _WORD.findall(cleaned.casefold())
    if not words:
        return Language.UNKNOWN
    hindi_hits = sum(w in _HINGLISH for w in words)
    tamil_hits = sum(w in _TANGLISH for w in words)
    if hindi_hits == 0 and tamil_hits == 0:
        return Language.ENGLISH
    return Language.TANGLISH if tamil_hits > hindi_hits else Language.HINGLISH
