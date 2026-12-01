"""
services/rag/hybrid.py — the keyword leg and the fusion step of hybrid search.

What it does:
    Turns a query into keyword terms, asks the store for keyword matches, and fuses that
    ranking with the vector ranking using reciprocal rank fusion (RRF).

Why its own module:
    retrieval.py owns the pipeline (embed -> candidates -> rerank -> Passage) and the models.
    Everything specific to "vector + keyword" lives here, so a better keyword ranker (real
    BM25) replaces code in one file and retrieval.py does not change.

What goes in / out:
    keyword_hits(store, query, fetch_k, source_filter) -> list[hit dict]   (ranked, best first)
    rrf(*ranked_lists)                                 -> list[hit dict]   (fused, with "rrf")
    A hit dict is what ChunkStore returns: id, content, source, metadata, cosine.

How it fails:
    keyword_hits lets StoreError through; the caller (retrieval.py) turns it into RetrievalError.
    Caveat: the store ranks with ts_rank_cd, which has no IDF, so rare terms are not weighted
    above common ones. The cross-encoder compensates. Revisit with real BM25 if the eval says so.
"""

import re

from services.rag.store import ChunkStore

RRF_K = 60  # standard reciprocal-rank-fusion damping constant

_STOPWORDS = frozenset(
    "a an and are as at be but by can do does for from has have how i if in is it its "
    "my of on or our so than that the their then there these they this to up was we "
    "what when where which who why will with you your".split()
)


def query_terms(query: str) -> list[str]:
    """Lowercased, de-duplicated (order kept) alphanumeric terms, minus stopwords and
    single letters. Single digits are kept: 'M300' and 'Part 2' matter in this corpus."""
    return [
        t for t in dict.fromkeys(re.findall(r"[a-z0-9]+", query.lower()))
        if t not in _STOPWORDS and (len(t) > 1 or t.isdigit())
    ]


def keyword_hits(store: ChunkStore, query: str, fetch_k: int, source_filter: str | None) -> list[dict]:
    """Chunks matching ANY query term, best first. [] if the query has no usable terms."""
    return store.keyword_search(query_terms(query), fetch_k, source_filter)


def rrf(*ranked_lists: list[dict]) -> list[dict]:
    """Reciprocal rank fusion: score = sum over lists of 1/(RRF_K + rank). No score
    normalization needed, which is why it suits mixing cosine similarity with ts_rank."""
    fused: dict[str, dict] = {}
    for lst in ranked_lists:
        for rank, c in enumerate(lst, start=1):
            entry = fused.setdefault(c["id"], {**c, "rrf": 0.0})
            entry["rrf"] += 1.0 / (RRF_K + rank)
            if entry.get("cosine") is None and c.get("cosine") is not None:
                entry["cosine"] = c["cosine"]
    return sorted(fused.values(), key=lambda c: c["rrf"], reverse=True)
