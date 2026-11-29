# 회원 가입, 로그인 확인, 회원 조회. 비밀번호는 원문을 저장하지 않는다.

import hashlib
import hmac
import os
import re
import sqlite3

from db import connect

TEAMS = ["A조", "B조", "C조", "D조"]
LINES = ["1라인", "2라인", "3라인", "4라인", "5라인"]
LIST_COLUMNS = ["이름", "사번", "라인", "근무조"]
SELECT_LISTED = 'SELECT name AS "이름", emp_no AS "사번", line AS "라인", team AS "근무조" FROM members'


EMP_NO_LENGTH = 8
EMP_NO_PATTERN = re.compile(rf"[0-9]{{{EMP_NO_LENGTH}}}")
EMP_NO_MESSAGE = "사번은 숫자 8자리입니다. 다시 입력해 주세요."


def valid_emp_no(emp_no):
    """사번이 숫자 8자리인지 확인한다. 앞뒤 빈칸은 무시한다."""
    return EMP_NO_PATTERN.fullmatch(emp_no.strip()) is not None


def hash_password(password, salt=None):
    salt = salt or os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}:{digest.hex()}"


def password_matches(password, stored):
    salt = bytes.fromhex(stored.split(":")[0])
    return hmac.compare_digest(hash_password(password, salt), stored)


def register(name, emp_no, password, line, team):
    """회원을 저장한다. 저장하지 못하면 이유를 돌려준다."""
    name, emp_no = name.strip(), emp_no.strip()
    if emp_no and not valid_emp_no(emp_no):
        return EMP_NO_MESSAGE
    if not (name and emp_no and password and line in LINES and team in TEAMS):
        return "모든 항목을 입력하세요."
    try:
        with connect() as connection:
            connection.execute(
                "INSERT INTO members (emp_no, name, password_hash, line, team)"
                " VALUES (?, ?, ?, ?, ?)",
                (emp_no, name, hash_password(password), line, team),
            )
    except sqlite3.IntegrityError:
        return "이미 가입한 사번입니다."
    return None


def find_member(emp_no):
    """사번이 같은 회원의 정보를 돌려준다. 없으면 None."""
    with connect() as connection:
        row = connection.execute(f"{SELECT_LISTED} WHERE emp_no = ?", (emp_no,)).fetchone()
    return dict(row) if row else None


def authenticate(emp_no, password):
    """사번과 비밀번호가 맞는 회원을 돌려준다. 없으면 None."""
    emp_no = emp_no.strip()
    with connect() as connection:
        row = connection.execute(
            "SELECT password_hash FROM members WHERE emp_no = ?", (emp_no,)
        ).fetchone()
    if row is None or not password_matches(password, row["password_hash"]):
        return None
    return find_member(emp_no)


def list_members():
    """가입한 순서대로 목록에 보여줄 열만 돌려준다."""
    with connect() as connection:
        rows = connection.execute(f"{SELECT_LISTED} ORDER BY id").fetchall()
    return [dict(row) for row in rows]
