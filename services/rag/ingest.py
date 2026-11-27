"""
services/rag/ingest.py — RAG ingestion pipeline

What it does:
    Reads PDF and TXT documents from a source directory, parses them with pymupdf,
    splits them into ≤512-token chunks (TOC-driven, paragraph fallback), embeds each
    chunk with nomic-embed-text-v1.5 via embedding.py (CPU), and upserts into the document_chunks
    table in PostgreSQL via psycopg2 + pgvector. Idempotent: the unique index on
    (source_doc, content_hash) means re-runs skip already-ingested chunks.

Why it exists:
    search_knowledge_base is the only way agents retrieve factual context. Without
    ingested documents, agents have no grounding and generate hallucinated citations.
    This script is a manual batch job — it runs when the document set changes, not
    at query time.

Why it lives in services/rag/ and not services/sync/ or services/agents/:
    Ingestion and retrieval are one capability that the agents, the eval and this CLI all
    use, so it is its own package. services/sync/ handles GovCloud data movement (Week 10);
    putting ingestion there would create a false dependency on the sync layer.

Chunking strategy (chunker_version "toc-v1", see services/rag/chunking.py):
    1. PDFs with an embedded table of contents are chunked along the TOC: subsections
       fold into their parent while they fit in MAX_TOKENS, oversized sections are
       windowed with exact page spans. Every chunk carries section_path + page range.
    2. Anything else (TXT files, PDFs without a TOC) falls back to paragraph/sentence
       splitting (no page metadata). Replaces the old numbered-heading regex chunker.
    The embedded text is prefixed with "<doc> > <section path>" for retrieval; the stored
    `content` stays clean so agents see (and cite) the original text.

Embedding text format (prefixes, breadcrumb, batching): see embedding.py. It is the single
place that decides what text the model sees, for both ingestion and queries.

Usage:
    python -m services.rag.ingest --source data/docs/
    python -m services.rag.ingest --source data/docs/ --dry-run
"""

import argparse
import hashlib
import json
import logging
import sys
from pathlib import Path

import fitz  # pymupdf
import psycopg2
import psycopg2.extensions

from services.rag import chunking
from services.rag.db import connect_sync
from services.rag.embedding import PassageText, default_embedder

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Reading a document and turning it into chunk records
# ---------------------------------------------------------------------------

def _chunk_doc(path: Path) -> list[dict]:
    """
    Return chunk records: {"content", "metadata"} for one document.
    Reading the file happens here; deciding how to split it is chunking.chunk()'s job.
    """
    source_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    base = {"chunker_version": chunking.CHUNKER_VERSION, "doc_title": path.stem,
            "source_hash": source_hash[:16]}

    if path.suffix.lower() == ".pdf":
        with fitz.open(str(path)) as doc:
            pages, toc = [p.get_text("text") for p in doc], doc.get_toc()
    else:
        pages, toc = [path.read_text(encoding="utf-8", errors="replace")], []

    chunks, info = chunking.chunk(pages, toc, chunking.default_tokenizer())
    logger.info(f"  {info['tier']} chunker → {path.name}")
    if info["tier"] == "toc":
        logger.info(f"  headings located by text: {info['headings_located']}/{info['entries']}")

    def chunk_metadata(c: chunking.Chunk) -> dict:
        # Only the fields this chunk has (paragraph-tier chunks have no section or pages).
        fields = {"section_path": c.section_path, "section_level": c.section_level,
                  "page_start": c.page_start, "page_end": c.page_end, "token_count": c.token_count}
        return {k: v for k, v in fields.items() if v is not None}

    return [{"content": c.content, "metadata": {**base, **chunk_metadata(c)}} for c in chunks]


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def _connect_db() -> psycopg2.extensions.connection:
    """
    Open a psycopg2 connection and register the pgvector type adapter.

    Why psycopg2 (not asyncpg) here:
        The ingestion script is a batch CLI job. Async adds complexity with no
        throughput benefit for sequential file processing. psycopg2 is simpler
        and correct for this use case.

    Why register_vector:
        Without it, passing a numpy array as a query parameter raises
        "can't adapt type 'numpy.ndarray'". register_vector teaches psycopg2
        how to serialize numpy arrays as the PostgreSQL vector type.
    """
    return connect_sync()


