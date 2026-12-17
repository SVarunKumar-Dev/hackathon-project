import pytest

from app.application.normalizer import normalize_text
from app.infrastructure.masking import verhoeff


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("९८७६५४३२१०", "9876543210"),  # Devanagari
        ("௯௮௭௬௫௪௩௨௧௦", "9876543210"),  # Tamil
        ("٩٨٧٦٥٤٣٢١٠", "9876543210"),  # Arabic-Indic
        ("９８７６５４３２１０", "9876543210"),  # fullwidth (NFKC)
        ("98765​43210", "9876543210"),  # zero-width space
        ("98‌76‍54﻿3210⁠", "9876543210"),
        ("ＡＢＣＤＥ１２３４Ｆ", "ABCDE1234F"),
        ("  hello world  ", "hello world"),
        ("en balance evvalavu?", "en balance evvalavu?"),
        ("मेरा बैलेंस कितना है?", "मेरा बैलेंस कितना है?"),
    ],
)
def test_normalize(raw, expected):
    assert normalize_text(raw) == expected


def test_idempotent():
    once = normalize_text("९८७६५​४३२१०")
    assert normalize_text(once) == once


def test_verhoeff_known_vector():
    # Standard test vector: payload 236 has check digit 3.
    assert verhoeff.check_digit("236") == "3"
    assert verhoeff.is_valid("2363")
    assert not verhoeff.is_valid("2364")
    assert not verhoeff.is_valid("23a3")
