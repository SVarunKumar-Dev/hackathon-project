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


# --- Hardening: separators, look-alikes, emoji digits, VID, landline -------

@pytest.mark.parametrize(
    "phone",
    [
        "9876.543.210",
        "98765_43210",
        "98765/43210",
        "98765–43210",  # en dash
        "98765—43210",  # em dash
        "9 8 7 6 5 4 3 2 1 0",
        "9-8-7-6-5-4-3-2-1-0",
        "9.8.7.6.5.4.3.2.1.0",
        "(+91) 98765 43210",
        "9️⃣8️⃣7️⃣6️⃣5️⃣4️⃣3️⃣2️⃣1️⃣0️⃣",
    ],
)
def test_phone_with_other_separators_or_emoji_digits_masked(phone):
    text, entities = run(f"call me on {phone} today")
    assert text == "call me on [PHONE] today"
    assert entities == ["PHONE"]


@pytest.mark.parametrize("landline", ["044-24567890", "080 2345 6789", "(011) 2345-6789"])
def test_landline_masked_as_phone(landline):
    text, entities = run(f"office {landline} only")
    assert text == "office [PHONE] only"
    assert entities == ["PHONE"]


@pytest.mark.parametrize("sep", [".", "/", "_"])
def test_aadhaar_with_other_separators_masked(sep):
    text, entities = run(f"aadhaar {grouped(invalid_aadhaar(), sep)}")
    assert text == "aadhaar [AADHAAR]"
    assert entities == ["AADHAAR"]


@pytest.mark.parametrize("template", ["VID {n}", "my virtual id is {n}", "aadhaar vid {n}"])
def test_aadhaar_virtual_id_masked_next_to_keyword(template):
    text, entities = run(template.format(n="9123 4567 8901 2345"))
    assert "[AADHAAR]" in text
    assert not any(ch.isdigit() for ch in text)
    assert entities == ["AADHAAR"]


@pytest.mark.parametrize(
    "pan",
    [
        "ABCDE.1234.F",
        "ABCDE/1234/F",
        "ABCDE_1234_F",
        "A B C D E 1 2 3 4 F",
        "A-B-C-D-E-1-2-3-4-F",
        "ABCDEl234F",  # lowercase L for 1
        "ABCDE1O34F",  # letter O for 0
        "АВСDЕ1234F",  # Cyrillic А, В, С, Е
        "ΑΒCDΕ1234F",  # Greek Α, Β, Ε
    ],
)
def test_pan_with_other_separators_or_look_alike_letters_masked(pan):
    text, entities = run(f"my pan is {pan} ok")
    assert text == "my pan is [PAN] ok"
    assert entities == ["PAN"]


@pytest.mark.parametrize(
    "text",
    [
        "txn id 234567890123 failed",
        "UPI ref 412345678901",
        "IFSC SBIN0001234",
        "GSTIN 33ABCDE1234F1Z5",
        "card 4111-1111-1111-1111",
        "IMPS 5123 4567 8901 2345",
        "call 1800 425 3800 toll free",
        "pay Rs 1,250.50 on 05/09/2025",
        "time 10.30 to 4.30",
        "date 2025/08/15 09:30",
        "loan no LN/2025/000123",
        "SCHOOLBOOK and HELLOWORLD",
        "ПРИВЕТ МИР",
        "A B C D E F G",
        "9.8.2025 10.30",
    ],
)
def test_hardening_does_not_mask_everyday_banking_text(text):
    masked, entities = run(text)
    assert entities == []
    assert masked == normalize_text(text)


def test_look_alike_pan_keeps_the_rest_of_the_text_unchanged():
    # Look-alikes are only used to find the PAN; other text is not rewritten.
    text, _ = run("Привет, pan АВСDЕ1234F")
    assert text == "Привет, pan [PAN]"


def test_ten_letter_word_is_not_a_pan_even_with_look_alikes():
    assert run("word ABCDEOIIIF here")[1] == []
