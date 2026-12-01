"""
evals/metrics/validate_golden_quotes.py — check every gold quote against the PDFs.

A quote label is only trustworthy if the quote really is on the page we say it is. For each
answerable golden row this checks, per `relevant` entry:
    - a "quote" exists and has >= MIN_WORDS words (too short = matches unrelated chunks)
    - <= MAX_WORDS words (longer than the chunker's overlap can straddle two chunks; see quote_match.py)
    - its words appear, in order and contiguous, in the text of pages page_start..page_end

Usage:
    .venv-training/Scripts/python.exe -m evals.metrics.validate_golden_quotes
Exit code 1 if any problem is found (so CI can gate on it).
"""

import json
import sys
from pathlib import Path

from evals.metrics.chunk_locator import DOCS_DIR, _load_pages
from evals.metrics.quote_match import words

GOLDEN = Path(__file__).resolve().parents[1] / "golden" / "rag_golden.jsonl"
MIN_WORDS, MAX_WORDS = 8, 30


def _contains(haystack: list[str], needle: list[str]) -> bool:
    n = len(needle)
    return any(haystack[i:i + n] == needle for i in range(len(haystack) - n + 1))


def validate(rows: list[dict]) -> list[str]:
    problems = []
    for r in rows:
        if not r["answerable"]:
            continue
        for gi, g in enumerate(r["relevant"]):
            where = f"{r['id']}[{gi}] {g['doc']} p{g['page_start']}-{g['page_end']}"
            quote = g.get("quote")
            if not quote:
                problems.append(f"{where}: no quote")
                continue
            n = len(words(quote))
            if not MIN_WORDS <= n <= MAX_WORDS:
                problems.append(f"{where}: quote has {n} words (want {MIN_WORDS}-{MAX_WORDS})")
            if not (DOCS_DIR / g["doc"]).exists():
                problems.append(f"{where}: PDF not found in data/docs")
                continue
            pages = _load_pages(g["doc"])
            page_words = [w for p in range(g["page_start"], g["page_end"] + 1) for w in words(pages[p - 1])]
            if not _contains(page_words, words(quote)):
                problems.append(f"{where}: quote not found verbatim on those pages: {quote[:70]!r}")
    return problems


def main() -> int:
    rows = [json.loads(line) for line in GOLDEN.read_text(encoding="utf-8").splitlines() if line.strip()]
    problems = validate(rows)
    entries = sum(len(r["relevant"]) for r in rows if r["answerable"])
    print(f"{entries} gold entries checked, {len(problems)} problems")
    for p in problems:
        print(" -", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
