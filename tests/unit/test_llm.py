import uuid

import pytest
from sqlalchemy import text

from intake.adapters.llm.base import LLMError, LLMProvider, LLMResponse
from intake.adapters.llm.budget import BudgetExceeded, TokenBudget
from intake.adapters.llm.cache import LLMCache
from intake.adapters.llm.client import LLMClient
from intake.adapters.llm.router import LLMRouter
from intake.db.session import get_engine


class FakeProvider(LLMProvider):
    name = "fake"

    def __init__(self, content="ok", tokens_in=1, tokens_out=2,
                 fail_times=0, retryable=False):
        self.content = content
        self.tokens_in = tokens_in
        self.tokens_out = tokens_out
        self.fail_times = fail_times
        self.retryable = retryable
        self.calls = 0

    def complete(self, prompt: str, *, model: str | None = None, **kwargs) -> LLMResponse:
        self.calls += 1
        if self.fail_times > 0:
            self.fail_times -= 1
            raise LLMError("fake fail", retryable=self.retryable, provider=self.name)
        return LLMResponse(
            content=self.content, provider=self.name,
            model=model or "fake-model",
            tokens_in=self.tokens_in, tokens_out=self.tokens_out, latency_ms=1,
        )


def test_router_uses_first_provider() -> None:
    a = FakeProvider(content="a")
    b = FakeProvider(content="b")
    r = LLMRouter([a, b])
    resp = r.complete("p")
    assert resp.content == "a"
    assert a.calls == 1 and b.calls == 0


def test_router_falls_back_on_retryable() -> None:
    a = FakeProvider(content="a", fail_times=10, retryable=True)
    b = FakeProvider(content="b")
    r = LLMRouter([a, b])
    resp = r.complete("p")
    assert resp.content == "b"
    assert b.calls == 1


def test_router_raises_on_non_retryable() -> None:
    a = FakeProvider(fail_times=1, retryable=False)
    b = FakeProvider(content="b")
    r = LLMRouter([a, b])
    with pytest.raises(LLMError):
        r.complete("p")
    assert b.calls == 0


def _db_ready() -> bool:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


pytestmark_db = pytest.mark.skipif(not _db_ready(), reason="DB unavailable")


@pytestmark_db
def test_cache_hit_skips_provider() -> None:
    engine = get_engine()
    p = FakeProvider(content="cached")
    client = LLMClient(
        router=LLMRouter([p]), cache=LLMCache(engine),
        budget=None, engine=engine,
    )
    uniq = uuid.uuid4().hex
    prompt = f"same prompt {uniq}"
    content = f"same content {uniq}"
    r1 = client.complete(prompt, content=content, model="fake-model")
    r2 = client.complete(prompt, content=content, model="fake-model")
    assert r1.content == "cached" and r2.content == "cached"
    assert p.calls == 1


@pytestmark_db
def test_llm_call_logged() -> None:
    engine = get_engine()
    p = FakeProvider(content="logged")
    client = LLMClient(
        router=LLMRouter([p]), cache=LLMCache(engine),
        budget=None, engine=engine, run_key="test-run-llm",
    )
    uniq = uuid.uuid4().hex
    client.complete(f"prompt-log {uniq}", content=f"content-log {uniq}", model="fake-model")
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT provider, model, tokens_in, tokens_out FROM intake.llm_call "
                 "WHERE run_key='test-run-llm' ORDER BY created_at DESC LIMIT 1")
        ).one()
    assert row[0] == "fake" and row[1] == "fake-model"
    assert row[2] == 1 and row[3] == 2


@pytestmark_db
def test_budget_charge_and_exceed() -> None:
    engine = get_engine()
    rk = "test-run-budget"
    with engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO intake.run (run_key, token_budget, tokens_used) "
            "VALUES (:rk, 5, 0) ON CONFLICT (run_key) DO UPDATE "
            "SET token_budget=5, tokens_used=0"
        ), {"rk": rk})
    b = TokenBudget(engine, rk)
    assert b.remaining() == 5
    b.charge(3)
    assert b.remaining() == 2
    with pytest.raises(BudgetExceeded):
        b.charge(100)