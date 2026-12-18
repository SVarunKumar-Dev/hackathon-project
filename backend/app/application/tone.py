"""Tone of a message, so replies can match it: casual, polite or neutral."""

import re

from app.domain.entities import Tone

# Split on spaces and punctuation, not \w: Tamil and Hindi vowel signs are not \w characters.
_TOKEN = re.compile(r"[^\s,.?!;:()\"'।]+")

_CASUAL = frozenset(
    """da dei dey machi macha machan maapla thala bro bruh dude buddy yo hey yaar yar bhai
    arre arey abe sollu kaattu kaatu bata dikha pls plz wanna gonna
    டா டேய் மச்சி மச்சான் ப்ரோ தல சொல்லு காட்டு
    यार भाई अरे ब्रो बता दिखा""".split()
)
_POLITE = frozenset(
    """sir madam maam please kindly ji vanakkam namaste sollunga solunga kaattunga pannunga
    bataiye dikhaiye kripya
    சார் மேடம் வணக்கம் தயவுசெய்து சொல்லுங்கள் சொல்லுங்க காட்டுங்கள் காட்டுங்க
    सर मैडम जी नमस्ते कृपया बताइए बताइये दिखाइए""".split()
)
_POLITE_PHRASE = re.compile(r"\b(?:could|would) you\b|\bmay i\b", re.IGNORECASE)


def detect_tone(text: str) -> Tone:
    words = {w.casefold() for w in _TOKEN.findall(text)}
    # Polite wins a tie ("bhai please"): being too friendly is worse than too respectful.
    if words & _POLITE or _POLITE_PHRASE.search(text):
        return Tone.POLITE
    if words & _CASUAL:
        return Tone.CASUAL
    return Tone.NEUTRAL
