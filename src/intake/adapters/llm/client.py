import hashlib
import uuid

from sqlalchemy import text
from sqlalchemy.engine import Engine

from intake.adapters.llm.base import LLMResponse
from intake.adapters.llm.budget import TokenBudget
from intake.adapters.llm.cache import LLMCache
from intake.adapters.llm.router import LLMRouter


def _h(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


class LLMClient:
    """Routes -> cache -> provider -> budget -> llm_call log."""

    def __init__(self, *, router: LLMRouter, cache: LLMCache,
                 budget: TokenBudget | None, engine: Engine,
                 run_key: str | None = None, job_key: str | None = None):
        self.router = router
        self.cache = cache
        self.budget = budget
        self.engine = engine
        self.run_key = run_key
        self.job_key = job_key

    def complete(self, prompt: str, *, content: str,
                 model: str | None = None) -> LLMResponse:
        lookup_model = model or "default"
        cached = self.cache.get(prompt, content, lookup_model)
        if cached is not None:
            self._log(cached, prompt, content, status="cached")
            return cached
        try:
            resp = self.router.complete(prompt, model=model)
        except Exception as exc:
            self._log_error(str(exc), prompt, content, model or "")
            raise
        self.cache.put(prompt, content, resp.model, resp)
        self._log(resp, prompt, content, status="ok")
        if self.budget is not None:
            self.budget.charge(resp.tokens_in + resp.tokens_out)
        return resp

    def _log(self, resp: LLMResponse, prompt: str, content: str, status: str) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO intake.llm_call "
                    "(call_key, run_key, job_key, provider, model, prompt_hash, "
                    "content_hash, tokens_in, tokens_out, latency_ms, status) "
                    "VALUES (:ck, :rk, :jk, :p, :m, :ph, :ch, :ti, :to, :lm, :s)"
                ),
                {"ck": f"call_{uuid.uuid4().hex[:16]}",
                 "rk": self.run_key, "jk": self.job_key,
                 "p": resp.provider, "m": resp.model,
                 "ph": _h(prompt), "ch": _h(content),
                 "ti": resp.tokens_in, "to": resp.tokens_out,
                 "lm": resp.latency_ms, "s": status},
            )

    def _log_error(self, error: str, prompt: str, content: str, model: str) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO intake.llm_call "
                    "(call_key, run_key, job_key, provider, model, prompt_hash, "
                    "content_hash, status, error) "
                    "VALUES (:ck, :rk, :jk, 'unknown', :m, :ph, :ch, 'error', :e)"
                ),
                {"ck": f"call_{uuid.uuid4().hex[:16]}",
                 "rk": self.run_key, "jk": self.job_key,
                 "m": model, "ph": _h(prompt), "ch": _h(content), "e": error},
            )