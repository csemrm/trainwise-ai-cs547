"""Corpus downloader: manifest parsing, verification, safety checks and the admin page section (all offline)."""
import hashlib
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from ingestion.download import (
    ManifestEntry,
    _check_url,
    check_status,
    download_all,
    download_entry,
    parse_manifest,
)

ROOT = Path(__file__).resolve().parent.parent
PDF = b"%PDF-1.7 fake"
SHA = hashlib.sha256(PDF).hexdigest()


def entry(name="a.pdf", sha=SHA):
    return ManifestEntry(name, f"https://docs.aws.amazon.com/pdfs/{name}", sha)


def test_real_manifest_has_eleven_entries():
    entries = parse_manifest(ROOT / "corpus" / "MANIFEST.md")
    assert len(entries) == 11 and all(e.url.startswith("https://") and len(e.sha256) == 64 for e in entries)
    for e in entries:
        _check_url(e.url)  # every manifest URL is on an allowed host


def test_parse_manifest_rejects_file_without_rows(tmp_path):
    (tmp_path / "m.md").write_text("# nothing\n")
    with pytest.raises(ValueError):
        parse_manifest(tmp_path / "m.md")


def test_download_ok_changed_and_status(tmp_path):
    assert check_status([entry()], tmp_path)[0].state == "missing"
    assert download_entry(entry(), tmp_path, fetch=lambda u: PDF).status == "ok"
    assert check_status([entry()], tmp_path)[0].state == "ok"
    r = download_entry(entry(sha="0" * 64), tmp_path, fetch=lambda u: PDF)
    assert r.status == "changed" and (tmp_path / "a.pdf").read_bytes() == PDF
    assert check_status([entry(sha="0" * 64)], tmp_path)[0].state == "changed"
    assert not list(tmp_path.glob("*.part"))


def test_failure_is_reported_and_leaves_no_file(tmp_path):
    def boom(url):
        raise OSError("network down")

    r = download_entry(entry(), tmp_path, fetch=boom)
    assert r.status == "error" and "network down" in r.error and not list(tmp_path.iterdir())


def test_download_all_continues_after_error_and_reports_progress(tmp_path):
    seen = []
    fetch = lambda u: (_ for _ in ()).throw(OSError("x")) if "bad" in u else PDF  # noqa: E731
    res = download_all([entry("bad.pdf"), entry("good.pdf")], tmp_path, fetch=fetch,
                       on_progress=lambda i, n, r: seen.append((i, n)))
    assert [r.status for r in res] == ["error", "ok"] and seen == [(1, 2), (2, 2)]


@pytest.mark.parametrize("url", ["http://docs.aws.amazon.com/a.pdf", "https://evil.example.com/a.pdf", "file:///etc/passwd"])
def test_disallowed_urls_are_refused(url):
    with pytest.raises(ValueError):
        _check_url(url)


def test_admin_page_shows_download_section_and_downloads(monkeypatch):
    import ingestion.download as dl
    monkeypatch.setenv("ADMIN_ENABLED", "true")
    monkeypatch.setattr(dl, "_fetch", lambda u: PDF)
    monkeypatch.setattr(dl, "download_all", lambda entries, raw, **kw: [dl.DownloadResult(e.file_name, "ok") for e in entries])
    at = AppTest.from_file(str(ROOT / "app" / "pages" / "1_Admin.py"), default_timeout=30).run()
    assert not at.exception
    assert any(s.value == "1. Download PDFs" for s in at.subheader)
    labels = [b.label for b in at.button]
    assert "Download missing PDFs" in labels and "Re-download all (overwrite)" in labels
