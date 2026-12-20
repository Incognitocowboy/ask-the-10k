"""Find the chunks whose embeddings are closest to a question's embedding."""

import numpy as np


def search(query_vec, matrix, k=20):
    """Return the k best (row index, score) pairs, best first.

    Every row of `matrix` and `query_vec` are normalized to length 1, so a plain
    dot product equals cosine similarity: 1.0 = same meaning, ~0 = unrelated.
    """
    scores = matrix @ query_vec
    k = min(k, len(scores))
    best = np.argsort(-scores)[:k]
    return [(int(i), float(scores[i])) for i in best]
