# 앱 시작점. 로그인 여부에 따라 보여줄 화면을 정한다.

import streamlit as st

from db import DB_ERRORS, report_db_error

st.session_state.setdefault("user", None)

logged_in = st.session_state.user is not None

# 화면 폭은 여기에서 한 번만 정한다. 화면 파일에서 다시 바꾸면
# 다시 그릴 때마다 좁은 폭이 잠깐(또는 계속) 보인다.
st.set_page_config(
    page_icon=":material/schedule:", layout="wide" if logged_in else "centered"
)

if not logged_in:
    pages = [
        st.Page("app_pages/login.py", title="로그인 · 근태프로그램", default=True),
        st.Page("app_pages/signup.py", title="회원가입 · 근태프로그램"),
    ]
else:
    pages = [
        st.Page("app_pages/home.py", title="근태프로그램", default=True),
        st.Page("app_pages/stats.py", title="근무 집계 · 근태프로그램"),
    ]

try:
    st.navigation(pages, position="hidden").run()
except DB_ERRORS as problem:
    st.error(report_db_error(problem))
