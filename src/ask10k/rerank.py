"""Re-rank search results with a cross-encoder.

Embedding search compares two separately made fingerprints, which is fast but
rough. A cross-encoder reads the question and a chunk *together* and scores how
well the chunk answers it. That's too slow to run on all 1,470 chunks, so we
only run it on the top 20 from search.
"""

from functools import lru_cache

from sentence_transformers import CrossEncoder

from ask10k.config import RERANK_MODEL


@lru_cache(maxsize=1)
def _model():
    return CrossEncoder(RERANK_MODEL, max_length=512)


def rerank(question, chunks, top_n=5):
    """Return the top_n chunks, best first, by cross-encoder score."""
    if not chunks:
        return []
    scores = _model().predict([(question, c.text) for c in chunks])
    ranked = sorted(zip(scores, range(len(chunks))), key=lambda pair: -pair[0])
    return [chunks[i] for _, i in ranked[:top_n]]
