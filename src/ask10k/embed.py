"""Turn text into embeddings: lists of 384 numbers that capture meaning."""

from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer

from ask10k.config import EMBED_MODEL

# The bge models were trained with this instruction in front of search queries
# (but not in front of the documents being searched).
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=1)
def _model():
    """Load the model once and reuse it (loading takes a few seconds)."""
    return SentenceTransformer(EMBED_MODEL)


def embed_texts(texts, batch_size=32):
    """Embed many documents. Returns a float32 array of shape (len(texts), 384)."""
    vectors = _model().encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,  # length 1, so dot product = cosine similarity
        show_progress_bar=len(texts) > 100,
    )
    return np.asarray(vectors, dtype=np.float32)


def embed_query(question):
    """Embed one search question."""
    return embed_texts([QUERY_PREFIX + question])[0]
