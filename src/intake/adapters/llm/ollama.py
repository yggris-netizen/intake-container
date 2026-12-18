import time

import httpx

from intake.adapters.llm.base import LLMError, LLMProvider, LLMResponse


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self, base_url: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.default_model = model

    def complete(self, prompt: str, *, model: str | None = None, **kwargs) -> LLMResponse:
        m = model or self.default_model
        if not m:
            raise LLMError("ollama model is empty", retryable=False, provider=self.name)
        t0 = time.perf_counter()
        try:
            with httpx.Client(timeout=120.0) as client:
                r = client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": m,
                        "messages": [{"role": "user", "content": prompt}],
                        "stream": False,
                        "options": {"temperature": 0},
                    },
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"ollama http error: {exc}", retryable=True,
                           provider=self.name) from exc
        latency_ms = int((time.perf_counter() - t0) * 1000)
        if r.status_code != 200:
            raise LLMError(f"ollama error {r.status_code}: {r.text[:200]}",
                           retryable=(r.status_code >= 500),
                           status=r.status_code, provider=self.name)
        data = r.json()
        content = data["message"]["content"]
        return LLMResponse(
            content=content,
            provider=self.name,
            model=m,
            tokens_in=int(data.get("prompt_eval_count", 0)),
            tokens_out=int(data.get("eval_count", 0)),
            latency_ms=latency_ms,
        )