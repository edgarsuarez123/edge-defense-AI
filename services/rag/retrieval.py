"""
services/rag/retrieval.py — query -> ranked, cited passages.

What it does:
    One front door, search(), runs the whole retrieval pipeline: embed the query, fetch
    candidates (vector, or vector + keyword fused with RRF), optionally rerank with a
    cross-encoder, and return the top_k passages with everything needed to cite them.

What goes in / out:
    in : query text, top_k, optional source_filter (document-name prefix), optional Pipeline
    out: list[Passage] — content, source, score, citation_key, page/section metadata.
         An EMPTY list means "searched, found nothing".

How it fails:
    Any infrastructure problem (database down, model missing/crashed) raises RetrievalError.
    It is never turned into an empty list: an agent that reads "no results" as "no evidence"
    is worse than one that sees the tool fail. A bad Pipeline setting raises ValueError.

Why one module instead of five functions:
    The agent tool and the eval harness used to assemble the stages themselves, so what the
    eval scored could drift from what agents got. Now both cross this one interface; vector,
    keyword, RRF, rerank and the SQL are private.

Dependencies are handed in (Retriever.__init__), not created inside, so tests build a
Retriever with a fake embedder/reranker and a test database. `search()` uses the production
instance, built lazily so importing this module loads no models.
"""

import logging
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

import psycopg2

from services.rag.db import connect_sync

logger = logging.getLogger(__name__)

RRF_K = 60  # standard reciprocal-rank-fusion damping constant
# Overridable so the eval can compare cross-encoders without code edits.
DEFAULT_RERANKER = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")

_STOPWORDS = frozenset(
    "a an and are as at be but by can do does for from has have how i if in is it its "
    "my of on or our so than that the their then there these they this to up was we "
    "what when where which who why will with you your".split()
)


# ---------------------------------------------------------------------------
# Public types
# ---------------------------------------------------------------------------

class RetrievalError(RuntimeError):
    """Retrieval infrastructure failed (database, embedder, reranker). Not 'no results'."""


@dataclass(frozen=True)
class Pipeline:
    """
    Which stages run. Production agents use the default; the eval varies it.
    Not exposed to the LLM — the model cannot choose its own retrieval mode.

    candidates       "vector" (pgvector HNSW) or "hybrid" (vector + keyword, fused by RRF)
    rerank           run the cross-encoder over the candidate pool
    fetch_multiplier candidate pool = top_k * this (3x over-fetch gives the reranker room)
    fetch_k          fixed pool size; overrides the multiplier (the eval uses 30 everywhere)
    reranker         cross-encoder model name; None = DEFAULT_RERANKER
    """
    candidates: str = "vector"
    rerank: bool = True
    fetch_multiplier: int = 3
    fetch_k: int | None = None
    reranker: str | None = None

    def __post_init__(self):
        if self.candidates not in ("vector", "hybrid"):
            raise ValueError(f"unknown retrieval mode: {self.candidates!r}")


@dataclass(frozen=True)
class Passage:
    """
    One retrieved chunk, ready to cite.

    score         ordering score of the LAST stage that ran: reranker score if reranked,
                  else RRF score (hybrid) or cosine similarity (vector). Compare scores only
                  within one pipeline setting.
    citation_key  stable across re-ingests, e.g. "atp3-01-81.pdf#14". chunk_id (the DB UUID)
                  changes on every --rebuild, so never store it as a citation.
    """
    content: str
    source: str
    score: float
    citation_key: str
    chunk_id: str
    metadata: dict

    @property
    def chunk_index(self) -> int | None:
        return self.metadata.get("chunk_index")

    @property
    def section_path(self) -> str | None:
        return self.metadata.get("section_path")

    @property
    def page_start(self) -> int | None:
        return self.metadata.get("page_start")

    @property
    def page_end(self) -> int | None:
        return self.metadata.get("page_end")


# ---------------------------------------------------------------------------
# The module
# ---------------------------------------------------------------------------

