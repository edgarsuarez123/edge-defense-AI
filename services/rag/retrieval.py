"""
services/rag/retrieval.py — query -> ranked passages (vector / keyword / fusion / rerank).

MOVE COMMIT: this is code cut verbatim from services/agents/tools.py. It is deepened into
a single retrieval interface in the next commits; nothing here has been rewritten yet.
"""

import logging
import os
import re

import psycopg2
import psycopg2.extensions
from sentence_transformers import CrossEncoder, SentenceTransformer

from services.rag.db import connect_sync

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lazy model singletons — loaded once per process, reused per tool call.
# Both models run on CPU: nomic-embed is 270MB, cross-encoder is 80MB.
# Loading on GPU would add ~350MB VRAM pressure on top of vLLM's 7.5GB budget.
# At query time, one embed call takes <50ms on CPU — invisible to the operator.
# ---------------------------------------------------------------------------

_embedder: SentenceTransformer | None = None
_rerankers: dict[str, CrossEncoder] = {}
# Overridable so the eval can compare cross-encoders without code edits.
DEFAULT_RERANKER = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")


def _get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        logger.info("Loading nomic-embed-text-v1.5 on CPU...")
        _embedder = SentenceTransformer("nomic-ai/nomic-embed-text-v1.5", device="cpu")
    return _embedder


def _get_reranker(name: str | None = None) -> CrossEncoder:
    name = name or DEFAULT_RERANKER
    if name not in _rerankers:
        logger.info(f"Loading cross-encoder {name} on CPU...")
        # float32 is forced: some checkpoints (mxbai) ship fp16 and fp16 on CPU is ~100x slower.
        _rerankers[name] = CrossEncoder(name, max_length=512, device=os.getenv("RERANK_DEVICE", "cpu"),
                                        model_kwargs={"torch_dtype": "float32"})
    return _rerankers[name]


def _open_db() -> psycopg2.extensions.connection:
    """
    Open a fresh psycopg2 connection per tool call.

    Why a new connection per call and not a pool:
        search_knowledge_base is called from LangGraph's thread pool executor
        (because it is a sync tool in an async graph). A new connection per call
        is safe across threads — no shared state to corrupt. The latency cost is
        <5ms, negligible compared to the embedding (~50ms) and re-ranking (~30ms).
        A pool can be added in Week 6 when the agents service is containerized and
        connection count becomes a concern.
    """
    return connect_sync()


# ---------------------------------------------------------------------------
# Shared tool — injected into ALL three agents
# ---------------------------------------------------------------------------

_STOPWORDS = frozenset(
    "a an and are as at be but by can do does for from has have how i if in is it its "
    "my of on or our so than that the their then there these they this to up was we "
    "what when where which who why will with you your".split()
)
RRF_K = 60  # standard reciprocal-rank-fusion damping constant


def _where(source_filter: str | None) -> tuple[str, list]:
    if source_filter:
        return "WHERE source_doc LIKE %s", [f"{source_filter}%"]
    return "", []


def _vector_candidates(query: str, fetch_k: int, source_filter: str | None) -> list[dict]:
    # "search_query: " prefix is required by nomic-embed-text-v1.5 at retrieval time;
    # passages were ingested with "search_document: " (asymmetric training convention).
    query_vec = _get_embedder().encode(f"search_query: {query}")
    where, wparams = _where(source_filter)
    conn = _open_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT id, content, source_doc, metadata,
                       1 - (embedding <=> %s) AS cosine_similarity
                FROM document_chunks {where}
                ORDER BY embedding <=> %s
                LIMIT %s
                """,
                [query_vec, *wparams, query_vec, fetch_k],
            )
            rows = cur.fetchall()
    finally:
        conn.close()
    return [
        {"id": str(i), "content": c, "source": src, "metadata": md or {}, "cosine": float(cos)}
        for i, c, src, md, cos in rows
    ]


def _lexical_candidates(query: str, fetch_k: int, source_filter: str | None) -> list[dict]:
    """
    Keyword branch: OR of the query's non-stopword terms against the 'simple' tsvector.
    Caveat: ts_rank_cd has no IDF, so rare terms are not weighted above common ones;
    the fusion + cross-encoder downstream compensate. Revisit with BM25 if the eval says so.
    """
    terms = [
        t for t in dict.fromkeys(re.findall(r"[a-z0-9]+", query.lower()))
        if t not in _STOPWORDS and (len(t) > 1 or t.isdigit())
    ]
    if not terms:
        return []
    tsq = " | ".join(terms)
    where, wparams = _where(source_filter)
    clause = "content_tsv @@ to_tsquery('simple', %s)"
    where = f"{where} AND {clause}" if where else f"WHERE {clause}"
    conn = _open_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT id, content, source_doc, metadata
                FROM document_chunks {where}
                ORDER BY ts_rank_cd(content_tsv, to_tsquery('simple', %s), 32) DESC
                LIMIT %s
                """,
                [*wparams, tsq, tsq, fetch_k],
            )
            rows = cur.fetchall()
    finally:
        conn.close()
    return [
        {"id": str(i), "content": c, "source": src, "metadata": md or {}, "cosine": None}
        for i, c, src, md in rows
    ]


def _rrf(*ranked_lists: list[dict]) -> list[dict]:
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


def retrieve_candidates(
    query: str,
    fetch_k: int,
    source_filter: str | None = None,
    mode: str = "vector",
) -> list[dict]:
    """
    Stage 1 candidate generation. mode="vector": pgvector HNSW cosine order.
    mode="hybrid": vector + keyword branches fused with RRF, truncated to fetch_k.
    Split out from the tool so the eval harness can score each ordering separately.
    """
    vec = _vector_candidates(query, fetch_k, source_filter)
    if mode == "vector":
        return vec
    if mode != "hybrid":
        raise ValueError(f"unknown retrieval mode: {mode!r}")
    return _rrf(vec, _lexical_candidates(query, fetch_k, source_filter))[:fetch_k]


def rerank(query: str, candidates: list[dict], model: str | None = None) -> list[dict]:
    """
    Stage 2: cross-encoder scores each (query, passage) pair jointly, catching
    relevance that embedding cosine misses. Returns candidates sorted by score desc,
    each with a "score" key added.
    """
    if not candidates:
        return []
    scores = _get_reranker(model).predict([(query, c["content"]) for c in candidates])
    scored = [{**c, "score": float(s)} for c, s in zip(candidates, scores)]
    return sorted(scored, key=lambda c: c["score"], reverse=True)
