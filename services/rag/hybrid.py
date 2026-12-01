"""
services/rag/hybrid.py — the two candidate generators: vector search and BM25.

What it does:
    vector_hits: embed the query, ask pgvector for the nearest chunks (meaning match).
    Bm25Searcher: rank chunks by BM25 over their words (exact-word match: part numbers,
    acronyms, "M300"). The two find different things, which is why you fuse them.

What it does NOT do:
    Fuse the two lists (RRF), rerank, or build Passages. retrieval.py does that.

What goes in / out:
    vector_hits(embedder, store, query, k, source_prefix) -> list[hit dict], best first
    Bm25Searcher(store).search(query, k, source_prefix)   -> list[hit dict], best first
    A hit dict is what ChunkStore returns (id, content, source, metadata, cosine) plus
    "bm25" on BM25 hits. BM25 returns ONLY chunks that share a word with the query; if
    nothing matches it returns [] (it never pads the list with zero-score chunks).

How it fails:
    StoreError (database) and EmbeddingError (embedder) propagate; retrieval.py turns both
    into RetrievalError so an outage is never mistaken for "no results".

BM25 vs the Postgres full-text search it replaces:
    ts_rank_cd has no IDF (inverse document frequency): "the" counted as much as "M300", so we
    needed a hand-kept stopword list. BM25 weighs a word by how rare it is across the corpus,
    so common words fade out on their own and there is no stopword list.
    The cost: the index lives in this process's memory, not in Postgres. It is rebuilt when
    store.corpus_signature() changes (any ingest), so it cannot silently go stale.
"""

import logging
import re
import threading

import numpy as np
from rank_bm25 import BM25Okapi

from services.rag.store import ChunkStore

logger = logging.getLogger(__name__)


class EmbeddingError(RuntimeError):
    """The query could not be embedded."""


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric words. 'M300' stays one token; 'AC_107-2A' -> ac, 107, 2a.
    Used for BOTH the chunks and the query: they must be split identically or nothing matches."""
    return re.findall(r"[a-z0-9]+", text.lower())


def vector_hits(embedder, store: ChunkStore, query: str, fetch_k: int, source_prefix: str | None) -> list[dict]:
    # The Embedder adds the "search_query: " prefix nomic needs (see embedding.py).
    try:
        query_vec = embedder.embed_query(query)
    except Exception as e:
        raise EmbeddingError(f"embedding the query failed: {e}") from e
    return store.vector_search(query_vec, fetch_k, source_prefix)


class Bm25Searcher:
    """BM25 over every chunk, built lazily and rebuilt whenever the corpus changes."""

    def __init__(self, store: ChunkStore):
        self._store = store
        self._lock = threading.Lock()  # one rebuild at a time if agents search concurrently
        self._signature = None
        self._chunks: list[dict] = []
        self._bm25: BM25Okapi | None = None

    def search(self, query: str, fetch_k: int, source_prefix: str | None = None) -> list[dict]:
        self._refresh()
        terms = tokenize(query)
        if self._bm25 is None or not terms:
            return []
        scores = self._bm25.get_scores(terms)
        hits = []
        for i in np.argsort(-scores):  # best first
            if scores[i] <= 0:
                break  # the rest share no word with the query
            chunk = self._chunks[i]
            # In Python startswith, so "%" and "_" are plain characters (no LIKE wildcards).
            if source_prefix and not chunk["source"].startswith(source_prefix):
                continue
            hits.append({**chunk, "bm25": float(scores[i])})
            if len(hits) == fetch_k:
                break
        return hits

    def _refresh(self) -> None:
        signature = self._store.corpus_signature()
        if signature == self._signature:
            return
        with self._lock:
            if signature == self._signature:  # another thread rebuilt while we waited
                return
            chunks = self._store.all_chunks()
            self._chunks = chunks
            self._bm25 = BM25Okapi([tokenize(c["content"]) for c in chunks]) if chunks else None
            self._signature = signature
            logger.info(f"BM25 index rebuilt over {len(chunks)} chunks")
