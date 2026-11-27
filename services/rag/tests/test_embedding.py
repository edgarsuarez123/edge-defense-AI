"""
services/rag/tests/test_embedding.py — the text sent to the model is the contract.

A changed prefix or breadcrumb silently invalidates every stored vector, so these tests pin
the exact strings. They use a fake model; nothing is downloaded or loaded.
"""

from services.rag.embedding import Embedder, PassageText, passage_input, query_input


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


def test_passage_with_a_section_gets_prefix_and_breadcrumb():
    p = PassageText("Pilots must keep the aircraft in sight.", "AC_107-2A", "Chapter 3 > Visual line of sight")
    assert passage_input(p) == (
        "search_document: AC_107-2A > Chapter 3 > Visual line of sight\n"
        "Pilots must keep the aircraft in sight."
    )


def test_passage_without_a_section_is_embedded_as_plain_content():
    # The paragraph-fallback chunker has no section path; it was never given a breadcrumb.
    assert passage_input(PassageText("Just text.", doc_title="notes")) == "search_document: Just text."


def test_embed_query_sends_the_prefixed_text_to_the_model():
    model = FakeModel()
    Embedder(lambda: model).embed_query("wind limit")
    assert model.calls == ["search_query: wind limit"]


def test_embed_passages_keeps_order_and_batches():
    model = FakeModel()
    passages = [PassageText(f"chunk {i}") for i in range(5)]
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
    e.embed_passages([PassageText("b")])
    assert len(loads) == 1
