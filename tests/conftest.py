import uuid
from pathlib import Path

import psycopg
import pytest

from ingestion.config import connect

SQL_DIR = Path(__file__).resolve().parent.parent / "database" / "sql"


@pytest.fixture
def db():
    """Connection pinned to a throwaway schema with the real DDL; dropped afterwards."""
    try:
        conn = connect()
    except psycopg.OperationalError:
        pytest.skip("PostgreSQL not available (docker compose up -d)")
    schema = f"test_{uuid.uuid4().hex[:8]}"
    conn.execute(f"CREATE SCHEMA {schema}")
    conn.execute(f"SET search_path TO {schema}")
    for sql_file in sorted(SQL_DIR.glob("*.sql")):
        conn.execute(sql_file.read_text())
    yield conn
    conn.execute("SET search_path TO public")
    conn.execute(f"DROP SCHEMA {schema} CASCADE")
    conn.close()
