"""Tests for quote labels: the matcher, and the metrics running with it."""

from evals.metrics.quote_match import Quote, quote_in_chunk, words
from evals.metrics.retrieval_metrics import hit_at_k, mrr, precision_at_k, recall_at_k

Q = Quote("Wind above 12 m/s is unsafe for small aircraft", grade=2)
ANSWER = "Flight rules. Wind above 12 m/s is unsafe for small aircraft. Do not launch in gusts."
SAME_PAGE_WRONG_PARAGRAPH = "Class B airspace requires ATC authorization before any flight operation begins."


def test_chunk_containing_the_quote_matches():
    assert quote_in_chunk(ANSWER, Q)


def test_case_punctuation_and_line_breaks_do_not_matter():
    assert quote_in_chunk("WIND above\n12 m/s,\nis unsafe -- for small aircraft!", Q)


def test_a_chunk_on_the_same_page_but_without_the_quote_does_not_match():
    assert not quote_in_chunk(SAME_PAGE_WRONG_PARAGRAPH, Q)


def test_a_chunk_that_lost_a_few_words_to_a_boundary_still_matches():
    # a boundary cut the first two words off: 14 of the quote's 16 runs remain (87%, >= 80%)
    long_q = Quote("the remote pilot must maintain visual line of sight with the unmanned aircraft at all times", 2)
    assert quote_in_chunk("pilot must maintain visual line of sight with the unmanned aircraft at all times", long_q)


def test_a_chunk_with_only_half_the_quote_does_not_match():
    long_q = Quote("the remote pilot must maintain visual line of sight with the unmanned aircraft at all times", 2)
    assert not quote_in_chunk("the remote pilot must maintain visual line of sight", long_q)


def test_a_quote_shorter_than_one_run_never_matches():
    assert not quote_in_chunk("wind above", Quote("wind above"))


def test_words_ignores_punctuation():
    assert words("M300-RTK, 2.4 GHz") == ["m300", "rtk", "2", "4", "ghz"]


# --- the metrics with match=quote_in_chunk -------------------------------------

def test_metrics_score_by_quote_not_by_page():
    gold = [Q]
    retrieved = [SAME_PAGE_WRONG_PARAGRAPH, ANSWER]  # right page, wrong paragraph first
    assert hit_at_k(retrieved, gold, 1, quote_in_chunk) == 0.0
    assert hit_at_k(retrieved, gold, 2, quote_in_chunk) == 1.0
    assert mrr(retrieved, gold, quote_in_chunk) == 0.5
    assert precision_at_k(retrieved, gold, 2, quote_in_chunk) == 0.5
    assert recall_at_k(retrieved, gold, 1, quote_in_chunk) == 0.0
