"""
services/rag/tests/conftest.py — shared pytest fixtures for the RAG tests.

What it provides:
    test_db_url   (session)  a throwaway database `edge_test`, created fresh and migrated to
                             head with the real Alembic migrations (same schema as production).
    corpus        (per test) empties document_chunks and loads the 12 fixture chunks, and points
                             the code under test at edge_test via DATABASE_SYNC_URL.
    FakeEmbedder / FakeReranker  stand-ins so no 350MB models load and results are predictable.

Safety:
    Tests TRUNCATE document_chunks. They only ever do that through the edge_test URL, and
    `_assert_test_db` refuses to run against any other database name. The real `edge`
    database (your 418-chunk corpus) is never touched.

If Postgres is not reachable the DB-backed tests are skipped, not failed, so the pure unit
tests (chunker, RRF) still run on a machine without Docker.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import psycopg2
import pytest
from dotenv import load_dotenv
from pgvector.psycopg2 import register_vector

from services.rag.tests.fixtures import CHUNKS

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")
TEST_DB = "edge_test"


def _plain(url: str) -> str:
    """Strip the SQLAlchemy '+psycopg2' suffix; psycopg2 only understands postgresql://."""
    return re.sub(r"^(postgresql|postgres)\+\w+://", r"\1://", url)


def _assert_test_db(url: str) -> None:
    if urlsplit(url).path != f"/{TEST_DB}":
        raise RuntimeError(f"refusing to touch a database other than {TEST_DB}: {url}")


class FakeEmbedder:
    """embed_query(text) returns a vector we registered for that query. Unknown query = loud error."""

    def __init__(self, queries: dict):
        self.queries = queries

    def embed_query(self, query: str):
        if query not in self.queries:
            raise KeyError(f"FakeEmbedder has no vector for query {query!r}; register it in the test")
        return self.queries[query]


class FakeReranker:
    """predict(pairs) scores each (query, passage) pair with a function the test supplies."""

    def __init__(self, score_fn):
        self.score_fn = score_fn
        self.seen: list[int] = []  # how many pairs each predict() call was asked to score

    def predict(self, pairs):
        self.seen.append(len(pairs))
        return [self.score_fn(q, p) for q, p in pairs]


@pytest.fixture(scope="session")
def test_db_url():
    raw = os.environ.get("DATABASE_SYNC_URL")
    if not raw:
        pytest.skip("DATABASE_SYNC_URL not set; DB-backed tests skipped")
    split = urlsplit(raw)
    test_url = urlunsplit(split._replace(path=f"/{TEST_DB}"))
    try:
        admin = psycopg2.connect(_plain(raw))
    except psycopg2.OperationalError as e:
        pytest.skip(f"Postgres not reachable; DB-backed tests skipped ({e})")
    admin.autocommit = True  # CREATE/DROP DATABASE cannot run inside a transaction
    with admin.cursor() as cur:
        cur.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
        cur.execute(f"CREATE DATABASE {TEST_DB}")
    admin.close()

    # Real migrations, same as production. alembic.ini's script_location is relative to cwd.
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=ROOT / "infra" / "postgres",
        env={**os.environ, "DATABASE_SYNC_URL": test_url},
        check=True, capture_output=True,
    )
    return test_url


@pytest.fixture
def corpus(test_db_url, monkeypatch):
    """Fresh fixture corpus in edge_test; code under test connects to it, not to `edge`."""
    _assert_test_db(test_db_url)
    monkeypatch.setenv("DATABASE_SYNC_URL", test_db_url)
    conn = psycopg2.connect(_plain(test_db_url))
    register_vector(conn)
    with conn.cursor() as cur:
        cur.execute("TRUNCATE document_chunks")
        for doc, idx, content, vector in CHUNKS:
            cur.execute(
                """
                INSERT INTO document_chunks
                    (source_doc, chunk_index, content, embedding, content_hash, metadata)
                VALUES (%s, %s, %s, %s, %s, %s::jsonb)
                """,
                (doc, idx, content, vector, hashlib.sha256(content.encode()).hexdigest(),
                 json.dumps({"chunk_index": idx, "page_start": idx + 1, "page_end": idx + 1,
                             "section_path": f"{doc} > section {idx}"})),
            )
    conn.commit()
    conn.close()
    return CHUNKS


@pytest.fixture
def empty_table(test_db_url, monkeypatch):
    """edge_test with an empty document_chunks table, and the code under test pointed at it."""
    _assert_test_db(test_db_url)
    monkeypatch.setenv("DATABASE_SYNC_URL", test_db_url)
    conn = psycopg2.connect(_plain(test_db_url))
    with conn.cursor() as cur:
        cur.execute("TRUNCATE document_chunks")
    conn.commit()
    conn.close()
    return test_db_url
