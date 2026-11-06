import pytest

from rag.choices import MAX_OPTION_CHARS, parse_choices

STEM = "A company runs its workloads on premises. Which AWS service will meet this requirement?"
OPTS = {"A": "AWS Cost Explorer", "B": "AWS Budgets", "C": "AWS Pricing Calculator", "D": "AWS Trusted Advisor"}


@pytest.mark.parametrize("text", [
    STEM + "\nA. AWS Cost Explorer\nB. AWS Budgets\nC. AWS Pricing Calculator\nD. AWS Trusted Advisor",
    STEM + " A. AWS Cost Explorer B. AWS Budgets C. AWS Pricing Calculator D. AWS Trusted Advisor",
    STEM + "\n(A) AWS Cost Explorer\n(B) AWS Budgets\n(C) AWS Pricing Calculator\n(D) AWS Trusted Advisor",
    STEM + "\nA) AWS Cost Explorer\nB) AWS Budgets\nC) AWS Pricing Calculator\nD) AWS Trusted Advisor",
    STEM + "\r\n\r\nA.   AWS Cost Explorer \r\nB.  AWS Budgets\r\nC. AWS Pricing Calculator\r\nD. AWS Trusted Advisor\r\n",
])
def test_formats_are_parsed(text):
    assert parse_choices(text) == (STEM, OPTS)


def test_two_options_are_enough_and_five_are_supported():
    assert parse_choices(STEM + " A. yes B. no") == (STEM, {"A": "yes", "B": "no"})
    five = parse_choices(STEM + " A. a1 B. b2 C. c3 D. d4 E. e5")
    assert list(five[1]) == ["A", "B", "C", "D", "E"]


def test_trailing_answer_key_text_is_dropped_from_the_last_option():
    text = STEM + "\nA. one\nB. two\nC. three\nCorrect Answer: C\nExplanation: because"
    assert parse_choices(text)[1] == {"A": "one", "B": "two", "C": "three"}


@pytest.mark.parametrize("text", [
    "What is Amazon S3?",  # no options
    STEM + " A. only one option",  # needs at least two
    STEM + " A. one C. three",  # letters must run in order
    STEM + " B. two C. three",  # must start at A
    "Plan A. is cheaper than the alternative and many people choose it.",  # "A." inside a sentence, no chain
    "A. one B. two",  # no question stem
    STEM + " A. B. C.",  # empty options
    STEM + " Select TWO answers. A. one B. two C. three",  # multi-select is not supported
    "",
])
def test_non_multiple_choice_text_is_not_parsed(text):
    assert parse_choices(text) is None


def test_a_sentence_ending_in_a_letter_does_not_hide_the_real_options():
    text = "Which tier is best for plan A. Choose carefully. A. Standard B. Premium"
    stem, options = parse_choices(text)
    assert options == {"A": "Standard", "B": "Premium"} and stem.endswith("Choose carefully.")


def test_long_options_are_truncated_and_whitespace_is_collapsed():
    stem, options = parse_choices(STEM + " A. " + "word " * 200 + " B.   spaced    out   text")
    assert len(options["A"]) <= MAX_OPTION_CHARS and options["B"] == "spaced out text"
