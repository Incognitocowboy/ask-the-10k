"""Ask a question and print the closest chunks. Usage: try_search.py "question" """

import sys

import numpy as np

from ask10k.chunk import load_chunks
from ask10k.config import PROCESSED_DIR
from ask10k.embed import embed_query
from ask10k.search import search


def main(question, k=10):
    chunks = load_chunks(PROCESSED_DIR / "chunks.jsonl")
    matrix = np.load(PROCESSED_DIR / "embeddings.npy")

    print(f"Q: {question}\n")
    for rank, (i, score) in enumerate(search(embed_query(question), matrix, k), 1):
        chunk = chunks[i]
        preview = chunk.text.split("\n\n", 1)[1][:90].replace("\n", " ")
        print(f"{rank:2}. {score:.3f}  {chunk.id:<16} {preview}")


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]))
