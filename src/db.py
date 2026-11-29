"""Database layer for UPI Shield.

Runs on SQLite by default (local development, file data/app.db).
If a DATABASE_URL is set (environment variable or Streamlit secret) it runs on Postgres instead,
so accounts and history survive restarts on hosts with a temporary file system.
"""
import hashlib
import hmac
import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

import imagehash
import pandas as pd

try:
    import psycopg2
except ImportError:  # only needed when DATABASE_URL is set
    psycopg2 = None


def get_secret(name: str, default=None):
    """Environment variable first, then Streamlit secrets. Never raises."""
    value = os.environ.get(name)
    if value:
        return value
    try:
        import streamlit as st
        return st.secrets.get(name, default)
    except Exception:
        return default


DATABASE_URL = get_secret("DATABASE_URL")
USE_PG = bool(DATABASE_URL)
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "app.db"

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_ATTEMPTS = 5
LOCK_MINUTES = 10

if USE_PG:
    _INTEGRITY_ERRORS = (psycopg2.IntegrityError,) if psycopg2 else ()
else:
    _INTEGRITY_ERRORS = (sqlite3.IntegrityError,)


def backend() -> str:
    return "postgres" if USE_PG else "sqlite"


# ----------------------------------------------------------------- connection
def _q(sql: str) -> str:
    """Queries are written with ? placeholders; Postgres wants %s."""
    return sql.replace("?", "%s") if USE_PG else sql


def _connect():
    if USE_PG:
        if psycopg2 is None:
            raise RuntimeError("DATABASE_URL is set but psycopg2 is not installed "
                               "(add psycopg2-binary to requirements.txt).")
        return psycopg2.connect(DATABASE_URL, connect_timeout=15)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)


class _Cur:
    """Small wrapper so the rest of the file does not care which database is used."""

    def __init__(self, cur):
        self.cur = cur

    def execute(self, sql, params=()):
        self.cur.execute(_q(sql), params)
        return self

    def rows(self) -> list:
        cols = [d[0] for d in self.cur.description]
        return [dict(zip(cols, r)) for r in self.cur.fetchall()]

    def one(self):
        r = self.cur.fetchone()
        if r is None:
            return None
        return dict(zip([d[0] for d in self.cur.description], r))

    def insert(self, sql, params=()) -> int:
        if USE_PG:
            self.execute(sql + " RETURNING id", params)
            return self.cur.fetchone()[0]
        self.execute(sql, params)
        return self.cur.lastrowid


@contextmanager
def _db():
    conn = _connect()
    try:
        yield _Cur(conn.cursor())
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _pk() -> str:
    return "SERIAL PRIMARY KEY" if USE_PG else "INTEGER PRIMARY KEY AUTOINCREMENT"


def _columns(c: _Cur, table: str) -> set:
    if USE_PG:
        c.execute("SELECT column_name FROM information_schema.columns "
                  "WHERE table_name = ? AND table_schema = current_schema()", (table,))
        return {r["column_name"] for r in c.rows()}
    c.execute(f"PRAGMA table_info({table})")
    return {r["name"] for r in c.rows()}


def init_db():
    pk = _pk()
    with _db() as c:
        c.execute(f"""CREATE TABLE IF NOT EXISTS users (
            id {pk},
            email TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
            pw_hash TEXT NOT NULL, salt TEXT NOT NULL, created_at TEXT,
            failed_attempts INTEGER DEFAULT 0, locked_until TEXT)""")
        c.execute(f"""CREATE TABLE IF NOT EXISTS screenshot_checks (
            id {pk},
            created_at TEXT, filename TEXT, score INTEGER, verdict TEXT,
            amount DOUBLE PRECISION, utr TEXT, txn_time TEXT, app TEXT, phash TEXT,
            verified INTEGER DEFAULT 0, user_id INTEGER,
            customer_name TEXT, payer_name TEXT, receiver_name TEXT)""")

        # databases created by older versions may miss some columns
        have = _columns(c, "screenshot_checks")
        for col, ddl in (("verified", "INTEGER DEFAULT 0"), ("user_id", "INTEGER"),
                         ("customer_name", "TEXT"), ("payer_name", "TEXT"),
                         ("receiver_name", "TEXT")):
            if col not in have:
                c.execute(f"ALTER TABLE screenshot_checks ADD COLUMN {col} {ddl}")

        c.execute("CREATE INDEX IF NOT EXISTS idx_checks_user ON screenshot_checks(user_id)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_checks_utr ON screenshot_checks(utr)")
        c.execute(f"""CREATE TABLE IF NOT EXISTS transaction_checks (
            id {pk},
            created_at TEXT, amount DOUBLE PRECISION, txn_type TEXT, hour INTEGER,
            probability DOUBLE PRECISION, risk_level TEXT)""")


# ----------------------------------------------------------------- accounts
def _hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)


def create_user(email: str, name: str, password: str):
    """Returns (user, error). Exactly one of them is None."""
    email, name = email.strip().lower(), name.strip()
    if len(name) < 2:
        return None, "Please enter your name."
    if not EMAIL_RE.match(email):
        return None, "Enter a valid email address."
    if len(password) < 8:
        return None, "Password must be at least 8 characters."
    salt = os.urandom(16)
    try:
        with _db() as c:
            uid = c.insert(
                "INSERT INTO users (email, name, pw_hash, salt, created_at) VALUES (?,?,?,?,?)",
                (email, name, _hash_password(password, salt).hex(), salt.hex(), _now()),
            )
    except _INTEGRITY_ERRORS:
        return None, "An account with this email already exists."
    return {"id": uid, "email": email, "name": name}, None


