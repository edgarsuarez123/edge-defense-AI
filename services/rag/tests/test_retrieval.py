"""
services/rag/tests/test_retrieval.py — characterization tests for services/rag/retrieval.py.

"Characterization" = they pin down what the code does TODAY, so the deepening refactor in the
next commits can change the structure without changing behaviour. They run against the
hand-written corpus in fixtures.py (see its docstring for the vector axes).

Known ranking, query "wind limit" = pure weather axis (cosine to each chunk):
    alpha#0 1.00 > alpha#1 0.97 > bravo#3 0.83 > alpha#3 0.39 > everything else 0.00
"""

import pytest

from services.rag import retrieval
from services.rag.tests.conftest import FakeEmbedder, FakeReranker
from services.rag.tests.fixtures import TRAP, vec

WIND = "wind limit"
HYBRID_Q = "Matrice 300 RTK wind limit"  # weather vector, but the words match the trap chunk
QUERIES = {
    WIND: vec(weather=1.0),
    HYBRID_Q: vec(weather=1.0),
    "jamming": vec(jamming=1.0),
}


def ids(candidates):
    """[(source_doc, chunk_index), ...] so assertions read like the fixture table."""
    return [(c["source"], c["metadata"]["chunk_index"]) for c in candidates]


@pytest.fixture(autouse=True)
def fake_models(monkeypatch):
    """Swap the 270MB embedder for FakeEmbedder in every test in this file."""
    monkeypatch.setattr(retrieval, "_get_embedder", lambda: FakeEmbedder(QUERIES))


# --- vector stage -----------------------------------------------------------

def test_vector_candidates_are_ordered_by_cosine(corpus):
    got = ids(retrieval.retrieve_candidates(WIND, fetch_k=4))
    assert got == [
        ("alpha_flight_rules.pdf", 0),
        ("alpha_flight_rules.pdf", 1),
        ("bravo_counter_uas.pdf", 3),
        ("alpha_flight_rules.pdf", 3),
    ]


def test_vector_candidates_report_cosine_similarity(corpus):
    top = retrieval.retrieve_candidates(WIND, fetch_k=1)[0]
    assert top["cosine"] == pytest.approx(1.0, abs=1e-5)


def test_fetch_k_limits_the_number_of_candidates(corpus):
    assert len(retrieval.retrieve_candidates(WIND, fetch_k=3)) == 3


# --- hybrid stage -----------------------------------------------------------

def test_vector_only_cannot_see_the_keyword_chunk(corpus):
    got = ids(retrieval.retrieve_candidates(HYBRID_Q, fetch_k=3, mode="vector"))
    assert TRAP not in got


def test_hybrid_surfaces_the_keyword_chunk(corpus):
    got = ids(retrieval.retrieve_candidates(HYBRID_Q, fetch_k=3, mode="hybrid"))
    assert TRAP in got
    assert len(got) == 3  # RRF output is truncated back to fetch_k


def test_unknown_mode_raises(corpus):
    with pytest.raises(ValueError, match="unknown retrieval mode"):
        retrieval.retrieve_candidates(WIND, fetch_k=3, mode="bogus")


# --- source_filter ----------------------------------------------------------

def test_source_filter_keeps_only_matching_documents(corpus):
    got = retrieval.retrieve_candidates(WIND, fetch_k=12, source_filter="bravo")
    assert got and all(c["source"].startswith("bravo") for c in got)


def test_source_filter_with_no_match_returns_empty_list(corpus):
    assert retrieval.retrieve_candidates(WIND, fetch_k=5, source_filter="zzz") == []


# --- rerank stage -----------------------------------------------------------

def test_rerank_orders_by_score_descending_and_adds_score(corpus, monkeypatch):
    # Fake cross-encoder that loves anything mentioning jamming, whatever the vectors said.
    fake = FakeReranker(lambda q, passage: 1.0 if "Jamming" in passage else 0.0)
    monkeypatch.setattr(retrieval, "_get_reranker", lambda name=None: fake)

    # fetch_k=12 = the whole corpus, so the jamming chunk is guaranteed to be a candidate
    # (it has cosine 0 against a weather query and would tie with others at a small fetch_k).
    cands = retrieval.retrieve_candidates(WIND, fetch_k=12)
    assert ids(cands)[0] == ("alpha_flight_rules.pdf", 0)  # vector order puts wind first...
    ranked = retrieval.rerank(WIND, cands)                 # ...the reranker overrules it

    scores = [c["score"] for c in ranked]
    assert scores == sorted(scores, reverse=True)
    assert "Jamming" in ranked[0]["content"]


def test_rerank_of_nothing_is_nothing():
    assert retrieval.rerank("anything", []) == []


# --- pure function, no database --------------------------------------------

def test_rrf_rewards_appearing_in_both_lists():
    a = {"id": "a", "cosine": 0.9}
    b = {"id": "b", "cosine": None}
    c = {"id": "c", "cosine": 0.5}
    # a is rank 1 in list one and rank 2 in list two; b and c each appear once.
    fused = retrieval._rrf([a, c], [b, a])
    assert [x["id"] for x in fused] == ["a", "b", "c"]
