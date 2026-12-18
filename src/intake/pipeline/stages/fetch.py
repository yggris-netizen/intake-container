from pathlib import Path

from intake.adapters.http.client import fetch
from intake.domain.schemas import FetchResult


def fetch_source(url: str, storage_dir: Path) -> FetchResult:
    return fetch(url, storage_dir)