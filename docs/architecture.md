# Architecture

**Print-ready versions** (architecture, request flows, physical and conceptual ER diagrams, constraints) are in `docs/diagrams/trainwise-diagrams.pdf`, with one SVG per page for slides; rebuild with `python3 docs/diagrams/build_diagrams.py` (needs Google Chrome).

Diagrams below are Mermaid (render on GitHub, VS Code with a Mermaid extension, or mermaid.live) so they stay in version control. For slides, export them as PNG/SVG from mermaid.live.

## System overview

```mermaid
flowchart LR
    subgraph Sources
        PDF["11 public AWS PDFs<br/>(corpus/raw, git-ignored)"]
    end

    subgraph Ingestion["Ingestion (python -m ingestion.*)"]
        EX["extract + clean<br/>PyMuPDF, header/footer strip,<br/>ligature normalization"]
        CH["chunk<br/>~450 tokens, sentence-aware,<br/>never crosses a page"]
        LD["load<br/>1 transaction per document,<br/>idempotent by SHA-256"]
        IX["index<br/>OpenAI text-embedding-3-small"]
    end

    subgraph Stores
        PG[("PostgreSQL 16<br/>documents, chunks, topics,<br/>questions, results")]
        CR[("ChromaDB<br/>cosine vectors keyed by vector_id")]
    end

    subgraph Services["Shared retrieval services (retrieval/)"]
        KW["keyword_search<br/>PostgreSQL full-text"]
        VS["vector_search<br/>Chroma ids joined to Postgres"]
        GD["get_document / list_documents"]
    end

    subgraph Clients
        UI["Streamlit UI<br/>(app/)"]
        MCP["MCP server, stdio<br/>search_documents, get_document,<br/>list_documents"]
        EV["Evaluation runner<br/>(evaluation/)"]
    end

    RAG["RAG (rag/)<br/>OpenAI gpt-4.1-mini, strict JSON,<br/>citation validation, refusal"]

    PDF --> EX --> CH --> LD --> PG
    CH --> IX
    PG --> IX --> CR
    PG --- KW
    PG --- VS
    CR --- VS
    PG --- GD
    KW --> RAG
    VS --> RAG
    RAG --> UI
    RAG --> EV
    KW --> MCP
    VS --> MCP
    GD --> MCP
    RAG -- "log question, retrieved chunks, cited flag" --> PG
```

Design rules that the diagram implies:

- **One place for retrieval logic.** The UI, the MCP server, the RAG pipeline and the evaluation all call `retrieval/search.py` and `retrieval/documents.py`; the MCP server is a thin adapter.
- **Vectors only in Chroma, metadata only in PostgreSQL.** `document_chunks.vector_id` is the link. A citation resolves to a stored chunk (document, page, section, text) through PostgreSQL.
- **Docker:** `postgres`, `app` (Streamlit) and an on-demand `mcp` service share one image; Chroma lives in a named volume.

## Question path (sequence)

```mermaid
sequenceDiagram
    actor U as User
    participant UI as Streamlit UI
    participant R as retrieval/search
    participant C as ChromaDB
    participant P as PostgreSQL
    participant L as OpenAI chat model

    U->>UI: question + method (vector | keyword)
    UI->>R: search(question, top_k=5)
    alt vector
        R->>L: embed question (text-embedding-3-small)
        R->>C: nearest 5 vector_ids (cosine)
        R->>P: join chunk text, document, page, section
    else keyword
        R->>P: full-text query (OR-ed terms, ts_rank_cd)
    end
    R-->>UI: ranked passages
    alt no passages
        UI-->>U: fixed "not enough information" reply (model never called)
    else passages found
        UI->>L: system rules + question + <passage id="S1"..."S5"> (untrusted data)
        L-->>UI: JSON {sufficient_evidence, answer, used_sources}
        UI->>UI: validate [S#] labels against the 5 passages; strip links/URLs; no valid citation -> refuse
        UI->>P: log question, answer, retrieved chunks, cited flags (one transaction)
        UI-->>U: answer as plain text + expandable cited passages + latency
    end
```

## Ingestion path (sequence)

```mermaid
sequenceDiagram
    participant D as Document (PDF)
    participant X as ingestion.extract / chunk
    participant P as PostgreSQL
    participant I as ingestion.index
    participant C as ChromaDB

    X->>D: read pages (PyMuPDF)
    X->>X: strip repeated headers, footer page number; NFKC; chunk within page
    X->>P: BEGIN; lock document; same SHA-256? -> skip
    X->>P: else delete old chunks (cascade), insert document, chunks, topic links; COMMIT
    Note over P: any failure rolls back the whole document
    I->>P: read chunks (vector_id, text)
    I->>C: compare text_sha; embed only new or changed chunks; delete vectors of removed chunks
```
