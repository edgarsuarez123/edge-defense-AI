"""
services/rag/embedding.py — text -> vectors for nomic-embed-text-v1.5.

What it does:
    Owns everything about how text becomes a vector: the model, the two prefixes nomic was
    trained with, the "<doc> > <section>" breadcrumb added to passages, and batching.

What goes in / out:
    embed_query(text)            -> one vector (768 floats)
    embed_passages([PassageText]) -> one vector per passage, same order

Why one module:
    Passages are stored with "search_document: " and queries are searched with
    "search_query: ". The model was trained on that asymmetric pair; if the two sides
    drift apart, recall degrades silently (nothing errors). Before this module the prefixes
    lived in ingest.py and retrieval.py. Now ingestion and retrieval cannot disagree.

What changing it costs:
    Any change to the text built here (prefix, breadcrumb format) changes every vector, so
    the whole corpus must be re-embedded: `python -m services.rag.ingest --rebuild`.

How it fails:
    Model load or encode errors propagate as-is. The caller decides what that means
    (retrieval wraps it in RetrievalError; ingest simply stops).
"""

import logging
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

logger = logging.getLogger(__name__)

MODEL_NAME = "nomic-ai/nomic-embed-text-v1.5"
DIM = 768  # must match document_chunks.embedding VECTOR(768)
BATCH_SIZE = 64  # passages per encode() call: balances throughput vs RAM on CPU
QUERY_PREFIX = "search_query: "
PASSAGE_PREFIX = "search_document: "


@dataclass(frozen=True)
class PassageText:
    """
    A chunk to embed. doc_title and section_path are optional: chunks from the paragraph
    fallback have no section, so they are embedded as plain content (same as before).
    """
    content: str
    doc_title: str | None = None
    section_path: str | None = None


def passage_input(p: PassageText) -> str:
    """The exact string the model sees for a passage (also what tests pin down)."""
    if p.section_path:
        body = f"{p.doc_title} > {p.section_path}\n{p.content}"
    else:
        body = p.content
    return f"{PASSAGE_PREFIX}{body}"


def query_input(query: str) -> str:
    return f"{QUERY_PREFIX}{query}"


def _load_sentence_transformer():
    # Imported here, not at the top: importing this module must not pull in the ML stack.
    from sentence_transformers import SentenceTransformer

    logger.info("Loading %s on CPU (one-time, ~270MB)...", MODEL_NAME)
    # CPU on purpose: nomic fp32 needs ~1.1GB VRAM, which the vLLM + YOLO budget cannot spare,
    # and one query embed is <50ms on CPU.
    return SentenceTransformer(MODEL_NAME, device="cpu")


class Embedder:
    """load_model is called once, on first use; tests pass a fake model with .encode()."""

    def __init__(self, load_model: Callable = _load_sentence_transformer):
        self._load_model = load_model
        self._model = None

    def _get_model(self):
        if self._model is None:
            self._model = self._load_model()
        return self._model

    def embed_query(self, query: str):
        return self._get_model().encode(query_input(query))

    def embed_passages(self, passages: list[PassageText], batch_size: int = BATCH_SIZE) -> list:
        if not passages:
            return []  # no work, and no 270MB model load for nothing
        texts = [passage_input(p) for p in passages]
        vectors = []
        for start in range(0, len(texts), batch_size):
            vectors.extend(self._get_model().encode(texts[start:start + batch_size], show_progress_bar=False))
        return vectors


@lru_cache(maxsize=1)
def default_embedder() -> Embedder:
    return Embedder()
