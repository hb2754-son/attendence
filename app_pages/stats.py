# 라인별, 월별 잔업과 휴가 집계

import pandas as pd
import streamlit as st

from chart import ranking_chart
from members import find_member, list_members
from schedule import LEAVE_TYPES, build_table, load_changes, summarize
from toss_style import CSS, summary_cards
from ui import log_out, select_month_and_line

user = find_member(st.session_state.user)
if user is None:
    log_out()
    st.rerun()

st.html(CSS)

with st.container(horizontal_alignment="center"):
    with st.container(width=1200, gap="medium"):
        with st.container(
            horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"
        ):
            st.title("근무 집계", anchor=False, width="content")
            with st.container(horizontal=True, vertical_alignment="center", width="content"):
                if st.button("근무표로", icon=":material/calendar_month:", key="home_button"):
                    st.switch_page("app_pages/home.py")
                st.button(
                    "로그아웃", icon=":material/logout:", on_click=log_out, key="logout_button"
                )

        with st.container(key="card_filter"):
            schedule, month, line = select_month_and_line(user)

        line_members = [member for member in list_members() if member["라인"] == line]
        table = build_table(month, schedule[month], line_members, load_changes(month))
        rows = summarize(table)

        st.html(
            summary_cards(
                [
                    ("잔업 합계", sum(row["잔업"] for row in rows), "개"),
                    ("잔업한 사람", sum(row["잔업"] > 0 for row in rows), "명"),
                    *[(kind, sum(row[kind] for row in rows), "개") for kind in LEAVE_TYPES],
                ]
            )
        )

        if not rows:
            st.info(f"{line}에 등록한 회원이 없습니다.")
        else:
            with st.container(key="card_chart"):
                st.subheader("누가 많았나", anchor=False)
                kinds = ["잔업", *LEAVE_TYPES]
                kind = st.segmented_control(
                    "항목",
                    kinds,
                    default=kinds[0],
                    required=True,
                    key="chart_kind",
                    label_visibility="collapsed",
                )
                st.altair_chart(
                    ranking_chart(rows, kind),
                    theme=None,
                    alt=f"{line} {month} 회원별 {kind} 개수 막대그래프",
                )

            with st.container(key="card_table"):
                st.subheader("전체 표", anchor=False)
                st.dataframe(
                    pd.DataFrame(rows),
                    hide_index=True,
                    height="content",
                    alt=f"{line} {month} 회원별 잔업과 휴가 개수",
                )

        st.caption(
            "잔업: D, S, G 뒤에 숫자가 붙은 칸과 02(오피스 잔업). 칸 하나를 1개로 셉니다. "
            "MR: 생리연차. 열 제목을 누르면 그 항목으로 정렬합니다."
        )
