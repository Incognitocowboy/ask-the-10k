import numpy as np

from ask10k import pipeline
from ask10k.chunk import save_chunks
from ask10k.models import Chunk


def test_index_builds_embeddings_when_missing(tmp_path, monkeypatch):
    chunks = [Chunk(f"c{i}", "NVDA", 2026, "Item 7", "t", "u", f"text {i}") for i in range(3)]
    save_chunks(chunks, tmp_path / "chunks.jsonl")
    monkeypatch.setattr(pipeline, "PROCESSED_DIR", tmp_path)
    monkeypatch.setattr(pipeline, "embed_texts",
                        lambda texts: np.ones((len(texts), 4), dtype=np.float32))
    pipeline._index.cache_clear()
    try:
        loaded, matrix = pipeline._index()
    finally:
        pipeline._index.cache_clear()
    assert loaded == chunks
    assert matrix.shape == (3, 4)
    assert (tmp_path / "embeddings.npy").exists()  # saved for next time


def test_index_rebuilds_stale_embeddings(tmp_path, monkeypatch):
    chunks = [Chunk(f"c{i}", "NVDA", 2026, "Item 7", "t", "u", f"text {i}") for i in range(3)]
    save_chunks(chunks, tmp_path / "chunks.jsonl")
    np.save(tmp_path / "embeddings.npy", np.zeros((2, 4), dtype=np.float32))  # old: 2 rows
    monkeypatch.setattr(pipeline, "PROCESSED_DIR", tmp_path)
    monkeypatch.setattr(pipeline, "embed_texts",
                        lambda texts: np.ones((len(texts), 4), dtype=np.float32))
    pipeline._index.cache_clear()
    try:
        _, matrix = pipeline._index()
    finally:
        pipeline._index.cache_clear()
    assert matrix.shape == (3, 4)
    assert np.load(tmp_path / "embeddings.npy").shape == (3, 4)
