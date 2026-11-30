# DB 연결과 테이블. 부서원 정보는 Neon(PostgreSQL), 바꾼 근무는 SQLite에 둔다.
# SQL을 쓰는 곳은 이 파일을 거쳐 연결한다.

import logging
import os
import sqlite3
from contextlib import contextmanager
from functools import cache
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

# 이미 설정된 환경 변수는 .env.local 의 값으로 덮어쓰지 않는다.
load_dotenv(Path(__file__).parent / ".env.local", encoding="utf-8-sig")

# 바꾼 근무를 저장하는 SQLite 파일. 시험할 때는 ATTENDANCE_DB로 다른 파일을 지정한다.
# 회원 정보는 이 값과 관계없이 DATABASE_URL의 Neon에 저장되므로,
# 가입까지 시험할 때는 DATABASE_URL도 시험용 DB로 지정한다.
DB_FILE = Path(os.environ.get("ATTENDANCE_DB") or Path(__file__).parent / "data" / "app.db")

# 두 DB에서 나는 오류를 함께 잡을 때 쓴다.
DB_ERRORS = (sqlite3.Error, psycopg.Error)

logger = logging.getLogger(__name__)

# 근무표 엑셀과 다르게 바꾼 칸만 저장한다. 사번이 회원인지는 코드에서 확인한다.
SHIFT_CHANGES = """
CREATE TABLE IF NOT EXISTS shift_changes (
    emp_no     TEXT NOT NULL,
    work_date  TEXT NOT NULL,
    shift      TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    PRIMARY KEY (emp_no, work_date)
)
"""


def report_db_error(problem):
    """DB 오류의 원인은 콘솔에 남기고, 화면에 보여줄 문구를 돌려준다."""
    logger.error("DB 오류", exc_info=problem)
    if isinstance(problem, psycopg.OperationalError):
        return "회원 DB에 연결하지 못했습니다. 인터넷 연결과 DB 설정을 확인한 뒤 다시 시도해 주세요."
    return "DB 작업에 실패했습니다. 잠시 뒤 다시 시도해 주세요."


@cache
def member_pool():
    """Neon 연결은 만드는 데 오래 걸려, 만들어 둔 것을 다시 쓴다."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise psycopg.OperationalError(".env.local 에 DATABASE_URL이 없습니다.")
    return ConnectionPool(
        url,
        min_size=1,
        max_size=4,
        timeout=15,
        # Neon이 쉬는 동안 끊어진 연결은 쓰기 전에 새로 바꾼다.
        check=ConnectionPool.check_connection,
        # Neon의 pooler 주소에서는 준비된 구문(prepared statement)을 쓰지 않는다.
        kwargs={"autocommit": True, "prepare_threshold": None, "row_factory": dict_row},
        open=True,
    )


def connect_members():
    """부서원 정보가 있는 Neon에 연결한다. SQL 한 문장마다 바로 저장된다."""
    return member_pool().connection()


@contextmanager
def connect():
    """SQLite 연결을 열고, 끝나면 저장(오류가 나면 취소)한 뒤 닫는다."""
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_FILE, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute(SHIFT_CHANGES)
        with connection:
            yield connection
    finally:
        connection.close()
