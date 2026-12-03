"""Admin page: corpus status, download PDFs, load documents into PostgreSQL, rebuild the vector index.

Disabled unless ADMIN_ENABLED=true. The app has no authentication, so keep it bound to localhost
(docker-compose.yml does) and enable this page only on a machine you control.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))  # make `import app...` work under `streamlit run`

import streamlit as st  # noqa: E402

from app.admin_data import collect_status  # noqa: E402
from app.services import get_services  # noqa: E402
from ingestion.config import load_env  # noqa: E402
from ingestion.download import check_status, download_all, parse_manifest  # noqa: E402
from ingestion.index import index_chunks  # noqa: E402
from ingestion.load import ingest_catalog  # noqa: E402
from ingestion.upload import CATEGORIES, add_pdf  # noqa: E402

CATALOG = ROOT / "corpus" / "catalog.json"
RAW_DIR = ROOT / "corpus" / "raw"
MANIFEST = ROOT / "corpus" / "MANIFEST.md"

st.set_page_config(page_title="TrainWise AI admin", page_icon=":wrench:", layout="wide")
st.title("Admin")

load_env(ROOT / ".env")  # the flag lives in .env; nothing else has loaded it yet on this page
if os.getenv("ADMIN_ENABLED", "").lower() != "true":
    st.warning("The admin page is disabled. Set ADMIN_ENABLED=true in .env and restart to enable it. "
               "The app has no login, so only do this on a machine you control.")
    st.stop()

st.caption("No authentication: anyone who can open this page can reload documents and spend embedding credits.")

st.subheader("1. Download PDFs")
st.write("Fetches the public AWS PDFs listed in `corpus/MANIFEST.md` into `corpus/raw/` and verifies each SHA-256. "
         "Free: no API calls. `changed` means AWS republished the file (update MANIFEST.md and reload).")
try:
    entries = parse_manifest(MANIFEST)
except Exception as exc:
    st.error(f"Could not read the manifest ({type(exc).__name__}: {exc}).")
else:
    if st.button("Download missing PDFs"):
        todo = [e for e in entries if not (RAW_DIR / e.file_name).is_file()]
        if not todo:
            st.info("All PDFs are already present.")
        else:
            bar = st.progress(0.0)
            results = download_all(todo, RAW_DIR, on_progress=lambda i, n, r: bar.progress(i / n, text=f"{i}/{n} {r.file_name}"))
            failed = [r for r in results if r.status == "error"]
            (st.error if failed else st.success)(f"{len(results) - len(failed)} downloaded, {len(failed)} failed")
            for r in failed:
                st.error(f"{r.file_name}: {r.error}")
    if st.button("Re-download all (overwrite)"):
        bar = st.progress(0.0)
        results = download_all(entries, RAW_DIR, on_progress=lambda i, n, r: bar.progress(i / n, text=f"{i}/{n} {r.file_name}"))
        failed = [r for r in results if r.status == "error"]
        (st.error if failed else st.success)(f"{len(results) - len(failed)} downloaded, {len(failed)} failed")
        for r in failed:
            st.error(f"{r.file_name}: {r.error}")
    files = check_status(entries, RAW_DIR)
    st.dataframe([{"file": f.file_name, "state": f.state, "size (MB)": round(f.size / 1e6, 2)} for f in files],
                 hide_index=True, use_container_width=True)
    if all(f.state == "ok" for f in files):
        st.success("All PDFs present and verified.")

st.subheader("Add your own PDF")
st.write("Saves a PDF into `corpus/raw/` and registers it in `corpus/catalog.json`. Then run step 2 (load) and step 3 (index). "
         "Only upload documents you are allowed to use (no copyrighted exam dumps).")
try:
    topic_codes = [t["code"] for t in json.loads(CATALOG.read_text(encoding="utf-8"))["topics"]]
except Exception as exc:
    st.error(f"Could not read the catalog ({type(exc).__name__}).")
else:
    with st.form("upload_pdf", clear_on_submit=True):
        upload = st.file_uploader("PDF file", type=["pdf"])
        up_title = st.text_input("Title", max_chars=200)
        up_category = st.selectbox("Category", CATEGORIES)
        up_topics = st.multiselect("Topics", topic_codes)
        submitted = st.form_submit_button("Add PDF")
    if submitted:
        if upload is None:
            st.error("Choose a PDF first.")
        else:
            try:
                added = add_pdf(upload.getvalue(), upload.name, up_title, up_category, up_topics, RAW_DIR, CATALOG)
            except ValueError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Could not save the PDF ({type(exc).__name__}).")
            else:
                st.success(f"Added {added}. Now run step 2 (Load documents) and step 3 (Update vector index).")

try:
    services = get_services()
    with services.connect_fn() as conn:
        status = collect_status(conn, services.collection)
except Exception as exc:
    st.error(f"Could not read the corpus status ({type(exc).__name__}). Is PostgreSQL running (`docker compose up -d`)?")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Documents", len(status.documents))
c2.metric("Chunks (PostgreSQL)", status.chunk_count)
c3.metric("Vectors (ChromaDB)", status.vector_count)
c4.metric("Questions logged", status.question_count)
if status.in_sync:
    st.success("PostgreSQL and the vector index are in sync.")
else:
    st.warning("Chunks and vectors differ. Run the index step below.")

st.dataframe(
    [{"id": d.document_id, "title": d.title, "category": d.category, "version": d.version,
      "hash": d.hash_prefix, "ingested": d.ingested_at, "chunks": d.chunks} for d in status.documents],
    hide_index=True, use_container_width=True,
)

st.subheader("2. Load documents")
st.write("Reads the PDFs in `corpus/raw/`, cleans and chunks them, and loads documents, topics and chunks into PostgreSQL. "
         "One transaction per document; unchanged files (same SHA-256) are skipped. Free: no API calls.")
if st.button("Load documents"):
    try:
        with st.spinner("Loading documents..."):
            with services.connect_fn() as conn:
                results = ingest_catalog(conn, str(CATALOG), str(RAW_DIR))
    except Exception as exc:
        st.error(f"Loading failed ({type(exc).__name__}). Check that corpus/raw contains the PDFs (corpus/download.sh).")
    else:
        failed = [r for r in results if r.status == "error"]
        (st.error if failed else st.success)(f"{len(results) - len(failed)} ok, {len(failed)} failed")
        st.dataframe([{"file": r.file_name, "status": r.status, "chunks": r.chunks,
                       "stale vectors": len(r.stale_vector_ids), "error": r.error or ""} for r in results],
                     hide_index=True, use_container_width=True)

st.subheader("3. Rebuild the vector index")
st.write("Embeds new or changed chunks with OpenAI and deletes vectors whose chunks were removed. "
         "Unchanged chunks are not re-embedded, so a re-run is cheap. Costs a few cents the first time.")
confirmed = st.checkbox("I understand this calls the OpenAI embeddings API")
if st.button("Update vector index", disabled=not confirmed):
    try:
        with st.spinner("Embedding chunks..."):
            with services.connect_fn() as conn:
                result = index_chunks(conn, services.collection, services.embedder)
    except Exception as exc:
        st.error(f"Indexing failed ({type(exc).__name__}). Check the API key and that PostgreSQL is running.")
    else:
        st.success(f"Added {result.added}, deleted {result.deleted}, unchanged {result.unchanged}.")