def _upsert_chunks(
    conn: psycopg2.extensions.connection,
    source_doc: str,
    records: list[dict],
    embeddings: list,
    dry_run: bool,
    rebuild: bool = False,
) -> tuple[int, int]:
    """
    Insert chunks into document_chunks. Returns (inserted, skipped).

    Why ON CONFLICT DO NOTHING (no conflict target):
        The unique index is defined as CREATE UNIQUE INDEX ... (source_doc, content_hash).
        PostgreSQL supports conflict target inference for unique indexes, but omitting
        the target and using DO NOTHING catches any unique violation safely. This is
        idempotent: re-running the script on an already-ingested document is a no-op.
    """
    if dry_run:
        logger.info(f"  [dry-run] {len(records)} chunks for {source_doc} — not writing")
        return len(records), 0

    inserted = 0
    skipped = 0
    with conn.cursor() as cur:
        if rebuild:
            # Delete + insert share one transaction (committed below): a failure leaves
            # the old chunks intact rather than a half-empty document.
            cur.execute("DELETE FROM document_chunks WHERE source_doc = %s", (source_doc,))
            logger.info(f"  --rebuild: removed {cur.rowcount} existing chunks for {source_doc}")
        for i, (rec, embedding) in enumerate(zip(records, embeddings)):
            chunk = rec["content"]
            content_hash = hashlib.sha256(chunk.encode()).hexdigest()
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
                    chunk,
                    embedding,  # numpy array — pgvector adapter handles serialization
                    content_hash,
                    json.dumps({**rec["metadata"], "chunk_index": i, "total_chunks": len(records)}),
                ),
            )
            if cur.rowcount > 0:
                inserted += 1
            else:
                skipped += 1
    conn.commit()
    return inserted, skipped


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def ingest(source_dir: str, dry_run: bool = False, rebuild: bool = False) -> None:
    source_path = Path(source_dir)
    if not source_path.exists():
        logger.error(f"Source directory not found: {source_path}")
        sys.exit(1)

    docs = sorted(
        list(source_path.glob("**/*.pdf")) + list(source_path.glob("**/*.txt"))
    )
    if not docs:
        logger.error(f"No PDF or TXT files found in {source_path}")
        sys.exit(1)

    logger.info(f"Found {len(docs)} document(s) in {source_path}")

    embedder = default_embedder()
    conn = None if dry_run else _connect_db()

    total_inserted = 0
    total_skipped = 0

    for doc_path in docs:
        source_doc = doc_path.name
        logger.info(f"Processing {source_doc}...")

        records = _chunk_doc(doc_path)
        if not records:
            logger.warning(f"  No chunks produced for {source_doc} — skipping")
            continue

        logger.info(f"  {len(records)} chunks")

        # embedding.py owns the text format (prefix + "<doc> > <section>" breadcrumb) and
        # batching, so ingest and retrieval cannot drift apart.
        embeddings = embedder.embed_passages([
            PassageText(r["content"], r["metadata"].get("doc_title"), r["metadata"].get("section_path"))
            for r in records
        ])

        inserted, skipped = _upsert_chunks(conn, source_doc, records, embeddings, dry_run, rebuild)
        logger.info(f"  Inserted: {inserted} | Skipped (already exists): {skipped}")
        total_inserted += inserted
        total_skipped += skipped

    if conn:
        conn.close()

    logger.info(
        f"Ingestion complete. Total inserted: {total_inserted} | "
        f"Total skipped: {total_skipped}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Ingest Distribution A documents into pgvector RAG store"
    )
    parser.add_argument(
        "--source", required=True, help="Directory containing PDF/TXT documents"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse and chunk without writing to the database",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Delete each ingested document's existing chunks first (use after changing "
             "the chunker; without it, hash dedup would mix old and new chunks)",
    )
    args = parser.parse_args()
    ingest(args.source, dry_run=args.dry_run, rebuild=args.rebuild)
