"""Environment config. Reads a git-ignored .env (without overriding real env vars)."""
import os
from pathlib import Path

import psycopg


def load_env(path: str | Path = ".env") -> None:
    p = Path(path)
    if not p.is_file():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


def connect(**overrides) -> psycopg.Connection:
    """Autocommit connection: transactions are explicit via `conn.transaction()`."""
    load_env()
    params = dict(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        dbname=os.getenv("POSTGRES_DB", "trainwise"),
        user=os.getenv("POSTGRES_USER", "trainwise"),
        password=os.getenv("POSTGRES_PASSWORD", ""),
        connect_timeout=5,
    )
    params.update(overrides)
    return psycopg.connect(autocommit=True, **params)
