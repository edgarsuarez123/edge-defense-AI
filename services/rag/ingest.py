"""
services/rag/ingest.py — RAG ingestion pipeline

What it does:
    Reads PDF and TXT documents from a source directory, parses them with pymupdf, splits
    them into overlapping chunks (chunking.py), embeds each chunk with nomic-embed-text-v1.5
    via embedding.py (CPU), and writes them to the document_chunks table through store.py.

    Re-runs are cheap and self-healing: every chunk is stamped with the file's hash, the
    chunker version and the embedding version. A document whose stored stamp equals the
    current one is skipped before any chunking or embedding. A document that differs (file
    edited, chunker or embedder changed, or old rows with no stamp) has ALL its old chunks
    replaced in one transaction, so stale rows never survive next to new ones.

Why it exists:
    search_knowledge_base is the only way agents retrieve factual context. Without
    ingested documents, agents have no grounding and generate hallucinated citations.
    This script is a manual batch job — it runs when the document set changes, not
    at query time.

Why it lives in services/rag/ and not services/sync/ or services/agents/:
    Ingestion and retrieval are one capability that the agents, the eval and this CLI all
    use, so it is its own package. services/sync/ handles GovCloud data movement (Week 10);
    putting ingestion there would create a false dependency on the sync layer.

Chunking (chunker_version "recursive-v1", see services/rag/chunking.py): every document is
    split the same way. PDF chunks carry page_start/page_end; .txt chunks have no pages.
    The stored `content` is the original text, which is what agents see and cite.

Embedding text format (prefix, batching): see embedding.py. It is the single place that
decides what text the model sees, for both ingestion and queries.

Usage:
    python -m services.rag.ingest --source data/docs/              (only stale/new documents)
    python -m services.rag.ingest --source data/docs/ --rebuild    (force every document)
    python -m services.rag.ingest --source data/docs/ --dry-run
"""

import argparse
import hashlib
import logging
import sys
from pathlib import Path

import fitz  # pymupdf

from services.rag import chunking
from services.rag.embedding import EMBEDDING_VERSION, default_embedder
from services.rag.store import ChunkStore, NewChunk

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Reading a document and turning it into chunk records
# ---------------------------------------------------------------------------

def _stamp(path: Path) -> dict:
    """What this document SHOULD look like in the store right now (see store.fingerprints)."""
    return {"source_hash": hashlib.sha256(path.read_bytes()).hexdigest()[:16],
            "chunker_version": chunking.CHUNKER_VERSION,
            "embedding_version": EMBEDDING_VERSION}


def _chunk_doc(path: Path, stamp: dict) -> list[dict]:
    """
    Return chunk records: {"content", "metadata"} for one document, every one carrying `stamp`.
    Reading the file happens here; deciding how to split it is chunking.chunk()'s job.
    """
    paged = path.suffix.lower() == ".pdf"
    if paged:
        with fitz.open(str(path)) as doc:
            pages = [p.get_text("text") for p in doc]
    else:
        pages = [path.read_text(encoding="utf-8", errors="replace")]  # one "page", no page numbers

    chunks = chunking.chunk(pages, chunking.default_tokenizer(), paged=paged)

    def chunk_metadata(c: chunking.Chunk) -> dict:
        fields = {"page_start": c.page_start, "page_end": c.page_end, "token_count": c.token_count}
        return {k: v for k, v in fields.items() if v is not None}  # .txt chunks have no pages

    return [{"content": c.content, "metadata": {**stamp, "doc_title": path.stem, **chunk_metadata(c)}}
            for c in chunks]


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
    store = ChunkStore()

    total_inserted = 0
    docs_skipped = 0

    for doc_path in docs:
        source_doc = doc_path.name
        logger.info(f"Processing {source_doc}...")

        stamp = _stamp(doc_path)
        # Exactly one stored combination, equal to today's = nothing to do. Anything else
        # (never ingested, edited file, new chunker/embedder, mixed or unstamped rows) re-ingests.
        # A dry run never touches the database, so it never skips.
        if not dry_run and not rebuild and store.fingerprints(source_doc) == [stamp]:
            logger.info("  up to date (same file, chunker and embedder): skipping")
            docs_skipped += 1
            continue

        records = _chunk_doc(doc_path, stamp)
        if not records:
            logger.warning(f"  No chunks produced for {source_doc} — skipping")
            continue

        logger.info(f"  {len(records)} chunks")

        # embedding.py owns the text format (prefix, batching), so ingest and retrieval
        # cannot drift apart.
        embeddings = embedder.embed_passages([r["content"] for r in records])

        if dry_run:
            logger.info(f"  [dry-run] {len(records)} chunks for {source_doc} — not writing")
            inserted = len(records)
        else:
            # rebuild=True: delete this document's old chunks and insert the new ones in ONE
            # transaction, so a failure leaves the old version intact and no stale rows survive.
            inserted, _ = store.add_document(
                source_doc,
                [NewChunk(r["content"], e, r["metadata"]) for r, e in zip(records, embeddings)],
                rebuild=True,
            )
        logger.info(f"  Inserted: {inserted}")
        total_inserted += inserted

    logger.info(
        f"Ingestion complete. Chunks inserted: {total_inserted} | "
        f"Documents skipped (up to date): {docs_skipped}"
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
        help="Re-ingest every document even if its stored stamp is up to date (normally "
             "unneeded: changed files, chunker and embedder versions are detected)",
    )
    args = parser.parse_args()
    ingest(args.source, dry_run=args.dry_run, rebuild=args.rebuild)
