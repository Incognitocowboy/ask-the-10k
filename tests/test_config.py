import pytest

from ask10k.config import sec_user_agent


def test_user_agent_missing_raises(monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    with pytest.raises(RuntimeError, match="SEC_USER_AGENT"):
        sec_user_agent()


def test_user_agent_reads_env(monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", "Test Person test@example.com")
    assert sec_user_agent() == "Test Person test@example.com"
