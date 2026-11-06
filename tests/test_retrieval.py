import pytest

from ingestion.chunk import Chunk
from ingestion.index import index_chunks
from ingestion.load import DocumentMeta, load_document, upsert_topics
from retrieval.embed import OpenAIEmbedder
from retrieval.search import Hit, fuse_hits, hybrid_search, keyword_search, vector_search
from retrieval.vector_store import collection_name, get_collection
from tests.fakes import FakeEmbedder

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


def test_hybrid_search_fuses_both_retrievers_and_relabels(loaded, collection):
    db, _ = loaded
    emb = FakeEmbedder()
    index_chunks(db, collection, emb)
    hits = hybrid_search(db, collection, emb, "shared responsibility model security AWS", top_k=3)
    assert 1 <= len(hits) <= 3 and all(h.method == "hybrid" for h in hits)
    assert [h.rank for h in hits] == list(range(1, len(hits) + 1))
    assert hits[0].vector_id == "doc-00000"  # best for both retrievers, so first after fusion
    assert all(a.score >= b.score for a, b in zip(hits, hits[1:], strict=False))
    keyword_ids = {h.vector_id for h in keyword_search(db, "shared responsibility model security AWS", 20)}
    vector_ids = {h.vector_id for h in vector_search(db, collection, emb, "shared responsibility model security AWS", 20)}
    assert {h.vector_id for h in hits} <= keyword_ids | vector_ids  # nothing invented by the fusion


def test_hybrid_search_validates_input(loaded, collection):
    db, _ = loaded
    for query, top_k in [("", 5), ("  ", 5), ("ok", 0), ("ok", 21)]:
        with pytest.raises(ValueError):
            hybrid_search(db, collection, FakeEmbedder(), query, top_k)


def _h(chunk_id, rank, score=0.5):
    return Hit(chunk_id, 1, "Doc", 1, None, f"t{chunk_id}", f"v{chunk_id}", "vector", rank, score)


def test_fuse_hits_relabels_and_uses_the_fused_score_only_when_asked():
    a, b = [_h(1, 1, 0.9), _h(2, 2, 0.8)], [_h(2, 1, 0.7), _h(3, 2, 0.6)]
    plain = fuse_hits([a, b], 3)
    assert [h.chunk_id for h in plain] == [2, 1, 3] and plain[0].method == "vector" and plain[0].score == 0.8
    fused = fuse_hits([a, b], 3, method="hybrid")
    assert {h.method for h in fused} == {"hybrid"}
    assert fused[0].score == pytest.approx(1 / 62 + 1 / 61) and fused[0].score > fused[1].score


class CountingClient:
    def __init__(self):
        self.inputs: list[list[str]] = []
        outer = self

        class Embeddings:
            @staticmethod
            def create(model, input):
                outer.inputs.append(list(input))
                data = [type("D", (), {"index": i, "embedding": [float(len(t)), 1.0]})() for i, t in enumerate(input)]
                return type("R", (), {"data": data})()

        self.embeddings = Embeddings


def test_query_embeddings_are_cached_and_only_misses_hit_the_api():
    client = CountingClient()
    emb = OpenAIEmbedder(model="m", client=client)
    assert emb.embed(["alpha", "beta"]) == [[5.0, 1.0], [4.0, 1.0]]
    assert emb.embed(["alpha"]) == [[5.0, 1.0]] and len(client.inputs) == 1  # fully cached: no new call
    assert emb.embed(["alpha", "gamma", "beta", "gamma"]) == [[5.0, 1.0], [5.0, 1.0], [4.0, 1.0], [5.0, 1.0]]
    assert client.inputs[1] == ["gamma"]  # only the unseen text, once, in a single request


def test_bulk_indexing_batches_bypass_the_cache():
    client = CountingClient()
    emb = OpenAIEmbedder(model="m", client=client)
    texts = [f"chunk number {i}" for i in range(30)]
    emb.embed(texts)
    emb.embed(texts)
    assert len(client.inputs) == 2 and not emb._cache  # nothing retained, nothing reused


def test_cache_evicts_the_oldest_entries():
    from retrieval import embed as embed_module

    client = CountingClient()
    emb = OpenAIEmbedder(model="m", client=client)
    for i in range(embed_module.CACHE_SIZE + 5):
        emb.embed([f"q{i}"])
    assert len(emb._cache) == embed_module.CACHE_SIZE and "q0" not in emb._cache and f"q{embed_module.CACHE_SIZE + 4}" in emb._cache
