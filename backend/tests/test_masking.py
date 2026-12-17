import pytest

from app.application.normalizer import normalize_text
from app.infrastructure.masking import verhoeff
from app.infrastructure.masking.regex_masker import RegexPiiMasker

masker = RegexPiiMasker()


def run(text: str):
    """Same order as the pipeline: normalise, then mask."""
    result = masker.mask(normalize_text(text))
    return result.text, [e.value for e in result.entities]


def valid_aadhaar(payload: str = "23456789012"[:11]) -> str:
    number = payload + verhoeff.check_digit(payload)
    assert verhoeff.is_valid(number)
    return number


def invalid_aadhaar() -> str:
    number = "234567890123"
    assert not verhoeff.is_valid(number)
    return number


def grouped(n: str, sep: str) -> str:
    return sep.join([n[:4], n[4:8], n[8:]])


# --- Aadhaar ---------------------------------------------------------------

@pytest.mark.parametrize("sep", ["", " ", "-"])
def test_valid_aadhaar_masked_without_context(sep):
    text, entities = run(f"number {grouped(valid_aadhaar(), sep)} please")
    assert text == "number [AADHAAR] please"
    assert entities == ["AADHAAR"]


@pytest.mark.parametrize(
    "template",
    [
        "my aadhaar is {n}",
        "Aadhar number: {n}",
        "UID {n}",
        "mera aadhaar {n} hai",
        "मेरा आधार {n} है",
        "என் ஆதார் எண் {n}",
        "{n} is my aadhaar",
    ],
)
def test_checksum_failing_aadhaar_masked_in_identity_context(template):
    text, entities = run(template.format(n=grouped(invalid_aadhaar(), " ")))
    assert "[AADHAAR]" in text
    assert "2345" not in text
    assert entities == ["AADHAAR"]


def test_checksum_failing_number_without_context_is_not_masked():
    text, entities = run(f"reference {invalid_aadhaar()} noted")
    assert entities == []
    assert invalid_aadhaar() in text


def test_aadhaar_in_indic_digits_is_masked_after_normalisation():
    n = grouped(invalid_aadhaar(), " ")
    devanagari = n.translate(str.maketrans("0123456789", "०१२३४५६७८९"))
    text, entities = run(f"आधार {devanagari}")
    assert text == "आधार [AADHAAR]"
    assert entities == ["AADHAAR"]


def test_zero_width_split_aadhaar_is_masked():
    n = valid_aadhaar()
    split = n[:4] + "​" + n[4:8] + "‍" + n[8:]
    text, _ = run(f"id {split}")
    assert text == "id [AADHAAR]"


def test_valid_looking_number_after_account_keyword_not_masked():
    text, entities = run(f"account number {valid_aadhaar()}")
    assert entities == []
    assert valid_aadhaar() in text


def test_sixteen_digit_card_number_not_masked_as_aadhaar():
    text, entities = run("card 4111 1111 1111 1111 blocked")
    assert entities == []
    assert text == "card 4111 1111 1111 1111 blocked"


def test_aadhaar_starting_with_0_or_1_needs_context():
    n = "1" + valid_aadhaar()[1:]
    text, entities = run(f"ref {n}")
    assert entities == []


# --- PAN -------------------------------------------------------------------

@pytest.mark.parametrize(
    "pan",
    ["ABCDE1234F", "abcde1234f", "AbCdE1234f", "ABCDE 1234 F", "ABCDE-1234-F", "ABCDE1234 F"],
)
def test_pan_masked(pan):
    text, entities = run(f"my pan is {pan} ok")
    assert text == "my pan is [PAN] ok"
    assert entities == ["PAN"]


def test_year_like_prose_not_masked_as_pan():
    text, entities = run("loan taken in march 2024 a long time ago")
    assert entities == []
    assert "march 2024 a" in text


def test_pan_not_matched_inside_longer_word():
    text, entities = run("XABCDE1234FY and ABCDE12345F")
    assert entities == []


# --- Phone -----------------------------------------------------------------

@pytest.mark.parametrize(
    "phone",
    [
        "9876543210",
        "98765 43210",
        "98765-43210",
        "987 654 3210",
        "+91 98765 43210",
        "+91-9876543210",
        "+919876543210",
        "91 9876543210",
        "919876543210",
        "0091 98765 43210",
        "09876543210",
        "6123456789",
    ],
)
def test_phone_masked(phone):
    text, entities = run(f"call me on {phone} today")
    assert text == "call me on [PHONE] today"
    assert entities == ["PHONE"]


def test_indic_digit_and_zero_width_phone_masked():
    assert run("नंबर ९८७६५४३२१०")[0] == "नंबर [PHONE]"
    assert run("௯௮௭௬௫௪௩௨௧௦")[0] == "[PHONE]"
    assert run("98765​43210")[0] == "[PHONE]"


def test_phone_right_after_amount_is_masked():
    text, entities = run("send 5000 9876543210")
    assert text == "send 5000 [PHONE]"
    assert entities == ["PHONE"]


def test_five_digit_numbers_not_phone():
    assert run("pin 560001 and 12345")[1] == []


# --- Amounts and dates must not be masked ---------------------------------

@pytest.mark.parametrize(
    "text",
    [
        "Rs 5000 transfer karo",
        "Rs. 50,000 bhejo",
        "₹1,00,000 loan",
        "₹ 1,25,000.50 balance",
        "balance 24500 rupees",
        "transfer 25000 INR",
        "9,87,65,43,210 total",
        "Rs 9876543210",  # amount-sized number after a currency marker
        "9876543210 rupees",
        "15-08-2025",
        "15/08/2025",
        "2025-08-15",
        "08-09-2025 to 10-09-2025",
        "9-8-2025 10 30",
        "on 1 Jan 2026 at 10:30",
        "26 08 2025 7 30",
        "txn on 15-08-2025 for Rs 2500",
        "EMI 12000 due on 05/09/2025",
        "en balance evvalavu?",
        "mera balance kitna hai",
        "ATM kitne baje khulta hai, 10 baje se 4 baje",
    ],
)
def test_amounts_dates_and_plain_text_are_not_masked(text):
    masked, entities = run(text)
    assert entities == []
    assert masked == normalize_text(text)


# --- Combined / structural -------------------------------------------------

def test_multiple_entities_in_order_and_deduplicated():
    n = grouped(valid_aadhaar(), " ")
    text, entities = run(f"pan abcde1234f aadhaar {n} phone 9876543210 alt 9123456780")
    assert text == "pan [PAN] aadhaar [AADHAAR] phone [PHONE] alt [PHONE]"
    assert entities == ["PAN", "AADHAAR", "PHONE"]


def test_twelve_digit_phone_with_country_code_prefers_phone():
    # 91 + 10-digit mobile must not be reported as Aadhaar.
    text, entities = run("number 919876543210")
    assert entities == ["PHONE"]


def test_masking_is_idempotent():
    once, _ = run("pan ABCDE1234F phone 9876543210")
    twice, entities = run(once)
    assert twice == once
    assert entities == []


def test_no_raw_digits_remain_for_masked_values():
    text, _ = run("call 98765 43210 or +91 98765 43210, pan ABCDE-1234-F")
    assert not any(ch.isdigit() for ch in text)
