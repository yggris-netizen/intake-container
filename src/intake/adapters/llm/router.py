from tenacity import (
    retry, retry_if_exception, stop_after_attempt, wait_exponential,
)

from intake.adapters.llm.base import LLMError, LLMProvider, LLMResponse


def _is_retryable(exc: BaseException) -> bool:
    return isinstance(exc, LLMError) and exc.retryable


@retry(
    stop=stop_after_attempt(2),
    wait=wait_exponential(multiplier=0.5, max=2),
    retry=retry_if_exception(_is_retryable),
    reraise=True,
)
def _call_with_retry(provider: LLMProvider, prompt: str,
                     model: str | None, kwargs: dict) -> LLMResponse:
    return provider.complete(prompt, model=model, **kwargs)


class LLMRouter:
    def __init__(self, providers: list[LLMProvider]):
        if not providers:
            raise ValueError("at least one provider required")
        self.providers = providers

    def complete(self, prompt: str, *, model: str | None = None, **kwargs) -> LLMResponse:
        last: LLMError | None = None
        for p in self.providers:
            try:
                return _call_with_retry(p, prompt, model, kwargs)
            except LLMError as exc:
                last = exc
                if not exc.retryable:
                    raise
                continue
        raise last or LLMError("no providers available", retryable=False)