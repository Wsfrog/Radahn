"""Conexão SQLite, migrações e utilidades. WAL permite que o coletor (processo
separado) grave enquanto o dashboard lê."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .migrations import MIGRATIONS

TS_FMT = "%Y-%m-%d %H:%M:%S"


class Database:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path, timeout=30)
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def migrate(self) -> None:
        with self.connect() as conn:
            current = conn.execute("PRAGMA user_version").fetchone()[0]
            for version, sql in MIGRATIONS:
                if version > current:
                    conn.executescript(sql)
                    conn.execute(f"PRAGMA user_version = {int(version)}")

    def reset(self) -> None:
        with self.connect() as conn:
            conn.executescript("DROP TABLE IF EXISTS events; DROP TABLE IF EXISTS traffic; "
                               "DROP TABLE IF EXISTS devices; PRAGMA user_version = 0;")
        self.migrate()

    def schema_version(self) -> int:
        with self.connect() as conn:
            return conn.execute("PRAGMA user_version").fetchone()[0]

    def data_version(self) -> str:
        """Muda quando tráfego ou inventário mudam (chave de cache do dashboard)."""
        with self.connect() as conn:
            row = conn.execute(
                "SELECT (SELECT COUNT(*) FROM traffic), (SELECT MAX(ts) FROM traffic), "
                "(SELECT COUNT(*) || ':' || COALESCE(SUM(is_known), 0) FROM devices)").fetchone()
        return "|".join(str(x) for x in row)
