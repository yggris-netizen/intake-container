from intake.config import Settings


def test_defaults() -> None:
    s = Settings(_env_file=None)
    assert s.translation_enabled is False
    assert s.scope_object_types == "devices"


def test_env_override(monkeypatch) -> None:
    monkeypatch.setenv("TRANSLATION_ENABLED", "true")
    s = Settings(_env_file=None)
    assert s.translation_enabled is True