class Retriever:
    """
    get_embedder / get_reranker are callables so models load lazily on first use.
    connect opens one fresh connection per query (see store.py plans: a pool is a Week 6
    follow-up; per-call is safe across LangGraph's thread pool and costs about 5ms).
    """

    def __init__(self, get_embedder: Callable, get_reranker: Callable, connect: Callable):
        self._get_embedder = get_embedder
        self._get_reranker = get_reranker
        self._connect = connect

    def search(
        self,
        query: str,
        top_k: int = 5,
        source_filter: str | None = None,
        pipeline: Pipeline | None = None,
    ) -> list[Passage]:
        pipeline = pipeline or Pipeline()
        pool = max(pipeline.fetch_k or top_k * pipeline.fetch_multiplier, top_k)

        hits = self._vector_hits(query, pool, source_filter)
        if pipeline.candidates == "hybrid":
            hits = _rrf(hits, self._keyword_hits(query, pool, source_filter))[:pool]
        if pipeline.rerank:
            hits = self._rerank(query, hits, pipeline.reranker)
        return [_to_passage(h, pipeline) for h in hits[:top_k]]

    # -- stage 1a: vector ---------------------------------------------------

    def _vector_hits(self, query: str, fetch_k: int, source_filter: str | None) -> list[dict]:
        # "search_query: " prefix is required by nomic-embed-text-v1.5 at retrieval time;
        # passages were ingested with "search_document: " (asymmetric training convention).
        try:
            query_vec = self._get_embedder().encode(f"search_query: {query}")
        except Exception as e:
            raise RetrievalError(f"embedding the query failed: {e}") from e
        where, wparams = _where(source_filter)
        rows = self._run(
            f"""
            SELECT id, content, source_doc, metadata,
                   1 - (embedding <=> %s) AS cosine_similarity
            FROM document_chunks {where}
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            [query_vec, *wparams, query_vec, fetch_k],
        )
        return [
            {"id": str(i), "content": c, "source": src, "metadata": md or {}, "cosine": float(cos)}
            for i, c, src, md, cos in rows
        ]

    # -- stage 1b: keyword --------------------------------------------------

    def _keyword_hits(self, query: str, fetch_k: int, source_filter: str | None) -> list[dict]:
        """
        OR of the query's non-stopword terms against the 'simple' tsvector.
        Caveat: ts_rank_cd has no IDF, so rare terms are not weighted above common ones;
        fusion + the cross-encoder compensate. Revisit with real BM25 if the eval says so.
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
        rows = self._run(
            f"""
            SELECT id, content, source_doc, metadata
            FROM document_chunks {where}
            ORDER BY ts_rank_cd(content_tsv, to_tsquery('simple', %s), 32) DESC
            LIMIT %s
            """,
            [*wparams, tsq, tsq, fetch_k],
        )
        return [
            {"id": str(i), "content": c, "source": src, "metadata": md or {}, "cosine": None}
            for i, c, src, md in rows
        ]

    # -- stage 2: rerank ----------------------------------------------------

    def _rerank(self, query: str, hits: list[dict], model: str | None) -> list[dict]:
        """Cross-encoder scores each (query, passage) pair jointly; sorted best first."""
        if not hits:
            return []
        try:
            scores = self._get_reranker(model or DEFAULT_RERANKER).predict(
                [(query, h["content"]) for h in hits]
            )
        except Exception as e:
            raise RetrievalError(f"reranking failed: {e}") from e
        scored = [{**h, "score": float(s)} for h, s in zip(hits, scores)]
        return sorted(scored, key=lambda h: h["score"], reverse=True)

    # -- database -----------------------------------------------------------

    def _run(self, sql: str, params: list) -> list[tuple]:
        try:
            conn = self._connect()
            try:
                with conn.cursor() as cur:
                    cur.execute(sql, params)
                    return cur.fetchall()
            finally:
                conn.close()
        except psycopg2.Error as e:
            raise RetrievalError(f"database query failed: {e}") from e


# ---------------------------------------------------------------------------
# Private helpers (pure)
# ---------------------------------------------------------------------------

def _escape_like(text: str) -> str:
    """Make '%', '_' and '\\' ordinary characters inside a LIKE pattern."""
    return re.sub(r"([\\%_])", r"\\\1", text)


def _where(source_filter: str | None) -> tuple[str, list]:
    # source_filter is typed by the LLM. Escaped so "%" or "_" in it cannot act as wildcards
    # and match documents the model did not name; ESCAPE says which character does the escaping.
    if source_filter:
        return "WHERE source_doc LIKE %s ESCAPE '\\'", [f"{_escape_like(source_filter)}%"]
    return "", []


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


def _to_passage(hit: dict, pipeline: Pipeline) -> Passage:
    if pipeline.rerank:
        score = hit["score"]
    elif pipeline.candidates == "hybrid":
        score = hit["rrf"]
    else:
        score = hit["cosine"]
    idx = hit["metadata"].get("chunk_index")
    key = f"{hit['source']}#{idx}" if idx is not None else hit["id"]
    return Passage(hit["content"], hit["source"], float(score), key, hit["id"], hit["metadata"])


# ---------------------------------------------------------------------------
# Production wiring: real models, loaded lazily once per process.
# Both run on CPU: nomic-embed is 270MB, cross-encoder is 80MB. GPU would add ~350MB of
# VRAM pressure on top of vLLM's 7.5GB budget; one query embed is <50ms on CPU.
# (embedding.py will own the embedder in a later commit.)
# ---------------------------------------------------------------------------

_embedder = None  # SentenceTransformer, imported lazily so this module imports fast
_rerankers: dict = {}  # model name -> CrossEncoder


def _load_embedder():
    global _embedder
    if _embedder is None:
        from sentence_transformers import SentenceTransformer

        logger.info("Loading nomic-embed-text-v1.5 on CPU...")
        _embedder = SentenceTransformer("nomic-ai/nomic-embed-text-v1.5", device="cpu")
    return _embedder


def _load_reranker(name: str):
    if name not in _rerankers:
        from sentence_transformers import CrossEncoder

        logger.info(f"Loading cross-encoder {name} on CPU...")
        # float32 is forced: some checkpoints (mxbai) ship fp16 and fp16 on CPU is ~100x slower.
        _rerankers[name] = CrossEncoder(name, max_length=512, device=os.getenv("RERANK_DEVICE", "cpu"),
                                        model_kwargs={"torch_dtype": "float32"})
    return _rerankers[name]


@lru_cache(maxsize=1)
def default_retriever() -> Retriever:
    return Retriever(_load_embedder, _load_reranker, connect_sync)


def search(
    query: str,
    top_k: int = 5,
    source_filter: str | None = None,
    pipeline: Pipeline | None = None,
) -> list[Passage]:
    """Search with the production retriever. See Retriever.search."""
    return default_retriever().search(query, top_k, source_filter, pipeline)
