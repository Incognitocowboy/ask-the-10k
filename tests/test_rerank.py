from ask10k import rerank as rerank_module
from ask10k.models import Chunk


def chunk(n):
    return Chunk(f"c{n}", "NVDA", 2026, "Item 7", "t", "u", f"text {n}")


class FakeCrossEncoder:
    """Scores each (question, text) pair by a preset number in the text."""

    def __init__(self):
        self.pairs = None

    def predict(self, pairs):
        self.pairs = pairs
        return [{"text 0": 0.1, "text 1": 0.9, "text 2": 0.5}[text] for _, text in pairs]


def test_rerank_orders_by_cross_encoder_score(monkeypatch):
    fake = FakeCrossEncoder()
    monkeypatch.setattr(rerank_module, "_model", lambda: fake)
    result = rerank_module.rerank("q?", [chunk(0), chunk(1), chunk(2)], top_n=2)
    assert [c.id for c in result] == ["c1", "c2"]
    assert fake.pairs[0] == ("q?", "text 0")


def test_rerank_empty_list(monkeypatch):
    monkeypatch.setattr(rerank_module, "_model", lambda: FakeCrossEncoder())
    assert rerank_module.rerank("q?", []) == []
