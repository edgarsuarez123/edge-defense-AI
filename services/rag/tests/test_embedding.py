"""
services/rag/tests/test_embedding.py — the text sent to the model is the contract.

A changed prefix or text format silently invalidates every stored vector, so these tests pin
the exact strings. They use a fake model; nothing is downloaded or loaded.
"""

from services.rag.embedding import EMBEDDING_VERSION, Embedder, passage_input, query_input


class FakeModel:
    """Records every encode() call so tests can see exactly what text and batching were used."""

    def __init__(self):
        self.calls = []

    def encode(self, text, **kwargs):
        self.calls.append(text)
        if isinstance(text, str):
            return [float(len(text))]
        return [[float(len(t))] for t in text]


def test_query_gets_the_search_query_prefix():
    assert query_input("wind limit") == "search_query: wind limit"


def test_passage_is_the_prefix_plus_its_text_and_nothing_else():
    assert passage_input("Pilots must keep the aircraft in sight.") == (
        "search_document: Pilots must keep the aircraft in sight."
    )


def test_embedding_version_names_the_model_and_the_text_format():
    # If you change passage_input() or MODEL_NAME, this must change too; ingest uses it to
    # find documents whose stored vectors are stale.
    assert EMBEDDING_VERSION == "nomic-embed-text-v1.5/plain-v1"


def test_embed_query_sends_the_prefixed_text_to_the_model():
    model = FakeModel()
    Embedder(lambda: model).embed_query("wind limit")
    assert model.calls == ["search_query: wind limit"]


def test_embed_passages_keeps_order_and_batches():
    model = FakeModel()
    passages = [f"chunk {i}" for i in range(5)]
    vectors = Embedder(lambda: model).embed_passages(passages, batch_size=2)

    assert [len(batch) for batch in model.calls] == [2, 2, 1]  # 5 passages, batches of 2
    assert [v[0] for v in vectors] == [len(f"search_document: chunk {i}") for i in range(5)]


def test_embed_nothing_does_not_load_the_model():
    def explode():
        raise AssertionError("model must not load when there is nothing to embed")

    assert Embedder(explode).embed_passages([]) == []


def test_model_is_loaded_once_and_reused():
    loads = []

    def loader():
        loads.append(1)
        return FakeModel()

    e = Embedder(loader)
    e.embed_query("a")
    e.embed_passages(["b"])
    assert len(loads) == 1
