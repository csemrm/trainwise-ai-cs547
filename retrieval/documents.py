"""Document lookup services (shared by the MCP server, UI and RAG citation tracing)."""
import psycopg

MAX_PASSAGES = 20  # per get_document call; use `offset` to continue


def list_documents(conn: psycopg.Connection) -> list[dict]:
    rows = conn.execute(
        """SELECT d.document_id, d.title, d.category, d.version,
                  (SELECT count(*) FROM document_chunks c WHERE c.document_id = d.document_id),
                  (SELECT max(page_number) FROM document_chunks c WHERE c.document_id = d.document_id),
                  COALESCE((SELECT array_agg(t.topic_code ORDER BY t.topic_code)
                            FROM document_topics dt JOIN topics t USING (topic_id)
                            WHERE dt.document_id = d.document_id), '{}')
           FROM documents d ORDER BY d.document_id"""
    ).fetchall()
    return [
        {"document_id": r[0], "title": r[1], "category": r[2], "version": r[3],
         "chunk_count": r[4], "last_page": r[5], "topics": r[6]}
        for r in rows
    ]


def _like_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def get_document(
    conn: psycopg.Connection,
    document_id: int,
    page: int | None = None,
    section: str | None = None,
    offset: int = 0,
) -> dict:
    """Document metadata plus passages in reading order, optionally limited to one PDF page
    and/or a section whose label contains `section` (case-insensitive)."""
    if not isinstance(document_id, int) or isinstance(document_id, bool) or document_id < 1:
        raise ValueError("document_id must be a positive integer")
    if page is not None and page < 1:
        raise ValueError("page must be a positive integer")
    if offset < 0:
        raise ValueError("offset must be >= 0")
    section = section.strip() if section else None

    meta = conn.execute(
        """SELECT d.title, d.category, d.version, d.file_path, d.content_hash,
                  COALESCE((SELECT array_agg(t.topic_code ORDER BY t.topic_code)
                            FROM document_topics dt JOIN topics t USING (topic_id)
                            WHERE dt.document_id = d.document_id), '{}'),
                  (SELECT count(*) FROM document_chunks c WHERE c.document_id = d.document_id),
                  (SELECT max(page_number) FROM document_chunks c WHERE c.document_id = d.document_id)
           FROM documents d WHERE d.document_id = %s""",
        (document_id,),
    ).fetchone()
    if meta is None:
        raise ValueError(f"document_id {document_id} not found")

    where, params = ["document_id = %s"], [document_id]
    if page is not None:
        where.append("page_number = %s")
        params.append(page)
    if section:
        where.append("section_label ILIKE %s")
        params.append(f"%{_like_escape(section)}%")
    clause = " AND ".join(where)

    total = conn.execute(f"SELECT count(*) FROM document_chunks WHERE {clause}", params).fetchone()[0]
    if total == 0:
        raise ValueError(
            f"no passages in document {document_id} match page={page!r} section={section!r} "
            f"(document has pages 1-{meta[7]})"
        )
    rows = conn.execute(
        f"""SELECT chunk_id, vector_id, chunk_index, page_number, section_label, text
            FROM document_chunks WHERE {clause} ORDER BY chunk_index LIMIT %s OFFSET %s""",
        [*params, MAX_PASSAGES, offset],
    ).fetchall()
    return {
        "document": {
            "document_id": document_id, "title": meta[0], "category": meta[1], "version": meta[2],
            "file_path": meta[3], "content_hash": meta[4], "topics": meta[5],
            "chunk_count": meta[6], "last_page": meta[7],
        },
        "passages": [
            {"chunk_id": r[0], "vector_id": r[1], "chunk_index": r[2], "page_number": r[3],
             "section_label": r[4], "text": r[5]}
            for r in rows
        ],
        "total_matching": total,
        "offset": offset,
        "returned": len(rows),
        "truncated": offset + len(rows) < total,
    }
