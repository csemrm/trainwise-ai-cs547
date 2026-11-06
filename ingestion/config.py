"""Environment config. Reads the git-ignored .env; its values override shell variables."""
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
            # .env wins over exported shell variables: a stale OPENAI_API_KEY in the
            # shell profile otherwise silently shadows the project's key (401 errors)
            os.environ[key.strip()] = value.strip()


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
