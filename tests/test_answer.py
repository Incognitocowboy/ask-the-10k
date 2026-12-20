from types import SimpleNamespace

from ask10k.answer import NOT_FOUND, SYSTEM_PROMPT, answer, build_prompt
from ask10k.models import Chunk


def make_chunk(i, company="NVDA", year=2026):
    return Chunk(
        id=f"{company}-{year}-7-{i}",
        company=company,
        fiscal_year=year,
        item="Item 7",
        title="Management's Discussion and Analysis",
        url=f"https://www.sec.gov/doc{i}.htm",
        text=f"Header\n\nChunk body number {i}.",
    )


CHUNKS = [make_chunk(0), make_chunk(1, "AAPL", 2025)]


class FakeClient:
    """Stands in for anthropic.Anthropic(): records the request, returns canned text."""

    def __init__(self, text="Revenue was $10 [1].", stop_reason="end_turn"):
        self.request = None
        reply = SimpleNamespace(
            content=[SimpleNamespace(type="text", text=text)], stop_reason=stop_reason
        )

        def create(**kwargs):
            self.request = kwargs
            return reply

        self.beta = SimpleNamespace(messages=SimpleNamespace(create=create))


def test_prompt_numbers_sources():
    prompt = build_prompt("What was revenue?", CHUNKS)
    assert "[1]" in prompt and "[2]" in prompt
    assert "Nvidia FY2026, Item 7" in prompt
    assert "Apple FY2025, Item 7" in prompt
    assert "https://www.sec.gov/doc1.htm" in prompt
    assert prompt.rstrip().endswith("Question: What was revenue?")


def test_prompt_requires_refusal_when_missing():
    assert "only" in SYSTEM_PROMPT.lower()
    assert NOT_FOUND in SYSTEM_PROMPT


def test_prompt_forbids_investment_advice():
    assert "investment advice" in SYSTEM_PROMPT.lower()


def test_answer_uses_client():
    client = FakeClient()
    result = answer("What was revenue?", CHUNKS, client=client)
    assert result.text == "Revenue was $10 [1]."
    assert result.sources == CHUNKS
    assert client.request["system"] == SYSTEM_PROMPT
    assert "Question: What was revenue?" in client.request["messages"][0]["content"]


def test_no_chunks_means_not_found_without_calling_claude():
    client = FakeClient()
    result = answer("Anything?", [], client=client)
    assert result.text == NOT_FOUND
    assert client.request is None


def test_refusal_is_reported_not_crashed():
    client = FakeClient(text="", stop_reason="refusal")
    result = answer("Something odd", CHUNKS, client=client)
    assert "can't help" in result.text.lower()


def test_api_error_gives_friendly_message():
    import anthropic
    import httpx2 as httpx

    def create(**kwargs):
        raise anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com"))

    client = FakeClient()
    client.beta.messages.create = create
    result = answer("What was revenue?", CHUNKS, client=client)
    assert result.failed
    assert "try again" in result.text.lower()
    assert result.sources == []


def test_cut_off_answer_says_so():
    client = FakeClient(text="Revenue was", stop_reason="max_tokens")
    result = answer("What was revenue?", CHUNKS, client=client)
    assert result.text.startswith("Revenue was")
    assert "cut short" in result.text.lower()
