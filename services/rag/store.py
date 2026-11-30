"""
services/rag/store.py — the document_chunks table: every SQL statement lives here.

What it does:
    ChunkStore writes chunks (ingest) and reads them back by vector or keyword (retrieval).
    Nothing outside this file contains SQL for document_chunks, so the table's columns, the
    metadata keys and the query shapes are defined in exactly one place.

What goes in / out:
    add_document(source_doc, [NewChunk], rebuild) -> (inserted, skipped)
    vector_search(query_vector, limit, source_prefix)  -> list[Hit], best match first
    keyword_search(terms, limit, source_prefix)        -> list[Hit], best match first
    fingerprints(source_doc)                           -> versions stored for a document

How it fails:
    Any database problem raises StoreError (callers decide what that means: retrieval turns
    it into RetrievalError, ingest lets it stop the run). Writes are all-or-nothing per
    document: a failure rolls the whole document back, so --rebuild never leaves a
    half-empty document behind.

Connections:
    One fresh psycopg2 connection per call (about 5ms, safe across LangGraph's thread pool,
    nothing to go stale). A pool is a planned Week 6 follow-up; because only this file opens
    connections, that change will be local to it.
"""

import hashlib
import json
import logging
import os
import re
from dataclasses import dataclass
from typing import Any, Callable, TypedDict

import psycopg2
from pgvector.psycopg2 import register_vector

logger = logging.getLogger(__name__)


class StoreError(RuntimeError):
    """A database operation on document_chunks failed."""


class Hit(TypedDict):
    """One row read back from the table. cosine is None for keyword hits."""
    id: str  # DB UUID: changes on every --rebuild, never use it as a citation
    content: str
    source: str
    metadata: dict
    cosine: float | None


@dataclass(frozen=True)
class NewChunk:
    """One chunk to insert. embedding is a 768-dim vector; metadata comes from the chunker."""
    content: str
    embedding: Any
    metadata: dict


# ---------------------------------------------------------------------------
# Connection (was services/rag/db.py)
# ---------------------------------------------------------------------------

def _normalize_url(raw: str) -> str:
    """psycopg2 only understands postgresql://. Strip '+asyncpg', '+psycopg2', etc."""
    return re.sub(r"^(postgresql|postgres)\+\w+://", r"\1://", raw)


def _connect_from_env():
    """
    Open a fresh connection and register the pgvector adapter.

    DATABASE_SYNC_URL wins over DATABASE_URL (it is the variable meant for sync drivers;
    Alembic uses it too). Falls back to POSTGRES_* vars if neither is set.
    register_vector teaches psycopg2 to serialize numpy arrays as the vector type; without
    it, passing an embedding raises "can't adapt type 'numpy.ndarray'".
    """
    raw = os.getenv("DATABASE_SYNC_URL") or os.getenv("DATABASE_URL", "")
    url = _normalize_url(raw)
    if url:
        conn = psycopg2.connect(url)
    else:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5433")),
            user=os.getenv("POSTGRES_USER", "edge"),
            password=os.getenv("POSTGRES_PASSWORD", "edge"),
            dbname=os.getenv("POSTGRES_DB", "edge"),
        )
    register_vector(conn)
    return conn


# ---------------------------------------------------------------------------
# The store
# ---------------------------------------------------------------------------

def _escape_like(text: str) -> str:
    """Make '%', '_' and '\\' ordinary characters inside a LIKE pattern."""
    return re.sub(r"([\\%_])", r"\\\1", text)


def _where(source_prefix: str | None) -> tuple[str, list]:
    # The prefix is typed by the LLM. Escaped so "%" or "_" in it cannot act as wildcards and
    # match documents the model did not name; ESCAPE says which character does the escaping.
    if source_prefix:
        return "WHERE source_doc LIKE %s ESCAPE '\\'", [f"{_escape_like(source_prefix)}%"]
    return "", []


