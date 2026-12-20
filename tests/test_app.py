from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from ask10k import pipeline
from ask10k.answer import Answer
from ask10k.models import Chunk

APP = str(Path(__file__).parents[1] / "app.py")

SOURCE = Chunk("NVDA-2026-7-12", "NVDA", 2026, "Item 7", "Management's Discussion",
               "https://www.sec.gov/nvda.htm", "Header\n\n| Research and development | $18,497 |")


@pytest.fixture
def calls(monkeypatch):
    seen = []

    def fake_ask(question, use_rerank=True):
        seen.append((question, use_rerank))
        return Answer("Nvidia spent $18,497 million on R&D [1].", [SOURCE])

    monkeypatch.setattr(pipeline, "ask", fake_ask)
    monkeypatch.setattr(pipeline, "warm_up", lambda: None)
    return seen


def test_empty_question_does_nothing(calls):
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="ask").click().run()
    assert calls == []
    assert not at.exception


def test_question_shows_answer_and_sources(calls):
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="question").input("How much did Nvidia spend on R&D?")
    at.button(key="ask").click().run()
    assert calls == [("How much did Nvidia spend on R&D?", True)]
    shown = " ".join(m.value for m in at.markdown)
    assert "$18,497 million" in shown
    assert any(e.label.startswith("[1] Nvidia FY2026") for e in at.expander)


def test_question_limit_per_visit(calls):
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.session_state["asked"] = 10
    at.text_input(key="question").input("One more?")
    at.button(key="ask").click().run()
    assert calls == []
    assert any("limit" in w.value.lower() for w in at.warning)


def test_answer_stays_when_toggle_changes(calls):
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="question").input("How much did Nvidia spend on R&D?")
    at.button(key="ask").click().run()
    at.toggle[0].set_value(False).run()
    assert len(calls) == 1  # flipping the toggle doesn't ask again (or cost money)
    assert "$18,497 million" in " ".join(m.value for m in at.markdown)


def test_failed_answer_does_not_use_up_a_question(monkeypatch):
    monkeypatch.setattr(pipeline, "warm_up", lambda: None)
    monkeypatch.setattr(pipeline, "ask",
                        lambda q, use_rerank=True: Answer("Service unavailable.", [], failed=True))
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="question").input("Anything?")
    at.button(key="ask").click().run()
    assert at.session_state["asked"] == 0
    assert not at.exception


def test_site_wide_limit(calls, monkeypatch):
    from ask10k import limits
    monkeypatch.setattr(limits.HourlyLimit, "try_use", lambda self: False)
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="question").input("Hello?")
    at.button(key="ask").click().run()
    assert calls == []
    assert any("busy" in w.value.lower() for w in at.warning)
