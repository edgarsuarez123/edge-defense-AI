"""
services/rag/tests/test_store.py — the document_chunks table, through ChunkStore only.

Reads use the fixture corpus (fixtures.py); writes start from an empty table. All of it runs
in the throwaway edge_test database.
"""

import psycopg2
import pytest

from services.rag.store import ChunkStore, NewChunk, StoreError
from services.rag.tests.fixtures import DIM, vec


def chunks(n, prefix="chunk"):
    return [NewChunk(f"{prefix} {i}", vec(weather=1.0), {"section_path": f"s{i}"}) for i in range(n)]


def count(store: ChunkStore, source_doc: str) -> int:
    return len([h for h in store.vector_search(vec(weather=1.0), 100) if h["source"] == source_doc])


# --- writing ----------------------------------------------------------------

def test_add_document_inserts_and_stamps_position_metadata(empty_table):
    store = ChunkStore()
    assert store.add_document("doc.pdf", chunks(3)) == (3, 0)

    hits = store.vector_search(vec(weather=1.0), 10)
    meta = sorted((h["metadata"]["chunk_index"], h["metadata"]["total_chunks"], h["metadata"]["section_path"])
                  for h in hits)
    assert meta == [(0, 3, "s0"), (1, 3, "s1"), (2, 3, "s2")]


def test_adding_the_same_document_twice_is_a_no_op(empty_table):
    store = ChunkStore()
    store.add_document("doc.pdf", chunks(3))
    assert store.add_document("doc.pdf", chunks(3)) == (0, 3)  # all skipped, nothing duplicated
    assert count(store, "doc.pdf") == 3


def test_rebuild_replaces_the_documents_chunks_and_leaves_other_documents_alone(empty_table):
    store = ChunkStore()
    store.add_document("doc.pdf", chunks(3, "old"))
    store.add_document("other.pdf", chunks(2))

    assert store.add_document("doc.pdf", chunks(2, "new"), rebuild=True) == (2, 0)

    assert count(store, "doc.pdf") == 2
    assert all(h["content"].startswith("new") for h in store.vector_search(vec(weather=1.0), 100)
               if h["source"] == "doc.pdf")
    assert count(store, "other.pdf") == 2


def stamped(n, **versions):
    meta = {"source_hash": "h1", "chunker_version": "c1", "embedding_version": "e1", **versions}
    return [NewChunk(f"chunk {i}", vec(weather=1.0), dict(meta)) for i in range(n)]


def test_fingerprints_is_empty_for_a_document_never_ingested(empty_table):
    assert ChunkStore().fingerprints("missing.pdf") == []


def test_fingerprints_reports_one_entry_for_a_uniform_document(empty_table):
    store = ChunkStore()
    store.add_document("doc.pdf", stamped(3))
    assert store.fingerprints("doc.pdf") == [
        {"source_hash": "h1", "chunker_version": "c1", "embedding_version": "e1"}]


def test_fingerprints_reports_every_version_in_a_mixed_document(empty_table):
    store = ChunkStore()
    store.add_document("doc.pdf", stamped(2))
    store.add_document("doc.pdf", [NewChunk("newer chunk", vec(weather=1.0),
                                            {"source_hash": "h2", "chunker_version": "c1"})])
    found = store.fingerprints("doc.pdf")
    assert len(found) == 2
    assert {"source_hash": "h2", "chunker_version": "c1", "embedding_version": None} in found


def test_a_failed_rebuild_rolls_back_and_keeps_the_old_chunks(empty_table):
    store = ChunkStore()
    store.add_document("doc.pdf", chunks(3, "old"))

    bad = chunks(2, "new")
    bad[1] = NewChunk("wrong size", [0.0] * (DIM - 1), {})  # a 767-dim vector cannot be stored
    with pytest.raises(StoreError, match="doc.pdf"):
        store.add_document("doc.pdf", bad, rebuild=True)

    assert count(store, "doc.pdf") == 3  # delete + inserts were one transaction: nothing lost


# --- reading ----------------------------------------------------------------

def test_vector_search_returns_hits_with_cosine_best_first(corpus):
    hits = ChunkStore().vector_search(vec(weather=1.0), 2)
    assert [h["source"] for h in hits] == ["alpha_flight_rules.pdf", "alpha_flight_rules.pdf"]
    assert hits[0]["cosine"] == pytest.approx(1.0, abs=1e-5) and hits[0]["cosine"] > hits[1]["cosine"]
    assert set(hits[0]) == {"id", "content", "source", "metadata", "cosine"}


def test_keyword_search_finds_any_term_and_has_no_cosine(corpus):
    hits = ChunkStore().keyword_search(["matrice", "300"], 5)
    assert [h["metadata"]["chunk_index"] for h in hits] == [1]
    assert hits[0]["source"] == "charlie_hardware.pdf" and hits[0]["cosine"] is None


def test_keyword_search_with_no_terms_is_empty_without_touching_the_database(corpus):
    def explode():
        raise AssertionError("must not connect when there is nothing to search for")

    assert ChunkStore(connect=explode).keyword_search([], 5) == []


@pytest.mark.parametrize("search", ["vector", "keyword"])
def test_source_prefix_restricts_documents_and_wildcards_are_literal(corpus, search):
    store = ChunkStore()
    run = (lambda p: store.vector_search(vec(weather=1.0), 20, p)) if search == "vector" else \
          (lambda p: store.keyword_search(["wind", "jamming", "limit"], 20, p))
    assert run("bravo") and all(h["source"].startswith("bravo") for h in run("bravo"))
    assert run("%") == [] and run("_lpha") == []  # wildcards match nothing, not everything
    assert run("alpha_flight") and all(h["source"] == "alpha_flight_rules.pdf" for h in run("alpha_flight"))


# --- failure ----------------------------------------------------------------

def test_a_database_that_is_down_raises_store_error():
    def db_down():
        raise psycopg2.OperationalError("connection refused")

    with pytest.raises(StoreError, match="database"):
        ChunkStore(connect=db_down).vector_search(vec(weather=1.0), 5)
    with pytest.raises(StoreError):
        ChunkStore(connect=db_down).add_document("doc.pdf", chunks(1))
