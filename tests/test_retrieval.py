import hashlib
import math
import re

import pytest

from ingestion.chunk import Chunk
from ingestion.index import index_chunks
from ingestion.load import DocumentMeta, load_document, upsert_topics
from retrieval.embed import OpenAIEmbedder
from retrieval.search import keyword_search, vector_search
from retrieval.vector_store import collection_name, get_collection


class FakeEmbedder:
    """Deterministic bag-of-words hashing embedder; counts calls to prove idempotent indexing."""

    model = "fake"

    def __init__(self):
        self.embedded: list[str] = []

    def embed(self, texts):
        self.embedded.extend(texts)
        out = []
        for text in texts:
            vec = [0.0] * 64
            for word in re.findall(r"[a-z0-9]+", text.lower()):
                vec[int(hashlib.md5(word.encode()).hexdigest(), 16) % 64] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            out.append([v / norm for v in vec])
        return out


TEXTS = [
    "The shared responsibility model divides security duties between AWS and the customer.",
    "Amazon S3 offers durable object storage with several storage classes.",
    "Reserved Instances reduce compute cost compared with on-demand pricing.",
]


def chunks(texts=TEXTS, prefix="doc"):
    return [Chunk(i, i + 1, f"Sec {i}", t, 10, f"{prefix}-{i:05d}") for i, t in enumerate(texts)]


@pytest.fixture
def loaded(db):
    upsert_topics(db, [{"code": "T1", "title": "T", "category": "exam_domain"}])
    meta = DocumentMeta("d.pdf", "Doc D", "security", ["T1"])
    load_document(db, meta, "corpus/raw/d.pdf", "a" * 64, chunks())
    return db, meta


@pytest.fixture
def collection(tmp_path):
    return get_collection("fake", path=str(tmp_path / "chroma"))


def test_collection_name_is_per_model_and_valid():
    assert collection_name("text-embedding-3-small") == "chunks_text-embedding-3-small"
    assert collection_name("org/model name") == "chunks_org_model_name"


def test_index_embeds_everything_once_then_is_idempotent(loaded, collection):
    db, _ = loaded
    emb = FakeEmbedder()
    first = index_chunks(db, collection, emb)
    assert (first.added, first.deleted, first.unchanged) == (3, 0, 0)
    assert collection.count() == 3
    second = index_chunks(db, collection, emb)
    assert (second.added, second.unchanged) == (0, 3)
    assert len(emb.embedded) == 3  # nothing re-embedded


def test_index_reembeds_changed_text_and_deletes_stale(loaded, collection):
    db, meta = loaded
    emb = FakeEmbedder()
    index_chunks(db, collection, emb)
    # replace document: same ids doc-00000/1, different text; doc-00002 disappears
    load_document(db, meta, "corpus/raw/d.pdf", "b" * 64, chunks(["New text about Lambda.", TEXTS[1]]))
    result = index_chunks(db, collection, emb)
    assert (result.added, result.deleted, result.unchanged) == (1, 1, 1)
    assert sorted(collection.get()["ids"]) == ["doc-00000", "doc-00001"]


def test_vector_search_returns_ranked_hits_with_provenance(loaded, collection):
    db, _ = loaded
    emb = FakeEmbedder()
    index_chunks(db, collection, emb)
    hits = vector_search(db, collection, emb, "shared responsibility model security", top_k=2)
    assert len(hits) == 2
    assert hits[0].vector_id == "doc-00000" and hits[0].rank == 1
    assert hits[0].score >= hits[1].score
    assert (hits[0].document_title, hits[0].page_number, hits[0].section_label, hits[0].method) == (
        "Doc D", 1, "Sec 0", "vector")


def test_vector_search_skips_chunks_missing_from_postgres(loaded, collection):
    db, _ = loaded
    emb = FakeEmbedder()
    index_chunks(db, collection, emb)
    db.execute("DELETE FROM document_chunks WHERE vector_id = 'doc-00000'")  # Chroma not yet synced
    hits = vector_search(db, collection, emb, "shared responsibility model", top_k=3)
    assert "doc-00000" not in [h.vector_id for h in hits]


def test_keyword_search_ranks_matching_chunks_and_ignores_stopwords(loaded):
    db, _ = loaded
    hits = keyword_search(db, "What is the shared responsibility model?", top_k=3)
    assert hits[0].vector_id == "doc-00000" and hits[0].method == "keyword"
    assert keyword_search(db, "the of and", top_k=3) == []  # only stop words
    assert keyword_search(db, "zzzzunmatchable", top_k=3) == []


def test_keyword_search_is_safe_against_tsquery_syntax(loaded):
    db, _ = loaded
    assert keyword_search(db, "storage' & | ! ( ) :* <->", top_k=3)[0].vector_id == "doc-00001"


@pytest.mark.parametrize("query,top_k", [("", 5), ("   ", 5), ("ok", 0), ("ok", 21)])
def test_invalid_inputs_raise(loaded, collection, query, top_k):
    db, _ = loaded
    with pytest.raises(ValueError):
        keyword_search(db, query, top_k)
    with pytest.raises(ValueError):
        vector_search(db, collection, FakeEmbedder(), query, top_k)


def test_openai_embedder_batches_orders_and_validates():
    class Resp:
        def __init__(self, n):
            self.data = [type("D", (), {"index": i, "embedding": [float(i)]})() for i in reversed(range(n))]

    calls = []

    class Client:
        class embeddings:
            @staticmethod
            def create(model, input):
                calls.append(len(input))
                return Resp(len(input))

    emb = OpenAIEmbedder(model="m", client=Client())
    out = emb.embed(["x"] * 250)
    assert calls == [100, 100, 50]
    assert out[:3] == [[0.0], [1.0], [2.0]]  # re-sorted by index within a batch
    with pytest.raises(ValueError):
        emb.embed(["ok", "  "])
