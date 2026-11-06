-- TrainWise AI relational metadata schema (PostgreSQL 16).
-- Vectors live in ChromaDB; document_chunks.vector_id is the link.

CREATE TABLE documents (
    document_id   SERIAL PRIMARY KEY,
    title         TEXT        NOT NULL,
    category      TEXT        NOT NULL
                  CHECK (category IN ('exam_guide', 'overview', 'security', 'pricing', 'adoption', 'well_architected')),
    file_path     TEXT        NOT NULL UNIQUE,
    version       TEXT        NOT NULL DEFAULT '1.0',
    content_hash  CHAR(64)    NOT NULL,           -- SHA-256 of source; detects changes on reindex
    ingested_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE topics (
    topic_id    SERIAL PRIMARY KEY,
    topic_code  TEXT NOT NULL UNIQUE,
    title        TEXT NOT NULL,
    category     TEXT NOT NULL
);

-- many-to-many: a document can cover several topics (exam domains) and vice versa
CREATE TABLE document_topics (
    document_id  INT NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
    topic_id    INT NOT NULL REFERENCES topics(topic_id)     ON DELETE RESTRICT,
    PRIMARY KEY (document_id, topic_id)
);

CREATE TABLE document_chunks (
    chunk_id       SERIAL PRIMARY KEY,
    document_id    INT  NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
    chunk_index    INT  NOT NULL CHECK (chunk_index >= 0),
    page_number    INT  CHECK (page_number > 0),
    section_label  TEXT,
    text           TEXT NOT NULL CHECK (length(text) > 0),
    vector_id      TEXT NOT NULL UNIQUE,          -- id of the matching ChromaDB record
    text_tsv       TSVECTOR GENERATED ALWAYS AS (to_tsvector('english', text)) STORED,
    UNIQUE (document_id, chunk_index)             -- blocks duplicate chunks on reindex
);

CREATE TABLE questions (
    question_id   SERIAL PRIMARY KEY,
    question_text TEXT NOT NULL CHECK (length(question_text) > 0),
    answer_text   TEXT,
    asked_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    response_ms   INT CHECK (response_ms >= 0)
);

CREATE TABLE retrieval_results (
    question_id      INT  NOT NULL REFERENCES questions(question_id)       ON DELETE CASCADE,
    chunk_id         INT  NOT NULL REFERENCES document_chunks(chunk_id)    ON DELETE CASCADE,
    retrieval_method TEXT NOT NULL CHECK (retrieval_method IN ('keyword', 'vector', 'hybrid')),
    rank             INT  NOT NULL CHECK (rank > 0),
    score            DOUBLE PRECISION,
    cited            BOOLEAN NOT NULL DEFAULT FALSE,   -- passage was cited in the generated answer
    PRIMARY KEY (question_id, chunk_id, retrieval_method)
);

CREATE TABLE evaluation_results (
    evaluation_id     SERIAL PRIMARY KEY,
    question_id       INT  NOT NULL REFERENCES questions(question_id) ON DELETE CASCADE,
    method            TEXT NOT NULL CHECK (method IN ('keyword', 'vector', 'hybrid')),
    relevance_grade   SMALLINT CHECK (relevance_grade BETWEEN 0 AND 2),   -- 0 none, 1 partial, 2 full
    correctness_grade TEXT CHECK (correctness_grade IN ('correct', 'partially_correct', 'incorrect')),
    citation_grade    SMALLINT CHECK (citation_grade BETWEEN 0 AND 2),
    notes             TEXT,
    UNIQUE (question_id, method)
);
