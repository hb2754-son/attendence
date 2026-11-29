# SQLite 연결과 테이블. SQL을 쓰는 곳은 이 파일을 거쳐 연결한다.

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

# 시험할 때는 ATTENDANCE_DB 환경 변수로 다른 파일을 지정한다.
DB_FILE = Path(os.environ.get("ATTENDANCE_DB") or Path(__file__).parent / "data" / "app.db")

TABLES = """
CREATE TABLE IF NOT EXISTS members (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    emp_no        TEXT NOT NULL UNIQUE,
    name          TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    line          TEXT NOT NULL,
    team          TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
-- 근무표 엑셀과 다르게 바꾼 칸만 저장한다.
CREATE TABLE IF NOT EXISTS shift_changes (
    emp_no     TEXT NOT NULL REFERENCES members (emp_no),
    work_date  TEXT NOT NULL,
    shift      TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    PRIMARY KEY (emp_no, work_date)
);
"""


def migrate(connection):
    """이전 버전에서 만든 DB의 부서 열을 지운다."""
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        columns = [row["name"] for row in connection.execute("PRAGMA table_info(members)")]
        if "dept" in columns:
            connection.execute("ALTER TABLE members DROP COLUMN dept")


@contextmanager
def connect():
    """연결을 열고, 끝나면 저장(오류가 나면 취소)한 뒤 닫는다."""
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_FILE, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(TABLES)
        migrate(connection)
        with connection:
            yield connection
    finally:
        connection.close()
