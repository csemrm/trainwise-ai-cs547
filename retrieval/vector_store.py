"""ChromaDB access. Vectors and chunk ids live here; all other metadata stays in PostgreSQL."""
import os
import re

import chromadb

from ingestion.config import load_env


def collection_name(model: str) -> str:
    """One collection per embedding model so vectors of different models never mix."""
    return "chunks_" + re.sub(r"[^A-Za-z0-9._-]", "_", model)[:50]


def get_collection(model: str, path: str | None = None):
    load_env()
    client = chromadb.PersistentClient(path=path or os.getenv("CHROMA_PATH", "chroma_data"))
    return client.get_or_create_collection(collection_name(model), metadata={"hnsw:space": "cosine"})
