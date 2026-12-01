"""
Property tests for chunking.chunk (recursive-v1), using the REAL nomic tokenizer.
Run: python -m pytest services/rag -q   (skipped if the tokenizer cannot be loaded)
"""

import pytest

from services.rag.chunking import MAX_TOKENS, PAGE_SEP, chunk, default_tokenizer


@pytest.fixture(scope="module")
def tok():
    try:
        return default_tokenizer()
    except Exception as e:  # offline and not cached
        pytest.skip(f"nomic tokenizer unavailable: {e}")


def n_tokens(tok, text):
    return len(tok.encode(text, add_special_tokens=False))


def tagged_page(tag, count):
    """One paragraph of `count` sentences, each starting with its page tag, e.g. '[P2] ...'."""
    return " ".join(f"{tag} Inspect rotor assembly number {i} before every flight." for i in range(count))


def test_a_short_document_is_one_chunk_with_its_text_intact(tok):
    chunks = chunk(["Land the drone before the battery is empty."], tok)
    assert [c.content for c in chunks] == ["Land the drone before the battery is empty."]
    assert (chunks[0].page_start, chunks[0].page_end) == (1, 1)


def test_no_text_gives_no_chunks(tok):
    assert chunk([], tok) == []
    assert chunk(["", "  \n "], tok) == []


def test_no_chunk_exceeds_the_cap_and_token_count_is_honest(tok):
    pages = [tagged_page("[P1]", 40), tagged_page("[P2]", 40)]
    chunks = chunk(pages, tok, max_tokens=60, overlap=10)
    assert len(chunks) > 3
    assert all(c.token_count <= 60 for c in chunks)
    assert all(c.token_count == n_tokens(tok, c.content) for c in chunks)


@pytest.mark.parametrize("sentences_per_page, crossing_expected", [(2, True), (6, False)])
def test_page_spans_match_an_independent_oracle(tok, sentences_per_page, crossing_expected):
    # The tag inside each sentence says which page it is really on. A chunk's page span must
    # be exactly the lowest and highest tag it contains. Small pages (2 sentences) fit together
    # in one chunk, so chunks cross page breaks. Big pages (6 sentences) exceed the cap alone,
    # so the splitter cuts inside each page and never merges across the break.
    pages = [tagged_page(f"[P{p}]", sentences_per_page) for p in (1, 2, 3)]
    chunks = chunk(pages, tok, max_tokens=80, overlap=10)
    for c in chunks:
        tags = [p for p in (1, 2, 3) if f"[P{p}]" in c.content]
        assert (c.page_start, c.page_end) == (min(tags), max(tags)), c.content
    assert any(c.page_start != c.page_end for c in chunks) == crossing_expected


def test_every_chunk_is_an_exact_slice_of_the_joined_text(tok):
    # Page numbers rely on text.find() locating each chunk, so a chunk that is not a verbatim
    # slice would silently get wrong pages.
    pages = [tagged_page("[P1]", 8), tagged_page("[P2]", 8)]
    joined = PAGE_SEP.join(pages)
    assert all(c.content in joined for c in chunk(pages, tok, max_tokens=50, overlap=8))


def test_a_text_file_has_no_page_numbers(tok):
    chunks = chunk([tagged_page("[P1]", 30)], tok, max_tokens=50, overlap=8, paged=False)
    assert len(chunks) > 1
    assert all(c.page_start is None and c.page_end is None for c in chunks)


def test_a_long_run_with_no_punctuation_still_splits_and_overlaps(tok):
    words = " ".join(f"word{i}" for i in range(300))  # no newline, no period: falls to word level
    chunks = chunk([words], tok, max_tokens=60, overlap=10)
    assert len(chunks) > 1 and all(c.token_count <= 60 for c in chunks)
    assert chunks[1].content.split()[0] in chunks[0].content.split()  # overlap is real


def test_the_default_cap_leaves_room_for_the_reranker_query():
    assert MAX_TOKENS <= 512 - 40
