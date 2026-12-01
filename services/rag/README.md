# services/rag

Turns documents into retrievable, cited passages. Agents reach it through one tool
(`search_knowledge_base` in `services/agents/tools.py`); the eval harness and the ingest
command are the other two callers.

## The two flows

```
INGEST (offline batch, manual)          RETRIEVE (every agent tool call)

 data/docs/*.pdf                         query text
      │                                       │
      ▼                                       ▼
 [ingest.py]  load pages (pymupdf);       [retrieval.py]  embed query
      │       skip up-to-date docs            │
      ▼                                       ▼
 [chunking.py] recursive 256-token       candidates: vector (pgvector HNSW)
      │        chunks with page spans     and optionally BM25 + RRF fusion
      ▼                                       │
 embed with nomic                             ▼
 ("search_document: ...")                 rerank (cross-encoder)
      │                                       │
      ▼                                       ▼
 document_chunks table  ◄───────────────  list[Passage] with citation_key,
 (Postgres + pgvector)                     source, page_start/end
```

## Files

| File | Job | Status |
|---|---|---|
| `retrieval.py` | query -> ranked cited passages. The public interface lives here. Calls `hybrid.py` for candidates, fuses them (RRF), reranks, builds `Passage`s. | deepened |
| `hybrid.py` | the two candidate searches: `vector_hits` (embed + pgvector) and `Bm25Searcher` (in-memory BM25, rebuilt when `store.corpus_signature()` changes). No fusion, no rerank. | new |
| `ingest.py` | CLI: stamp the file -> skip if the store already has that stamp -> else `chunking.chunk()` -> `embedding` -> `store.add_document()` (replaces the document's old chunks). No SQL left. | thin; reading may split out to `loading.py` |
| `chunking.py` | one `chunk()`: LangChain `RecursiveCharacterTextSplitter` sized in nomic tokens (256, overlap 25); finds each chunk's page span. No section names. | deepened |
| `store.py` | every SQL statement for `document_chunks`: write a document, vector search, `all_chunks()` + `corpus_signature()` (feed the BM25 index), `fingerprints()`; the record shape; the Postgres connection | deepened |
| `embedding.py` | text -> vectors: model, `search_query`/`search_document` prefixes, batching, `EMBEDDING_VERSION` | deepened |
| `tests/` | fixture corpus, fake models, throwaway `edge_test` database | |

Planned (see `decision-log.md`): `loading.py`, `config.py`.

## Re-ingest rules

Every chunk carries `source_hash` (file bytes), `chunker_version` and `embedding_version`. A
document is skipped when the store holds exactly one stamp and it equals today's. Anything else
replaces that document's chunks in one transaction: an edited file, a changed chunker or
embedder (bump `CHUNKER_VERSION` / `EMBEDDING_VERSION` when you change them), mixed or old
unstamped rows. `--rebuild` forces every document.

## Public surface

```python
from services.rag import search, Pipeline, Passage, RetrievalError  # (+ DEFAULT_RERANKER)

passages = search("what stops a drone from flying at night?", top_k=5)
passages[0].citation_key   # e.g. "AC_107-2A.pdf#41"  stable across re-ingests
passages[0].page_start     # e.g. 25
```

- Empty list = searched, found nothing. `RetrievalError` = the search itself broke.
- `Passage.score` is from the last stage that ran; compare scores only within one `Pipeline`.
- `Pipeline` picks the stages (vector or hybrid, rerank on/off). Agents use the default; the
  LLM never chooses it.

## Running things

```
python -m services.rag.ingest --source data/docs/             # new/changed docs only (load .env first)
python -m services.rag.ingest --source data/docs/ --rebuild   # force every document
python -m pytest services/rag -q                              # needs Postgres on :5433
python -m evals.metrics.rag_retrieval_eval --label <name>     # retrieval quality on the golden set
```

Tests run in a throwaway `edge_test` database and refuse to touch any other. They are skipped,
not failed, when Postgres is not running.

## Assumption worth knowing

Every document here is public (Distribution A), so retrieval has **no access control**. If a
non-public document is ever ingested, that assumption breaks and per-document filtering has to
be designed first.
