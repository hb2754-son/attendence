# 여러 화면에서 함께 쓰는 창과 입력 제한

import zipfile
from datetime import date

import streamlit as st

from members import EMP_NO_LENGTH, EMP_NO_MESSAGE, LINES, list_members
from schedule import SCHEDULE_FILE, ScheduleError, read_schedule

# 글자를 칠 때 바로 막아야 해서 브라우저에서 처리한다.
# React가 바뀐 값을 알아차리도록 기본 value 설정 함수를 쓴다.
DIGITS_ONLY_JS = """
export default function ({ data, parentElement, setTriggerValue }) {
  const selector = `input[aria-label="${data.label}"]`
  const setValue = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set
  // 다시 실행될 때 이전에 단 처리기를 먼저 없앤다.
  if (parentElement.onDigits) {
    document.removeEventListener("input", parentElement.onDigits, true)
  }
  parentElement.onDigits = (event) => {
    const input = event.target
    if (!(input instanceof HTMLInputElement) || !input.matches(selector)) return
    const typed = input.value
    const digits = typed.replace(/[^0-9]/g, "")
    const next = digits.slice(0, data.length)
    if (next !== typed) setValue.call(input, next)
    if (digits !== typed) setTriggerValue("blocked", true)
  }
  document.addEventListener("input", parentElement.onDigits, true)
  return () => document.removeEventListener("input", parentElement.onDigits, true)
}
"""

_DIGITS_ONLY = st.components.v2.component(
    "digits_only", html="<span></span>", js=DIGITS_ONLY_JS
)


@st.dialog("사번 확인")
def show_emp_no_warning(message):
    st.warning(message, icon=":material/warning:")
    if st.button("확인", type="primary", width="stretch", key="emp_no_ok"):
        st.rerun()


def limit_to_emp_no(label, *, key):
    """label 입력 칸에 숫자만, 사번 자릿수까지만 들어가게 하고 다른 글자는 경고창으로 알린다."""
    result = _DIGITS_ONLY(
        data={"label": label, "length": EMP_NO_LENGTH},
        key=key,
        on_blocked_change=lambda: None,
    )
    if result.blocked:
        show_emp_no_warning(EMP_NO_MESSAGE)


@st.cache_data(max_entries=2)
def load_schedule(path, modified):
    # modified가 바뀌면(엑셀을 저장하면) 다시 읽는다.
    return read_schedule(path)


def current_schedule():
    return load_schedule(str(SCHEDULE_FILE), SCHEDULE_FILE.stat().st_mtime)


def log_out():
    st.session_state.user = None
    st.session_state.pop("month", None)
    st.session_state.pop("line", None)


def load_members():
    """회원 목록을 한 번 읽어 (로그인한 회원, 전체 회원)을 돌려준다.

    로그인한 회원이 목록에 없으면 로그아웃한다.
    """
    members = list_members()
    user = next((m for m in members if m["사번"] == st.session_state.user), None)
    if user is None:
        log_out()
        st.rerun()
    return user, members


def month_label(month):
    return f"{month[:4]}년 {int(month[5:])}월"


def move(key, options, step):
    index = options.index(st.session_state[key]) + step
    st.session_state[key] = options[max(0, min(index, len(options) - 1))]


def stepper(title, key, options, text, helps):
    """값을 상자에 보여주고 ◀ ▶ 버튼으로 session_state[key]를 앞뒤로 바꾼다."""
    value = st.session_state[key]
    with st.container(horizontal=True, vertical_alignment="bottom", width="content"):
        # 직접 고르지 않으므로, 흐리게 보이는 입력 칸 대신 상자에 글자로 보여준다.
        st.html(
            f'<div style="margin-bottom:0.25rem; font-size:0.875rem">{title}</div>'
            f'<div id="{key}-label" style="height:2.5rem; line-height:2.5rem;'
            " padding:0 0.75rem; border:1px solid var(--st-border-color, #d9d9d9);"
            f' border-radius:0.5rem">{text}</div>',
            width=200,
        )
        st.button(
            "◀︎",
            help=helps[0],
            on_click=move,
            args=(key, options, -1),
            disabled=value == options[0],
            key=f"prev_{key}",
        )
        st.button(
            "▶︎",
            help=helps[1],
            on_click=move,
            args=(key, options, 1),
            disabled=value == options[-1],
            key=f"next_{key}",
        )


def select_month_and_line(user):
    """월과 라인 선택 칸을 그리고 (근무표, 월, 라인)을 돌려준다."""
    try:
        schedule = current_schedule()
    except FileNotFoundError:
        st.error(f"근무표 파일이 없습니다: {SCHEDULE_FILE.name}")
        st.stop()
    except (OSError, zipfile.BadZipFile, ScheduleError) as error:
        st.error(f"근무표 파일을 읽지 못했습니다. {error}")
        st.stop()

    months = sorted(schedule)
    this_month = date.today().strftime("%Y-%m")
    if st.session_state.get("month") not in months:
        st.session_state.month = this_month if this_month in months else months[0]
    month = st.session_state.month

    if st.session_state.get("line") not in LINES:
        st.session_state.line = user["라인"] if user["라인"] in LINES else LINES[0]
    line = st.session_state.line

    with st.container(horizontal=True, vertical_alignment="bottom", gap="large"):
        stepper("월", "month", months, month_label(month), ("이전 달", "다음 달"))
        stepper("라인", "line", LINES, line, ("이전 라인", "다음 라인"))
    return schedule, month, line
