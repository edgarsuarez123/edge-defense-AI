"""Hand-computed cases for the pure parts of rag_faithfulness. Run: python -m pytest evals/metrics -q"""

from evals.metrics.rag_faithfulness import faithfulness, is_abstention, is_supported, parse_claims


def test_parse_claims_reads_a_plain_json_array():
    assert parse_claims('["A is 5.", "B is 6."]') == ["A is 5.", "B is 6."]


def test_parse_claims_flattens_the_nested_form_the_model_often_returns():
    assert parse_claims('[["A is 5."], ["B is 6.", "C"]]') == ["A is 5.", "B is 6.", "C"]


def test_parse_claims_reads_an_array_wrapped_in_a_fence_or_prose():
    assert parse_claims('Here you go:\n```json\n["A is 5."]\n```') == ["A is 5."]


def test_parse_claims_drops_non_strings_and_blanks():
    assert parse_claims('["A", 3, "", "  ", null, "B"]') == ["A", "B"]


def test_parse_claims_returns_none_when_unusable_and_empty_list_when_no_claims():
    assert parse_claims("no array here") is None
    assert parse_claims("[unterminated") is None
    assert parse_claims("[]") == []


def test_faithfulness_is_the_supported_share_and_none_without_claims():
    assert faithfulness([True, True, False, True]) == 0.75
    assert faithfulness([]) is None


def test_abstention_is_detected_whatever_the_case_or_spacing():
    assert is_abstention("Not in the  provided\ndocuments.")
    assert not is_abstention("The limit is 12 m/s [1].")


def test_a_real_answer_that_ends_with_the_refusal_is_not_an_abstention():
    # Its claims must still be checked; treating it as a refusal would drop them.
    assert not is_abstention("Night flights need anti-collision lights visible for 3 statute miles [2]. "
                             "Not in the provided documents.")


def test_judge_counts_only_a_leading_yes_as_supported():
    assert is_supported("c", "p", ask=lambda *a: "YES") is True
    assert is_supported("c", "p", ask=lambda *a: " yes.") is True
    assert is_supported("c", "p", ask=lambda *a: "NO") is False
    assert is_supported("c", "p", ask=lambda *a: "The claim is partly YES") is False
