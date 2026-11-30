"""
services/rag/chunking.py — split a document into overlapping chunks (chunker_version "recursive-v1").

What it does:
    Joins a document's pages into one text, splits it with LangChain's
    RecursiveCharacterTextSplitter (paragraph -> line -> sentence -> word), and works out
    which page(s) each chunk came from. No section names: the splitter does not know the
    document's outline.

Size is counted in nomic-embed-text-v1.5 tokens. The MiniLM reranker uses the same
vocabulary (measured: identical counts on all 418 chunks), so a chunk this size is read
whole by both models. MAX_TOKENS is below 512 on purpose: the reranker's 512-token limit
is shared with the user's question.
"""

import bisect
import logging
from dataclasses import dataclass
from functools import lru_cache

from services.rag.embedding import MODEL_NAME

logger = logging.getLogger(__name__)

CHUNKER_VERSION = "recursive-v1"
MAX_TOKENS = 460
OVERLAP_TOKENS = 50


@dataclass
class Chunk:
    """page_start/page_end are None when the source has no pages (a .txt file)."""
    content: str
    page_start: int | None
    page_end: int | None
    token_count: int


@lru_cache(maxsize=1)
def default_tokenizer():
    """The embedding model's tokenizer, loaded once (tokenizer files only, no model weights)."""
    from transformers import AutoTokenizer  # lazy: importing this module stays fast

    logger.info(f"Loading tokenizer for {MODEL_NAME} (one-time)...")
    return AutoTokenizer.from_pretrained(MODEL_NAME)


def _page_starts(pages: list[str], sep: str) -> list[int]:
    """Character offset where each page begins in sep.join(pages)."""
    starts, pos = [], 0
    for page in pages:
        starts.append(pos)
        pos += len(page) + len(sep)
    return starts


# Tried in order: paragraph break, line break, sentence end, word, letter.
_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]


def _make_splitter(tokenizer, max_tokens: int, overlap: int):
    from langchain_text_splitters import RecursiveCharacterTextSplitter  # lazy import

    return RecursiveCharacterTextSplitter(
        chunk_size=max_tokens,
        chunk_overlap=overlap,
        length_function=lambda text: len(tokenizer.encode(text, add_special_tokens=False)),
        separators=_SEPARATORS,
        keep_separator="end",  # the ". " stays with its own sentence, not the next chunk
    )


PAGE_SEP = "\n"  # pages are glued with this; _page_starts must use the same string


def chunk(pages: list[str], tokenizer, max_tokens: int = MAX_TOKENS,
          overlap: int = OVERLAP_TOKENS, paged: bool = True) -> list[Chunk]:
    """Split one document. pages = text per page (a .txt file is one "page", paged=False)."""
    text = PAGE_SEP.join(pages)
    starts = _page_starts(pages, PAGE_SEP)
    page_of = lambda offset: bisect.bisect_right(starts, offset)  # noqa: E731 — 1-based page

    chunks, search_from = [], 0
    for piece in _make_splitter(tokenizer, max_tokens, overlap).split_text(text):
        start = text.find(piece, search_from)  # we find it ourselves: see add_start_index note
        if start == -1:
            logger.warning("chunk not found in source text; its page numbers may be off")
            start = search_from
        search_from = start + 1  # the next chunk overlaps this one, so it starts after, not at, its end
        n_tokens = len(tokenizer.encode(piece, add_special_tokens=False))
        chunks.append(Chunk(piece, page_of(start) if paged else None,
                            page_of(start + len(piece) - 1) if paged else None, n_tokens))
    return chunks
