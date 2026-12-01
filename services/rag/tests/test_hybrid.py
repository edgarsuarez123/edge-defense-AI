"""Pure-function tests for services/rag/hybrid.py: no database, no models."""

from services.rag.hybrid import query_terms, rrf


def test_rrf_rewards_appearing_in_both_lists():
    a = {"id": "a", "cosine": 0.9}
    b = {"id": "b", "cosine": None}
    c = {"id": "c", "cosine": 0.5}
    # a is rank 1 in list one and rank 2 in list two; b and c each appear once.
    fused = rrf([a, c], [b, a])
    assert [x["id"] for x in fused] == ["a", "b", "c"]


def test_rrf_keeps_the_cosine_from_the_list_that_had_one():
    kw_first = {"id": "a", "cosine": None}
    vec = {"id": "a", "cosine": 0.8}
    assert rrf([kw_first], [vec])[0]["cosine"] == 0.8


def test_query_terms_drops_stopwords_and_duplicates_keeps_order():
    assert query_terms("What is the wind limit of the Wind sensor") == ["wind", "limit", "sensor"]


def test_query_terms_keeps_part_numbers_and_single_digits():
    assert query_terms("M300 RTK part 2") == ["m300", "rtk", "part", "2"]


def test_query_terms_empty_when_only_stopwords():
    assert query_terms("what is the") == []
