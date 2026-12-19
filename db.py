import sqlite3
from datetime import datetime, timedelta

from events import log_event

DB_FILE = "linuxguard.db"


def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def now_text():
    return datetime.now().isoformat(timespec="seconds")


def pretty_duration(hours):
    if hours < 1:
        return f"{round(hours * 3600)} s"
    return f"{hours:g} h"


def init_db():
    with get_conn() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS attacks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ip TEXT NOT NULL,
                country TEXT NOT NULL,
                tries INTEGER NOT NULL,
                detected_at TEXT NOT NULL
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS blocked (
                ip TEXT PRIMARY KEY,
                blocked_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )"""
        )


def add_attack(ip, tries, country="Unknown"):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO attacks (ip, country, tries, detected_at) VALUES (?, ?, ?, ?)",
            (ip, country, tries, now_text()),
        )
    log_event("attack", f"ATTACK  {ip} ({country}) - {tries} failed tries")


def block_ip(ip, hours=24):
    expires = (datetime.now() + timedelta(hours=hours)).isoformat(timespec="seconds")
    with get_conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO blocked (ip, blocked_at, expires_at) VALUES (?, ?, ?)",
            (ip, now_text(), expires),
        )
    log_event("block", f"BLOCK   {ip} for {pretty_duration(hours)}")


def is_blocked(ip):
    with get_conn() as conn:
        row = conn.execute("SELECT 1 FROM blocked WHERE ip = ?", (ip,)).fetchone()
    return row is not None


def unblock_ip(ip):
    with get_conn() as conn:
        conn.execute("DELETE FROM blocked WHERE ip = ?", (ip,))
    log_event("unblock", f"UNBLOCK {ip} (block time over)")


def get_expired():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT ip FROM blocked WHERE expires_at <= ?", (now_text(),)
        ).fetchall()
    return [r["ip"] for r in rows]


def list_attacks():
    with get_conn() as conn:
        return conn.execute("SELECT * FROM attacks ORDER BY id DESC").fetchall()


def list_blocked():
    with get_conn() as conn:
        return conn.execute("SELECT * FROM blocked ORDER BY blocked_at DESC").fetchall()
