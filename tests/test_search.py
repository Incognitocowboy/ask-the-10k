import numpy as np

from ask10k.search import search

# Four tiny "embeddings" (real ones have 384 numbers each, not 3).
MATRIX = np.array(
    [
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.7071, 0.7071, 0.0],
        [0.0, 0.0, 1.0],
    ],
    dtype=np.float32,
)


def test_best_match_first():
    query = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    results = search(query, MATRIX, k=2)
    assert [i for i, _ in results] == [0, 2]
    assert results[0][1] > results[1][1]


def test_returns_k_results():
    query = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    assert len(search(query, MATRIX, k=3)) == 3


def test_k_larger_than_rows_returns_all():
    query = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    results = search(query, MATRIX, k=20)
    assert len(results) == 4
    assert results[0][0] == 3


def test_scores_are_plain_floats():
    query = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    _, score = search(query, MATRIX, k=1)[0]
    assert isinstance(score, float)
    assert abs(score - 1.0) < 1e-6
