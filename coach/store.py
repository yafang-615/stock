"""Optimistic updates let learners use separate sessions during a model call."""

import hashlib
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from threading import Lock

import psycopg

from .common import ROOT, Problem, fresh

_initialized: set[str] = set()
_guard = Lock()


def connect():
    url = os.getenv("DATABASE_URL")
    if os.getenv("VERCEL") and not url:
        raise Problem("部署環境需設定持久化 PostgreSQL DATABASE_URL。", 503)
    path = os.getenv("FINCOACH_SQLITE") or str(ROOT / "instance/fincoach.sqlite3")
    db: sqlite3.Connection | psycopg.Connection
    if url:
        db = psycopg.connect(
            url, connect_timeout=5, prepare_threshold=None, sslmode="require"
        )
    else:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(path, timeout=5)
    key = url or path
    with _guard:
        if key not in _initialized:
            if url:
                db.execute("SELECT pg_advisory_xact_lock(327421, 1)")
                db.execute("CREATE SCHEMA IF NOT EXISTS fincoach_private")
                db.execute("SET LOCAL search_path TO fincoach_private")
            execute(
                db,
                "CREATE TABLE IF NOT EXISTS fc_sessions (id TEXT PRIMARY KEY, rev INTEGER NOT NULL, data TEXT NOT NULL)",
                (),
            )
            execute(
                db,
                "CREATE TABLE IF NOT EXISTS fc_limits (id TEXT PRIMARY KEY, bucket INTEGER NOT NULL, hits INTEGER NOT NULL)",
                (),
            )
            db.commit()
            _initialized.add(key)
    if url:
        db.execute("SET LOCAL search_path TO fincoach_private")
    return db


def execute(db, sql, values):
    if isinstance(db, psycopg.Connection):
        sql = sql.replace("?", "%s")

    return db.execute(sql, values)


def identify(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def create():
    token = secrets.token_urlsafe(32)
    sid = identify(token)
    with closing(connect()) as db:
        execute(
            db,
            "INSERT INTO fc_sessions (id,rev,data) VALUES (?,0,?)",
            (sid, json.dumps(fresh())),
        )
        db.commit()
    return token


def read(sid):
    with closing(connect()) as db:
        row = execute(
            db, "SELECT rev,data FROM fc_sessions WHERE id=?", (sid,)
        ).fetchone()
    if not row:
        raise Problem("學習階段已失效，請重新開啟首頁。", 401)
    return row[0], json.loads(row[1])


def save(sid, rev, state):
    data = json.dumps(state, ensure_ascii=False, separators=(",", ":"))
    if len(data.encode()) > 3_000_000:
        raise Problem("此階段的紀錄容量已滿，請先刪除大型教材。", 413)
    with closing(connect()) as db:
        cur = execute(
            db,
            "UPDATE fc_sessions SET data=?,rev=rev+1 WHERE id=? AND rev=?",
            (data, sid, rev),
        )
        if cur.rowcount != 1:
            raise Problem("另一個分頁剛更新了學習紀錄，請重新整理後再操作。", 409)
        db.commit()


def reserve_call(sid):
    bucket = int(time.time() // 3600)
    with closing(connect()) as db:
        for key, limit in [(sid, 40), ("global", 180)]:
            row = execute(
                db,
                """INSERT INTO fc_limits (id,bucket,hits) VALUES (?,?,1)
                ON CONFLICT(id) DO UPDATE SET bucket=excluded.bucket,
                hits=CASE WHEN fc_limits.bucket=excluded.bucket THEN fc_limits.hits+1 ELSE 1 END
                RETURNING hits""",
                (key, bucket),
            ).fetchone()
            if row[0] > limit:
                raise Problem("本時段模型呼叫額度已滿，請稍後再試。", 429)
        db.commit()
