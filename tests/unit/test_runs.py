from intake.domain import keys
from intake.pipeline import runs


def test_run_key_deterministic() -> None:
    scope = {
        "source_urls": ["https://a"],
        "manufacturer_name_original": "M",
        "model_name_original": "X",
    }
    assert runs.compute_run_key(scope, "b1") == runs.compute_run_key(scope, "b1")
    assert runs.compute_run_key(scope, "b1") != runs.compute_run_key(scope, "b2")


def test_run_key_order_independent() -> None:
    a = {"a": 1, "b": 2}
    b = {"b": 2, "a": 1}
    assert runs.compute_run_key(a, "x") == runs.compute_run_key(b, "x")


def test_job_key_deterministic() -> None:
    a = keys.job_key("run_1", "pipeline", "devices", "https://a")
    b = keys.job_key("run_1", "pipeline", "devices", "https://a")
    c = keys.job_key("run_1", "pipeline", "devices", "https://b")
    assert a == b
    assert a != c