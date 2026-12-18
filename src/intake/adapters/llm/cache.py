import hashlib
import json

from sqlalchemy import text
from sqlalchemy.engine import Engine

from intake.adapters.llm.base import LLMResponse


def _h(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def cache_key(prompt_hash: str, content_hash: str, model: str) -> str:
    return _h(f"{prompt_hash}|{content_hash}|{model}")


class LLMCache:
    def __init__(self, engine: Engine):
        self.engine = engine

    def get(self, prompt: str, content: str, model: str) -> LLMResponse | None:
        ck = cache_key(_h(prompt), _h(content), model)
        with self.engine.connect() as conn:
            row = conn.execute(
                text("SELECT response_json FROM intake.llm_cache WHERE cache_key = :ck"),
                {"ck": ck},
            ).scalar_one_or_none()
        if row is None:
            return None
        data = row if isinstance(row, dict) else json.loads(row)
        return LLMResponse(
            content=data["content"], provider=data["provider"],
            model=data["model"], tokens_in=data["tokens_in"],
            tokens_out=data["tokens_out"], latency_ms=data["latency_ms"],
        )

    def put(self, prompt: str, content: str, model: str, response: LLMResponse) -> None:
        ph, ch = _h(prompt), _h(content)
        ck = cache_key(ph, ch, model)
        payload = {
            "content": response.content, "provider": response.provider,
            "model": response.model, "tokens_in": response.tokens_in,
            "tokens_out": response.tokens_out, "latency_ms": response.latency_ms,
        }
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO intake.llm_cache "
                    "(cache_key, prompt_hash, content_hash, model, provider, response_json) "
                    "VALUES (:ck, :ph, :ch, :m, :p, CAST(:rj AS jsonb)) "
                    "ON CONFLICT (cache_key) DO UPDATE "
                    "SET response_json = EXCLUDED.response_json, updated_at = now()"
                ),
                {"ck": ck, "ph": ph, "ch": ch, "m": model,
                 "p": response.provider, "rj": json.dumps(payload, ensure_ascii=False)},
            )