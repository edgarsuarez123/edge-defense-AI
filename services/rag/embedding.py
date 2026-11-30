"""
services/rag/embedding.py — text -> vectors for nomic-embed-text-v1.5.

What it does:
    Owns everything about how text becomes a vector: the model, the two prefixes nomic was
    trained with, and batching. A passage is embedded as its text alone (no title, no section).

What goes in / out:
    embed_query(text)        -> one vector (768 floats)
    embed_passages([text])   -> one vector per passage, same order

Why one module:
    Passages are stored with "search_document: " and queries are searched with
    "search_query: ". The model was trained on that asymmetric pair; if the two sides
    drift apart, recall degrades silently (nothing errors). Before this module the prefixes
    lived in ingest.py and retrieval.py. Now ingestion and retrieval cannot disagree.

What changing it costs:
    Any change to the text built here (prefix, format) or to the model changes every vector.
    Bump EMBEDDING_VERSION when that happens: ingest compares it with the version stored on
    each document and re-embeds the documents that differ (`python -m services.rag.ingest`).

How it fails:
    Model load or encode errors propagate as-is. The caller decides what that means
    (retrieval wraps it in RetrievalError; ingest simply stops).
"""

import logging
from functools import lru_cache
from typing import Callable

logger = logging.getLogger(__name__)

MODEL_NAME = "nomic-ai/nomic-embed-text-v1.5"
DIM = 768  # must match document_chunks.embedding VECTOR(768)
BATCH_SIZE = 64  # passages per encode() call: balances throughput vs RAM on CPU
QUERY_PREFIX = "search_query: "
PASSAGE_PREFIX = "search_document: "
# Names the model AND the text format. Stored on every chunk; bump the "plain-v1" part by hand
# when passage_input() changes, because the model name alone cannot tell the formats apart.
EMBEDDING_VERSION = "nomic-embed-text-v1.5/plain-v1"


def passage_input(text: str) -> str:
    """The exact string the model sees for a passage (also what tests pin down)."""
    return f"{PASSAGE_PREFIX}{text}"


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

    def embed_passages(self, passages: list[str], batch_size: int = BATCH_SIZE) -> list:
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
