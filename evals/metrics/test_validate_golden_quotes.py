"""The quote validator must catch bad quotes, not just pass good ones."""

import json

import pytest

from evals.metrics.chunk_locator import DOCS_DIR
from evals.metrics.validate_golden_quotes import GOLDEN, validate

needs_pdfs = pytest.mark.skipif(not (DOCS_DIR / "AC_107-2A.pdf").exists(), reason="PDFs not in data/docs")


def row(quote, page=29):
    return {"id": "t-01", "answerable": True,
            "relevant": [{"doc": "AC_107-2A.pdf", "page_start": page, "page_end": page, "grade": 2, "quote": quote}]}


GOOD = "Cannot be flown higher than 400 feet above ground level (AGL), unless flown within a 400-foot radius of a structure"


@needs_pdfs
def test_a_verbatim_quote_on_its_page_passes():
    assert validate([row(GOOD)]) == []


@needs_pdfs
def test_an_altered_quote_is_rejected():
    assert validate([row(GOOD.replace("400 feet", "500 feet"))])


@needs_pdfs
def test_a_quote_on_the_wrong_page_is_rejected():
    assert validate([row(GOOD, page=30)])


def test_missing_and_too_short_quotes_are_rejected():
    assert validate([row("")])
    assert validate([row("too short")])


def test_unanswerable_rows_need_no_quote():
    assert validate([{"id": "u-01", "answerable": False, "relevant": []}]) == []


@needs_pdfs
def test_the_real_golden_set_is_valid():
    rows = [json.loads(line) for line in GOLDEN.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert validate(rows) == []
