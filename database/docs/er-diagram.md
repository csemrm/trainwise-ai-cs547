# ER Diagram

```mermaid
erDiagram
    documents ||--o{ document_chunks : "has"
    documents ||--o{ document_topics : "covers"
    topics   ||--o{ document_topics : "described by"
    questions ||--o{ retrieval_results : "retrieves"
    document_chunks ||--o{ retrieval_results : "returned as"
    questions ||--o{ evaluation_results : "graded in"

    documents {
        int document_id PK
        text title
        text category
        text file_path UK
        text version
        char content_hash
        timestamptz ingested_at
    }
    document_chunks {
        int chunk_id PK
        int document_id FK
        int chunk_index
        int page_number
        text section_label
        text text
        text vector_id UK
        tsvector text_tsv
    }
    topics {
        int topic_id PK
        text topic_code UK
        text title
        text category
    }
    document_topics {
        int document_id PK,FK
        int topic_id PK,FK
    }
    questions {
        int question_id PK
        text question_text
        text answer_text
        timestamptz asked_at
        int response_ms
    }
    retrieval_results {
        int question_id PK,FK
        int chunk_id PK,FK
        text retrieval_method PK
        int rank
        float score
        boolean cited
    }
    evaluation_results {
        int evaluation_id PK
        int question_id FK
        text method
        smallint relevance_grade
        text correctness_grade
        smallint citation_grade
        text notes
    }
```

## Normalization note

Every table is in 3NF: non-key attributes depend only on the key. Topic facts live once in `topics`; the M:N link is `document_topics`, so no repeating groups. Deliberate denormalization: `text_tsv` is a generated column (derived from `text`) kept for full-text search speed, and `questions.response_ms` stores a measured value, not derivable.
