# 근무표 엑셀을 읽고, 회원 이름과 바꾼 근무를 합쳐 표를 만든다.

import re
from collections import Counter
from pathlib import Path

import openpyxl

from db import connect
from members import TEAMS, find_member

SCHEDULE_FILE = Path(__file__).parent / "근무표_2026-11_2028-10.xlsx"
MONTH_SHEET = re.compile(r"\d{4}-\d{2}")
MAX_SHIFT_LENGTH = 10
# 잔업: D, S, G 뒤에 숫자가 붙은 값. 02(O2)는 오피스 잔업. 숫자와 관계없이 1개로 센다.
OVERTIME = re.compile(r"[DSGO0][0-9]+", re.IGNORECASE)
LEAVE_TYPES = ["연차", "반차", "교육", "병가", "MR"]  # MR: 생리연차
PLAIN_SHIFTS = {"", "D", "S", "G", "휴"}


class ScheduleError(Exception):
    """근무표 파일의 모양이 달라 읽을 수 없을 때."""


def read_schedule(path):
    """월(YYYY-MM)별 날짜, 요일, 조별 근무를 돌려준다.

    줄은 A열의 이름(DAY, DATE, A조~D조)으로, 날짜 칸은 DAY 줄의 숫자로 찾는다.
    그래서 제목 줄이나 이름 열이 더해지거나 빠져도 읽을 수 있다.
    """
    workbook = openpyxl.load_workbook(path, data_only=True)
    schedule = {}
    for sheet in workbook.worksheets:
        if not MONTH_SHEET.fullmatch(sheet.title):
            continue
        rows = {}
        for row in sheet.iter_rows(values_only=True):
            label = str(row[0]).strip() if row and row[0] is not None else ""
            # 같은 조가 여러 줄이면 첫 줄의 근무를 쓴다.
            rows.setdefault(label, row)
        missing = [label for label in ["DAY", "DATE", *TEAMS] if label not in rows]
        if missing:
            raise ScheduleError(f"{sheet.title} 시트에 {', '.join(missing)} 줄이 없습니다.")
        columns = [
            index
            for index, value in enumerate(rows["DAY"])
            if isinstance(value, (int, float))
        ]
        if not columns:
            raise ScheduleError(f"{sheet.title} 시트의 DAY 줄에 날짜가 없습니다.")

        def cells(label):
            return [str(rows[label][i] or "").strip() for i in columns]

        schedule[sheet.title] = {
            "days": [int(rows["DAY"][i]) for i in columns],
            "weekdays": cells("DATE"),
            "teams": {team: cells(team) for team in TEAMS},
        }
    if not schedule:
        raise ScheduleError("이름이 YYYY-MM 형식인 시트가 없습니다.")
    return schedule


def load_changes(month):
    """해당 월에 바꾼 근무를 {(사번, 날짜): 근무}로 돌려준다."""
    with connect() as connection:
        rows = connection.execute(
            "SELECT emp_no, work_date, shift FROM shift_changes WHERE work_date LIKE ?",
            (f"{month}-%",),
        ).fetchall()
    return {(row["emp_no"], row["work_date"]): row["shift"] for row in rows}


def build_table(month, data, members, changes):
    """조별로 회원 한 명당 한 줄을 만든다. 회원이 없는 조는 빈 줄 하나를 둔다.

    base는 엑셀의 근무, cells는 바꾼 근무를 반영한 값이다.
    """
    dates = [f"{month}-{day:02d}" for day in data["days"]]
    rows = []
    for team in TEAMS:
        base = data["teams"][team]
        team_members = [member for member in members if member["근무조"] == team]
        for member in team_members or [None]:
            emp_no = member["사번"] if member else None
            rows.append(
                {
                    "team": team,
                    "name": member["이름"] if member else "",
                    "emp_no": emp_no,
                    "base": base,
                    "cells": [
                        changes.get((emp_no, date), shift)
                        for date, shift in zip(dates, base)
                    ],
                }
            )
    return {
        "month": month,
        "days": data["days"],
        "weekdays": data["weekdays"],
        "dates": dates,
        "rows": rows,
    }


def save_change(schedule, emp_no, work_date, shift, editor):
    """한 사람의 하루 근무를 바꾼다. 저장하지 못하면 이유를 돌려준다.

    값을 비우거나 엑셀과 같게 쓰면 바꾼 기록을 지운다.
    """
    member = find_member(emp_no)
    if member is None:
        return "회원 정보가 없어 저장하지 못했습니다."
    data = schedule.get(work_date[:7])
    dates = [f"{work_date[:7]}-{day:02d}" for day in data["days"]] if data else []
    if work_date not in dates:
        return "근무표에 없는 날짜입니다."
    shift = shift.strip()
    if len(shift) > MAX_SHIFT_LENGTH:
        return f"근무는 {MAX_SHIFT_LENGTH}자까지 입력할 수 있습니다."
    base = data["teams"][member["근무조"]][dates.index(work_date)]
    with connect() as connection:
        if shift in ("", base):
            connection.execute(
                "DELETE FROM shift_changes WHERE emp_no = ? AND work_date = ?",
                (emp_no, work_date),
            )
        else:
            connection.execute(
                "INSERT INTO shift_changes (emp_no, work_date, shift, updated_by)"
                " VALUES (?, ?, ?, ?)"
                " ON CONFLICT (emp_no, work_date) DO UPDATE SET"
                " shift = excluded.shift, updated_by = excluded.updated_by,"
                " updated_at = datetime('now', 'localtime')",
                (emp_no, work_date, shift, editor),
            )
    return None


def summarize(table):
    """표의 회원별 잔업과 휴가 개수를 잔업이 많은 순서로 돌려준다."""
    result = []
    for row in table["rows"]:
        if row["emp_no"] is None:
            continue
        counts = dict.fromkeys(["잔업", *LEAVE_TYPES], 0)
        others = Counter()
        for value in row["cells"]:
            text = value.replace(" ", "")
            if OVERTIME.fullmatch(text):
                counts["잔업"] += 1
            elif text.upper() in LEAVE_TYPES:
                counts[text.upper()] += 1
            elif text.upper() not in PLAIN_SHIFTS:
                others[text] += 1
        result.append(
            {
                "이름": row["name"],
                "조": row["team"],
                **counts,
                "기타": ", ".join(f"{name} {count}" for name, count in others.items()),
            }
        )
    result.sort(key=lambda item: (-item["잔업"], item["조"], item["이름"]))
    # 잔업 개수가 같으면 같은 순위다.
    ranks = [item["잔업"] for item in result]
    return [{"순위": ranks.index(item["잔업"]) + 1, **item} for item in result]
