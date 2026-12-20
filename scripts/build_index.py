"""Build the search index: download filings, split them, chunk them, embed them.

Usage: build_index.py            (everything)
       build_index.py --embed-only (just embed the saved chunks.jsonl)
"""

import sys
from collections import Counter

import numpy as np

from ask10k.chunk import chunk_section, load_chunks, save_chunks
from ask10k.config import COMPANIES, PROCESSED_DIR
from ask10k.embed import embed_texts
from ask10k.fetch import download_filing, list_10k_filings
from ask10k.sections import html_to_text, split_sections

CHUNKS_PATH = PROCESSED_DIR / "chunks.jsonl"
EMBEDDINGS_PATH = PROCESSED_DIR / "embeddings.npy"


def build_chunks():
    chunks = []
    for company in COMPANIES:
        for filing in list_10k_filings(company):
            html = download_filing(filing).read_text(errors="ignore")
            for section in split_sections(html_to_text(html)):
                chunks.extend(chunk_section(section, filing))
    return chunks


def embed_chunks(chunks):
    # Row i of the matrix is the embedding of chunk i.
    embeddings = embed_texts([c.text for c in chunks])
    np.save(EMBEDDINGS_PATH, embeddings)
    print(f"Embeddings: {embeddings.shape} -> {EMBEDDINGS_PATH}")


def main():
    if "--embed-only" in sys.argv:
        embed_chunks(load_chunks(CHUNKS_PATH))
        return

    chunks = build_chunks()
    save_chunks(chunks, CHUNKS_PATH)

    per_filing = Counter(f"{c.company} FY{c.fiscal_year}" for c in chunks)
    for name, count in sorted(per_filing.items()):
        print(f"{name}: {count} chunks")
    print(f"Total: {len(chunks)} chunks -> {CHUNKS_PATH}")
    embed_chunks(chunks)


if __name__ == "__main__":
    main()
