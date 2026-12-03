"""Download the corpus PDFs listed in corpus/MANIFEST.md and verify their SHA-256 (Python twin of corpus/download.sh).

Only https URLs on the allow-listed AWS hosts are fetched, files are size-capped and must start with ``%PDF``,
and each file is written atomically (temp file, then rename) so a failed download never leaves a partial PDF.
"""
import hashlib
import os
import re
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

ALLOWED_HOSTS = {"docs.aws.amazon.com", "d1.awsstatic.com"}
MAX_BYTES = 50 * 1024 * 1024
TIMEOUT = 180
_ROW = re.compile(r"^\|\s*\d+\s*\|\s*(?P<file>[\w.\-]+\.pdf)\s*\|[^|]*\|[^|]*\|\s*(?P<url>https://\S+)\s*\|\s*(?P<sha>[0-9a-f]{64})\s*\|\s*$")


@dataclass(frozen=True)
class ManifestEntry:
    file_name: str
    url: str
    sha256: str


@dataclass(frozen=True)
class FileStatus:
    file_name: str
    state: str  # missing | ok | changed
    size: int = 0


@dataclass(frozen=True)
class DownloadResult:
    file_name: str
    status: str  # ok | changed | error
    size: int = 0
    error: str | None = None


def parse_manifest(path: str | Path) -> list[ManifestEntry]:
    entries = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = _ROW.match(line.strip())
        if m:
            entries.append(ManifestEntry(m["file"], m["url"], m["sha"]))
    if not entries:
        raise ValueError(f"No document rows found in {path}")
    return entries


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check_status(entries: list[ManifestEntry], raw_dir: str | Path) -> list[FileStatus]:
    """Local state of each manifest file: missing, ok (hash matches) or changed (hash differs)."""
    out = []
    for e in entries:
        p = Path(raw_dir) / e.file_name
        if not p.is_file():
            out.append(FileStatus(e.file_name, "missing"))
        else:
            out.append(FileStatus(e.file_name, "ok" if sha256_file(p) == e.sha256 else "changed", p.stat().st_size))
    return out


def _check_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"Refusing to download from {parsed.hostname or url!r}: not an allowed AWS host")


def _fetch(url: str) -> bytes:
    _check_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": "trainwise-corpus-downloader"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310 (scheme/host checked above)
        _check_url(resp.geturl())  # a redirect must stay on an allowed host
        data = resp.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("File is larger than the 50 MB limit")
    if not data.startswith(b"%PDF"):
        raise ValueError("Response is not a PDF")
    return data


def download_entry(entry: ManifestEntry, raw_dir: str | Path, fetch=_fetch) -> DownloadResult:
    """Download one file; never raises. ``changed`` means saved but the hash differs from MANIFEST.md."""
    try:
        data = fetch(entry.url)
        raw = Path(raw_dir)
        raw.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=raw, suffix=".part")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            os.replace(tmp, raw / entry.file_name)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
        ok = hashlib.sha256(data).hexdigest() == entry.sha256
        return DownloadResult(entry.file_name, "ok" if ok else "changed", len(data))
    except Exception as exc:  # surfaced to the UI, one file must not abort the rest
        return DownloadResult(entry.file_name, "error", error=f"{type(exc).__name__}: {exc}")


def download_all(entries: list[ManifestEntry], raw_dir: str | Path, fetch=_fetch, on_progress=None) -> list[DownloadResult]:
    results = []
    for i, e in enumerate(entries):
        results.append(download_entry(e, raw_dir, fetch))
        if on_progress:
            on_progress(i + 1, len(entries), results[-1])
    return results
