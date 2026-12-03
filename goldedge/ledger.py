"""SQLite experiment journal. A registration and every attempt are committed separately."""
from contextlib import closing
from datetime import UTC, datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sqlite3
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "local" / "registry.sqlite3"
HISTORICAL_DB = ROOT / "experiments" / "registry.sqlite3"
DB = Path(os.environ.get("GOLDEDGE_REGISTRY_DB") or DEFAULT_DB).resolve()


def now():
    return datetime.now(UTC).isoformat()


def code_hash():
    digest = sha256()
    for path in sorted((ROOT / "goldedge").rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
            digest.update(sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def connection(db):
    db = Path(db).resolve()
    if db == HISTORICAL_DB.resolve():
        raise ValueError("The tracked registry is historical; use the central registry")
    if db == DEFAULT_DB.resolve() and not db.is_file():
        raise FileNotFoundError("Central registry missing; reconcile or restore it before research")
    con = sqlite3.connect(db, timeout=15)
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript("""
        CREATE TABLE IF NOT EXISTS plans (
            id TEXT PRIMARY KEY, registered TEXT NOT NULL, spec TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS attempts (
            id TEXT PRIMARY KEY, plan TEXT NOT NULL REFERENCES plans(id),
            started TEXT NOT NULL, metadata TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS results (
            attempt TEXT PRIMARY KEY REFERENCES attempts(id), finished TEXT NOT NULL,
            status TEXT NOT NULL, evidence TEXT NOT NULL);
    """)
    return con


def register(plan, db=DB):
    fields = ("id", "kind", "question", "inputs", "method", "decision_rule")
    for key in fields:
        if not isinstance(plan.get(key), str) or not plan[key].strip():
            raise ValueError(f"missing registration field: {key}")
    if plan["id"] == "REPLACE-WITH-UNIQUE-ID":
        raise ValueError("assign a unique ID and complete the registration template")
    spec = json.dumps(plan, sort_keys=True)
    with closing(connection(db)) as con, con:
        con.execute("INSERT OR IGNORE INTO plans VALUES (?, ?, ?)", (plan["id"], now(), spec))
        if con.execute("SELECT spec FROM plans WHERE id=?", (plan["id"],)).fetchone()[0] != spec:
            raise ValueError("plan ID already reserved for different content; assign a new ID")


def start(plan_id, metadata, db=DB, *, once=False):
    attempt = str(uuid4())
    details = {**metadata, "python": sys.version, "platform": platform.platform(), "code_sha256": code_hash()}
    with closing(connection(db)) as con, con:
        if once:
            con.execute("BEGIN IMMEDIATE")
            if con.execute("SELECT 1 FROM attempts WHERE plan=? LIMIT 1", (plan_id,)).fetchone():
                raise ValueError("Frozen experiment already attempted; do not rerun")
        con.execute("INSERT INTO attempts VALUES (?, ?, ?, ?)",
                    (attempt, plan_id, now(), json.dumps(details, sort_keys=True)))
    return attempt


def finish(attempt, status, evidence, db=DB):
    if status not in ("accepted", "rejected", "inconclusive", "error", "completed"):
        raise ValueError("invalid result status")
    with closing(connection(db)) as con, con:
        con.execute("INSERT INTO results VALUES (?, ?, ?, ?)",
                    (attempt, now(), status, json.dumps(evidence, sort_keys=True)))


def history(db=DB):
    with closing(connection(db)) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute("""SELECT p.id AS plan,p.registered,p.spec,a.id AS attempt,a.started,
            a.metadata,r.finished,COALESCE(r.status,CASE WHEN a.id IS NULL THEN 'registered'
            ELSE 'unfinished' END) AS status,r.evidence FROM plans p
            LEFT JOIN attempts a ON a.plan=p.id LEFT JOIN results r ON r.attempt=a.id
            ORDER BY p.registered,a.started""")
        for row in rows:
            entry = dict(row)
            for key in ("spec", "metadata", "evidence"):
                if entry[key] is not None:
                    entry[key] = json.loads(entry[key])
            yield entry
