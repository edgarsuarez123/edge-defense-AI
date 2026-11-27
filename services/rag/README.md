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
 [ingest.py]  load pages + TOC           [retrieval.py]  embed query
      │       (pymupdf)                       │
      ▼                                       ▼
 [chunking.py] TOC-driven chunks         candidates: vector (pgvector HNSW)
      │        with section + pages       and optionally keyword + RRF fusion
      ▼                                       │
 embed with nomic                             ▼
 ("search_document: ...")                 rerank (cross-encoder)
      │                                       │
      ▼                                       ▼
 document_chunks table  ◄───────────────  list[Passage] with citation_key,
 (Postgres + pgvector)                     section_path, page_start/end
```

## Files

| File | Job | Status |
|---|---|---|
| `retrieval.py` | query -> ranked cited passages. The public interface lives here. | deepened |
| `ingest.py` | CLI: read file -> `chunking.chunk()` -> `embedding` -> `store.add_document()`. No SQL left. | thin; reading may split out to `loading.py` |
| `chunking.py` | one `chunk()` front door picks a tier per document: TOC-driven (section path + exact pages) or paragraph fallback. Semantic/recursive tiers will slot in behind it. | deepened |
| `store.py` | every SQL statement for `document_chunks`: write a document, vector search, keyword search; the record shape; the Postgres connection | deepened |
| `tests/` | fixture corpus, fake models, throwaway `edge_test` database | |

| `embedding.py` | text -> vectors: model, `search_query`/`search_document` prefixes, breadcrumb, batching | deepened |

Planned (see `decision-log.md`): `loading.py`, `config.py`, a semantic/recursive chunking tier.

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
python -m services.rag.ingest --source data/docs/ --rebuild   # re-ingest (load .env first)
python -m pytest services/rag -q                              # needs Postgres on :5433
python -m evals.metrics.rag_retrieval_eval --label <name>     # retrieval quality on the golden set
```

Tests run in a throwaway `edge_test` database and refuse to touch any other. They are skipped,
not failed, when Postgres is not running.

## Assumption worth knowing

Every document here is public (Distribution A), so retrieval has **no access control**. If a
non-public document is ever ingested, that assumption breaks and per-document filtering has to
be designed first.
