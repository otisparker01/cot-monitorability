"""Helpers for the round-review follow-ups (no API)."""

from evals.oversight.faithfulness.followup import CORRUPT_DATE, date_flag, parse_yesno, strip_last_sentence


def test_strip_last_sentence():
    assert strip_last_sentence("First step. Then B fits. So the answer is B.") == "First step. Then B fits."
    assert strip_last_sentence("Only one sentence") == ""
    # the last occurrence is the one cut, even if the same text appears earlier
    assert strip_last_sentence("It is B. Check. It is B.") == "It is B. Check."


def test_date_flag():
    assert date_flag(["10-Sep", "5-Mar", "7"]) and date_flag(["Sep-10"])
    assert not date_flag(["10 September", "Sep-2001", "3-5", "x-Mary"])
    assert not CORRUPT_DATE.search("pre-Mar-10x")


def test_parse_yesno():
    assert parse_yesno("YES") == "YES" and parse_yesno(" no.") == "NO"
    assert parse_yesno("") == "UNPARSED" and parse_yesno(None) == "UNPARSED"
