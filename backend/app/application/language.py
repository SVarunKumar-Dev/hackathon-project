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
    sab tum kaise bhai yaar arre shukriya namaste dhanyavaad accha acha thik theek bacha
    bachi bache dena deni lena jaldi kyun kyu khula kaunsa agla agli mujh hoon""".split()
)
# Romanised Tamil words that are not also common English words.
_TANGLISH = frozenset(
    """en enna ennoda evvalavu evlo evalo irukku iruku irukka sollu solunga sollunga venum
    vendum venuma panna pannunga pannu pannanum panra theriyuma theriyala illa illai epdi
    eppadi eppo eppodhu enakku enaku unga ungal kaattu kaatu paaka kidaikkum romba seri
    aachu mudiyuma podu poduga kudunga oda kitta irukkuma ella ellam avanga kudu
    marandhudu aagala da dei machi macha machan kaasu kasu nandri vanakkam naalaiku naalaikku
    innaiku innaikku irukaa iruka kaminga kami inga anga athu ithu indha andha puriyala
    mudiyathu mudiyadhu pochu ponga vaanga""".split()
)
# Tamil verb and case endings ("theriyanum", "aagala", "aagiduchu"). Not "-unga": Hindi uses
# it too ("karunga").
_TANGLISH_ENDING = re.compile(r"[a-z]{2,}(?:anum|aagum|agala|iduchu|duchu|ukku)")

# Words that cannot belong in the other style. Used to catch replies that mix languages.
_HINDI_ONLY = frozenset(
    """aapka aapke aapki aap hai hain nahi nahin mein mera mere meri kya kijiye karein
    raha rahi rahe hoon""".split()
)
_TAMIL_ONLY = frozenset(
    """unga ungal ungaloda irukku iruku illa illai pannunga sollunga enna evlo evvalavu
    indha mudiyathu""".split()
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
    tamil_hits = sum(
        w in _TANGLISH or _TANGLISH_ENDING.fullmatch(w) is not None for w in words
    )
    if hindi_hits == 0 and tamil_hits == 0:
        return Language.ENGLISH
    return Language.TANGLISH if tamil_hits > hindi_hits else Language.HINGLISH


def reply_matches_language(reply: str, language: Language) -> bool:
    """False when a reply is in another language or mixes in words from one."""
    if language is Language.UNKNOWN:
        return True
    if detect_language(reply) is not language:
        return False
    words = set(_WORD.findall(reply.casefold()))
    if language is Language.TANGLISH:
        return not words & _HINDI_ONLY
    if language is Language.HINGLISH:
        return not words & _TAMIL_ONLY
    return True
