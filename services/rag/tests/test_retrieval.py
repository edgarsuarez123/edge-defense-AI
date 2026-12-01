"""
services/rag/tests/test_retrieval.py — tests for services/rag/retrieval.py.

Every test crosses the module's one interface (Retriever.search) with a fake embedder and
reranker and the hand-written corpus in fixtures.py (see its docstring for the vector axes).
Nothing here reaches into the SQL or stage functions, so the internals can change freely.

Known ranking, query "wind limit" = pure weather axis (cosine to each chunk):
    alpha#0 1.00 > alpha#1 0.97 > bravo#3 0.83 > alpha#3 0.39 > everything else 0.00
"""

import psycopg2
import pytest

from services.rag.retrieval import Pipeline, RetrievalError, Retriever, _rrf
from services.rag.store import ChunkStore
from services.rag.tests.conftest import FakeEmbedder, FakeReranker
from services.rag.tests.fixtures import TRAP, vec

WIND = "wind limit"
HYBRID_Q = "Matrice 300 RTK wind limit"  # weather vector, but the words match the trap chunk
QUERIES = {
    WIND: vec(weather=1.0),
    HYBRID_Q: vec(weather=1.0),
    "jamming": vec(jamming=1.0),
}

VECTOR_ONLY = Pipeline(candidates="vector", rerank=False)
HYBRID_ONLY = Pipeline(candidates="hybrid", rerank=False)
BM25_ONLY = Pipeline(candidates="bm25", rerank=False)


def ids(passages):
    """[(source_doc, chunk_index), ...] so assertions read like the fixture table."""
    return [(p.source, p.chunk_index) for p in passages]


def loves_jamming(query, passage):
    return 1.0 if "Jamming" in passage else 0.0


@pytest.fixture
def make_retriever(corpus):
    """Retriever wired to the fixture corpus; the reranker is a fake we can inspect."""
    def make(reranker=None, store=None, embedder=None):
        reranker = reranker or FakeReranker(loves_jamming)
        return Retriever(embedder or FakeEmbedder(QUERIES), lambda name: reranker, store or ChunkStore())
    return make


@pytest.fixture
def retriever(make_retriever):
    return make_retriever()


# --- vector candidates ------------------------------------------------------

def test_vector_results_are_ordered_by_cosine(retriever):
    got = retriever.search(WIND, top_k=4, pipeline=VECTOR_ONLY)
    assert ids(got) == [
        ("alpha_flight_rules.pdf", 0),
        ("alpha_flight_rules.pdf", 1),
        ("bravo_counter_uas.pdf", 3),
        ("alpha_flight_rules.pdf", 3),
    ]


def test_vector_score_is_cosine_similarity(retriever):
    top = retriever.search(WIND, top_k=1, pipeline=VECTOR_ONLY)[0]
    assert top.score == pytest.approx(1.0, abs=1e-5)


def test_top_k_limits_the_number_of_passages(retriever):
    assert len(retriever.search(WIND, top_k=3, pipeline=VECTOR_ONLY)) == 3


# --- hybrid candidates ------------------------------------------------------

def test_vector_only_cannot_see_the_keyword_chunk(retriever):
    got = retriever.search(HYBRID_Q, top_k=3, pipeline=Pipeline(rerank=False, fetch_k=3))
    assert TRAP not in ids(got)


def test_hybrid_surfaces_the_keyword_chunk(retriever):
    got = retriever.search(HYBRID_Q, top_k=3, pipeline=Pipeline(candidates="hybrid", rerank=False, fetch_k=3))
    assert TRAP in ids(got)
    assert len(got) == 3  # RRF output is truncated back to the pool size


def test_hybrid_score_is_the_fused_score_in_descending_order(retriever):
    scores = [p.score for p in retriever.search(HYBRID_Q, top_k=5, pipeline=HYBRID_ONLY)]
    assert scores == sorted(scores, reverse=True)


def test_unknown_candidate_mode_is_rejected_before_any_work():
    with pytest.raises(ValueError, match="unknown retrieval mode"):
        Pipeline(candidates="bogus")


# --- source_filter ----------------------------------------------------------

def test_source_filter_keeps_only_matching_documents(retriever):
    got = retriever.search(WIND, top_k=12, source_filter="bravo", pipeline=VECTOR_ONLY)
    assert got and all(p.source.startswith("bravo") for p in got)


