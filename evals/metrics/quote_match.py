"""
evals/metrics/quote_match.py — is this retrieved chunk the one that holds the answer?

Gold label = a verbatim sentence from the PDF (the "quote"). A chunk is relevant when it
contains that quote, not merely when it sits on the same page.

Why contains-the-quote and not page overlap:
    A 256-token chunk is a few paragraphs; a page holds several chunks. Page overlap counts
    every chunk on the right page as correct, so it overstates hit@k and precision@k.

Why a fuzzy match (80% of the quote's 3-word runs) and not exact substring:
    A chunk boundary can cut a few words off the quote's start or end, and the neighbouring
    chunk then holds only most of it. Dropping up to ~20% of the runs keeps that chunk
    relevant, while a chunk that merely shares topic words shares almost none of the runs.
    Keep quotes short (<= ~20 words): the chunker's 25-token overlap then guarantees some
    chunk holds the whole quote.

Why not chunk IDs: they change on every re-chunk. A quote survives any chunker.
"""

import re
from typing import NamedTuple

_WORD = re.compile(r"[a-z0-9]+")
RUN = 3          # words per run
THRESHOLD = 0.8  # fraction of the quote's runs that must appear in the chunk


class Quote(NamedTuple):
    text: str
    grade: int = 1  # 2 = direct answer, 1 = supporting (same scale as the page labels)


def words(text: str) -> list[str]:
    """Lowercase alphanumeric words: punctuation, case and line breaks cannot break a match."""
    return _WORD.findall(text.lower())


def _runs(text: str) -> set[tuple[str, ...]]:
    w = words(text)
    return {tuple(w[i:i + RUN]) for i in range(len(w) - RUN + 1)}


def quote_in_chunk(chunk_text: str, quote: Quote) -> bool:
    runs = _runs(quote.text)
    if not runs:  # fewer than RUN words: cannot be matched reliably (validate_quotes rejects these)
        return False
    return len(runs & _runs(chunk_text)) / len(runs) >= THRESHOLD