class ChunkStore:
    def __init__(self, connect: Callable | None = None):
        self._connect = connect or _connect_from_env

    # -- write ---------------------------------------------------------------

    def add_document(self, source_doc: str, chunks: list[NewChunk], rebuild: bool = False) -> tuple[int, int]:
        """
        Insert a document's chunks. Returns (inserted, skipped).

        Idempotent: the unique index on (source_doc, content_hash) makes re-running on an
        already-ingested document a no-op (ON CONFLICT DO NOTHING catches that unique
        violation without naming a conflict target). With rebuild=True the document's old
        chunks are deleted first, in the same transaction as the inserts.
        """
        inserted = skipped = 0
        try:
            conn = self._connect()
            try:
                with conn.cursor() as cur:
                    if rebuild:
                        cur.execute("DELETE FROM document_chunks WHERE source_doc = %s", (source_doc,))
                        logger.info(f"  --rebuild: removed {cur.rowcount} existing chunks for {source_doc}")
                    for i, chunk in enumerate(chunks):
                        cur.execute(
                            """
                            INSERT INTO document_chunks
                                (source_doc, chunk_index, content, embedding, content_hash, metadata)
                            VALUES (%s, %s, %s, %s, %s, %s::jsonb)
                            ON CONFLICT DO NOTHING
                            """,
                            (
                                source_doc,
                                i,
                                chunk.content,
                                chunk.embedding,  # numpy array: the pgvector adapter serializes it
                                hashlib.sha256(chunk.content.encode()).hexdigest(),
                                json.dumps({**chunk.metadata, "chunk_index": i, "total_chunks": len(chunks)}),
                            ),
                        )
                        if cur.rowcount > 0:
                            inserted += 1
                        else:
                            skipped += 1
                conn.commit()
            finally:
                conn.close()  # closing without commit rolls back a failed document
        except psycopg2.Error as e:
            raise StoreError(f"writing {source_doc} failed: {e}") from e
        return inserted, skipped

    # -- read ----------------------------------------------------------------

    def vector_search(self, query_vector, limit: int, source_prefix: str | None = None) -> list[Hit]:
        """Nearest chunks by cosine distance (pgvector HNSW index)."""
        where, wparams = _where(source_prefix)
        rows = self._fetch(
            f"""
            SELECT id, content, source_doc, metadata,
                   1 - (embedding <=> %s) AS cosine_similarity
            FROM document_chunks {where}
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            [query_vector, *wparams, query_vector, limit],
        )
        return [
            {"id": str(i), "content": c, "source": src, "metadata": md or {}, "cosine": float(cos)}
            for i, c, src, md, cos in rows
        ]

    def keyword_search(self, terms: list[str], limit: int, source_prefix: str | None = None) -> list[Hit]:
        """
        Chunks containing ANY of the terms, ranked by Postgres full-text rank (the 'simple'
        config: no stemming, no stopword removal, so acronyms and part numbers survive).
        Caveat: ts_rank_cd has no IDF, so rare terms are not weighted above common ones.
        """
        if not terms:
            return []
        tsq = " | ".join(terms)
        where, wparams = _where(source_prefix)
        clause = "content_tsv @@ to_tsquery('simple', %s)"
        where = f"{where} AND {clause}" if where else f"WHERE {clause}"
        rows = self._fetch(
            f"""
            SELECT id, content, source_doc, metadata
            FROM document_chunks {where}
            ORDER BY ts_rank_cd(content_tsv, to_tsquery('simple', %s), 32) DESC
            LIMIT %s
            """,
            [*wparams, tsq, tsq, limit],
        )
        return [
            {"id": str(i), "content": c, "source": src, "metadata": md or {}, "cosine": None}
            for i, c, src, md in rows
        ]

    def fingerprints(self, source_doc: str) -> list[dict]:
        """
        The distinct (source_hash, chunker_version, embedding_version) combinations stored for
        one document. [] = never ingested. Exactly one entry = a uniform document. More than
        one = a mix of old and new chunks. A value is None on rows written before it existed.
        """
        rows = self._fetch(
            """
            SELECT DISTINCT metadata->>'source_hash', metadata->>'chunker_version',
                            metadata->>'embedding_version'
            FROM document_chunks WHERE source_doc = %s
            """,
            [source_doc],
        )
        return [{"source_hash": h, "chunker_version": c, "embedding_version": e} for h, c, e in rows]

    def _fetch(self, sql: str, params: list) -> list[tuple]:
        try:
            conn = self._connect()
            try:
                with conn.cursor() as cur:
                    cur.execute(sql, params)
                    return cur.fetchall()
            finally:
                conn.close()
        except psycopg2.Error as e:
            raise StoreError(f"database query failed: {e}") from e
