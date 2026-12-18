import unicodedata

# Invisible characters used to split numbers or keywords and slip past pattern checks.
# Note: ZWNJ/ZWJ (U+200C/D) also occur in Indic conjuncts; removing them only affects
# rendering, which is acceptable for a safety copy of the text.
_INVISIBLE = dict.fromkeys(
    [
        0x00AD,  # soft hyphen
        0x180E,  # Mongolian vowel separator
        *range(0x200B, 0x2010),  # zero-width space, ZWNJ, ZWJ, LRM, RLM
        *range(0x202A, 0x202F),  # bidi embeddings/overrides
        0x2060, 0x2061, 0x2062, 0x2063, 0x2064,  # word joiner, invisible operators
        *range(0x2066, 0x206A),  # bidi isolates
        0xFEFF,  # zero-width no-break space / BOM
        # Keycap emoji digits ("9️⃣" = 9 + VS16 + combining keycap): keep the digit.
        0xFE0E, 0xFE0F,  # variation selectors (text / emoji style)
        0x20E3,  # combining enclosing keycap
    ]
)


def _ascii_digit(ch: str) -> str:
    """Map any Unicode decimal digit (Devanagari, Tamil, Arabic-Indic...) to ASCII."""
    if ch.isascii() or unicodedata.category(ch) != "Nd":
        return ch
    return str(unicodedata.digit(ch))


def normalize_text(text: str) -> str:
    """NFKC, strip invisible characters, map non-ASCII digits to ASCII, trim."""
    text = text.translate(_INVISIBLE)
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(_INVISIBLE)  # NFKC can expose new ones
    text = "".join(_ascii_digit(c) for c in text)
    return text.strip()
