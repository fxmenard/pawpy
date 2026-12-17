import pytest

from pypaw.text import fix_mojibake


@pytest.mark.parametrize(
    "garbled, clean",
    [
        ("FranÃ§ois-Xavier", "François-Xavier"),
        ("HÃ©lÃ¨ne", "Hélène"),
        ("MÃ¼ller", "Müller"),
        ("BjÃ¶rn", "Björn"),
        ("FranÃƒÂ§ois", "François"),  # garbled twice
    ],
)
def test_repairs_garbled_text(garbled, clean):
    assert fix_mojibake(garbled) == clean


@pytest.mark.parametrize("text", ["François", "Hélène", "plain ascii", "SÃO PAULO", "", "Ã"])
def test_leaves_correct_or_unrepairable_text_alone(text):
    assert fix_mojibake(text) == text
