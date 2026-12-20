from ask10k.chunk import chunk_section, load_chunks, save_chunks
from ask10k.models import Filing, Section

FILING = Filing("NVDA", "0001045810", 2026, "0001045810-26-000021",
                "2026-02-25", "https://www.sec.gov/example.htm")


def words(n, word="risk"):
    return " ".join(f"{word}{i}" for i in range(n))


def body(chunk):
    return chunk.text.split("\n\n", 1)[1]


def table(rows):
    return "\n".join(f"| Segment {i} | $1,{i:03d} | $2,{i:03d} |" for i in range(rows))


def test_chunk_header_and_metadata():
    section = Section("Item 1A", "Risk Factors", "Short section text.")
    [chunk] = chunk_section(section, FILING)
    assert chunk.text.startswith("Nvidia — FY2026 — Item 1A. Risk Factors\n\n")
    assert chunk.id == "NVDA-2026-1A-0"
    assert (chunk.company, chunk.fiscal_year, chunk.item) == ("NVDA", 2026, "Item 1A")
    assert chunk.url == FILING.url


def test_chunks_respect_max_words():
    section = Section("Item 7", "MD&A", "\n\n".join(words(150) for _ in range(10)))
    chunks = chunk_section(section, FILING)
    assert len(chunks) > 1
    assert all(len(body(c).split()) <= 380 for c in chunks)


def test_long_paragraph_is_split():
    section = Section("Item 7", "MD&A", words(1000))
    chunks = chunk_section(section, FILING)
    assert len(chunks) >= 3
    assert all(len(body(c).split()) <= 380 for c in chunks)


def test_overlap():
    section = Section("Item 7", "MD&A", words(1000))
    chunks = chunk_section(section, FILING)
    for first, second in zip(chunks, chunks[1:]):
        tail = body(first).split()[-40:]
        assert body(second).split()[:40] == tail


def test_no_text_lost():
    text = words(1000)
    chunks = chunk_section(Section("Item 7", "MD&A", text), FILING)
    seen = set()
    for c in chunks:
        seen.update(body(c).split())
    assert seen == set(text.split())


def test_table_never_split():
    big_table = table(150)  # about 600 words
    text = f"{words(100)}\n\n{big_table}\n\n{words(100)}"
    chunks = chunk_section(Section("Item 8", "Financials", text), FILING)
    holding = [c for c in chunks if "| Segment 0 |" in c.text]
    assert len(holding) == 1
    assert big_table in holding[0].text


def test_small_table_stays_with_its_text():
    text = f"Revenue by segment:\n\n{table(3)}"
    [chunk] = chunk_section(Section("Item 7", "MD&A", text), FILING)
    assert "Revenue by segment:" in chunk.text and "| Segment 2 |" in chunk.text


def test_empty_section_gives_no_chunks():
    assert chunk_section(Section("Item 9B", "Other Information", ""), FILING) == []


def test_save_load_roundtrip(tmp_path):
    chunks = chunk_section(Section("Item 1A", "Risk Factors", words(500)), FILING)
    path = tmp_path / "chunks.jsonl"
    save_chunks(chunks, path)
    assert load_chunks(path) == chunks
