"""Split sections into overlapping chunks small enough to search and cite."""

import json
from dataclasses import asdict
from pathlib import Path

from ask10k.config import COMPANIES
from ask10k.models import Chunk

# ~500 tokens. One English word is about 1.3 tokens, so 380 words.
MAX_WORDS = 380
# Repeat the end of each chunk at the start of the next, so a sentence that
# falls on a boundary still appears whole in at least one chunk.
OVERLAP_WORDS = 40


def _is_table(block):
    return all(line.startswith("|") for line in block.splitlines())


def _blocks(text, max_words, overlap):
    """Break text into paragraphs and tables; split paragraphs that are too long."""
    for block in text.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        words = block.split()
        if _is_table(block) or len(words) <= max_words:
            yield block
        else:
            # Leave room for the overlap that may be added in front.
            step = max_words - overlap
            for start in range(0, len(words), step):
                yield " ".join(words[start : start + step])


def _pack(text, max_words, overlap):
    """Group blocks into chunk bodies of at most max_words (tables stay whole)."""
    bodies = []
    current = []  # blocks in the chunk being built
    size = 0  # words in the chunk being built

    for block in _blocks(text, max_words, overlap):
        n = len(block.split())
        if current and size + n > max_words:
            bodies.append("\n\n".join(current))
            last = current[-1]
            # Start the next chunk with the tail of this one (not for tables:
            # half a table is confusing, and the table is already whole above).
            tail = [] if _is_table(last) else last.split()[-overlap:]
            if tail and len(tail) + n <= max_words:
                current, size = [" ".join(tail)], len(tail)
            else:
                current, size = [], 0
        current.append(block)
        size += n

    if current:
        bodies.append("\n\n".join(current))
    return bodies


def chunk_section(section, filing, max_words=MAX_WORDS, overlap=OVERLAP_WORDS):
    """Turn one section of one filing into labelled chunks."""
    name = COMPANIES[filing.company]["name"]
    header = f"{name} — FY{filing.fiscal_year} — {section.item}. {section.title}"
    item_code = section.item.replace("Item ", "")

    return [
        Chunk(
            id=f"{filing.company}-{filing.fiscal_year}-{item_code}-{i}",
            company=filing.company,
            fiscal_year=filing.fiscal_year,
            item=section.item,
            title=section.title,
            url=filing.url,
            text=f"{header}\n\n{body}",
        )
        for i, body in enumerate(_pack(section.text, max_words, overlap))
    ]


def save_chunks(chunks, path):
    """Write chunks to a JSON Lines file (one chunk per line)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        for chunk in chunks:
            f.write(json.dumps(asdict(chunk), ensure_ascii=False) + "\n")


def load_chunks(path):
    """Read chunks back from a JSON Lines file."""
    with Path(path).open() as f:
        return [Chunk(**json.loads(line)) for line in f]
