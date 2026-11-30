# 회원가입 화면

import psycopg
import streamlit as st

from db import report_db_error
from members import EMP_NO_MESSAGE, LINES, TEAMS, register
from ui import limit_to_emp_no, show_emp_no_warning

TEXT_KEYS = ["signup_name", "signup_emp_no", "signup_password"]
CHOICE_KEYS = ["signup_line", "signup_team"]


def submit():
    state = st.session_state
    try:
        error = register(
            state.signup_name,
            state.signup_emp_no,
            state.signup_password,
            state.signup_line,
            state.signup_team,
        )
    except psycopg.Error as problem:
        error = f"저장하지 못했습니다. {report_db_error(problem)}"
    if error:
        # 사번 조건은 경고창으로, 나머지는 화면의 안내 문구로 알린다.
        kind = "emp_no" if error == EMP_NO_MESSAGE else "error"
        state.signup_result = (kind, error)
        return
    state.signup_result = ("success", f"{state.signup_name.strip()}님, 가입했습니다.")
    for key in TEXT_KEYS:
        state[key] = ""
    for key in CHOICE_KEYS:
        state[key] = None


def row(label):
    """왼쪽에 항목 이름을 쓰고, 오른쪽 입력 칸을 돌려준다."""
    left, right = st.columns([1, 3], vertical_alignment="center", wrap=False)
    left.markdown(label)
    return right


def choice(label, options, key):
    """누르면 목록이 나오는 선택 칸."""
    row(label).selectbox(
        label,
        options,
        index=None,
        placeholder=f"{label} 선택",
        key=key,
        label_visibility="collapsed",
    )


st.space("large")

with st.container(horizontal_alignment="center"):
    with st.container(width=400):
        st.title("회원가입", anchor=False, text_alignment="center")

        with st.form("signup", border=False):
            row("이름").text_input("이름", key="signup_name", label_visibility="collapsed")
            row("사번").text_input("사번", key="signup_emp_no", label_visibility="collapsed")
            row("비밀번호").text_input(
                "비밀번호",
                type="password",
                autocomplete="new-password",
                key="signup_password",
                label_visibility="collapsed",
            )
            choice("라인", LINES, "signup_line")
            choice("근무조", TEAMS, "signup_team")
            row("").form_submit_button(
                "가입", type="primary", width="stretch", on_click=submit, key="join_button"
            )

        result = st.session_state.pop("signup_result", None)
        if result:
            kind, message = result
            if kind == "emp_no":
                show_emp_no_warning(message)
            else:
                (st.success if kind == "success" else st.error)(message)

        if st.button("로그인 화면으로", width="stretch", key="back_button"):
            st.switch_page("app_pages/login.py")

        limit_to_emp_no("사번", key="signup_emp_no_limit")
