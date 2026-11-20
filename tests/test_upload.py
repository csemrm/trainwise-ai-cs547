"""PDF upload: validation, slugging, catalog rewrite and the admin form (all in temp dirs, no network, no DB)."""
import json
import shutil
from pathlib import Path

import fitz
import pytest
from streamlit.testing.v1 import AppTest

from ingestion.upload import CATEGORIES, add_pdf, slugify, validate_pdf

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "corpus" / "catalog.json"


def make_pdf(text="Amazon S3 stores objects in buckets.") -> bytes:
    doc = fitz.open()
    doc.new_page().insert_text((72, 72), text)
    return doc.tobytes()


@pytest.fixture
def corpus_dirs(tmp_path):
    catalog = tmp_path / "catalog.json"
    shutil.copy(CATALOG, catalog)
    return tmp_path / "raw", catalog


def test_slugify_strips_paths_and_unsafe_characters():
    assert slugify("My Notes (v2).PDF") == "my-notes-v2"
    assert slugify("../../etc/passwd.pdf") == "passwd"
    assert slugify("C:\\docs\\Évaluation 1.pdf") == "valuation-1"
    with pytest.raises(ValueError):
        slugify("???.pdf")


def test_validate_pdf_accepts_good_and_rejects_bad():
    assert validate_pdf(make_pdf()) == 1
    for bad in (b"not a pdf", b"%PDF-1.4 garbage", b""):
        with pytest.raises(ValueError):
            validate_pdf(bad)
    with pytest.raises(ValueError, match="no extractable text"):
        validate_pdf(make_pdf(text=" "))
    with pytest.raises(ValueError, match="50 MB"):
        validate_pdf(b"%PDF" + b"0" * (50 * 1024 * 1024))


def test_add_pdf_saves_file_and_updates_catalog_in_existing_layout(corpus_dirs):
    raw, catalog = corpus_dirs
    name = add_pdf(make_pdf(), "S3 Guide.pdf", " S3 Guide ", "overview", ["CLF-D3"], raw, catalog)
    assert name == "s3-guide.pdf" and (raw / name).read_bytes().startswith(b"%PDF")
    data = json.loads(catalog.read_text())
    assert data["documents"][-1] == {"file": name, "title": "S3 Guide", "category": "overview", "topics": ["CLF-D3"]}
    assert len(data["documents"]) == 12 and data["topics"] == json.loads(CATALOG.read_text())["topics"]
    assert catalog.read_text().count("\n") == CATALOG.read_text().count("\n") + 1  # one new line, layout kept
    assert not list(catalog.parent.glob("*.part"))


@pytest.mark.parametrize("kwargs,match", [
    ({"title": "  "}, "Title"),
    ({"category": "bogus"}, "Category"),
    ({"topics": []}, "topic"),
    ({"topics": ["CLF-D9"]}, "Unknown topic"),
    ({"data": b"junk"}, "not a PDF"),
])
def test_add_pdf_rejects_bad_input_without_side_effects(corpus_dirs, kwargs, match):
    raw, catalog = corpus_dirs
    before = catalog.read_text()
    args = {"data": make_pdf(), "file_stem": "x.pdf", "title": "T", "category": CATEGORIES[0], "topics": ["CLF-D1"]} | kwargs
    with pytest.raises(ValueError, match=match):
        add_pdf(raw_dir=raw, catalog_path=catalog, **args)
    assert catalog.read_text() == before
    assert not raw.exists() or not list(raw.glob("*.pdf"))


def test_add_pdf_never_overwrites(corpus_dirs):
    raw, catalog = corpus_dirs
    add_pdf(make_pdf(), "a.pdf", "A", "overview", ["CLF-D1"], raw, catalog)
    with pytest.raises(ValueError, match="already exists"):
        add_pdf(make_pdf("other"), "A.pdf", "A2", "overview", ["CLF-D1"], raw, catalog)
    with pytest.raises(ValueError, match="already exists"):  # name taken by a catalog entry
        add_pdf(make_pdf(), "how-aws-pricing-works.pdf", "Dup", "pricing", ["CLF-D4"], raw, catalog)


def test_admin_page_has_upload_form(monkeypatch):
    monkeypatch.setenv("ADMIN_ENABLED", "true")
    at = AppTest.from_file(str(ROOT / "app" / "pages" / "1_Admin.py"), default_timeout=30).run()
    assert not at.exception
    assert any(s.value == "Add your own PDF" for s in at.subheader)
    assert any(b.label == "Add PDF" for b in at.button)
    at.button[[b.label for b in at.button].index("Add PDF")].click().run()  # no file chosen
    assert any("Choose a PDF" in e.value for e in at.error)
