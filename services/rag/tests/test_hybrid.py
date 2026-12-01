"""Tests for services/rag/hybrid.py: tokenizer (pure), BM25 and vector candidates (fixture DB)."""

import pytest

from services.rag.hybrid import Bm25Searcher, EmbeddingError, tokenize, vector_hits
from services.rag.store import ChunkStore
from services.rag.tests.conftest import FakeEmbedder
from services.rag.tests.fixtures import TRAP, vec
from services.rag.tests.test_store import chunks


def keys(hits):
    return [(h["source"], h["metadata"]["chunk_index"]) for h in hits]


# --- tokenizer (no database) -------------------------------------------------

def test_tokenize_lowercases_and_keeps_part_numbers_whole():
    assert tokenize("Matrice M300 RTK, part 2") == ["matrice", "m300", "rtk", "part", "2"]


def test_tokenize_splits_on_punctuation_and_underscores():
    assert tokenize("AC_107-2A") == ["ac", "107", "2a"]


# --- BM25 --------------------------------------------------------------------

def test_bm25_ranks_the_rare_word_match_first(corpus):
    hits = Bm25Searcher(ChunkStore()).search("Matrice 300 RTK wind limit", 5)
    assert keys(hits)[0] == TRAP  # matrice/300/rtk appear in one chunk only: high IDF
    assert all(h["bm25"] > 0 and h["cosine"] is None for h in hits)
    assert [h["bm25"] for h in hits] == sorted((h["bm25"] for h in hits), reverse=True)


def test_bm25_returns_only_chunks_that_share_a_word(corpus):
    hits = Bm25Searcher(ChunkStore()).search("spoofing", 10)
    assert keys(hits) == [("bravo_counter_uas.pdf", 1)]  # not padded with zero-score chunks


@pytest.mark.parametrize("query", ["", "!!!", "zzzznotaword"])
def test_bm25_with_no_matching_words_is_empty(corpus, query):
    assert Bm25Searcher(ChunkStore()).search(query, 5) == []


def test_bm25_respects_fetch_k(corpus):
    assert len(Bm25Searcher(ChunkStore()).search("wind", 1)) == 1


def test_bm25_source_prefix_restricts_documents_and_wildcards_are_literal(corpus):
    s = Bm25Searcher(ChunkStore())
    assert {h["source"] for h in s.search("wind", 10, "bravo")} == {"bravo_counter_uas.pdf"}
    assert s.search("wind", 10, "%") == [] and s.search("wind", 10, "_lpha") == []


def test_bm25_sees_documents_ingested_after_the_index_was_built(corpus):
    store = ChunkStore()
    searcher = Bm25Searcher(store)
    assert searcher.search("chunk", 5) == []  # builds the index
    store.add_document("late.pdf", chunks(1))  # its content is "chunk 0"
    assert [h["source"] for h in searcher.search("chunk", 5)] == ["late.pdf"]


# --- vector ------------------------------------------------------------------

def test_vector_hits_embeds_then_searches(corpus):
    hits = vector_hits(FakeEmbedder({"wind limit": vec(weather=1.0)}), ChunkStore(), "wind limit", 2, None)
    assert keys(hits) == [("alpha_flight_rules.pdf", 0), ("alpha_flight_rules.pdf", 1)]


def test_vector_hits_wraps_an_embedder_crash(corpus):
    class Broken:
        def embed_query(self, q):
            raise RuntimeError("model gone")

    with pytest.raises(EmbeddingError, match="embedding"):
        vector_hits(Broken(), ChunkStore(), "x", 2, None)