def authenticate(email: str, password: str):
    """Returns (user, error). Exactly one of them is None."""
    email = email.strip().lower()
    with _db() as c:
        row = c.execute("SELECT * FROM users WHERE email = ?", (email,)).one()
        if row is None:
            _hash_password(password, os.urandom(16))  # same time cost as a real check
            return None, "Wrong email or password."

        now = datetime.now()
        if row["locked_until"] and datetime.fromisoformat(row["locked_until"]) > now:
            return None, f"Too many wrong attempts. Try again in {LOCK_MINUTES} minutes."

        ok = hmac.compare_digest(
            _hash_password(password, bytes.fromhex(row["salt"])),
            bytes.fromhex(row["pw_hash"]),
        )
        if ok:
            c.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?",
                      (row["id"],))
            return {"id": row["id"], "email": row["email"], "name": row["name"]}, None

        attempts = (row["failed_attempts"] or 0) + 1
        if attempts >= MAX_ATTEMPTS:
            c.execute("UPDATE users SET failed_attempts = 0, locked_until = ? WHERE id = ?",
                      ((now + timedelta(minutes=LOCK_MINUTES)).isoformat(), row["id"]))
        else:
            c.execute("UPDATE users SET failed_attempts = ? WHERE id = ?", (attempts, row["id"]))
        return None, "Wrong email or password."


def delete_account(user_id: int):
    with _db() as c:
        c.execute("DELETE FROM screenshot_checks WHERE user_id = ?", (user_id,))
        c.execute("DELETE FROM users WHERE id = ?", (user_id,))


# ----------------------------------------------------------------- checks
def log_screenshot(res: dict, filename: str, user_id: int, customer_name=None) -> int:
    f = res["fields"]
    with _db() as c:
        return c.insert(
            """INSERT INTO screenshot_checks
               (created_at, filename, score, verdict, amount, utr, txn_time, app, phash,
                user_id, customer_name, payer_name, receiver_name)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (_now(), Path(str(filename)).name, res["score"], res["verdict"],
             f["amount"], f["utr"],
             f["datetime"].isoformat() if f["datetime"] else None,
             f["app"], res["phash"], user_id,
             (customer_name or "").strip()[:80] or None,
             f.get("payer_name"), f.get("receiver_name")),
        )


def mark_verified(record_id: int, user_id: int):
    """A user can only verify their own records."""
    with _db() as c:
        c.execute("UPDATE screenshot_checks SET verified = 1 WHERE id = ? AND user_id = ?",
                  (record_id, user_id))


def find_by_utr(utr: str) -> list:
    """All users' records. The caller must never show other users' details."""
    with _db() as c:
        return c.execute("SELECT * FROM screenshot_checks WHERE utr = ? ORDER BY id", (utr,)).rows()


def find_by_phash(phash: str, max_dist: int = 2) -> list:
    target = imagehash.hex_to_hash(phash)
    with _db() as c:
        rows = c.execute(
            "SELECT * FROM screenshot_checks WHERE phash IS NOT NULL ORDER BY id").rows()
    return [r for r in rows if target - imagehash.hex_to_hash(r["phash"]) <= max_dist]


_HISTORY_COLS = ["created_at", "filename", "score", "verdict", "amount", "utr", "app",
                 "verified", "customer", "paid_to"]


def screenshot_history(user_id: int) -> pd.DataFrame:
    with _db() as c:
        rows = c.execute(
            """SELECT created_at, filename, score, verdict, amount, utr, app, verified,
                      COALESCE(NULLIF(customer_name, ''), payer_name) AS customer,
                      receiver_name AS paid_to
               FROM screenshot_checks WHERE user_id = ? ORDER BY id DESC""",
            (user_id,)).rows()
    return pd.DataFrame(rows, columns=_HISTORY_COLS)


def delete_my_history(user_id: int):
    with _db() as c:
        c.execute("DELETE FROM screenshot_checks WHERE user_id = ?", (user_id,))


def clear_history():
    """Developer helper: wipes every user's checks."""
    with _db() as c:
        c.execute("DELETE FROM screenshot_checks")


# kept for the optional risk-scoring page / API
def log_transaction(txn: dict, res: dict):
    with _db() as c:
        c.execute(
            """INSERT INTO transaction_checks
               (created_at, amount, txn_type, hour, probability, risk_level)
               VALUES (?,?,?,?,?,?)""",
            (_now(), txn["amount"], txn["txn_type"], txn["hour"],
             res["fraud_probability"], res["risk_level"]),
        )


def transaction_history() -> pd.DataFrame:
    cols = ["created_at", "amount", "txn_type", "hour", "probability", "risk_level"]
    with _db() as c:
        rows = c.execute(
            "SELECT created_at, amount, txn_type, hour, probability, risk_level "
            "FROM transaction_checks ORDER BY id DESC").rows()
    return pd.DataFrame(rows, columns=cols)


def ping() -> str:
    """Quick connection check, used by the deployment self-test."""
    with _db() as c:
        c.execute("SELECT 1")
        return backend()


init_db()
