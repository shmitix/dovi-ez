"""SQLite persistence for dovi_web: settings, scan cache, job queue."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS scans (
    path       TEXT PRIMARY KEY,
    size       INTEGER NOT NULL,
    mtime_ns   INTEGER NOT NULL,
    status     TEXT NOT NULL,
    action     TEXT NOT NULL,
    scanned_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    kind        TEXT NOT NULL CHECK (kind IN ('scan', 'convert')),
    path        TEXT NOT NULL,
    state       TEXT NOT NULL DEFAULT 'queued'
                CHECK (state IN ('queued', 'running', 'done', 'failed')),
    exit_code   INTEGER,
    error       TEXT,
    log_path    TEXT,
    created_at  TEXT NOT NULL,
    started_at  TEXT,
    finished_at TEXT
);
"""

DEFAULTS = {"library_dirs": [], "tmp_dir": "/cache", "recursive": True}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(db_path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db(db_path) -> None:
    conn = connect(db_path)
    with conn:
        conn.executescript(SCHEMA)
    conn.close()


def get_settings(conn) -> dict:
    rows = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM settings")}
    return {
        "library_dirs": json.loads(rows.get("library_dirs", "[]")),
        "tmp_dir": rows.get("tmp_dir", DEFAULTS["tmp_dir"]),
        "recursive": rows.get("recursive", "1") == "1",
    }


def set_settings(conn, *, library_dirs, tmp_dir, recursive) -> None:
    values = {
        "library_dirs": json.dumps(list(library_dirs)),
        "tmp_dir": tmp_dir,
        "recursive": "1" if recursive else "0",
    }
    with conn:
        conn.executemany(
            "INSERT INTO settings(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            list(values.items()),
        )


def get_scan(conn, path):
    return conn.execute("SELECT * FROM scans WHERE path = ?", (str(path),)).fetchone()


def scan_is_fresh(conn, path, size: int, mtime_ns: int) -> bool:
    row = get_scan(conn, path)
    return row is not None and row["size"] == size and row["mtime_ns"] == mtime_ns


def save_scan(conn, path, size: int, mtime_ns: int, status: str, action: str) -> None:
    with conn:
        conn.execute(
            "INSERT INTO scans(path, size, mtime_ns, status, action, scanned_at) "
            "VALUES(?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(path) DO UPDATE SET size = excluded.size, mtime_ns = excluded.mtime_ns, "
            "status = excluded.status, action = excluded.action, scanned_at = excluded.scanned_at",
            (str(path), size, mtime_ns, status, action, utc_now()),
        )


def delete_scan(conn, path) -> None:
    with conn:
        conn.execute("DELETE FROM scans WHERE path = ?", (str(path),))


def enqueue_job(conn, kind: str, path) -> int:
    with conn:
        cur = conn.execute(
            "INSERT INTO jobs(kind, path, state, created_at) VALUES(?, ?, 'queued', ?)",
            (kind, str(path), utc_now()),
        )
    return cur.lastrowid


def next_queued_job(conn):
    return conn.execute("SELECT * FROM jobs WHERE state = 'queued' ORDER BY id LIMIT 1").fetchone()


def finish_job(conn, job_id, *, state, exit_code=None, error=None, log_path=None) -> None:
    with conn:
        conn.execute(
            "UPDATE jobs SET state = ?, exit_code = ?, error = ?, "
            "log_path = COALESCE(?, log_path), finished_at = ? WHERE id = ?",
            (state, exit_code, error, log_path, utc_now(), job_id),
        )


def mark_interrupted(conn) -> None:
    with conn:
        conn.execute(
            "UPDATE jobs SET state = 'failed', error = 'interrompu au redémarrage', "
            "finished_at = ? WHERE state = 'running'",
            (utc_now(),),
        )
