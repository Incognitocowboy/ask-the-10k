# Ask the 10-K

Ask questions about Apple, Microsoft and Nvidia's annual reports and get short answers that cite the exact filing and section.

> **Live demo:** [ask-the-10k.streamlit.app](https://ask-the-10k.streamlit.app/) (the first load after a quiet period takes a minute while the server wakes up) · **Demo video:** _coming soon_

```
Q: How much did Nvidia spend on research and development in fiscal 2026?

A: Nvidia spent $18,497 million on research and development in fiscal 2026,
   up from $12,914 million in fiscal 2025 [3].

   [3] Nvidia FY2026, Item 7. Management's Discussion and Analysis
```

It's a retrieval-augmented generation (RAG) system built from scratch: no LangChain, no vector database, just the pieces, so each one can be measured.

## How it works

```mermaid
flowchart LR
    A[SEC EDGAR<br/>9 annual reports] --> B[Clean HTML<br/>tables to Markdown]
    B --> C[Split into<br/>10-K Items]
    C --> D[Chunks<br/>~380 words, labeled]
    D --> E[Embeddings<br/>bge-small]
    Q[Question] --> F[Vector search<br/>top 20]
    E --> F
    F --> G[Cross-encoder<br/>re-rank to top 5]
    G --> H[Claude<br/>cited answer]
```

1. **Fetch.** Downloads the 3 most recent 10-K filings for each company from SEC EDGAR, skipping amendments (10-K/A).
2. **Clean.** Turns the HTML into text, keeps tables as Markdown rows (`| Revenue | $215,938 | $130,497 |`), and strips page headers, footers and page numbers.
3. **Split by section.** Every 10-K follows the same SEC outline (Item 1 Business, Item 1A Risk Factors, Item 7 MD&A, ...), so each chunk knows where it came from.
4. **Chunk.** Splits sections into ~380-word chunks with a 40-word overlap. Tables are never cut in half. Every chunk starts with a label like `Nvidia — FY2026 — Item 7`, so the company and year travel with the text.
5. **Search.** Embeds the question with a local model and finds the 20 closest chunks by cosine similarity (plain NumPy, since 1,470 chunks don't need a vector database).
6. **Re-rank.** A cross-encoder reads the question and each candidate together and keeps the best 5.
7. **Answer.** Claude answers using only those 5 chunks, cites each fact, says so when the answer isn't there, and never gives investment advice.

## Results

The test set has 42 questions: 24 with exact numbers or names, 15 about topics in specific sections, and 3 that can't be answered from the data. Each answer was checked against the filings. Full results are in [eval/results.md](eval/results.md).

**Retrieval** (39 answerable questions):

| Method | Right chunk ranked #1 | Right chunk in top 5 | MRR |
| --- | --- | --- | --- |
| Embedding search only | 23% | 62% | 0.39 |
| Search + re-ranking | **54%** | **79%** | **0.65** |

**End-to-end answers:** 21 of 27 automatically checked answers were correct, including all 3 unanswerable questions (Tesla, fiscal 2015, a 2030 forecast). The 6 misses all said "I couldn't find that". None contained a wrong number.

### Where re-ranking helped

| Question | Search rank | After re-ranking |
| --- | --- | --- |
| Nvidia's R&D spending in fiscal 2026 | 19 | 3 |
| Apple's net income for fiscal 2026 | 16 | 1 |
| Apple's products and services (fiscal 2024) | 14 | 1 |

Embedding search finds the right *topic* but is weak on details like *which year*, and on number-heavy tables. The re-ranker reads question and chunk together, so it catches those.

### A measured tradeoff

| Candidates re-ranked | Right chunk in top 5 | Time per question |
| --- | --- | --- |
| 20 | 79% | 1.6s |
| 50 | 87% | 3.5s |

The app re-ranks 20, because it runs on a slow free server.

## Things that broke

- **Microsoft prints "Item 1A" at the top of every page.** The section splitter treated each one as a new section and silently dropped most of Microsoft's text. All tests passed; it showed up only when comparing section sizes across companies.
- **Nvidia puts its financial statements under Item 15, not Item 8.** That's legal (its Item 8 points to Item 15), but it matters for evaluation labels.
- **Fiscal years don't line up.** Nvidia's fiscal 2026 ended in January 2026, so it's mostly calendar 2025. The prompt warns the model about this.
- **Invisible characters.** Non-breaking spaces (`&#160;`) inside dates broke a simple text search for "fiscal year ended".
- **Remaining misses** are employee headcounts and auditor names: short facts in long sections, or split across a chunk boundary. Next steps would be hybrid keyword + vector search, or re-ranking more candidates.

## Run it yourself

Requires [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/Incognitocowboy/ask-the-10k.git
cd ask-the-10k
cp .env.example .env    # add your name/email (SEC requires it) and an Anthropic API key
uv sync
uv run python scripts/build_index.py --embed-only   # optional: the app also does this on first start
uv run streamlit run app.py
```

Other commands:

```bash
uv run pytest                          # tests (no API calls; Claude is faked)
uv run python eval/run_eval.py         # retrieval scores (free)
uv run python eval/run_eval.py --answers   # plus end-to-end answers (~$1 in API calls)
```

## Project layout

```
src/ask10k/
  fetch.py      find and download filings from EDGAR
  sections.py   HTML to clean text, split into 10-K Items
  chunk.py      labeled, overlapping chunks
  embed.py      embeddings (BAAI/bge-small-en-v1.5)
  search.py     cosine similarity search
  rerank.py     cross-encoder re-ranking (BAAI/bge-reranker-base)
  answer.py     prompt and Claude call
  pipeline.py   retrieve() and ask()
  metrics.py    hit@k and MRR
eval/           questions, evaluation script, results
app.py          Streamlit web app
```

## Limitations

- Only 3 companies and 3 years each. Adding more means adding tickers to `config.py` and rebuilding.
- Not investment advice. It summarizes what the filings say.
