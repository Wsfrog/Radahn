"""Migrações versionadas (PRAGMA user_version). Para mudar o esquema, ADICIONE uma
nova entrada com versão maior; nunca edite uma migração já publicada."""

MIGRATIONS: list[tuple[int, str]] = [
    (1, """
    CREATE TABLE IF NOT EXISTS devices (
        mac         TEXT PRIMARY KEY,
        hostname    TEXT,
        ip          TEXT,
        device_type TEXT,
        first_seen  TEXT NOT NULL,
        last_seen   TEXT NOT NULL,
        is_known    INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS traffic (
        ts          TEXT NOT NULL,
        mac         TEXT NOT NULL,
        bytes_sent  INTEGER NOT NULL,
        bytes_recv  INTEGER NOT NULL,
        connections INTEGER NOT NULL,
        dns_queries INTEGER NOT NULL,
        PRIMARY KEY (ts, mac),
        FOREIGN KEY (mac) REFERENCES devices(mac)
    );
    CREATE INDEX IF NOT EXISTS idx_traffic_ts ON traffic(ts);
    -- events é derivada (recalculada a cada análise): pode ser recriada com segurança
    DROP TABLE IF EXISTS events;
    CREATE TABLE events (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        ts       TEXT NOT NULL,
        mac      TEXT NOT NULL,
        severity INTEGER NOT NULL,      -- 1 = Atenção, 2 = Crítico
        metric   TEXT NOT NULL,
        actual   REAL,
        expected REAL,
        z_score  REAL,
        message  TEXT,
        UNIQUE (ts, mac, metric)
    );
    CREATE INDEX idx_events_ts ON events(ts);
    """),
]
