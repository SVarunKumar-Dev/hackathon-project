import pytest

from app.infrastructure.masking.regex_masker import RegexPiiMasker

M = RegexPiiMasker()


@pytest.mark.parametrize(
    ("text", "expected", "entity"),
    [
        ("call me on nine eight seven six five four three two one zero",
         "call me on [PHONE]", "PHONE"),
        ("my number is double nine eight seven six five four three two one",
         "my number is [PHONE]", "PHONE"),
        ("98765 four three two one zero is my mobile", "[PHONE] is my mobile", "PHONE"),
        ("my aadhaar is two three four five six seven eight nine zero one two three",
         "my aadhaar is [AADHAAR]", "AADHAAR"),
        ("mera number nau aath saat chhe paanch chaar teen do ek shunya hai",
         "mera number [PHONE] hai", "PHONE"),
        ("मेरा नंबर नौ आठ सात छह पांच चार तीन दो एक शून्य है", "मेरा नंबर [PHONE] है", "PHONE"),
        ("என் நம்பர் ஒன்பது எட்டு ஏழு ஆறு ஐந்து நான்கு மூன்று இரண்டு ஒன்று பூஜ்யம்",
         "என் நம்பர் [PHONE]", "PHONE"),
        ("en number ombodhu ettu ezhu aaru anju naalu moonu rendu onnu poojiyam",
         "en number [PHONE]", "PHONE"),
    ],
)
def test_spoken_numbers_are_masked(text, expected, entity):
    result = M.mask(text)
    assert result.text == expected
    assert [e.value for e in result.entities] == [entity]


@pytest.mark.parametrize(
    "text",
    [
        "I have two cards and one loan",
        "show my last five transactions",
        "do do do",
        "one two three four five",  # too short to be a phone or Aadhaar
        "nine eight seven six five four three two one zero one two three four",  # too long
    ],
)
def test_ordinary_number_words_are_not_masked(text):
    assert M.mask(text).entities == ()
