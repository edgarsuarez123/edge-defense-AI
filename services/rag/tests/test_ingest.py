"""
services/rag/tests/test_ingest.py — ingest() decides per document: skip, or replace.

Uses small .txt files, a fake embedder that counts its calls (a skipped document must cause
ZERO new calls), and a one-token-per-word tokenizer. Runs in the throwaway edge_test database.
"""

import hashlib

import pytest

from services.rag import ingest as ingest_mod
from services.rag.chunking import CHUNKER_VERSION
from services.rag.embedding import EMBEDDING_VERSION
from services.rag.store import ChunkStore, NewChunk
from services.rag.tests.fixtures import vec


class FakeEmbedder:
    def __init__(self):
        self.calls = []  # one entry per embed_passages() call: how many passages it was given

    def embed_passages(self, passages):
        self.calls.append(len(passages))
        return [vec(weather=1.0) for _ in passages]


class WordTokenizer:
    def encode(self, text, add_special_tokens=False):
        return text.split()


def words(n, tag):
    return " ".join(f"{tag}{i}" for i in range(n))  # n words = n tokens, enough for 3 chunks at 1000


@pytest.fixture
def env(empty_table, tmp_path, monkeypatch):
    embedder = FakeEmbedder()
    monkeypatch.setattr(ingest_mod, "default_embedder", lambda: embedder)
    monkeypatch.setattr(ingest_mod.chunking, "default_tokenizer", lambda: WordTokenizer())
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "alpha.txt").write_text(words(1000, "a"), encoding="utf-8")
    (docs / "bravo.txt").write_text(words(1000, "b"), encoding="utf-8")
    return docs, embedder


def run(docs, **kw):
    ingest_mod.ingest(str(docs), **kw)


def stored(source):
    return [h for h in ChunkStore().vector_search(vec(weather=1.0), 1000) if h["source"] == source]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def test_first_run_inserts_and_stamps_every_chunk(env):
    docs, embedder = env
    run(docs)

    assert len(stored("alpha.txt")) >= 2 and len(stored("bravo.txt")) >= 2
    assert ChunkStore().fingerprints("alpha.txt") == [
        {"source_hash": sha(docs / "alpha.txt"), "chunker_version": CHUNKER_VERSION,
         "embedding_version": EMBEDDING_VERSION}]
    meta = stored("alpha.txt")[0]["metadata"]
    assert meta["doc_title"] == "alpha" and meta["token_count"] > 0
    assert "page_start" not in meta  # a .txt file has no pages


def test_second_run_on_unchanged_files_embeds_nothing(env):
    docs, embedder = env
    run(docs)
    calls_after_first, count = list(embedder.calls), len(stored("alpha.txt"))

    run(docs)

    assert embedder.calls == calls_after_first  # skipped before chunking or embedding
    assert len(stored("alpha.txt")) == count


def test_an_edited_file_replaces_its_chunks_and_leaves_the_others_alone(env):
    docs, embedder = env
    run(docs)
    bravo_before = sorted(h["content"] for h in stored("bravo.txt"))
    calls_before = len(embedder.calls)

    (docs / "alpha.txt").write_text(words(1000, "z"), encoding="utf-8")  # every word changes
    run(docs)

    assert len(embedder.calls) == calls_before + 1  # only alpha was re-embedded
    assert all("a5" not in h["content"].split() for h in stored("alpha.txt"))  # no stale rows
    assert any("z5" in h["content"].split() for h in stored("alpha.txt"))
    assert ChunkStore().fingerprints("alpha.txt")[0]["source_hash"] == sha(docs / "alpha.txt")
    assert len(ChunkStore().fingerprints("alpha.txt")) == 1
    assert sorted(h["content"] for h in stored("bravo.txt")) == bravo_before


def test_a_new_embedding_version_re_ingests_everything(env, monkeypatch):
    docs, embedder = env
    run(docs)
    calls_before = len(embedder.calls)

    monkeypatch.setattr(ingest_mod, "EMBEDDING_VERSION", "other-model/plain-v2")
    run(docs)

    assert len(embedder.calls) == calls_before + 2  # both documents
    assert ChunkStore().fingerprints("alpha.txt")[0]["embedding_version"] == "other-model/plain-v2"


def test_rebuild_forces_re_ingest_of_up_to_date_documents(env):
    docs, embedder = env
    run(docs)
    calls_before = len(embedder.calls)

    run(docs, rebuild=True)

    assert len(embedder.calls) == calls_before + 2


def test_old_rows_with_no_stamp_are_replaced(env):
    docs, embedder = env
    legacy = NewChunk("legacy chunk from the toc-v1 era", vec(weather=1.0), {"section_path": "Old > Section"})
    ChunkStore().add_document("alpha.txt", [legacy])

    run(docs)

    assert all(h["content"] != legacy.content for h in stored("alpha.txt"))
    assert len(ChunkStore().fingerprints("alpha.txt")) == 1


def test_dry_run_writes_nothing(env):
    docs, embedder = env
    run(docs, dry_run=True)
    assert stored("alpha.txt") == [] and stored("bravo.txt") == []
