"""Implementações SQLite dos ports de repositório."""
from __future__ import annotations

from typing import Optional, Sequence

import pandas as pd

from ...domain.models import Device, Sample
from .database import TS_FMT, Database


def _s(ts) -> str:
    return pd.Timestamp(ts).strftime(TS_FMT)


class SqliteDeviceRepository:
    def __init__(self, db: Database):
        self.db = db

    def upsert_seen(self, samples: Sequence[Sample]) -> list[str]:
        agg: dict[str, dict] = {}
        for s in samples:                        # 1 passada: resume por MAC
            a = agg.setdefault(s.mac, dict(hostname=s.hostname, ip=s.ip, type=s.device_type,
                                           first=s.ts, last=s.ts))
            if s.ts >= a["last"]:
                a["ip"] = s.ip
            a["first"], a["last"] = min(a["first"], s.ts), max(a["last"], s.ts)
        new = []
        with self.db.connect() as conn:
            existing = {r[0] for r in conn.execute("SELECT mac FROM devices")}
            for mac, a in agg.items():
                if mac in existing:
                    conn.execute("UPDATE devices SET last_seen = MAX(last_seen, ?), "
                                 "first_seen = MIN(first_seen, ?), ip = ? WHERE mac = ?",
                                 (_s(a["last"]), _s(a["first"]), a["ip"], mac))
                else:   # nunca visto => entra como NÃO conhecido
                    conn.execute("INSERT INTO devices VALUES (?, ?, ?, ?, ?, ?, 0)",
                                 (mac, a["hostname"], a["ip"], a["type"], _s(a["first"]), _s(a["last"])))
                    new.append(mac)
        return new

    def add(self, d: Device) -> None:
        with self.db.connect() as conn:
            conn.execute("INSERT OR REPLACE INTO devices VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (d.mac, d.hostname, d.ip, d.device_type, _s(d.first_seen), _s(d.last_seen),
                          int(d.is_known)))

    def list(self) -> pd.DataFrame:
        with self.db.connect() as conn:
            return pd.read_sql_query("SELECT * FROM devices ORDER BY hostname", conn,
                                     parse_dates=["first_seen", "last_seen"])

    def mark_known(self, mac: str) -> None:
        with self.db.connect() as conn:
            conn.execute("UPDATE devices SET is_known = 1 WHERE mac = ?", (mac,))


class SqliteTrafficRepository:
    def __init__(self, db: Database):
        self.db = db

    def add(self, samples: Sequence[Sample]) -> None:
        rows = [(_s(s.ts), s.mac, s.bytes_sent, s.bytes_recv, s.connections, s.dns_queries) for s in samples]
        with self.db.connect() as conn:
            conn.executemany("INSERT OR REPLACE INTO traffic VALUES (?, ?, ?, ?, ?, ?)", rows)

    def load(self, start: Optional[pd.Timestamp] = None, end: Optional[pd.Timestamp] = None) -> pd.DataFrame:
        sql, params = "SELECT * FROM traffic WHERE 1=1", []
        if start is not None:
            sql += " AND ts >= ?"; params.append(_s(start))
        if end is not None:
            sql += " AND ts <= ?"; params.append(_s(end))
        with self.db.connect() as conn:
            return pd.read_sql_query(sql + " ORDER BY ts", conn, params=params, parse_dates=["ts"])

    def latest_ts(self) -> Optional[pd.Timestamp]:
        with self.db.connect() as conn:
            v = conn.execute("SELECT MAX(ts) FROM traffic").fetchone()[0]
        return pd.Timestamp(v) if v else None

    def purge_before(self, ts: pd.Timestamp) -> int:
        with self.db.connect() as conn:
            return conn.execute("DELETE FROM traffic WHERE ts < ?", (_s(ts),)).rowcount


class SqliteEventRepository:
    def __init__(self, db: Database):
        self.db = db

    def replace_since(self, since: pd.Timestamp, events: pd.DataFrame) -> None:
        with self.db.connect() as conn:
            conn.execute("DELETE FROM events WHERE ts >= ?", (_s(since),))
            if events.empty:
                return
            rows = [(_s(r.ts), r.mac, int(r.sev_rank), r.metric,
                     None if pd.isna(r.actual) else float(r.actual),
                     None if pd.isna(r.expected) else float(r.expected),
                     None if pd.isna(r.z_score) else float(r.z_score), r.message)
                    for r in events.itertuples()]
            conn.executemany("INSERT OR REPLACE INTO events (ts, mac, severity, metric, actual, expected, "
                             "z_score, message) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)

    def list(self, since: Optional[pd.Timestamp] = None) -> pd.DataFrame:
        sql, params = "SELECT * FROM events", []
        if since is not None:
            sql += " WHERE ts >= ?"; params.append(_s(since))
        with self.db.connect() as conn:
            return pd.read_sql_query(sql + " ORDER BY ts DESC", conn, params=params, parse_dates=["ts"])
