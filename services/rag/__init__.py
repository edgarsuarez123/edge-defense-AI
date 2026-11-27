"""
services/rag — everything about turning documents into retrievable, cited passages.

Public surface (the only names code outside this package should import):

    search, Pipeline, Passage, RetrievalError    query -> cited passages
                                                 (see retrieval.py for what each means)
    DEFAULT_RERANKER                             name of the cross-encoder agents use (the eval logs it)

Ingestion is a command-line job, not a function other code calls:

    python -m services.rag.ingest --source data/docs/

Everything else (chunking, loading, SQL, RRF, model loaders) is internal and may change.
Importing this package is cheap: models are loaded on first use, never at import.
"""

from services.rag.retrieval import DEFAULT_RERANKER, Passage, Pipeline, RetrievalError, search

__all__ = ["search", "Pipeline", "Passage", "RetrievalError", "DEFAULT_RERANKER"]
