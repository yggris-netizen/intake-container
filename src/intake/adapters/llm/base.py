from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str
    tokens_in: int
    tokens_out: int
    latency_ms: int


class LLMError(Exception):
    def __init__(self, message: str, *, retryable: bool = False,
                 status: int | None = None, provider: str | None = None):
        super().__init__(message)
        self.retryable = retryable
        self.status = status
        self.provider = provider


class LLMProvider(ABC):
    name: str

    @abstractmethod
    def complete(self, prompt: str, *, model: str | None = None, **kwargs) -> LLMResponse:
        """Send prompt, return response with token usage."""