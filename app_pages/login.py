# 로그인 화면

import streamlit as st

from members import EMP_NO_MESSAGE, authenticate, valid_emp_no
from ui import limit_to_emp_no, show_emp_no_warning

st.space("large")

with st.container(horizontal_alignment="center"):
    with st.container(width=400):
        st.title("근태프로그램", anchor=False, text_alignment="center")
        st.caption("사번과 비밀번호를 입력해서 로그인 하세요.", text_alignment="center")

        with st.form("login", border=False):
            emp_no = st.text_input("사번", placeholder="사번 입력", key="emp_no")
            password = st.text_input(
                "비밀번호",
                type="password",
                placeholder="비밀번호 입력",
                autocomplete="current-password",
                key="password",
            )
            left, right = st.columns(2, wrap=False)
            login_clicked = left.form_submit_button(
                "로그인", type="primary", width="stretch", key="login_button"
            )
            signup_clicked = right.form_submit_button(
                "회원가입", width="stretch", key="signup_button"
            )

        if signup_clicked:
            st.switch_page("app_pages/signup.py")

        if login_clicked:
            if emp_no.strip() and not valid_emp_no(emp_no):
                show_emp_no_warning(EMP_NO_MESSAGE)
            elif not emp_no.strip() or not password:
                st.error("사번과 비밀번호를 모두 입력하세요.")
            else:
                member = authenticate(emp_no, password)
                if member is None:
                    st.error("사번 또는 비밀번호가 맞지 않습니다.")
                else:
                    st.session_state.user = member["사번"]
                    st.rerun()

        limit_to_emp_no("사번", key="login_emp_no_limit")
