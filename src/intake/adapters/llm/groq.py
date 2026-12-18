import time

import httpx

from intake.adapters.llm.base import LLMError, LLMProvider, LLMResponse


class GroqProvider(LLMProvider):
    name = "groq"

    def __init__(self, api_key: str, model: str,
                 base_url: str = "https://api.groq.com/openai/v1"):
        self.api_key = api_key
        self.default_model = model
        self.base_url = base_url.rstrip("/")

    def complete(self, prompt: str, *, model: str | None = None, **kwargs) -> LLMResponse:
        m = model or self.default_model
        if not self.api_key:
            raise LLMError("groq api_key is empty", retryable=False, provider=self.name)
        if not m:
            raise LLMError("groq model is empty", retryable=False, provider=self.name)
        t0 = time.perf_counter()
        try:
            with httpx.Client(timeout=60.0) as client:
                r = client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": m,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0,
                    },
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"groq http error: {exc}", retryable=True,
                           provider=self.name) from exc
        latency_ms = int((time.perf_counter() - t0) * 1000)
        if r.status_code == 429:
            raise LLMError("groq rate limit", retryable=True, status=429, provider=self.name)
        if r.status_code >= 500:
            raise LLMError(f"groq server error {r.status_code}", retryable=True,
                           status=r.status_code, provider=self.name)
        if r.status_code != 200:
            raise LLMError(f"groq error {r.status_code}: {r.text[:200]}",
                           retryable=False, status=r.status_code, provider=self.name)
        data = r.json()
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage") or {}
        return LLMResponse(
            content=content,
            provider=self.name,
            model=m,
            tokens_in=int(usage.get("prompt_tokens", 0)),
            tokens_out=int(usage.get("completion_tokens", 0)),
            latency_ms=latency_ms,
        )