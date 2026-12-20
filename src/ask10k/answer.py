"""Ask Claude to answer a question using only the retrieved chunks."""

from dataclasses import dataclass

import anthropic

from ask10k.config import COMPANIES
from ask10k.models import Chunk

MODEL = "claude-opus-5-5"

NOT_FOUND = "I couldn't find that in the annual reports I have."
UNAVAILABLE = "Sorry, the answering service isn't available right now. Please try again later."
CUT_SHORT = "\n\n_(This answer was cut short.)_"

SYSTEM_PROMPT = f"""You answer questions about Apple, Microsoft and Nvidia using \
excerpts from their annual reports (Form 10-K).

Rules:
- Use only the numbered sources you are given. Do not use outside knowledge, \
even if you think you know the answer.
- Cite every fact with its source number in square brackets, like [2].
- If the sources don't contain the answer, reply exactly: "{NOT_FOUND}" \
You may then add one short sentence on what the sources do cover.
- Be careful with years. Each source says its company and fiscal year, and \
tables often show several years side by side. Fiscal years end on different \
dates: Apple in late September, Microsoft on June 30, Nvidia in late January \
(so Nvidia's fiscal 2026 is mostly calendar 2025).
- Copy numbers exactly as written, with their units (for example "in millions").
- Do not give investment advice or opinions on whether to buy, sell or hold a \
stock. If asked, say you can't give investment advice, then describe what the \
filings say that is relevant.
- Keep answers short: a few sentences, or a short list."""


@dataclass
class Answer:
    text: str
    sources: list[Chunk]
    failed: bool = False  # True when Claude couldn't be reached (doesn't count toward limits)


def _label(chunk):
    name = COMPANIES[chunk.company]["name"]
    return f"{name} FY{chunk.fiscal_year}, {chunk.item}. {chunk.title}"


def build_prompt(question, chunks):
    """Lay out the numbered sources, then the question."""
    parts = []
    for n, chunk in enumerate(chunks, 1):
        body = chunk.text.split("\n\n", 1)[-1]  # the label below replaces the header
        parts.append(f"[{n}] {_label(chunk)}\nURL: {chunk.url}\n\n{body}")
    sources = "\n\n---\n\n".join(parts)
    return f"Sources:\n\n{sources}\n\n---\n\nQuestion: {question}"


def answer(question, chunks, client=None):
    """Get Claude's cited answer. Returns NOT_FOUND without calling Claude if there are no chunks."""
    if not chunks:
        return Answer(NOT_FOUND, [])

    try:
        response = _ask_claude(client or anthropic.Anthropic(), question, chunks)
    except anthropic.AnthropicError:
        # Missing key, spending limit reached, rate limited, network down:
        # show a friendly message instead of a stack trace.
        return Answer(UNAVAILABLE, [], failed=True)

    if response.stop_reason == "refusal":
        return Answer("Sorry, I can't help with that question.", chunks)
    text = "".join(block.text for block in response.content if block.type == "text").strip()
    if response.stop_reason == "max_tokens":
        text += CUT_SHORT
    return Answer(text, chunks)


def _ask_claude(client, question, chunks):
    return client.beta.messages.create(
        model=MODEL,
        max_tokens=4000,
        output_config={"effort": "medium"},
        # If a safety check declines the request, the API retries it on a
        # fallback model in the same call instead of just stopping.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_prompt(question, chunks)}],
    )
