# 로그인한 뒤의 화면: 월별 근무표

import zipfile
from functools import partial

import pandas as pd
import streamlit as st

from db import DB_ERRORS, report_db_error
from members import LIST_COLUMNS
from schedule import ScheduleError, build_table, load_changes, save_change
from schedule_table import schedule_table
from ui import current_schedule, load_members, log_out, select_month_and_line


def save_edit(editor):
    # editor는 표를 그릴 때의 로그인 사번이다. 고친 직후 로그아웃해도 저장된다.
    edit = st.session_state.schedule_table.edit
    if not edit:
        return
    try:
        error = save_change(
            current_schedule(),
            str(edit.get("emp_no", "")),
            str(edit.get("date", "")),
            str(edit.get("shift", "")),
            editor=editor,
        )
    except DB_ERRORS as problem:
        error = f"저장하지 못했습니다. {report_db_error(problem)}"
    except (OSError, zipfile.BadZipFile, ScheduleError) as problem:
        error = f"저장하지 못했습니다. {problem}"
    # 번호를 올리면 표가 저장된 값을 다시 받아 그린다.
    st.session_state.revision = st.session_state.get("revision", 0) + 1
    st.session_state.edit_result = error or ""


@st.dialog("회원 목록", width="medium")
def show_members(members):
    # 창 안의 오류는 app.py에서 잡히지 않으므로, 화면에서 이미 읽은 목록을 받는다.
    st.caption(f"{len(members)}명")
    st.dataframe(
        pd.DataFrame(members, columns=LIST_COLUMNS),
        hide_index=True,
        alt="가입한 회원의 이름, 사번, 라인, 근무조 목록",
    )


user, members = load_members()

with st.container(
    horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"
):
    st.title("근무표", anchor=False, width="content")
    with st.container(horizontal=True, vertical_alignment="center", width="content"):
        st.text(f"{user['이름']}님 ({user['근무조']})", width="content")
        if st.button("근무 집계", icon=":material/bar_chart:", key="stats_button"):
            st.switch_page("app_pages/stats.py")
        if st.button("회원 목록", icon=":material/group:", key="members_button"):
            show_members(members)
        st.button("로그아웃", icon=":material/logout:", on_click=log_out, key="logout_button")

schedule, month, line = select_month_and_line(user)

result = st.session_state.pop("edit_result", None)
if result:
    st.error(result)
elif result == "":
    st.toast("저장했습니다.")

line_members = [member for member in members if member["라인"] == line]
table = build_table(month, schedule[month], line_members, load_changes(month))
table["revision"] = st.session_state.get("revision", 0)
schedule_table(table, key="schedule_table", on_edit=partial(save_edit, user["사번"]))
st.caption("D: 주간 / S: 오후 / G: 야간 / 휴: 휴무")
st.caption(
    "이름이 있는 줄의 칸을 누르면 고칠 수 있습니다. "
    "Enter 또는 다른 곳 누르기: 저장, Esc: 취소, 비우고 저장: 엑셀 근무로 되돌리기"
)
