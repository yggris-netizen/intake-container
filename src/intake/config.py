from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+psycopg://intake:intake@localhost:5432/intake"
    log_level: str = "INFO"
    translation_enabled: bool = False
    scope_object_types: str = "devices"
    user_agent: str = "Mozilla/5.0 (compatible; MedTechIntake/0.1; +https://github.com/yggris-netizen/intake-container)"

    @property
    def object_types_list(self) -> list[str]:
        return [s.strip() for s in self.scope_object_types.split(',') if s.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()