# Architecture

**Print-ready versions** (architecture, request flows, physical and conceptual ER diagrams, constraints) are in `docs/diagrams/trainwise-diagrams.pdf`, with one SVG per page for slides; rebuild with `python3 docs/diagrams/build_diagrams.py` (needs Google Chrome).

Diagrams below are Mermaid (render on GitHub, VS Code with a Mermaid extension, or mermaid.live) so they stay in version control. For slides, prefer the SVG pages above.

## System overview

```mermaid
flowchart LR
    subgraph Sources
        PDF["11 public AWS PDFs<br/>(corpus/raw, git-ignored)"]
    end

    subgraph Ingestion["Ingestion (python -m ingestion.*)"]
        EX["extract + clean<br/>PyMuPDF, header/footer strip,<br/>ligature normalization"]
        CH["chunk<br/>up to 450 tokens, sentence-aware,<br/>never crosses a page"]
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
        HY["hybrid_search<br/>keyword + vector fused by RRF"]
        GD["get_document / list_documents"]
    end

    subgraph Clients
        UI["Streamlit UI (app/)<br/>+ optional admin page"]
        MCP["MCP server, stdio<br/>search_documents, get_document,<br/>list_documents"]
        EV["Evaluation runner<br/>(evaluation/)"]
    end

    RAG["RAG (rag/)<br/>clarify, retrieve, generate,<br/>3 verification gates, refusal"]
    LLM(["OpenAI API<br/>embeddings + gpt-4.1-mini"])

    PDF --> EX --> CH --> LD --> PG
    CH --> IX
    PG --> IX --> CR
    PG --- KW
    PG --- VS
    CR --- VS
    KW --> HY
    VS --> HY
    PG --- GD
    KW --> RAG
    VS --> RAG
    HY --> RAG
    RAG <--> LLM
    IX --> LLM
    VS --> LLM
    RAG --> UI
    RAG --> EV
    KW --> MCP
    VS --> MCP
    HY --> MCP
    GD --> MCP
    RAG -- "log question, retrieved chunks, cited flag" --> PG
```

Design rules that the diagram implies:

- **One place for retrieval logic.** The UI, the MCP server, the RAG pipeline and the evaluation all call `retrieval/search.py` and `retrieval/documents.py`; the MCP server is a thin adapter.
- **Three retrieval methods.** `keyword` (PostgreSQL full-text, the baseline), `vector` (ChromaDB cosine) and `hybrid` (the top 20 of each, fused by reciprocal rank fusion). All return the same `Hit` object and accept `top_k` from 1 to 20.
- **Vectors only in Chroma, metadata only in PostgreSQL.** `document_chunks.vector_id` is the link. A citation resolves to a stored chunk (document, page, section, text) through PostgreSQL.
- **Docker:** `postgres`, `app` (Streamlit) and an on-demand `mcp` service share one image; Chroma lives in a named volume. PostgreSQL and the UI listen on `127.0.0.1` only.
- **Admin page** (`app/pages/1_Admin.py`) exists only when `ADMIN_ENABLED=true`, because the app has no login.

## Question path (sequence)

```mermaid
sequenceDiagram
    actor U as User
    participant UI as Streamlit UI
    participant CL as rag/clarify
    participant R as retrieval/search
    participant C as ChromaDB
    participant P as PostgreSQL
    participant L as OpenAI chat model

    U->>UI: question + method (vector, keyword or hybrid)
    UI->>CL: needs_clarification?
    alt pronoun-only subject, 2 or fewer content words
        CL-->>UI: ask back "Which AWS service or topic do you mean?"
        UI-->>U: clarification (no search, no model call)
    else answerable question
        opt 30 or more words and rewrite on
            UI->>L: write 3 alternative search queries
        end
        opt multiple choice (stem + options A, B, C, D)
            UI->>UI: parse options, search stem and each option
        end
        UI->>R: search(question, top_k=5), all queries embedded in one batch
        alt vector
            R->>L: embed query (text-embedding-3-small)
            R->>C: nearest vector_ids (cosine)
            R->>P: join chunk text, document, page, section
        else keyword
            R->>P: full-text query (OR-ed terms, ts_rank_cd)
        else hybrid
            R->>R: keyword top 20 + vector top 20 fused by RRF
        end
        R-->>UI: ranked passages (fused if several queries)
        alt no passages
            UI-->>U: fixed "not enough information" reply (model never called)
        else passages found
            UI->>L: system rules + question + passage S1..S5 (escaped, untrusted data)
            L-->>UI: JSON sufficient_evidence, answer, used_sources, evidence quotes (and choice)
            UI->>UI: gate 1: every [S#] label must be one of the supplied labels
            UI->>UI: gate 2: every quote must occur in order on the cited page
            UI->>L: gate 3: independent support check (supported, partially_supported, unsupported)
            L-->>UI: verdict with reasoning
            alt any gate fails or sufficient_evidence is false
                UI-->>U: fixed refusal plus the reason (for example no_verified_quote)
            else all gates pass
                UI->>P: log question, answer, retrieved chunks, cited flags (one transaction)
                UI-->>U: answer as plain text, exact quotes, verification note, latency
            end
        end
    end
```

Refusal reasons: `needs_clarification`, `no_passages`, `model_insufficient`, `no_valid_citation`, `no_verified_quote`, `verification_failed`, `invalid_choice`. A verifier API error raises a visible error instead of showing an unverified answer; verification can be switched off in the UI.

## Ingestion path (sequence)

```mermaid
sequenceDiagram
    participant D as Document (PDF)
    participant X as ingestion.extract / chunk
    participant P as PostgreSQL
    participant I as ingestion.index
    participant C as ChromaDB

    X->>D: read pages (PyMuPDF)
    X->>X: strip repeated headers and footer page number, NFKC, chunk within page
    X->>P: BEGIN, lock document, same SHA-256? then skip
    X->>P: else delete old chunks (cascade), insert document, chunks, topic links, COMMIT
    Note over P: any failure rolls back the whole document
    I->>P: read chunks (vector_id, text)
    I->>C: compare text_sha, embed only new or changed chunks, delete vectors of removed chunks
```

## MCP server (sequence)

```mermaid
sequenceDiagram
    participant K as MCP client (for example Claude Code)
    participant M as mcp_server (stdio)
    participant S as retrieval/ services
    participant P as PostgreSQL
    participant C as ChromaDB

    K->>M: call search_documents(query, top_k, method)
    M->>S: search_by_method(...)
    S->>P: keyword and metadata queries
    S->>C: vector query (vector and hybrid only)
    S-->>M: Hit objects
    M-->>K: ranked passages with page, section, chunk id, vector id, score
    K->>M: call get_document(document_id, page or section)
    M->>S: get_document(...)
    S->>P: passages in reading order (max 20 per call)
    M-->>K: metadata + passages + truncated flag
    Note over M,K: expected failures raise ToolError, so the client sees a readable message, never a stack trace or secrets
```
