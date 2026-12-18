import hashlib
from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname, urlopen
from urllib.robotparser import RobotFileParser

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from intake.domain.schemas import FetchResult

_USER_AGENT = "MedTechIntake/0.1 (research; contact: yggris@gmail.com)"


def _check_robots(url: str) -> None:
    p = urlparse(url)
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    rp = RobotFileParser()
    rp.set_url(robots_url)
    try:
        rp.read()
    except Exception:
        return
    if not rp.can_fetch("MedTechIntake", url):
        raise PermissionError(f"robots.txt disallows {url}")


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.5, max=4), reraise=True)
def _get(url: str) -> httpx.Response:
    headers = {"User-Agent": _USER_AGENT}
    with httpx.Client(timeout=30.0, follow_redirects=True, headers=headers) as client:
        return client.get(url)


def _ext_for(ct: str, url: str) -> str:
    if "pdf" in ct:
        return "pdf"
    if "html" in ct:
        return "html"
    if url.lower().endswith(".pdf"):
        return "pdf"
    return "bin"


def _fetch_local(url: str, storage_dir: Path) -> FetchResult:
    p = urlparse(url)
    if p.scheme != "file":
        raise ValueError(f"not file:// url: {url}")
    if p.netloc and p.netloc not in ("", "localhost"):
        raise ValueError(f"unsupported file:// host: {p.netloc}")
    path = Path(url2pathname(unquote(p.path)))
    if not path.is_file():
        raise FileNotFoundError(str(path))
    content = path.read_bytes()
    sha = hashlib.sha256(content).hexdigest()
    ct = "application/pdf" if content[:5] == b"%PDF-" else "application/octet-stream"
    ext = "pdf" if ct == "application/pdf" else "bin"
    filename = f"{sha[:16]}.{ext}"
    storage_dir.mkdir(parents=True, exist_ok=True)
    target = storage_dir / filename
    if not target.exists():
        target.write_bytes(content)
    return FetchResult(
        url=url,
        status=200,
        content_type=ct,
        content_sha256=sha,
        filename=filename,
        local_path=str(target),
    )


def fetch(url: str, storage_dir: Path) -> FetchResult:
    if url.startswith("file://"):
        return _fetch_local(url, storage_dir)
    _check_robots(url)
    resp = _get(url)
    resp.raise_for_status()
    content = resp.content
    sha = hashlib.sha256(content).hexdigest()
    ct = resp.headers.get("content-type", "application/octet-stream").split(";")[0].strip()
    ext = _ext_for(ct, url)
    filename = f"{sha[:16]}.{ext}"
    storage_dir.mkdir(parents=True, exist_ok=True)
    path = storage_dir / filename
    if not path.exists():
        path.write_bytes(content)
    return FetchResult(
        url=url,
        status=resp.status_code,
        content_type=ct,
        content_sha256=sha,
        filename=filename,
        local_path=str(path),
    )