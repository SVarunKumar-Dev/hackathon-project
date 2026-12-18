"""Replies follow the language and tone of the customer's message."""

import pytest

from app.application.language import detect_language, reply_matches_language
from app.application.static_replies import block_reply, review_reply
from app.application.tone import detect_tone
from app.domain.entities import Intent, Language, ReplyContext, Tone
from app.infrastructure.llm.llm_chat_model import _STYLE, _TONE, SYSTEM_PROMPT, LlmChatModel

SUPPORTED = [lang for lang in Language if lang is not Language.UNKNOWN]


class Scripted:
    def __init__(self, *script):
        self.script, self.calls = list(script), []

    def complete(self, *, system, user, max_tokens, timeout):
        self.calls.append((system, user))
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def context(language: Language, tone: Tone = Tone.NEUTRAL) -> ReplyContext:
    return ReplyContext(Intent.BALANCE, language, "balance", {"balance": "₹1.00"}, tone)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("last 5 transactions kaminga", Language.TANGLISH),
        ("naalaiku bank irukaa", Language.TANGLISH),
        ("yen card work aagala", Language.TANGLISH),
        ("account balance theriyanum", Language.TANGLISH),
        ("card miss aagiduchu", Language.TANGLISH),
        ("shukriya bhai", Language.HINGLISH),
        ("do i have any loan", Language.ENGLISH),
        ("my sister lost her card", Language.ENGLISH),
    ],
)
def test_slang_is_detected(text, expected):
    assert detect_language(text) is expected


def test_hindi_unga_ending_is_not_tanglish():
    assert detect_language("main kal jaunga") is not Language.TANGLISH


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("dei machi balance evlo da", Tone.CASUAL),
        ("bhai balance bata de", Tone.CASUAL),
        ("yo bro whats my balance", Tone.CASUAL),
        ("என் பேலன்ஸ் எவ்ளோ டா", Tone.CASUAL),
        ("यार मेरा बैलेंस", Tone.CASUAL),
        ("sir, loan status sollunga", Tone.POLITE),
        ("could you tell me my balance", Tone.POLITE),
        ("பேலன்ஸ் சொல்லுங்க", Tone.POLITE),
        ("कृपया बैलेंस बताइए", Tone.POLITE),
        ("bhai please balance", Tone.POLITE),
        ("what is my balance", Tone.NEUTRAL),
        ("", Tone.NEUTRAL),
    ],
)
def test_detect_tone(text, expected):
    assert detect_tone(text) is expected


@pytest.mark.parametrize(
    ("language", "reply", "ok"),
    [
        # The mixed reply seen from the live model before this check existed.
        (Language.TANGLISH, "Aapka account la balance ₹24,500.50 irukku.", False),
        (Language.TANGLISH, "Unga account-la balance ₹24,500.50 irukku.", True),
        (Language.TANGLISH, "Your balance is ₹24,500.50.", False),
        (Language.HINGLISH, "Aapka balance ₹24,500.50 hai.", True),
        (Language.HINGLISH, "Aapka balance hai, unga account.", False),
        (Language.HINDI, "आपका बैलेंस ₹24,500.50 है।", True),
        (Language.HINDI, "Aapka balance hai.", False),
        (Language.TAMIL, "உங்க பேலன்ஸ் ₹24,500.50 இருக்கு.", True),
        (Language.ENGLISH, "Your balance is ₹24,500.50.", True),
        (Language.ENGLISH, "Aapka balance hai.", False),
        (Language.UNKNOWN, "Hello!", True),
    ],
)
def test_reply_matches_language(language, reply, ok):
    assert reply_matches_language(reply, language) is ok


@pytest.mark.parametrize("tone", list(Tone))
@pytest.mark.parametrize("language", SUPPORTED)
def test_fixed_replies_are_in_the_customer_language(language, tone):
    assert reply_matches_language(block_reply(language, tone), language)
    assert reply_matches_language(review_reply(language, tone), language)


def test_prompt_carries_style_and_tone_outside_the_protected_system_prompt():
    transport = Scripted("Unga balance ₹1.00 irukku.")
    LlmChatModel(transport, 1).generate(context(Language.TANGLISH, Tone.CASUAL))
    system, user = transport.calls[0]
    assert _STYLE[Language.TANGLISH] in user and _TONE[Tone.CASUAL] in user
    # Quoting the system prompt gets a reply blocked, so the examples must not be in it.
    assert _STYLE[Language.TANGLISH] not in system
    assert system == SYSTEM_PROMPT


def test_mixed_reply_is_corrected_once():
    transport = Scripted("Aapka balance ₹1.00 irukku.", "Unga balance ₹1.00 irukku.")
    reply = LlmChatModel(transport, 1).generate(context(Language.TANGLISH))
    assert reply == "Unga balance ₹1.00 irukku."
    assert len(transport.calls) == 2


@pytest.mark.parametrize("second", ["Aapka balance ₹1.00 hai.", "", TimeoutError()])
def test_failed_correction_keeps_the_first_reply(second):
    transport = Scripted("Aapka balance ₹1.00 irukku.", second)
    reply = LlmChatModel(transport, 1).generate(context(Language.TANGLISH))
    assert reply == "Aapka balance ₹1.00 irukku."
    assert len(transport.calls) == 2


def test_matching_reply_needs_no_extra_call():
    transport = Scripted("Aapka balance ₹1.00 hai.")
    LlmChatModel(transport, 1).generate(context(Language.HINGLISH))
    assert len(transport.calls) == 1


def test_casual_and_polite_block_replies_differ():
    assert block_reply(Language.TANGLISH, Tone.CASUAL) != block_reply(Language.TANGLISH, Tone.POLITE)


def test_casual_slang_examples_use_the_script_of_the_reply():
    transport = Scripted("உங்க பேலன்ஸ் ₹1.00 இருக்கு.")
    LlmChatModel(transport, 1).generate(context(Language.TAMIL, Tone.CASUAL))
    tone_line = next(x for x in transport.calls[0][1].splitlines() if x.startswith("Tone:"))
    assert "மச்சி" in tone_line
    assert "machi" not in tone_line and " da" not in tone_line