@pytest.mark.parametrize("mode", ["vector", "hybrid"])
@pytest.mark.parametrize("wildcard_filter", ["%", "_lpha", "alpha%flight"])
def test_source_filter_wildcards_are_literal_characters(retriever, mode, wildcard_filter):
    # "%" and "_" mean "anything" in a SQL LIKE. The filter is typed by the LLM, so they must
    # be matched as ordinary characters: none of these is a real document-name prefix.
    pipeline = Pipeline(candidates=mode, rerank=False)
    assert retriever.search(WIND, top_k=12, source_filter=wildcard_filter, pipeline=pipeline) == []


def test_source_filter_still_matches_a_real_prefix_containing_an_underscore(retriever):
    # Guards against over-escaping: "alpha_flight" is a genuine prefix and must still match.
    got = retriever.search(WIND, top_k=12, source_filter="alpha_flight", pipeline=VECTOR_ONLY)
    assert got and all(p.source == "alpha_flight_rules.pdf" for p in got)


def test_no_match_is_an_empty_list_not_an_error(retriever):
    assert retriever.search(WIND, top_k=5, source_filter="zzz") == []


# --- rerank -----------------------------------------------------------------

def test_reranker_overrules_vector_order_and_sets_score(retriever):
    pool = Pipeline(rerank=False, fetch_k=12)  # fetch_k=12 = whole corpus: jamming chunk is a candidate
    assert ids(retriever.search(WIND, top_k=12, pipeline=pool))[0] == ("alpha_flight_rules.pdf", 0)

    ranked = retriever.search(WIND, top_k=12, pipeline=Pipeline(rerank=True, fetch_k=12))
    assert "Jamming" in ranked[0].content
    scores = [p.score for p in ranked]
    assert scores == sorted(scores, reverse=True)


def test_default_pipeline_overfetches_three_times_top_k(make_retriever):
    fake = FakeReranker(loves_jamming)
    got = make_retriever(reranker=fake).search(WIND, top_k=2)
    assert fake.seen == [6]  # reranker was asked to score top_k * 3 candidates...
    assert len(got) == 2     # ...but the caller gets only top_k


# --- citations --------------------------------------------------------------

def test_passage_carries_everything_needed_to_cite_it(retriever):
    p = retriever.search(WIND, top_k=1, pipeline=VECTOR_ONLY)[0]
    assert p.citation_key == "alpha_flight_rules.pdf#0"  # stable across re-ingest
    assert p.section_path == "alpha_flight_rules.pdf > section 0"
    assert (p.page_start, p.page_end) == (1, 1)
    assert isinstance(p.chunk_id, str) and p.chunk_id  # internal id, not for citing


# --- failure is not "no results" -------------------------------------------

def test_database_failure_raises_retrieval_error(make_retriever):
    def db_down():
        raise psycopg2.OperationalError("connection refused")

    with pytest.raises(RetrievalError, match="database"):
        make_retriever(store=ChunkStore(connect=db_down)).search(WIND)


def test_embedder_failure_raises_retrieval_error(make_retriever):
    class ModelMissing:
        def embed_query(self, query):
            raise OSError("model files not found")

    with pytest.raises(RetrievalError, match="embedding"):
        make_retriever(embedder=ModelMissing()).search(WIND)


def test_reranker_failure_raises_retrieval_error(make_retriever):
    class Broken:
        def predict(self, pairs):
            raise RuntimeError("out of memory")

    with pytest.raises(RetrievalError, match="reranking"):
        make_retriever(reranker=Broken()).search(WIND)


# --- bm25 candidates --------------------------------------------------------

def test_bm25_mode_finds_the_keyword_chunk_without_the_embedder(make_retriever):
    class NoEmbedder:
        def embed_query(self, q):
            raise AssertionError("bm25 mode must not embed the query")

    got = make_retriever(embedder=NoEmbedder()).search(HYBRID_Q, top_k=3, pipeline=BM25_ONLY)
    assert ids(got)[0] == ("charlie_hardware.pdf", 1)
    assert [p.score for p in got] == sorted((p.score for p in got), reverse=True)


def test_bm25_mode_with_no_matching_word_is_empty_not_an_error(retriever):
    assert retriever.search("zzzznotaword", top_k=3, pipeline=BM25_ONLY) == []


# --- pure function, no database --------------------------------------------

def test_rrf_rewards_appearing_in_both_lists():
    a = {"id": "a", "cosine": 0.9}
    b = {"id": "b", "cosine": None}
    c = {"id": "c", "cosine": 0.5}
    # a is rank 1 in list one and rank 2 in list two; b and c each appear once.
    fused = _rrf([a, c], [b, a])
    assert [x["id"] for x in fused] == ["a", "b", "c"]


def test_rrf_keeps_the_cosine_from_the_list_that_had_one():
    assert _rrf([{"id": "a", "cosine": None}], [{"id": "a", "cosine": 0.8}])[0]["cosine"] == 0.8
