"""The whole question-answering flow: search, (re-rank), answer."""

import sys
from functools import lru_cache

import numpy as np

from ask10k.answer import answer
from ask10k.chunk import load_chunks
from ask10k.config import PROCESSED_DIR
from ask10k.embed import embed_query, embed_texts
from ask10k.rerank import _model as _rerank_model
from ask10k.rerank import rerank
from ask10k.search import search


@lru_cache(maxsize=1)
def _index():
    """Load the chunks and their embeddings once.

    Embeddings aren't stored in git (they're binary and easy to rebuild), so a
    fresh server computes them on first start and saves them for next time.
    They're also rebuilt if they don't match the chunks (row i must be chunk i).
    """
    chunks = load_chunks(PROCESSED_DIR / "chunks.jsonl")
    path = PROCESSED_DIR / "embeddings.npy"
    matrix = np.load(path) if path.exists() else None
    if matrix is None or matrix.shape[0] != len(chunks):
        matrix = embed_texts([c.text for c in chunks])
        np.save(path, matrix)
    return chunks, matrix


def warm_up():
    """Load the data and both models now, so the first question isn't slow."""
    _index()
    embed_query("warm up")
    _rerank_model()


def retrieve(question, k=20, use_rerank=True, top_n=5):
    """Find the top_n chunks: search grabs k candidates, the re-ranker picks the best."""
    chunks, matrix = _index()
    candidates = [chunks[i] for i, _ in search(embed_query(question), matrix, k)]
    if use_rerank:
        return rerank(question, candidates, top_n)
    return candidates[:top_n]


def ask(question, use_rerank=True):
    """Answer a question with citations."""
    return answer(question, retrieve(question, use_rerank=use_rerank))


if __name__ == "__main__":
    result = ask(" ".join(sys.argv[1:]))
    print(result.text, "\n\nSources:")
    for n, chunk in enumerate(result.sources, 1):
        print(f"[{n}] {chunk.id}  {chunk.url}")
